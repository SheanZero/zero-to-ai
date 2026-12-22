"""R03 G04–G05。在隔离安装副本上逐次核对读路径、阶段状态、版本和文件原件。"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import tempfile
import unittest

from output_fixture import PROFILE as COLUMN
from test_r02_scope import ARTICLE, AUTHOR, PROBE, S, STATE, T, WRITE, snapshot

PHASES = ("discuss", "research", "outline", "write", "review")
BRIEF = "## Thesis\n初稿\n## Supporting Claims\n- 甲\n- 乙\n"
RESEARCH = "## §1 Evidence Cards\n### C1 — 甲\n### C2 — 乙\n"
OUTLINE = """## §1 Thesis Map
### Supporting
#### S1 · C1
## §2 Section Slices
### §2. 交叉
- **Core claim**：C1 + C2
```markdown
### §2. 围栏
- **Core claim**：C9
```
### §1. 引入
- **Core claim**：C1
"""
DRAFT = """## 序言
引子
## §2. 交叉
本节修正
~~~
## §9. 围栏
~~~
## §1. 引入
保留原文
## 附录
附录内容
"""
REVIEW = """## §1 Phase 1 — Skeptical Review
### HIGH issues
#### I1 · HIGH · `fact` · `S2 §3`
请在第二节补证据。
## §2 Phase 2 — Style Capture
不应采纳的风格候选
"""
PASSED = "## §1 Phase 1 — Skeptical Review\n无问题。\n"
STATUS = "review_failed"
REVISION = f"/szw-write {S} S2 --mode polish"
ROW_S = f"| {S} | {STATUS} | 2026-12-16 | {REVISION} |"
ROW_T = f"| {T} | draft_done | 2026-12-01 | /szw-review {T} |"
ACTIVE = "| Slug | Status | Last touched | Next action |\n|---|---|---|---|"
PROFILE = "## Stable Patterns（作者已确认）\n- 句子简洁\n"
CANDIDATE = "## Recent Edits（待合并的增量）\n- 候选短语\n- 候选短语\n"


def digest(raw: str) -> str:
    return sha256(raw.encode()).hexdigest()


def metadata(slug: str, status: str, *, stale: tuple[str, ...] = (), brief: str = BRIEF) -> str:
    """独立构造 ARTICLE.md。重做选题后 02–05 保留原依赖和文件摘要。"""
    title = "第一篇" if slug == S else "第二篇"
    raw = (BRIEF, RESEARCH, OUTLINE, DRAFT if slug == S else "Keep this draft")
    if status == "created":
        raw = ()
    elif status in ("review_failed", "review_passed") or "review" in stale:
        raw += (PASSED if status == "review_passed" else REVIEW,)
    stages, dependencies = {}, {}
    for stage, text in zip(PHASES, raw):
        stages[stage] = {"sha256": digest(text), "dependencies": dict(dependencies)}
        dependencies[stage] = digest(text)
    if "review" in stages:
        stages["review"]["passed"] = status == "review_passed"
    if "discuss" in stages:
        stages["discuss"]["sha256"] = digest(brief)
    pause = "paused_from: draft_done\n" if status == "paused" else ""
    return (f"---\nslug: {slug}\ntitle: {title}\ntype: build-notes\n"
            f"target_platforms: [blog]\nstatus: {status}\ncreated_at: 2026-12-01\n{pause}"
            f"stages: {json.dumps(stages)}\nstale: {json.dumps(stale)}\n---\n"
            f"\n## Source Material\n\n{AUTHOR}\n\n## Status Log\n")


class ReadingTests(unittest.TestCase):
    """真实进程，检查 stderr 与 stdout 互斥、首读边界、临时写入及全树字节。"""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "N"
        self.root.mkdir()
        install = self.base / "isolated install"
        shutil.copytree(WRITE, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = [sys.executable, "-B", install / "szw_core/cli.py"]
        subprocess.run([*self.cli, "init", self.root, "--profile"], cwd=self.base, check=True,
                       capture_output=True, input=json.dumps(COLUMN).encode(), timeout=10)
        subprocess.run([*self.cli, "check"], cwd=self.root, check=True,
                       capture_output=True, input=b"", timeout=10)
        self.article = self.root / "articles" / S
        self.other = self.root / "articles" / T
        self.state = self.root / STATE
        self.index = self.state.read_text(encoding="utf-8").replace(
            ACTIVE, f"{ACTIVE}\n{ROW_S}\n{ROW_T}", 1)
        config = json.loads((self.root / ".zero/szw-config.json").read_bytes())
        self.external = self.base / "never-open"
        self.external.write_bytes(b"private data")
        config["vault"] = {"path": str(self.external)}
        self.write({
            STATE: self.index,
            ARTICLE: metadata(S, STATUS),
            f"articles/{S}/01-brief.md": BRIEF,
            f"articles/{S}/02-research.md": RESEARCH,
            f"articles/{S}/03-outline.md": OUTLINE,
            f"articles/{S}/04-draft.md": DRAFT,
            f"articles/{S}/05-review.md": REVIEW,
            f"articles/{T}/ARTICLE.md": metadata(T, "draft_done"),
            f"articles/{T}/01-brief.md": BRIEF,
            f"articles/{T}/02-research.md": RESEARCH,
            f"articles/{T}/03-outline.md": OUTLINE,
            f"articles/{T}/04-draft.md": "Keep this draft",
            ".zero/szw-config.json": json.dumps(config),
            ".zero/szw-config.local.json": "never-open",
            ".zero/style-profile.md": PROFILE + CANDIDATE,
            ".zero/evidence/topic.md": "证据",
            "glossary/term.md": "术语",
            "editorial-adr/0001-test.md": "作者决定",
        })
        self.log = self.base / "access.log"
        (self.base / "sitecustomize.py").write_text(PROBE, encoding="utf-8")

    def write(self, entries: dict[str, str]) -> None:
        for name, raw in entries.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw.encode())

    def invoke(self, *args: str, cwd: Path | None = None, code: int = 0,
               watch: tuple[Path, ...] = ()) -> dict | str:
        self.log.write_bytes(b"")
        watched = [self.external, self.root / ".zero/szw-config.local.json", *watch]
        env = dict(os.environ, PYTHONPATH=str(self.base), ACCESS_LOG=str(self.log),
                   WATCHED=json.dumps(list(map(str, watched))), SZW_TEST_READ_ONLY="1")
        before = snapshot(self.base)
        result = subprocess.run([*self.cli, *args], cwd=cwd or self.root, env=env,
                                input=b"", capture_output=True, timeout=10)
        after = snapshot(self.base)
        changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
        self.assertEqual(changed - {self.log}, set(), result)
        self.assertEqual(self.log.read_bytes(), b"ready\n", result)
        self.assertEqual(result.returncode, code, result)
        self.assertEqual(result.stdout if code else result.stderr, b"", result)
        raw = (result.stderr if code else result.stdout).decode()
        self.assertTrue(raw.strip(), result)
        self.assertNotIn("Traceback", raw)
        self.assertNotIn("never-open", raw)
        return raw if code else json.loads(raw)

    def test_v08_v24_offline_help_and_first_read(self) -> None:
        catalog = self.invoke("help", watch=(self.root / ".zero", self.root / "articles"))
        self.assertEqual((len(catalog["commands"]), len(catalog["planned"])), (10, 16))
        self.assertEqual(self.invoke("help", cwd=self.base), catalog)
        self.write({"O/.zero/szw-config.json": "invalid", "O/.zero/STATE.md": "bad state"})
        old = self.root / "O"
        self.assertEqual(self.invoke("help", cwd=old, watch=(old / ".zero",)), catalog)
        watch = (old / STATE, old / ".zero/szw-config.json", self.state)
        for command in (("help", "--next"), ("progress",), ("prepare", "discuss")):
            self.assertIn("旧版", self.invoke(*command, cwd=old, watch=watch, code=1))
            self.assertIn("未建栏", self.invoke(*command, cwd=self.base, code=1))
        self.write({".szw-journal": "pending"})
        self.assertIn("recover", self.invoke("prepare", "write", code=11, watch=(self.state,)))

    def test_v08_v10_explicit_directory_and_ranking(self) -> None:
        active = self.invoke("progress", "active")
        self.assertEqual([r["slug"] for r in active["articles"]], [S, T])
        self.assertNotIn("Keep this draft", str(active))
        advice = self.invoke("help", "--next")
        self.assertEqual(active["global_recommendation"], {k: v for k, v in advice.items() if k != "selected_by"})
        self.assertEqual(self.invoke("help", "--next", "--slug", S)["next_action"], REVISION)
        self.assertEqual(self.invoke("progress"), active)
        samples = (("progress", "article"), *(("prepare", name) for name in PHASES))
        nested = self.article / "notes"
        nested.mkdir()
        for command in samples:
            with self.subTest(command=command):
                expected = self.invoke(*command, "--slug", S)
                self.assertEqual(expected, self.invoke(*command, cwd=nested))
                self.assertEqual(expected, self.invoke(*command, "--slug", S, cwd=self.other))
                self.assertEqual((expected["slug"], expected["status"], expected["next_action"]),
                                 (S, STATUS, REVISION))
                parsed = expected["artifacts"]
                self.assertEqual(parsed["claims"], {"C1": "甲", "C2": "乙"})
                self.assertEqual(parsed["research_claims"], ["C1", "C2"])
                self.assertEqual(list(parsed["outline"]), ["S2", "S1"])
                self.assertEqual(list(parsed["draft"]), ["S2", "S1"])
                self.assertEqual(parsed["outline"]["S2"]["claims"], ["C1", "C2"])
                self.assertEqual(parsed["repair_section"], "S2")
        self.assertEqual(self.invoke("progress", "--slug", S),
                         self.invoke("progress", "article", cwd=nested))
        self.assertEqual(self.invoke("progress", "completed")["completed_count"], 0)
        self.assertEqual(self.invoke("progress", "validate")["active_count"], 2)

    def test_v08_ambiguous_invalid_and_single_candidate(self) -> None:
        unrelated = (self.other / "04-draft.md",)
        message = self.invoke("prepare", "discuss", code=9, watch=unrelated)
        for token in ("第一篇", "第二篇", S, T, "review_failed", "draft_done"):
            self.assertIn(token, message)
        for slug in ("unknown", "../elsewhere", str(self.external), ""):
            self.invoke("prepare", "write", "--slug", slug, cwd=self.article, code=9)
        self.write({STATE: self.index.replace(ROW_T, "")})
        self.assertIn(T, self.invoke("prepare", "write", "--slug", S, code=9))
        header = "| Slug | Completed at | Disposition | Platforms |\n|---|---|---|---|"
        done = self.index.replace(ROW_T, "").replace(
            header, f"{header}\n| {T} | 2026-12-10 | published | blog |", 1)
        self.write({STATE: done, f"articles/{T}/ARTICLE.md": metadata(T, "completed")})
        self.assertEqual(self.invoke("progress", "completed")["articles"][0]["slug"], T)
        self.assertEqual(self.invoke("prepare", "write", watch=unrelated)["slug"], S)
        self.invoke("prepare", "write", cwd=self.other, code=9)

    def test_v08_paused_is_a_pointer_not_permission(self) -> None:
        self.write({STATE: self.index.replace(ROW_T, ROW_T.replace("draft_done", "paused")),
                    f"articles/{T}/ARTICLE.md": metadata(T, "paused"),
                    ".zero/.continue-here": json.dumps({"slug": T, "paused_from": "draft_done"})})
        self.assertEqual(self.invoke("progress", "article")["slug"], T)
        message = self.invoke("prepare", "discuss", code=9, watch=(self.other / "04-draft.md",))
        self.assertIn("恢复", message)
        self.assertEqual(self.invoke("prepare", "discuss", cwd=self.article)["slug"], S)
        self.assertEqual(self.invoke("prepare", "discuss", "--slug", S, cwd=self.other)["slug"], S)
        self.write({".zero/.continue-here": "slug: bad\npaused_from: draft_done\n"})
        self.invoke("progress", "validate", code=9)

    def test_v09_table_damage_and_cross_file_conflicts(self) -> None:
        broken = (
            self.index.replace(ROW_S, f"{ROW_S}\n{ROW_S}"),
            self.index.replace("## Active Articles", "## No table"),
            self.index.replace(ACTIVE, ACTIVE.splitlines()[0]),
            self.index.replace(ROW_S, ROW_S.replace("2026-12-16", "2026-02-30")),
            self.index.replace(ROW_S, ROW_S.replace(STATUS, "unknown")),
        )
        commands = (("progress", "validate"), ("progress", "active"), ("prepare", "write", "--slug", S))
        for idx, text in enumerate(broken):
            self.write({STATE: text})
            for command in commands:
                with self.subTest(case=idx, command=command):
                    self.assertIn("STATE", self.invoke(*command, code=3))
        self.write({STATE: self.index, ARTICLE: metadata(S, "draft_done")})
        for command in commands:
            message = self.invoke(*command, code=9)
            for token in (S, "draft_done", STATUS):
                self.assertIn(token, message)

    def test_v10_invalid_references_are_not_silently_dropped(self) -> None:
        for name, raw, error in (
            ("02-research.md", RESEARCH.replace("C2", "C9"), "C9"),
            ("03-outline.md", OUTLINE.replace("C2", "C9"), "C9"),
            ("03-outline.md", OUTLINE.replace("§1.", "§2."), "S2"),
            ("04-draft.md", DRAFT.replace("§1.", "§2."), "S2"),
            ("05-review.md", REVIEW.replace("S2", "S9"), "S9"),
        ):
            path = self.article / name
            previous = path.read_bytes()
            path.write_bytes(raw.encode())
            for command in (("progress", "validate"), ("progress", "article"), ("prepare", "write")):
                with self.subTest(file=name, command=command):
                    self.assertIn(error, self.invoke(*command, cwd=self.article, code=9))
            path.write_bytes(previous)

    def test_v08_v10_rerun_and_action_scope(self) -> None:
        for stage in ("discuss", "research", "outline"):
            result = self.invoke("prepare", stage, "--slug", S, "--rerun")
            self.assertTrue(result["rerun"])
            self.assertEqual(result["action"], "commit")
            self.assertEqual(result["article"]["source_material"], AUTHOR)
            self.assertEqual(result["artifacts"]["files"][stage],
                             {"discuss": BRIEF, "research": RESEARCH, "outline": OUTLINE}[stage])
            self.assertEqual(result["context"]["decisions"]["editorial-adr/0001-test.md"], "作者决定")
            if stage == "discuss":
                self.assertEqual(result["mode"], "multi_round")
            if stage == "research":
                self.assertEqual(result["context"]["execution"], "current_host")
                self.assertEqual(result["context"]["evidence"][".zero/evidence/topic.md"], "证据")
        for action in ("abort", "revalidate"):
            result = self.invoke("prepare", "discuss", "--action", action, cwd=self.article)
            self.assertEqual(result["action"], action)
        for args in (("review", "--action", "abort"), ("discuss", "--action", "abort", "--rerun"),
                     ("research", "--section", "S2"), ("write", "--section", "S9"),
                     ("write", "--section", "S02")):
            self.invoke("prepare", *args, cwd=self.article, code=9)
        (self.other / "01-brief.md").unlink()
        self.assertIn("01-brief", self.invoke("prepare", "write", "--slug", T, code=9))

    def test_v12_changed_brief_or_reviewed_draft_must_be_revalidated(self) -> None:
        row = f"| {S} | review_passed | 2026-12-16 | 旧建议 |"
        self.write({STATE: self.index.replace(ROW_S, row), ARTICLE: metadata(S, "review_passed"),
                    f"articles/{S}/05-review.md": PASSED})
        initial = self.invoke("progress", "--slug", S)
        self.assertEqual(initial["changed"], {})
        self.assertEqual(initial["stale"], [])
        for stage, name, original, downstream in (
            ("discuss", "01-brief.md", BRIEF, "research"),
            ("write", "04-draft.md", DRAFT, "review"),
        ):
            with self.subTest(stage=stage):
                path = self.article / name
                edited = original + "\r\n作者手改。\r\n"
                path.write_bytes(edited.encode())
                change = {stage: {"file": name, "old": digest(original), "new": digest(edited)}}
                action = f"prepare {stage} --slug {S} --action revalidate"
                article = self.invoke("progress", "--slug", S)
                summary = self.invoke("help", "--next", "--slug", S)
                active = self.invoke("progress", "active")
                self.assertIn({k: v for k, v in summary.items() if k != "selected_by"}, active["articles"])
                for result in (summary, article, self.invoke("prepare", stage, cwd=self.article),
                               self.invoke(*action.split())):
                    self.assertEqual(result["changed"], change)
                    self.assertEqual(result["stale"], list(PHASES[PHASES.index(stage) + 1:]))
                    self.assertEqual(result["next_action"], action)
                self.assertIn(name, self.invoke("progress", "validate", code=9))
                self.assertIn(action, self.invoke("prepare", downstream, cwd=self.article, code=9))
                path.write_bytes(original.encode())

    def test_v12_stale_downstream_references_do_not_block_upstream_work(self) -> None:
        brief = BRIEF.replace("- 乙\n", "")
        row = f"| {S} | brief_done | 2026-12-16 | /szw-research {S} |"
        self.write({STATE: self.index.replace(ROW_S, row),
                    ARTICLE: metadata(S, "brief_done", stale=PHASES[1:], brief=brief),
                    f"articles/{S}/01-brief.md": brief})
        for args in (("progress", "article"), ("prepare", "discuss"), ("prepare", "research", "--rerun")):
            result = self.invoke(*args, cwd=self.article)
            self.assertEqual(result["next_action"], f"/szw-research {S}")
            self.assertEqual(result["stale"], list(PHASES[1:]))
            self.assertEqual(result["changed"], {})
            self.assertIn("C2", result["artifacts"]["errors"]["research"])
            self.assertEqual(result["artifacts"]["files"]["outline"], OUTLINE)
            self.assertNotIn("不应采纳", str(result))
            self.assertIsNone(result["artifacts"]["repair_section"])
        self.assertIn("02-research", self.invoke("prepare", "write", cwd=self.article, code=9))

    def test_v12_v28_invalidated_review_cannot_steer_revision(self) -> None:
        self.write({f"articles/{S}/04-draft.md": DRAFT + "作者改稿\n"})
        for args in (("progress", "article"), ("prepare", "write", "--action", "revalidate")):
            result = self.invoke(*args, cwd=self.article)
            self.assertEqual(result["stale"], ["review"])
            self.assertEqual(result["artifacts"]["issues"], [])
            self.assertNotIn("feedback", result.get("context", {}))
            self.assertNotIn("补证据", str(result))
            self.assertNotIn("不应采纳", str(result))

    def test_v12_revalidation_preview_identifies_malformed_edit(self) -> None:
        malformed = DRAFT.replace("§1.", "§2.")
        self.write({f"articles/{S}/04-draft.md": malformed})
        result = self.invoke("prepare", "write", "--action", "revalidate", cwd=self.article)
        self.assertEqual(result["changed"]["write"]["new"], digest(malformed))
        self.assertEqual(result["artifacts"]["files"]["write"], malformed)
        self.assertIn("S2", result["artifacts"]["errors"]["write"])
        self.assertIn("S2", self.invoke("prepare", "review", cwd=self.article, code=9))

    def test_v13_prepared_versions_bind_target_scope_and_inputs(self) -> None:
        def version(*args: str, cwd: Path = self.root) -> str:
            result = self.invoke("prepare", *args, "--slug", S, cwd=cwd)
            self.assertRegex(result["version"], r"^[a-f0-9]{64}$")
            self.assertNotIn(str(cwd), str(result))
            return result["version"]

        scopes = [(stage,) for stage in PHASES] + [
            ("discuss", "--action", "abort"), ("discuss", "--action", "revalidate"),
            ("research", "--rerun"), ("write", "--section", "S2"), ("write", "--section", "S1"),
        ]
        versions = [version(*args) for args in scopes]
        self.assertEqual(len(set(versions)), len(scopes))
        self.assertEqual(version("discuss", "--action", "commit", cwd=self.article), versions[0])
        clone = self.base / "copy"
        shutil.copytree(self.root, clone)
        self.assertNotEqual(version("discuss", cwd=clone), versions[0])
        self.write({STATE: self.index.replace("2026-12-01", "2026-12-02")})
        self.assertEqual(version("discuss"), versions[0])
        self.write({"COLUMN.md": "操作前已改的专栏定位。"})
        self.assertNotEqual(version("discuss"), versions[0])

    def test_v13_external_edit_while_collecting_context_returns_no_version(self) -> None:
        """读到专栏定位后停住真实进程。锁外改动 04，旧材料不得带版本返回。"""
        # 只拦住准备上下文的实际读取，不能在签发版本时的首行检查就提前放行。
        pause = """
def barrier(frame, event, result):
    if (event == "return" and frame.f_code.co_name == "_text"
            and frame.f_globals.get("__name__") == "reading"
            and frame.f_locals.get("relative") == "COLUMN.md" and result is not None):
        sys.setprofile(None)
        os.write(2, b"ready\\n")
        os.read(0, 1)
sys.setprofile(barrier)
"""
        (self.base / "sitecustomize.py").write_text(PROBE + pause, encoding="utf-8")
        env = dict(os.environ, PYTHONPATH=str(self.base), ACCESS_LOG=str(self.log),
                   WATCHED="[]", SZW_TEST_READ_ONLY="1")
        draft = self.article / "04-draft.md"
        with subprocess.Popen([*self.cli, "prepare", "write", "--slug", S], cwd=self.root,
                              env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            self.assertTrue(select.select([process.stderr], [], [], 10)[0])
            self.assertEqual(process.stderr.readline(), b"ready\n")
            draft.write_bytes((DRAFT + "来自外部编辑器\n").encode())
            before = snapshot(self.base)
            stdout, stderr = process.communicate(b"1", timeout=10)
        self.assertEqual(process.returncode, 10, stderr)
        self.assertEqual(stdout, b"")
        self.assertIn("重新准备", stderr.decode())
        self.assertIn(S, stderr.decode())
        self.assertEqual(self.log.read_bytes(), b"ready\n")
        self.assertEqual(snapshot(self.base), before)

    def test_v10_v27_v28_only_explicit_style_and_scoped_history(self) -> None:
        def writing() -> dict:
            result = self.invoke("prepare", "write", "--section", "S2", cwd=self.article)
            self.assertEqual(result["section"], "S2")
            self.assertNotIn("候选短语", str(result))
            self.assertNotIn("不应采纳", str(result))
            self.assertNotIn("codex", str(result))
            context = result["context"]
            self.assertEqual(context["glossary"]["glossary/term.md"], "术语")
            self.assertIn("补证据", str(context["feedback"]))
            self.assertEqual(context["mode_recommendation"], "polish")
            return context

        ctx = writing()
        self.assertEqual(ctx["confirmed_style"], "- 句子简洁")
        style = ".zero/style-profile.md"
        self.write({style: PROFILE})
        self.assertEqual(writing(), ctx)
        self.write({style: "## Stable Patterns（频次 ≥ 3，已合并）\n- 候选短语\n" + CANDIDATE})
        self.assertEqual(writing()["confirmed_style"], "")
        history = f".zero/writing-history/{S}"
        latest = "11-polish-S2-2026-12-16T12-32.md"
        self.write({f"{history}/INDEX.md": "记录",
                    f"{history}/02-both-full-2026-12-14T12-32.md": DRAFT,
                    f"{history}/{latest}": "<!--\ntarget: S2\n-->\n\n## §2. 交叉\n原版本\n"})
        ctx = self.invoke("prepare", "review", cwd=self.article)["context"]
        self.assertEqual(ctx["execution"], "current_host")
        self.assertEqual(ctx["history"], {"count": 2, "index": "记录", "latest": latest})
        self.assertEqual(ctx["comparison"]["target"], "S2")
        diff = ctx["comparison"]["diff"]
        self.assertIn("本节修正", diff)
        self.assertIn("原版本", diff)
        self.assertNotIn("保留原文", diff)

    def test_v08_v24_context_rejects_linked_material(self) -> None:
        for stage, name in (("discuss", "editorial-adr/0001-test.md"),
                            ("write", ".zero/style-profile.md"),
                            ("research", ".zero/evidence/topic.md"),
                            ("review", f".zero/writing-history/{S}/INDEX.md")):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            original = path.read_bytes() if path.exists() else None
            path.unlink(missing_ok=True)
            path.symlink_to(self.external)
            self.assertIn("链接", self.invoke("prepare", stage, cwd=self.article, code=9))
            path.unlink()
            if original is not None:
                path.write_bytes(original)

    def test_v08_v24_same_priority_and_first_discussion_ignore_unknown_fields(self) -> None:
        for stage in self.article.glob("0*.md"):
            stage.unlink()
        source = metadata(S, "created").replace(
            "title:", 'wiki_refs: ["never-open"]\ntitle:')
        row = f"| {S} | created | 2026-12-16 | /szw-discuss {S} |"
        self.write({STATE: self.index.replace(ROW_S, row), ARTICLE: source})
        self.assertEqual(self.invoke("help", "--next")["slug"], T)
        self.assertEqual(self.invoke("progress", "--slug", S)["next_action"], f"/szw-discuss {S}")
        result = self.invoke("prepare", "discuss", cwd=self.article, watch=(self.other / "04-draft.md",))
        self.assertEqual(result["article"]["source_material"], AUTHOR)
        self.assertEqual(result["mode"], "first_round")
        self.assertEqual(result["artifacts"]["files"], {})
        self.assertEqual(self.invoke("prepare", "discuss", "--action", "abort",
                                     cwd=self.article)["context"], {})
