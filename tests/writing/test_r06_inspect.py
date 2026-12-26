"""建栏只认当前目录，并可在作者同意后只读查看另一个专栏的设置。"""

from __future__ import annotations

import os
import unittest

from r06_flow import ANALYSIS, CONFIG, ESSAY, PAIR, RULES, WRITE, ColumnCase

HABIT = {"category": "rhythm", "pattern": "每段只讲一件事。", "source": "旧稿节选"}
KEYS = {"root", "column", "editorial_context", "rules", "article_types", "platforms",
        "writing_lang", "confirmed_style"}
SECRET = "PRIVATE_CONTENT"


class CurrentDirectoryTests(ColumnCase):
    def test_init_uses_only_the_current_directory(self) -> None:
        other = self.empty("other")
        for extra in (str(other), str(self.root), ".", "../other"):
            with self.subTest(extra=extra):
                self.run_cli("init", extra, "--profile", data={"article_types": PAIR}, code=9)
        self.assertEqual(self.init()["root"], str(self.root))
        self.assertEqual(list(other.iterdir()), [])

    def test_init_from_linked_directory_reports_the_real_one(self) -> None:
        link = self.base / "alias"
        link.symlink_to(self.root)
        self.assertEqual(self.init(root=link)["root"], str(self.root))

    def test_one_directory_holds_one_column(self) -> None:
        self.init()
        self.init(code=2)
        self.assertIn("一个目录只能有一个专栏", self.message)
        self.init(root=self.root / "articles", code=2)


class InspectTests(ColumnCase):
    def setUp(self) -> None:
        super().setUp()
        self.other = self.empty("other")
        self.init(root=self.other, positioning="比较常见做法。", platforms=["blog"], writing_lang="mixed",
                  principles=["先说结论。"], style_patterns=[HABIT])

    def inspect(self, value: object, *, code: int = 0, cwd=None) -> dict:
        return self.run_cli("inspect", str(value), code=code, cwd=cwd, readonly=True)

    def test_returns_only_settings(self) -> None:
        for name in ("ROADMAP.md", ".zero/STATE.md", "inbox/pending/a.md", "articles/a.md",
                     ".zero/settings.local.json"):
            (self.other / name).write_text(SECRET, encoding="utf-8")
        profile = self.other / ".zero/style-profile.md"
        profile.write_text(self.text(".zero/style-profile.md", self.other) + SECRET, encoding="utf-8")
        result = self.inspect(self.other)
        self.assertEqual(set(result), KEYS)
        self.assertEqual(result["root"], str(self.other))
        self.assertEqual(result["article_types"], PAIR)
        self.assertEqual((result["platforms"], result["writing_lang"]), (["blog"], "mixed"))
        self.assertIn("比较常见做法。", result["column"])
        self.assertIn("先说结论。", result["editorial_context"])
        self.assertIn(("3.1", "先说结论。"), [(rule["id"], rule["text"]) for rule in result["rules"]])
        self.assertIn(HABIT["pattern"], result["confirmed_style"])
        self.assertNotIn(SECRET, str(result))
        self.assertNotIn("stages", str(result))

    def test_settings_can_be_reused_by_init(self) -> None:
        found = self.inspect(self.other)
        self.init(types=found["article_types"], platforms=found["platforms"],
                  writing_lang=found["writing_lang"])
        self.assertEqual(self.config()["article_types"], [ANALYSIS, ESSAY])

    def test_missing_optional_material_is_empty(self) -> None:
        for name in ("COLUMN.md", RULES, ".zero/style-profile.md"):
            (self.other / name).unlink()
        found = self.inspect(self.other)
        self.assertEqual((found["column"], found["editorial_context"], found["rules"],
                          found["confirmed_style"]), (None, None, [], ""))

    def test_rejected_targets(self) -> None:
        plain = self.empty("plain")
        link = self.base / "alias"
        link.symlink_to(self.other)
        for value, code in (("", 1), (self.base / "missing", 1), (plain, 1), (link, 9),
                            ("../other", 9), (self.other / "articles", 9)):
            with self.subTest(value=value):
                self.inspect(value, code=code)
        self.assertIn(str(self.other), self.message)

    def test_same_or_nested_directories_are_not_another_column(self) -> None:
        for cwd in (self.other, self.other / "articles", self.base):
            with self.subTest(cwd=cwd):
                self.inspect(self.other, code=9, cwd=cwd)
                self.assertIn("一个目录只能有一个专栏", self.message)

    def test_damaged_column_stops(self) -> None:
        journal = self.other / ".szw-journal"
        journal.write_bytes(b"")
        self.inspect(self.other, code=11)
        journal.unlink()
        config = self.other / CONFIG
        saved = config.read_bytes()
        config.unlink()
        os.link(self.other / "COLUMN.md", config)
        self.inspect(self.other, code=9)
        config.unlink()
        config.write_bytes(saved)
        (self.other / ".zero/FORMAT").write_bytes(b"3\n")
        self.inspect(self.other, code=9)


class EntryTests(unittest.TestCase):
    """只核对入口约定存在，申请权限的实际对话须人工走查。"""

    def setUp(self) -> None:
        self.entry = (WRITE / "szw-init/SKILL.md").read_text(encoding="utf-8")

    def test_directory_is_reported_not_asked(self) -> None:
        self.assertIn("不询问建在哪里", self.entry)
        self.assertNotIn('init "$target"', self.entry)
        self.assertNotIn("作者指定的目录", self.entry)

    def test_other_columns_are_asked_and_permitted_before_reading(self) -> None:
        part = self.entry.partition("### 参考其他专栏\n")[2].partition("\n### 访谈\n")[0]
        steps = [part.index(text) for text in ("**问目录。**", "**申请权限。**", 'cli.py" inspect ', "**读文章。**",
                                               "**由作者决定。**")]
        self.assertEqual(steps, sorted(steps))
        for phrase in ("不搜索磁盘", "只给出目录不算同意", "只读作者点名的文件", "跳过该专栏", "逐条确认"):
            self.assertIn(phrase, part)
