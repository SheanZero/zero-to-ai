"""R06 V14–V15。两份指引覆盖三种宿主，刷新仍逐块确认且不产生第三份文件。"""

from __future__ import annotations

import re

from r06_flow import BANNED, ColumnCase, snapshot

GUIDES = ("CLAUDE.md", "AGENTS.md")
RECORD = ".zero/guides.json"
KEY = "AGENTS.md:red-lines"
OTHER = "CLAUDE.md:style-prefs"
HEADING = "## 4. 原件保护\n"


class GuideTests(ColumnCase):
    def setUp(self) -> None:
        super().setUp()
        self.init()

    def tearDown(self) -> None:
        self.assertEqual({p.name for p in self.root.glob("*.md")},
                         {*GUIDES, "COLUMN.md", "EDITORIAL_CONTEXT.md", "ROADMAP.md"})

    def edit(self, name: str, old: str, new: str) -> None:
        path = self.root / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def changed(self, before: dict) -> set[str]:
        after = snapshot(self.root)
        return {p.relative_to(self.root).as_posix() for p in before.keys() | after.keys()
                if before.get(p) != after.get(p)}

    def test_v14_two_guides_for_three_hosts(self) -> None:
        text = self.text("AGENTS.md")
        entry = text.partition("[section: skill-routing, ")[2].partition("<!-- szw-init:auto-end")[0]
        for words in ("同时供 Codex 和 Antigravity 读取", "手动使用", "不自动调用"):
            self.assertIn(words, entry)
        sentences = [s for s in re.split(r"[。\n]", text) if "Antigravity" in s]
        self.assertTrue(sentences)
        for sentence in sentences:
            self.assertNotRegex(sentence, r"/szw-|\$szw-|\bagy\b|`")
        for name in GUIDES:
            self.assert_neutral(self.text(name), (*BANNED, "技术术语", "GEMINI"), name)
        preview = self.run_cli("guides", readonly=True)
        self.assertEqual({item["action"] for item in preview["changes"]}, {"keep"})
        self.assertEqual({item["key"].partition(":")[0] for item in preview["changes"]}, set(GUIDES))

    def test_v14_refresh_only_the_confirmed_block(self) -> None:
        original = self.text("AGENTS.md")
        self.edit("AGENTS.md", HEADING, HEADING + "手改一行\n")
        self.edit("AGENTS.md", "## 用户自定义区\n", "## 用户自定义区\n\n自己的约定  \n")
        self.edit("CLAUDE.md", "## 6. 写作风格\n", "## 6. 写作风格\n另一处手改\n")
        self.assertEqual(self.run_cli("guides", readonly=True)["required"], [OTHER, KEY])
        preview = self.run_cli("guides", "--only", KEY, readonly=True)
        self.assertEqual(preview["required"], [KEY])
        before = snapshot(self.root)
        result = self.run_cli("guides", "--only", KEY, "--apply",
                              data={"version": preview["version"], "confirm": [KEY]})
        self.assertIn("AGENTS.md", result["updated"])
        self.assertLessEqual(self.changed(before), {"AGENTS.md", RECORD})
        self.assertEqual(self.text("AGENTS.md"),
                         original.replace("## 用户自定义区\n", "## 用户自定义区\n\n自己的约定  \n"))
        self.assertIn("另一处手改", self.text("CLAUDE.md"))

    def test_v14_both_guides_and_record_update_together(self) -> None:
        for name in GUIDES:
            template = self.install / "szw-init/templates" / name
            text = template.read_text(encoding="utf-8")
            template.write_text(text.replace(HEADING, HEADING + "新版说明\n"), encoding="utf-8")
        preview = self.run_cli("guides", readonly=True)
        self.assertEqual(preview["required"], [])
        before = snapshot(self.root)
        result = self.run_cli("guides", "--apply", data={"version": preview["version"], "confirm": []})
        self.assertEqual(set(result["updated"]), {*GUIDES, RECORD})
        self.assertEqual(self.changed(before), {*GUIDES, RECORD})

    def test_v15_stale_unconfirmed_and_broken(self) -> None:
        self.edit("AGENTS.md", HEADING, HEADING + "手改一行\n")
        preview = self.run_cli("guides", readonly=True)
        self.assertEqual(preview["required"], [KEY])
        self.run_cli("guides", "--apply", data={"version": preview["version"], "confirm": []}, code=9)
        self.edit("CLAUDE.md", "刷新指引时", "每次刷新指引时")
        self.run_cli("guides", "--apply", data={"version": preview["version"], "confirm": [KEY]}, code=10)
        self.edit("CLAUDE.md", "<!-- szw-init:auto-end [section: red-lines] -->", "")
        self.run_cli("guides", code=9)

    def test_v15_deleted_guide_is_restored_alone(self) -> None:
        blocks = re.compile(r"(?s)<!-- szw-init:auto-start.*?<!-- szw-init:auto-end \[section: [a-z-]+\] -->")
        expected = blocks.findall(self.text("AGENTS.md"))
        self.assertEqual(len(expected), 7)
        (self.root / "AGENTS.md").unlink()
        preview = self.run_cli("guides", readonly=True)
        self.assertEqual({item["key"].partition(":")[0] for item in preview["changes"]
                          if item["action"] == "add"}, {"AGENTS.md"})
        before = snapshot(self.root)
        self.run_cli("guides", "--apply",
                     data={"version": preview["version"], "confirm": preview["required"]})
        self.assertLessEqual(self.changed(before), {"AGENTS.md", RECORD})
        self.assertEqual(blocks.findall(self.text("AGENTS.md")), expected)
