"""R12 V10、V11。升级前确认的旧 03 缺新字段：没有正文时先补大纲，已有正文的照常使用。"""

from __future__ import annotations

import json
import re
import unittest

from flow import DRAFT, FAILED, FILES, OUTLINE, S, SECTIONS
from output_fixture import body_digest, stamped
from r05_flow import HandoffCase

FIX = f"/szw-outline {S}"
OLD = re.sub(r"(?m)^- \*\*(?!Core claim).*\n", "", OUTLINE)
IMPORTED = "## 计时\n九秒。\n## 对照\n五秒。\n## 复测\n再测一次。\n"
TITLED = re.sub(r"(?m)^(### §\d\. (.+)\n)", lambda m: f"{m[1]}- **Original**：{m[2]} | {'edit' if m[2] == '计时' else 'keep'}\n",
                OUTLINE)


class OlderCase(HandoffCase):
    PARTIAL = False

    def command(self, *args: str, **options) -> dict:
        if args[0] == "new" and self.PARTIAL:
            source = self.base / "draft.md"
            source.write_text(IMPORTED, encoding="utf-8")
            args = (*args, "--from-file", str(source), "--approach", "partial_edit", "--scope=计时")
        return super().command(*args, **options)

    def adopt(self, content: str) -> None:
        """直接写盘旧 03，并同步 ARTICLE.md 里的摘要，使摘要和依赖都有效。"""
        path = self.article / FILES["outline"]
        old = body_digest(path.read_bytes())
        path.write_text(stamped(content), encoding="utf-8")
        article = self.article / "ARTICLE.md"
        text = article.read_text(encoding="utf-8")
        self.assertIn(old, text)
        article.write_text(text.replace(old, body_digest(path.read_bytes())), encoding="utf-8")

    def next_actions(self) -> set[str]:
        return {self.command("progress", "article", "--slug", S)["next_action"],
                self.command("progress", "active")["articles"][0]["next_action"],
                self.command("help", "--next")["next_action"]}


class UndraftedTests(OlderCase):
    def test_v10_drafting_waits_for_the_outline(self) -> None:
        self.through("outline")
        version = self.prepare("write")["version"]
        self.configure("write")
        self.adopt(OLD)
        state = self.state.read_bytes()
        for args, data in ((("prepare", "write", "--slug", S), None),
                           (("commit", "write", "--slug", S), {"version": version, "content": DRAFT, "mode": "draft",
                                                              "diff_summary": "起稿"})):
            self.command(*args, data=data, code=10 if data else 9)
        self.refused(("prepare", "write", "--slug", S), "S1", "Reader question", "Source", "S3")
        for stage in ("discuss", "research", "outline"):
            self.prepare(stage)
        self.command("progress", "validate")
        self.assertEqual(self.next_actions(), {FIX})
        self.assertEqual(self.state.read_bytes(), state)
        self.submit("outline")
        self.assertEqual(self.next_actions(), {f"/szw-write {S}"})
        self.assertEqual(self.submit("write")["status"], "draft_done")

    def refused(self, args: tuple[str, ...], *phrases: str) -> None:
        import subprocess
        import sys
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=self.root, env=self.env, capture_output=True)
        self.assertEqual((result.returncode, result.stdout), (9, b""))
        for phrase in (FIX, *phrases):
            self.assertIn(phrase, result.stderr.decode())

    def test_v10_commit_and_handoff_are_refused_with_a_current_version(self) -> None:
        """准备已被拦下，拿不到版本。直接用核心算出的有效版本，证明提交和交接各自也拦。"""
        self.through("outline")
        self.configure("write")
        self.adopt(OLD)
        version = self.issue("write")
        prepared = {"stage": "write", "slug": S, "version": version, "section": None, "rerun": False, "action": "commit"}
        self.local(prepared, code=9)
        self.handoff(prepared, code=9, sent=False)
        self.assertIn(FIX, self.message)

    def issue(self, stage: str) -> str:
        import subprocess
        import sys
        code = (f"import sys; sys.path.insert(0, {str(self.cli.parent)!r}); from pathlib import Path; import versions; "
                f"print(versions.issue(Path({str(self.root)!r}), {S!r}, {stage!r}))")
        return subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True).stdout.strip()


class DraftedTests(OlderCase):
    def test_v11_drafted_articles_go_on_as_before(self) -> None:
        self.through("write")
        self.adopt(OLD)
        self.assertEqual(self.next_actions(), {f"/szw-review {S}"})
        for section in self.prepare("write")["artifacts"]["outline"].values():
            self.assertEqual((section["question"], section["sources"], section["part"]), (None, [], None))
        self.configure("write")
        self.handoff(self.prepare("write"))
        self.configure("review")
        self.handoff(self.prepare("review"))
        self.assertEqual(self.submit("review", content=FAILED, verdict="review_failed")["status"], "review_failed")
        self.assertEqual(self.next_actions(), {f"/szw-write {S} S2 --mode polish"})
        self.assertEqual(self.submit("write", section="S2")["status"], "draft_done")
        self.assertEqual(self.submit("write", content=DRAFT + "补一句。\n")["status"], "draft_done")
        self.assertEqual(self.submit("review")["status"], "review_passed")
        kept = self.command("progress", "article", "--slug", S)["next_action"]
        self.assertNotIn("/szw-outline", kept)
        path = self.article / FILES["write"]
        path.write_text(path.read_text(encoding="utf-8") + "再补一句。\n", encoding="utf-8")
        self.assertEqual(self.submit("write", action="revalidate")["status"], "draft_done")

    def test_v11_refilled_outline_keeps_the_draft(self) -> None:
        self.through("review")
        self.adopt(OLD)
        saved = {stage: (self.article / FILES[stage]).read_bytes() for stage in ("write", "review")}
        result = self.submit("outline")
        self.assertEqual((result["status"], result["stale"]), ("outline_done", ["write", "review"]))
        self.assertEqual({stage: (self.article / FILES[stage]).read_bytes() for stage in saved}, saved)
        self.assertEqual(self.submit("write", action="revalidate")["status"], "draft_done")
        self.assertEqual((self.article / FILES["write"]).read_bytes(), saved["write"])


class PartialTests(OlderCase):
    PARTIAL = True
    # 保留的节只写 Original。
    CURRENT = re.sub(r"(?ms)^(### §[23]\. [^\n]+\n- \*\*Original\*\*[^\n]+\n).*?(?=^###|\Z)", r"\1", TITLED)

    WRITTEN = SECTIONS["S1"] + "## §2. 对照\n### 对照\n五秒。\n\n## §3. 复测\n### 复测\n再测一次。\n"

    def outlined(self) -> None:
        self.submit("discuss")
        self.submit("research")
        self.submit("outline", content=self.CURRENT.replace("#### S2 · C2\n", ""))

    def test_v10_missing_titles_also_wait(self) -> None:
        self.outlined()
        self.adopt(OUTLINE)
        self.command("prepare", "write", "--slug", S, code=9)
        self.assertEqual(self.next_actions(), {FIX})

    def test_v11_drafted_partial_article_is_not_handed_off(self) -> None:
        self.outlined()
        self.submit("write", content=self.WRITTEN)
        self.adopt(OUTLINE)
        for stage, section in (("write", None), ("write", "S1"), ("review", None)):
            with self.subTest(stage=stage, section=section):
                self.configure(stage)
                self.handoff(self.prepare(stage, section=section), code=9, sent=False)
                self.assertIn("手动", self.message)
        self.assertEqual(self.submit("write", section="S1", content=SECTIONS["S1"])["status"], "draft_done")


if __name__ == "__main__":
    unittest.main()
