"""V11、V14、V16、V23。只在真实 CLI 的合法准备与保存之间插入受控交接。"""

from __future__ import annotations

import json
import shutil

from flow import DRAFT, FAILED, FILES, REPAIR, RESEARCH, REVIEW, S, SECTIONS, T, new
from output_fixture import stamped
from r05_flow import ANSWERS, TARGETS, HandoffCase


class AuthorizationTests(HandoffCase):
    def test_v11_created_bad_root_routing_queries_and_cancel(self) -> None:
        self.configure("research")
        self.command("prepare", "research", code=9)
        self.command("handoff", "research", "--slug", S, data={}, code=10)
        self.submit("discuss")
        self.command(*new(T), readonly=False)
        self.command("prepare", "research", code=9)
        self.command("prepare", "research", "--slug", "not-here", cwd=self.article, code=9)
        self.command("handoff", "research", "--slug", "not-here", cwd=self.article, code=9)
        self.command("progress", "active")
        self.command("help", "--next", "--slug", S)
        self.command("check", cwd=self.article)
        self.assertEqual(self.command("prepare", "research", cwd=self.article),
                         self.prepare("research"))
        self.prepare("research", rerun=True)  # 取消，未请求执行
        for stage in ("discuss", "outline"):
            self.command("handoff", stage, "--slug", S, code=9)
        for name, code in ((".szw-journal", 11), (".zero/FORMAT", 1)):
            path = self.root / name
            if code == 1:
                path.unlink()  # 无标志的旧栏。标志损坏属于格式冲突 9。
            else:
                path.write_bytes(b"invalid")
            self.command("check", code=code)
            self.command("prepare", "research", "--slug", S, code=code)
            self.command("handoff", "research", "--slug", S, code=code)
            if code == 11:
                path.unlink()

    def test_v11_edit_before_prepare_requires_confirmed_whole_stage_revalidation(self) -> None:
        self.submit("discuss")
        for stage in ANSWERS:
            with self.subTest(stage=stage):
                if stage == "write":
                    self.submit("outline")
                self.configure(stage)
                self.submit(stage)
                path = self.article / FILES[stage]
                original = path.read_bytes()
                edited = (original.replace("五秒".encode(), "五秒钟".encode())
                          if stage == "write" else original + "补充说明。\n".encode())
                self.assertNotEqual(original, edited)
                path.write_bytes(edited)
                scope = {"section": "S2"} if stage == "write" else {}
                ordinary = self.prepare(stage, **scope)
                self.assertIn(stage, ordinary["changed"])
                self.assertNotEqual(ordinary["context"].get("execution"), "handoff")
                self.handoff(ordinary, code=9)
                check = self.prepare(stage, action="revalidate")
                self.assertNotEqual(check["context"].get("execution"), "handoff")
                self.handoff(check, code=10)
                self.local(check, confirmed=False, code=9)
                self.local(check)
                self.assertEqual(path.read_bytes(), edited)
                self.handoff(self.prepare(stage, **scope))

    def test_v23_only_one_stage_can_send_and_gemini_is_manual(self) -> None:
        """每阶段首次执行前轮流只开一个目标，验证关闭项不能借用其他授权。"""
        for stage, (tool, model) in TARGETS.items():
            self.configure(stage, tool, model, enabled=False)
        self.submit("discuss")
        for stage, (tool, model) in TARGETS.items():
            if stage == "write":
                self.submit("outline")
            for active, (name, version) in TARGETS.items():
                with self.subTest(stage=stage, enabled=active):
                    path = f"stages.{active}.auto"
                    self.command("config", "set", path, "true", "--expect-tool", name,
                                 "--expect-model", version, readonly=False)
                    prepared = self.prepare(stage)
                    context = prepared["context"]
                    if active == stage:
                        self.assertEqual(context["execution"], "handoff")
                        self.assertEqual(context["settings"], dict(tool=tool, model=model, auto=True))
                        self.handoff(prepared)
                    else:
                        self.assertNotEqual(context.get("execution"), "handoff")
                        self.handoff(prepared, code=9)
                        self.assertIn("手动", self.message)
                    self.command("config", "set", path, "false", readonly=False)
            self.configure(stage, tool, model)
            path = f"stages.{stage}"
            self.command("config", "set", path + ".tool", "gemini", readonly=False)
            self.assertEqual(self.command("config", "get", path)["value"],
                             dict(tool="gemini", model=model, auto=False))
            self.command("config", "set", path + ".auto", "true", "--expect-tool", "gemini",
                         "--expect-model", model, code=3)
            manual = self.prepare(stage)
            self.handoff(manual, code=9)
            self.assertIn("手动", self.message)
            self.assertIn("gemini", self.message)
            self.local(manual)
            self.configure(stage, tool, model, enabled=False)


class SubmissionTests(HandoffCase):
    def test_v14_local_decisions_evidence_review_history_and_section_bytes(self) -> None:
        for stage in ANSWERS:
            self.configure(stage)
        self.submit("discuss")
        research = self.prepare("research")
        high = RESEARCH.replace("**Risk**: L", "**Risk**: H", 1)
        candidate = self.handoff(research, reply=json.dumps({"content": high}))
        risk = dict(**candidate, high_risk_claims=["C1"], verdict="passed_with_high_risk")
        self.local(research, code=5, **risk)
        self.assertEqual(self.local(research, user_decision="accept", **risk)["status"], "research_done")
        self.assertEqual((self.article / FILES["research"]).read_bytes(), stamped(high).encode())
        self.submit("outline")
        write = self.prepare("write")
        self.assertEqual(self.local(write, **self.handoff(write))["status"], "draft_done")
        review = self.prepare("review")
        candidate = self.handoff(review, reply=json.dumps({"content": FAILED}))
        self.local(review, code=5, **candidate)
        self.assertEqual(self.local(review, **candidate, verdict="review_failed")["status"], "review_failed")
        edit = self.prepare("write", section="S2")
        replacement = self.handoff(edit)
        self.assertIn("去掉因果推断", self.received["feedback"][0])
        self.assertEqual(self.local(edit, **replacement)["stale"], ["review"])
        self.assertEqual((self.article / FILES["write"]).read_bytes(),
                         stamped(DRAFT.replace(SECTIONS["S2"], REPAIR)).encode())
        self.assertEqual((self.article / FILES["review"]).read_bytes(), stamped(FAILED).encode())
        updated = self.prepare("review")
        self.assertEqual(self.local(updated, **self.handoff(updated))["status"], "review_passed")
        self.assertEqual((self.article / FILES["review"]).read_bytes(), stamped(REVIEW).encode())
        self.command("progress", "validate")


class VersionTests(HandoffCase):
    def setUp(self) -> None:
        super().setUp()
        for stage in ANSWERS:
            self.configure(stage)
        self.through("review")

    def test_v16_version_required_and_each_scope_bound_in_both_directions(self) -> None:
        self.command(*new(T), readonly=False)
        self.through("review", T)
        clone = shutil.copytree(self.root, self.base / "clone")
        self.command("check", cwd=clone)
        ordinary = {stage: self.prepare(stage) for stage in ANSWERS}
        for stage, base in ordinary.items():
            with self.subTest(stage=stage):
                for bad in ({}, {"version": ""}, {"version": None}, {"version": 0}):
                    self.handoff(base, code=10, request=bad)
                repeated = self.prepare(stage, rerun=True)
                recheck = self.prepare(stage, action="revalidate")
                self.handoff(recheck, code=10)
                self.local(recheck, version=base["version"], code=10)
                for other, cwd in ((self.prepare(stage, cwd=clone), clone),
                                   (self.prepare(stage, slug=T), None), (repeated, None)):
                    self.handoff(base, request={"version": other["version"]}, code=10)
                    self.handoff(other, request={"version": base["version"]}, cwd=cwd, code=10)
                for key, other in ordinary.items():
                    if key != stage:
                        self.handoff(base, request={"version": other["version"]}, code=10)
                self.handoff(base)
                self.handoff(repeated)
        scopes = [ordinary["write"], self.prepare("write", section="S1"),
                  self.prepare("write", section="S2")]
        for source in scopes:
            for target in scopes:
                if source is not target:
                    self.handoff(target, request={"version": source["version"]}, code=10)
        again = self.prepare("write", section="S2", rerun=True)
        self.handoff(again, request={"version": scopes[-1]["version"]}, code=10)
        self.handoff(scopes[-1], request={"version": again["version"]}, code=10)
        self.handoff(again)

    def test_v16_originals_and_settings_before_during_and_after_send(self) -> None:
        brief = self.article / FILES["discuss"]
        for stage in ANSWERS:
            with self.subTest(stage=stage):
                prepared = self.prepare(stage)
                original = brief.read_bytes()
                temporary = brief.rename(self.base / "brief")
                self.handoff(prepared, code=10)
                temporary.rename(brief)
                self.command("config", "set", f"stages.{stage}.model", "replacement", readonly=False)
                self.handoff(prepared, code=10)
                self.configure(stage)
                prepared = self.prepare(stage)
                path = self.article / FILES[stage]
                saved = path.read_bytes()
                external = saved.decode() + "并发手改。\n"
                for probe in (True, False):
                    self.handoff(prepared, edit=(path, external), code=10, sent=not probe, probe_only=probe)
                    path.write_bytes(saved)
                settings = self.config.read_bytes()
                changed = json.loads(settings)
                changed["stages"][stage]["auto"] = False
                self.handoff(prepared, edit=(self.config, json.dumps(changed)), code=10, sent=True)
                self.config.write_bytes(settings)
                candidate = self.handoff(prepared)
                path.write_bytes(external.encode())
                self.local(prepared, code=10, **candidate)
                path.write_bytes(saved)
                self.assertEqual(brief.read_bytes(), original)

    def test_v16_other_article_does_not_invalidate_but_bound_files_do(self) -> None:
        self.command(*new(T), readonly=False)
        other = self.root / "articles" / T / FILES["write"]
        for stage in ANSWERS:
            with self.subTest(stage=stage):
                prepared = self.prepare(stage)
                other.write_text(f"PRIVATE_OTHER_{stage}", encoding="utf-8")
                self.handoff(prepared)
                for path in (self.state, self.article / "ARTICLE.md", *[self.article / f for f in FILES.values()]):
                    raw = path.read_bytes()
                    if path == self.state:
                        changed = raw.replace(f"| {S} |".encode(), f"| {S}  |".encode())
                    else:
                        changed = raw + b"\r\n"
                    self.assertNotEqual(changed, raw)
                    path.write_bytes(changed)
                    self.handoff(prepared, code=10)
                    path.write_bytes(raw)
