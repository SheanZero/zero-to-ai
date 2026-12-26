"""R03 G07。V18–20、V26–28、V31 的实际 CLI，含 V13 版本误用与 R01 D2–D5。"""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import shutil
import subprocess

from faults import pause
from flow import (BRIEF, CANDIDATE, DRAFT, EVIDENCE, FAILED, FILES, HISTORY, OUTLINE, POLISHED,
                  REDRAFT, REPAIR, RESEARCH, REVIEW, S, SECTIONS, STAGES, STYLE, T,
                  PipelineCase, arguments, new, payload, snapshot)
from output_fixture import body_digest, stamped
from test_r02_scope import PROBE
from test_r03_reading import ACTIVE, ROW_T, metadata

DONE = ("brief_done", "research_done", "outline_done", "draft_done", "review_passed")
CONTENTS = (BRIEF, RESEARCH, OUTLINE, DRAFT, REVIEW)
DRAFT_PATH = FILES["write"]
REVIEW_PATH = FILES["review"]


class PipelineTests(PipelineCase):
    """检查落盘结果，状态、字节与依赖摘要的预期独立于被测解析器。"""

    def other_draft(self) -> Path:
        """R01 旁稿 T，日期和原文字节固定，不参加主稿的任何提交。"""
        other = self.root / "articles" / T
        other.mkdir()
        (other / "ARTICLE.md").write_text(metadata(T, "draft_done"), encoding="utf-8")
        (other / DRAFT_PATH).write_bytes(b"Keep this draft")
        state = self.state.read_text(encoding="utf-8")
        state = state.replace(ACTIVE, ACTIVE + "\n" + ROW_T, 1)
        self.state.write_bytes(state.replace("Articles in progress: 1", "Articles in progress: 2").encode())
        return other

    def assert_status(self, result: dict, expected: str, stale: tuple[str, ...] = ()) -> None:
        """核对活动行、元数据、阶段摘要与读端建议。"""
        self.assertEqual(result["slug"], S)
        self.assertEqual(result["status"], expected)
        self.assertEqual(result["stale"], list(stale))
        self.assertIn(S, result["next_action"])
        header = (self.article / "ARTICLE.md").read_bytes().split(b"---\n")[1].decode().splitlines()
        self.assertIn("format_version: 2", header)
        self.assertIn(f"status: {expected}", header)
        stages = json.loads(next(line[8:] for line in header if line.startswith("stages: ")))
        dependencies = {}
        last = "review" if expected == "review_failed" else STAGES[DONE.index(expected)]
        for stage in STAGES[:STAGES.index(last) + 1]:
            digest = body_digest((self.article / FILES[stage]).read_bytes())
            self.assertEqual(stages[stage]["sha256"], digest)
            self.assertEqual(stages[stage]["dependencies"], dependencies)
            dependencies[stage] = digest
        if last == "review":
            self.assertIs(stages[last]["passed"], expected == "review_passed")
        rows = [line for line in self.state.read_text(encoding="utf-8").splitlines()
                if line.startswith(f"| {S} |")]
        self.assertEqual(len(rows), 1)
        self.assertIn(f"| {expected} |", rows[0])
        self.assertTrue(rows[0].endswith(f"| {result['next_action']} |"), rows[0])
        progress = self.command("progress", "--slug", S)
        for key in ("slug", "status", "next_action", "stale", "changed"):
            self.assertEqual(progress[key], result[key], key)
        self.assertEqual(progress["changed"], {})

    def test_v18_d5_chain_section_draft_repair_review_and_polish(self) -> None:
        started = datetime.now()
        for stage, status, content in zip(STAGES[:4], DONE, CONTENTS):
            result = self.submit(stage)
            self.assert_status(result, status)
            self.assertEqual((self.article / FILES[stage]).read_bytes(), stamped(content).encode())
        self.assertIn(BRIEF.splitlines()[1], (self.article / "ARTICLE.md").read_text(encoding="utf-8"))
        evidence = (self.root / EVIDENCE).read_text(encoding="utf-8")
        for fragment in ("### 材料 (2026-12-16)", "https://example.org/", "摘录", S, "C1"):
            self.assertEqual(evidence.count(fragment), 1, evidence)
        prepared = self.prepare("write", section="S2")["artifacts"]
        self.assertEqual(list(prepared["claims"]), ["C1", "C2"])
        self.assertEqual(prepared["research_claims"], ["C1", "C2"])
        self.assertEqual(prepared["outline"]["S2"]["claims"], ["C1", "C2"])
        self.assertEqual({k: v["content"] for k, v in prepared["draft"].items()},
                         {**SECTIONS, "S3": SECTIONS["S3"] + "\n"})
        self.command(*arguments("write", section="S9", prepare=True), code=9)
        self.submit("write", section="S2", content=REPAIR + SECTIONS["S3"], code=5)
        self.submit("write", section="S2", content=REDRAFT, mode="draft")
        draft = self.article / DRAFT_PATH
        self.assertEqual(draft.read_bytes(), stamped(DRAFT.replace(SECTIONS["S2"], REDRAFT)).encode())
        self.submit("review", content=FAILED, verdict="review_passed", code=5)
        result = self.submit("review", content=FAILED, verdict="review_failed", style_candidates=[])
        self.assert_status(result, "review_failed")
        self.assertEqual(result["next_action"], f"/szw-write {S} S2 --mode polish")
        prepared = self.prepare("write", section="S2")
        self.assertEqual(prepared["artifacts"]["repair_section"], "S2")
        self.assertIn("去掉因果推断", prepared["context"]["feedback"][0])
        self.assert_status(self.submit("write", section="S2"), "draft_done", ("review",))
        self.assertEqual(draft.read_bytes(), stamped(DRAFT.replace(SECTIONS["S2"], REPAIR)).encode())
        review = self.article / REVIEW_PATH
        self.assertEqual(review.read_bytes(), stamped(FAILED).encode())
        self.assertEqual(self.prepare("review")["context"]["comparison"]["diff_pct"], 0)
        self.assert_status(self.submit("review"), "review_passed")
        self.assertIn(CANDIDATE, (self.root / STYLE).read_text(encoding="utf-8"))
        polished = self.submit("write", mode="polish", content=POLISHED)
        self.assert_status(polished, "draft_done", ("review",))
        self.assertEqual(draft.read_bytes(), stamped(POLISHED).encode())
        self.assertEqual(review.read_bytes(), stamped(REVIEW).encode())
        self.assertEqual(self.command("progress")["global_recommendation"]["next_action"],
                         f"/szw-review {S}")
        self.command(*arguments("review", action="revalidate", prepare=True), code=9)

        history = self.root / HISTORY
        index = (history / "INDEX.md").read_text(encoding="utf-8")
        snapshots = sorted(history.glob("[0-9]*.md"))
        self.assertEqual(len(snapshots), 5)
        for path, prefix, body in zip(snapshots, ("01-draft-full-", "02-draft-S2-", "03-polish-S2-",
                                                 "04-kept-full-", "05-polish-full-"),
                                      (DRAFT, REDRAFT, REPAIR, DRAFT.replace(SECTIONS["S2"], REPAIR), POLISHED)):
            self.assertTrue(path.name.startswith(prefix), path.name)
            minute = datetime.strptime(path.stem[len(prefix):], "%Y-%m-%dT%H-%M")
            self.assertLessEqual(started - timedelta(minutes=1), minute)
            self.assertLessEqual(minute, datetime.now())
            number, mode, target, _ = prefix.split("-")
            row = f"| {number} | {minute:%Y-%m-%d %H:%M} | {mode} | {target} |"
            self.assertEqual(index.count(row), 1, index)
            self.assertEqual(path.read_bytes().split(b"-->\n\n", 1)[1], body.encode())

    def test_v18_d3_confirmations_risks_weak_sections_and_missing_inputs(self) -> None:
        other = self.other_draft()
        saved = snapshot(other)
        self.submit("discuss", confirmed=False, code=9)
        self.submit("discuss", alignment_check={"conflicts": ["超出范围"]}, code=5)
        self.submit("discuss", target_platforms=["blog"])
        self.assertEqual(self.prepare("research")["article"]["target_platforms"], ["blog"])
        self.command(*arguments("write", prepare=True), code=9)
        self.command(*arguments("write"), data=payload("write", ""), code=10)
        missing = RESEARCH.replace("- **Evidence Available**: 首次九秒，第二次五秒。\n", "")
        self.submit("research", content=missing, code=5)
        high = RESEARCH.replace("**Risk**: L", "**Risk**: H", 1)
        self.submit("research", content=high, code=4)
        risk = dict(content=high, high_risk_claims=["C1"], verdict="passed_with_high_risk")
        self.submit("research", **risk, code=5)
        self.assert_status(self.submit("research", **risk, user_decision="accept"), "research_done")
        self.command(*arguments("write", prepare=True), code=9)
        self.submit("outline", confirmed=False, code=9)
        self.submit("outline", verdict="weak_section_unresolved", code=5)
        self.submit("outline", content=OUTLINE.replace("C1 + C2", "C9"), code=9)
        self.submit("outline")
        self.command(*arguments("write", section="S2", prepare=True))
        for stage in ("research", "outline"):
            path = self.article / FILES[stage]
            original = path.read_bytes()
            path.write_bytes(original + "手改。\n".encode())
            self.command(*arguments("write", section="S2", prepare=True), code=9)
            path.write_bytes(original)
        for stage, mode in (("research", "draft"), ("outline", "polish")):
            args, data = self.request("write", mode=mode)
            path = self.article / FILES[stage]
            original = path.read_bytes()
            path.unlink()
            self.command(*args, data=data, code=10)
            self.command(*arguments("write", prepare=True), code=9)
            path.write_bytes(original)
        self.assertEqual(snapshot(other), saved)
        self.assertIn(ROW_T.encode(), self.state.read_bytes())
        self.assertFalse((self.article / DRAFT_PATH).exists())
        self.assertFalse((self.root / HISTORY).exists())

    def test_v19_d4_prepare_cancel_retry_and_invalidate_descendants(self) -> None:
        self.through("review")
        for stage in STAGES:
            with self.subTest(unchanged=stage):
                self.assertEqual(self.prepare(stage)["artifacts"]["files"][stage],
                                 CONTENTS[STAGES.index(stage)])
                args, data = self.request(stage, rerun=True)
                self.assertFalse(self.command(*args, data=data)["written"])
        for n in (2, 1, 0):
            stage = STAGES[n]
            downstream = STAGES[n + 1:]
            original = {s: (self.article / FILES[s]).read_bytes() for s in downstream}
            revised = CONTENTS[n] + "\n## 复核\n对照同一环境下的两次记录。\n"
            before = snapshot(self.root)
            result = self.submit(stage, rerun=True, content=revised,
                                 **({"updated_claims": []} if stage == "research" else {}))
            self.assert_status(result, DONE[n], downstream)
            self.assertEqual(result["next_action"], f"/szw-{downstream[0]} {S}")
            for item in downstream:
                self.assertEqual((self.article / FILES[item]).read_bytes(), original[item])
            after = snapshot(self.root)
            changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
            expected = {self.article / "ARTICLE.md", self.state, self.article / FILES[stage]}
            if stage == "research":  # 只多出一份旧 02 的快照。
                kept, = changed - expected
                self.assertEqual(kept.parent, self.root / HISTORY)
                self.assertRegex(kept.name, r"^research-01-\d{4}-\d\d-\d\dT\d\d-\d\d\.md$")
                self.assertEqual(kept.read_bytes(), stamped(CONTENTS[n]).encode())
                expected.add(kept)
            self.assertEqual(changed, expected)
            args, data = self.request(stage, rerun=True, content=revised)
            self.assertFalse(self.command(*args, data=data)["written"])
            self.command(*arguments("review", prepare=True), code=9)

    def test_v20_two_real_processes_share_a_prepared_version(self) -> None:
        """两个进程都停在取锁前。放行后一个落盘，另一个遇锁或版本失效。"""
        self.submit("discuss")
        for stage, status in (("research", "research_done"), ("write", "draft_done")):
            if stage == "write":
                self.submit("outline")
            args, data = self.request(stage)
            self.assertEqual(data["version"], self.prepare(stage, cwd=self.article)["version"])
            with pause(self.cli, self.root, *args, at="before:lock", data=data) as first, \
                    pause(self.cli, self.root, *args, at="before:lock", data=data) as second:
                self.assertNotEqual(first.process.pid, second.process.pid)
                first.release()
                second.release()
                winner, loser = sorted([first.result(), second.result()], key=lambda r: r.returncode)
            self.assert_status(self.check(winner, 0), status)
            self.assertIn(loser.returncode, (10, 11), loser)
            self.check(loser, loser.returncode)
            self.command(*args, data=data, code=10)
        self.assertEqual((self.root / EVIDENCE).read_bytes().count(b"**Used in**"), 1)
        self.assertEqual(len(list((self.root / HISTORY).glob("[0-9]*.md"))), 1)
        self.assertEqual((self.root / HISTORY / "INDEX.md").read_bytes().count(b"| 01 |"), 1)

    def test_v20_d2_invalid_advancement_and_independent_t_update(self) -> None:
        other = self.other_draft()
        self.through("review")
        args, data = self.request("write", mode="polish", content=POLISHED)
        no_version = {k: v for k, v in data.items() if k != "version"}
        self.command(*args, data={**no_version, "advance_status_to": "published"}, code=4)
        self.command(*args, data=no_version, code=10)
        self.command(*args, data={**data, "advance_status_to": "draft_done"}, code=6)
        self.assertEqual((self.article / DRAFT_PATH).read_bytes(), stamped(DRAFT).encode())

        # S 的版本仍应有效。锁外修改 T 的行、换行和文章笔记都须按原字节保留。
        later = ROW_T.replace("2026-12-01", "2026-12-02") + "\r\n"
        self.state.write_bytes(self.state.read_bytes().replace((ROW_T + "\n").encode(), later.encode()))
        with (other / "ARTICLE.md").open("ab") as note:
            note.write("旁稿的新笔记。\r\n".encode())
        saved = snapshot(other)
        self.assert_status(self.command(*args, data=data, readonly=False), "draft_done", ("review",))
        self.assertEqual(self.state.read_bytes().count(later.encode()), 1)
        self.assertNotIn(ROW_T.encode(), self.state.read_bytes())
        self.assertEqual(snapshot(other), saved)
        self.assertEqual((self.article / DRAFT_PATH).read_bytes(), stamped(POLISHED).encode())

    def test_v13_v26_new_target_and_replay_each_first_commit(self) -> None:
        for stage, status in zip(STAGES, DONE):
            args, data = self.request(stage)
            path = self.article / FILES[stage]
            self.assertFalse(path.exists())
            path.write_bytes(b"external\r\n")
            self.command(*args, data=data, code=10)
            path.unlink()
            result = self.command(*args, data=data, readonly=False, cwd=self.article)
            self.assert_status(result, status)
            self.command(*args, data=data, code=10)

    def test_v13_v26_every_stage_action_across_columns_articles_and_inputs(self) -> None:
        """两篇稿均已审，避免错误的目标自身缺前置。单次只换一个维度。"""
        self.through("review")
        self.command(*new(T), readonly=False)
        self.through("review", slug=T)
        clone = shutil.copytree(self.root, self.base / "N2")
        operations = [(s, a) for s in STAGES for a in ("commit", "revalidate")]
        operations.append(("discuss", "abort"))
        versions = {(s, a): self.prepare(s, action=a)["version"] for s, a in operations}
        for (stage, action), version in versions.items():
            with self.subTest(stage=stage, action=action):
                args = arguments(stage, action=action)
                data = payload(stage, version, action=action)
                self.command(*args, data={k: v for k, v in data.items() if k != "version"}, code=10)
                self.command(*args, data=data, cwd=clone, code=10)
                self.command(*arguments(stage, action=action, slug=T), data=data, code=10)
                for (s, a), wrong in versions.items():
                    if (stage == s and action != a) or (stage != s and action == a):
                        self.command(*args, data={**data, "version": wrong}, code=10)
                if action == "commit":
                    self.command(*arguments(stage, rerun=True), data=data, code=10)
                    rerun = self.prepare(stage, rerun=True)
                    self.command(*args, data={**data, "version": rerun["version"]}, code=10)
                path = self.article / FILES[stage]
                raw = path.read_bytes()
                try:
                    path.write_bytes(raw + b"\r\n")
                    self.command(*args, data=data, code=10)
                finally:
                    path.write_bytes(raw)
                if action != "abort":
                    result = self.command(*args, data=data, cwd=self.article)
                    self.assertFalse(result["written"])
        # 已准备的归档操作同样保护目标目录的不存在状态及整目录内容。
        args, data = self.request("discuss", action="abort")
        archive = self.root / "articles/archived" / S
        archive.mkdir(parents=True)
        self.command(*args, data=data, code=10)

    def test_v26_created_discussion_and_archive_swap_both_ways(self) -> None:
        """在未写入 01 的同一稿上互换版本，再分别以正确操作跨根与子目录提交。"""
        other = self.other_draft()
        clone = shutil.copytree(self.root, self.base / "N2")
        commit, proposal = self.request("discuss", cwd=self.article)
        abort, withdrawal = self.request("discuss", action="abort")
        self.command(*commit, data={**proposal, "version": withdrawal["version"]}, code=10)
        self.command(*abort, data={**withdrawal, "version": proposal["version"]}, code=10)
        self.command(*commit, data=proposal, cwd=clone, code=10)
        self.command(*abort, data=withdrawal, cwd=clone, code=10)

        original = snapshot(self.root)
        clone_article = clone / "articles" / S
        request = self.prepare("discuss", action="abort", cwd=clone)
        result = self.command(*abort, data={**withdrawal, "version": request["version"]},
                              cwd=clone_article, readonly=False)
        self.assertEqual(result["status"], "archived")
        self.assertEqual(snapshot(self.root), original)
        self.assertFalse(clone_article.exists())
        archived = clone / "articles/archived" / S / "ARTICLE.md"
        self.assertIn(withdrawal["reason"].encode(), archived.read_bytes())
        active, completed = (clone / ".zero/STATE.md").read_bytes().split(b"## Recently Completed")
        self.assertNotIn(S.encode(), active)
        self.assertIn(ROW_T.encode(), active)
        self.assertEqual(completed.count(S.encode()), 1)
        self.assertIn(b"| archived |", completed)
        self.command(*abort, data={**withdrawal, "version": request["version"]}, cwd=clone, code=10)

        saved = snapshot(other)
        self.assert_status(self.command(*commit, data=proposal, readonly=False), "brief_done")
        self.assertEqual((self.article / FILES["discuss"]).read_bytes(), stamped(BRIEF).encode())
        self.assertEqual(snapshot(other), saved)

    def test_v26_write_scope_swaps_and_cross_directory_success(self) -> None:
        self.through("write")
        requests = {target: self.request("write", section=target)
                    for target in (None, "S1", "S2")}
        for target, (args, data) in requests.items():
            for source, (_, other) in requests.items():
                if target != source:
                    self.command(*args, data={**data, "version": other["version"]}, code=10)
        args, data = requests["S2"]
        self.command(*args, data=data, cwd=self.article, readonly=False)
        revised = DRAFT.replace(SECTIONS["S2"], REPAIR)
        self.assertEqual((self.article / DRAFT_PATH).read_bytes(), stamped(revised).encode())
        fresh = SECTIONS["S1"].replace("九秒", "9 秒")
        args, data = self.request("write", cwd=self.article, section="S1", content=fresh)
        self.command(*args, data=data, readonly=False)
        self.assertEqual((self.article / DRAFT_PATH).read_bytes(),
                         stamped(revised.replace(SECTIONS["S1"], fresh)).encode())
        self.submit("write")
        self.assertEqual((self.article / DRAFT_PATH).read_bytes(), stamped(DRAFT).encode())

    def test_v27_codex_preference_neither_runs_a_tool_nor_enters_context(self) -> None:
        """PATH 替身和审计钩子观察真实子进程。对话文本的纸面走查另外记录。"""
        config = self.root / ".zero/szw-config.json"
        settings = json.loads(config.read_bytes())
        settings["subagents"] = {agent: "codex" for agent in
                                 ("evidence_researcher", "claim_diagnoser", "skeptical_reviewer")}
        for stage in ("research", "write", "review"):
            settings["stages"][stage].update(tool="codex", auto=False)
        config.write_bytes(json.dumps(settings).encode())
        fake, trace, audit = self.base / "codex", self.base / "called", self.base / "audit"
        fake.write_bytes(b'#!/bin/sh\necho invoked >> "$TRACE"\n')
        fake.chmod(0o700)
        self.env.update(PATH=str(self.base), TRACE=str(trace), PYTHONPATH=str(self.base),
                        ACCESS_LOG=str(audit), WATCHED="[]")
        (self.base / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
        subprocess.run(["codex"], cwd=self.root, env=self.env, check=True, timeout=5)
        self.assertEqual(trace.read_bytes(), b"invoked\n")
        trace.unlink()
        for stage in STAGES:
            prepared = self.prepare(stage)
            if stage in ("research", "review"):
                self.assertEqual(prepared["context"]["execution"], "current_host")
                self.assertNotIn("codex", json.dumps(prepared).lower())
            self.command(*arguments(stage), data=payload(stage, prepared["version"]), readonly=False)
        self.assertFalse(trace.exists())
        self.assertEqual(audit.read_bytes(), b"ready\n" * (2 * len(STAGES)))

    def test_v28_repeated_unconfirmed_edits_do_not_enter_other_draft(self) -> None:
        self.through("review")
        self.submit("write", content=POLISHED, mode="polish")
        second = {"category": "vocab", "detail": "大概 → 删除", "frequency": 20}
        self.submit("review", content=REVIEW + "\n复审无新增问题。\n",
                    style_candidates=[second, {"category": "vocab", "detail": CANDIDATE}])
        self.command(*new(T), readonly=False)
        self.through("outline", slug=T)
        path = self.root / STYLE
        stable, pending = path.read_text(encoding="utf-8").split("## Recent Edits（待确认）")
        for detail in (CANDIDATE, second["detail"]):
            self.assertNotIn(detail, stable)
            self.assertEqual(pending.count(detail), 1)
        self.assertEqual(self.prepare("write", slug=T)["context"]["confirmed_style"], "")
        stable += "\n- 数字统一写作汉字。\n"
        path.write_text(stable + "\n## Recent Edits（待确认）" + pending, encoding="utf-8")
        with_candidates = self.prepare("write", slug=T)
        self.assertEqual(with_candidates["context"]["confirmed_style"], "- 数字统一写作汉字。")
        for detail in (CANDIDATE, second["detail"]):
            self.assertNotIn(detail, json.dumps(with_candidates, ensure_ascii=False))
        path.write_text(stable, encoding="utf-8")
        without_candidates = self.prepare("write", slug=T)
        self.assertNotEqual(with_candidates.pop("version"), without_candidates.pop("version"))
        self.assertEqual(with_candidates, without_candidates)

    def test_v31_keep_edited_brief_and_reviewed_draft_then_continue(self) -> None:
        """旧提交、普通覆盖、未确认重验、确认后再改均不可改写手稿。"""
        self.through("review")
        for stage, next_stage, status, stale in (
            ("discuss", "research", "brief_done", STAGES[1:]),
            ("write", "review", "draft_done", ("review",)),
        ):
            path = self.article / FILES[stage]
            before = path.read_bytes()
            args, old = self.request(stage)
            first = before + "\r\n作者手改一。  \r\n".encode()
            path.write_bytes(first)
            self.command(*args, data=old, code=10)
            recommendation = self.command("help", "--next", "--slug", S)
            self.assertEqual(recommendation["next_action"],
                             f"prepare {stage} --slug {S} --action revalidate")
            self.command(*arguments(next_stage, prepare=True), code=9)
            self.submit(stage, code=9)
            prepared = self.prepare(stage, action="revalidate")
            self.assertEqual(prepared["changed"][stage], {
                "file": path.name, "old": body_digest(before), "new": body_digest(first),
            })
            args = arguments(stage, action="revalidate")
            data = payload(stage, prepared["version"], action="revalidate")
            self.command(*args, data={**data, "confirmed": False}, code=9)
            path.write_bytes(first + "又改了一次。  \r\n".encode())
            self.command(*args, data=data, code=10)
            saved = snapshot(self.root)
            result = self.submit(stage, action="revalidate", cwd=self.article)
            self.assert_status(result, status, stale)
            self.assertEqual(result["next_action"], f"/szw-{next_stage} {S}")
            after = snapshot(self.root)
            changed = {p for p in saved.keys() | after.keys() if saved.get(p) != after.get(p)}
            history = self.root / HISTORY
            manual = {history / "INDEX.md", *history.glob("02-manual-full-*.md")} if stage == "write" else set()
            self.assertEqual(len(manual), 2 if stage == "write" else 0)
            self.assertEqual(changed, {self.state, self.article / "ARTICLE.md", *manual})
            if stage == "discuss":
                # 手改接在最后一条主张后面，02 须照抄新的 C2。
                claim = self.prepare("research")["artifacts"]["claims"]["C2"]
                self.submit("research", content=RESEARCH.replace("两次运行的缓存状态不同。", " ".join(claim.split())),
                            updated_claims=["C2"])
                for current in STAGES[2:]:
                    self.submit(current)
            else:
                self.assertGreater(self.prepare("review")["context"]["comparison"]["diff_pct"], 0)
                self.assert_status(self.submit("review"), "review_passed")

    def test_v31_invalid_manual_structure_and_references_cannot_be_confirmed(self) -> None:
        self.through("review")
        malformed = {
            "discuss": BRIEF.replace("Supporting Claims", "未分配编号"),
            "research": RESEARCH.replace("C1", "C9"),
            "outline": OUTLINE.replace("C1 + C2", "C9"),
            "write": DRAFT.replace("§2.", "§1."),
            "review": FAILED.replace("S2", "S9"),
        }
        for stage, content in malformed.items():
            with self.subTest(stage=stage):
                path = self.article / FILES[stage]
                original = path.read_bytes()
                try:
                    path.write_bytes(content.encode())
                    self.submit(stage, action="revalidate", code=9)
                finally:
                    path.write_bytes(original)
