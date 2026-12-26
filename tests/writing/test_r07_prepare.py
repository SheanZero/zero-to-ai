"""R07 V10–V14。准备带出方式、范围和原件，失配即停，弃稿放行，交接不带原件正文。"""

from __future__ import annotations

import json
import unittest

from flow import SECTIONS, STAGES, payload, titled_outline
from r05_flow import HandoffCase
from r07_flow import DRAFT, FIELDS, MARK, ORIGINAL, S, STATE, ImportCase, adapted, digest, mapped

T = "2026-12-idea"
MIXED = "\ufeff\r\n# 雨后的河堤\r\n\r\n## 沿堤走\r\n\r\n我走了四十分钟。\r\n\r\n## 回程\r\n\r\n天黑前到家。\r\n".encode()
SENTENCE = "河堤第七级台阶上有一只蓝色搪瓷杯"


class PreparedCase(ImportCase):
    def setUp(self) -> None:
        super().setUp()
        self.bring(self.write("mixed.md", MIXED), "partial_edit", "--scope=沿堤走")
        self.original = self.folder() / ORIGINAL

    def submit(self, stage: str, slug: str, **changes) -> dict:
        """导入稿的大纲要逐个对应原稿标题，正文照抄保留的部分，其余阶段沿用默认正文。"""
        if (stage, slug) == ("outline", S):
            changes.setdefault("content", mapped(["沿堤走"]))
        if (stage, slug) == ("write", S):
            changes.setdefault("content", adapted(MIXED, ["沿堤走"]))
        return super().submit(stage, slug, **changes)

    def expected(self) -> dict:
        return {"path": f"articles/{S}/{ORIGINAL}", "source": "mixed.md", "sha256": digest(MIXED), "intact": True}

    def assert_prepared(self, prepared: dict) -> None:
        article = prepared["article"]
        self.assertEqual((article["approach"], article["edit_scope"]), ("partial_edit", ["沿堤走"]))
        content = article["original"]["content"]
        self.assertEqual(content.encode(), MIXED)
        self.assertEqual(article["original"], {**self.expected(), "content": content})

    def abort(self, slug: str) -> dict:
        prepared = self.prepare("discuss", slug, "--action", "abort")
        return self.run_cli("abort", "discuss", "--slug", slug,
                            data={"version": prepared["version"], "confirmed": True, "reason": "暂不写"})


class ReadingTests(PreparedCase):
    def test_v10_every_stage_returns_the_original(self) -> None:
        for stage in STAGES:
            with self.subTest(stage=stage):
                self.assert_prepared(self.prepare(stage, S))
                if stage != "review":
                    self.submit(stage, S)
                    self.assert_prepared(self.prepare(stage, S, "--action", "revalidate"))
        detail = self.run_cli("progress", "article", "--slug", S, readonly=True)["article"]
        self.assertEqual(detail["original"], self.expected())
        self.assertEqual((detail["approach"], detail["edit_scope"]), ("partial_edit", ["沿堤走"]))
        advice = self.run_cli("help", "--next", "--slug", S, readonly=True)
        self.assertEqual(advice["article"]["original"], self.expected())
        self.assertTrue(self.run_cli("progress", "validate", readonly=True)["valid"])

    def test_v10_idea_article_has_only_the_default_approach(self) -> None:
        self.new(slug=T)
        for stage in STAGES:
            article = self.prepare(stage, T)["article"]
            self.assertEqual(article["approach"], "from_scratch")
            self.assertFalse({"edit_scope", "original", "original_source", "original_sha256"} & article.keys())
            if stage != "review":
                self.submit(stage, T)
        self.assertEqual(self.run_cli("progress", "article", "--slug", T, readonly=True)["article"]["approach"],
                         "from_scratch")
        self.assertNotIn("article", self.run_cli("help", "--next", "--slug", T, readonly=True))

    def test_v11_damaged_original_stops_every_stage(self) -> None:
        for stage in STAGES[:-1]:
            self.submit(stage, S)
        self.submit("review", S)
        damaged = MIXED.replace("四十".encode(), "五十".encode())
        for state in ("edited", "missing", "link", "directory"):
            self.original.unlink(missing_ok=True)
            if state == "edited":
                self.original.write_bytes(damaged)
            if state == "link":
                self.original.symlink_to(self.outside / "mixed.md")
            if state == "directory":
                self.original.mkdir()
            for command in (*(("prepare", stage, "--slug", S, "--action", action) for stage in STAGES
                              for action in ("commit", "revalidate")), ("progress", "validate")):
                with self.subTest(state=state, command=command):
                    self.run_cli(*command, code=9)
                    for part in (ORIGINAL, digest(MIXED), "还原"):
                        self.assertIn(part, self.message)
                    if state == "edited":
                        self.assertIn(digest(damaged), self.message)
            with self.subTest(state=state):
                detail = self.run_cli("progress", "article", "--slug", S, readonly=True)["article"]
                self.assertEqual(detail["original"], {**self.expected(), "intact": False})
                advice = self.run_cli("help", "--next", "--slug", S, readonly=True)
                self.assertFalse(advice["article"]["original"]["intact"])
                self.run_cli("progress", "active", readonly=True)
                self.run_cli("help", "--next", readonly=True)
            if state == "directory":
                self.original.rmdir()
        self.original.write_bytes(MIXED)
        self.assert_prepared(self.prepare("review", S))
        self.assertTrue(self.run_cli("progress", "validate", readonly=True)["valid"])

    def test_v12_every_version_binds_the_original(self) -> None:
        for stage in STAGES:
            versions = {action: self.prepare(stage, S, "--action", action)["version"]
                        for action in ("commit", *(("abort",) if stage == "discuss" else ()))}
            self.original.write_bytes(MIXED + b"x")
            with self.subTest(stage=stage):
                self.run_cli("commit", stage, "--slug", S, data=payload(stage, versions["commit"]), code=10)
                if stage == "discuss":
                    self.run_cli("abort", "discuss", "--slug", S, code=10,
                                 data={"version": versions["abort"], "confirmed": True, "reason": "暂不写"})
            self.original.write_bytes(MIXED)
            self.submit(stage, S)

    def test_v12_version_binds_the_original(self) -> None:
        fields = self.imported()
        version = self.prepare("discuss", S)["version"]
        for change in (MIXED + b"x", None):
            with self.subTest(change=change):
                self.original.unlink()
                if change:
                    self.original.write_bytes(change)
                self.run_cli("commit", "discuss", "--slug", S, data=payload("discuss", version), code=10)
                self.assertFalse((self.folder() / "01-brief.md").exists())
                self.original.write_bytes(MIXED)
        self.assertEqual(self.submit("discuss", S)["status"], "brief_done")
        self.assertEqual(self.imported(), fields)
        self.assertEqual(len(fields), len(FIELDS))

    def test_v13_damaged_original_does_not_block_giving_up(self) -> None:
        for number, state in enumerate(("edited", "missing", "link", "directory")):
            slug = f"{S}-{number}"
            self.bring(self.write("own.md", DRAFT + str(number).encode()), slug=slug)
            original = self.folder(slug) / ORIGINAL
            original.unlink()
            if state == "edited":
                original.write_bytes(b"changed")
            if state == "link":
                original.symlink_to(self.outside / "own.md")
            if state == "directory":
                original.mkdir()
                (original / "note.txt").write_text("作者的附件", encoding="utf-8")
            if state in ("link", "directory"):
                with self.subTest(state=state):
                    self.prepare("discuss", slug, "--action", "abort", code=9)
                    self.assertIn(ORIGINAL, self.message)
                original.rename(self.outside / f"moved-{number}")
            with self.subTest(state=state):
                fields = self.imported(slug)
                self.abort(slug)
                target = self.root / "articles/archived" / slug
                self.assertFalse(self.folder(slug).exists())
                self.assertEqual((target / ORIGINAL).exists(), state == "edited")
                if state == "edited":
                    self.assertEqual((target / ORIGINAL).read_bytes(), b"changed")
                header = (target / "ARTICLE.md").read_text(encoding="utf-8").split("---\n")[1].splitlines()
                self.assertEqual([line for line in header if line in fields], fields)
                rows = [line for line in self.text(STATE).splitlines() if f"| {slug} |" in line]
                self.assertEqual(len(rows), 1)
                self.assertIn("| archived |", rows[0])

    def test_v13_idea_article_ignores_the_reserved_name(self) -> None:
        self.new(slug=T)
        (self.folder(T) / ORIGINAL).mkdir()
        self.assertNotIn("original", self.prepare("discuss", T)["article"])
        self.abort(T)
        self.assertTrue((self.root / "articles/archived" / T / ORIGINAL).is_dir())

    def test_v14_new_import_needs_the_first_stage(self) -> None:
        for command in (("research",), ("outline",), ("write",), ("review",), ("write", "--section", "S2"),
                        ("write", "--action", "revalidate")):
            with self.subTest(command=command):
                self.prepare(command[0], S, *command[1:], code=9)
                self.assertIn("缺少有效 01-brief.md", self.message)
                self.assertIn(f"/szw-discuss {S}", self.message)
        self.assertEqual({p.name for p in self.folder().iterdir()}, {"ARTICLE.md", ORIGINAL})


class ImportHandoffTests(HandoffCase):
    def command(self, *args: str, **options) -> dict:
        """主稿改由初稿导入，初稿里预置一句不应外发的文字。"""
        if args[0] == "new":
            source = self.base / MARK / "draft.md"
            source.parent.mkdir()
            source.write_text(f"## 计时\n\n{SENTENCE}。\n\n## 对照\n\n## 复测\n", encoding="utf-8")
            args = (*args, "--from-file", str(source), "--approach", "partial_edit",
                    "--scope=计时", "--scope=对照", "--scope=复测")
        return super().command(*args, **options)

    def test_v14_original_is_never_sent(self) -> None:
        self.submit("discuss")
        for stage in STAGES[1:]:
            if stage != "outline":
                with self.subTest(stage=stage):
                    self.configure(stage)
                    prepared = self.prepare(stage)
                    self.assertIn(SENTENCE, prepared["article"]["original"]["content"])
                    # 局部修改稿的全文候选只含所发的节，不带文首和附录。
                    self.handoff(prepared, reply=json.dumps({"content": "".join(SECTIONS.values())})
                                 if stage == "write" else None)
                    self.assertTrue(self.received)
                    sent = json.dumps(self.received, ensure_ascii=False)
                    for private in (SENTENCE, ORIGINAL, MARK, prepared["article"]["original"]["sha256"]):
                        self.assertNotIn(private, sent)
            self.submit(stage, **({"content": titled_outline(("计时 | edit",), ("对照 | edit",), ("复测 | edit",))}
                                  if stage == "outline" else
                                  {"content": "".join(SECTIONS.values())} if stage == "write" else {}))


if __name__ == "__main__":
    unittest.main()
