"""R06 V11–V12。建栏同一事务写入已确认的样稿习惯，中断可恢复，审稿不改确认区。"""

from __future__ import annotations

from datetime import date

from faults import pause
from output_fixture import HEADER
from r06_flow import ColumnCase, snapshot

STYLE = ".zero/style-profile.md"
SOURCE = "2025 年终随笔"
HABITS = [
    {"category": "sentence", "pattern": "先写动作，再写感受。", "source": SOURCE},
    {"category": "punctuation", "pattern": "并列短语之间用顿号。", "source": SOURCE},
    {"category": "anti-pattern", "pattern": "不用「众所周知」开头。", "source": SOURCE},
]
REJECTED = "每段以反问收尾。"
S = "a1"
CONFIRMED = "## Stable Patterns（作者已确认）"
PENDING = "## Recent Edits（待确认）"


class StyleTests(ColumnCase):
    def test_v11_confirmed_habits_with_source_and_day(self) -> None:
        created = self.init(style_patterns=HABITS)["created"]
        self.assertIn(STYLE, created)
        self.assertEqual(created[-1], ".zero/FORMAT")
        text = self.text(STYLE)
        self.assertTrue(text.startswith(HEADER))
        self.assertEqual(text.count("\n## "), 2)
        confirmed, pending = text.partition(CONFIRMED)[2].split(PENDING)
        rows = [line for line in confirmed.splitlines() if line.strip()]
        self.assertEqual(len(rows), 3)
        day = self.text("COLUMN.md").partition("> Created: ")[2][:10]
        self.assertEqual(day, date.fromisoformat(day).isoformat())
        for row, habit in zip(rows, HABITS):
            self.assertTrue(row.startswith(f"- {habit['pattern']}"), row)
            tail = row.partition(habit["pattern"])[2]
            for word in (habit["category"], SOURCE, day):
                self.assertIn(word, tail)
        self.assertEqual([line for line in pending.splitlines() if line.strip()], [
            "| 日期 | Article | Category | Detail | Frequency |", "|---|---|---|---|---|"])
        self.run_cli("new", "--slug", S, "--type", "essay")
        self.through("outline", S)
        self.assertEqual(self.prepare("write", S)["context"]["confirmed_style"], confirmed.strip())
        for path, (kind, content) in snapshot(self.root).items():
            if kind == "file":
                self.assertNotIn(REJECTED.encode(), content, path)

    def test_v11_nothing_accepted_creates_no_profile(self) -> None:
        for name, fields in (("omitted", {}), ("empty", {"style_patterns": []})):
            with self.subTest(name=name):
                self.root = self.empty(name)
                self.assertNotIn(STYLE, self.init(**fields)["created"])
                self.assertFalse((self.root / STYLE).exists())

    def test_v12_invalid_habits_write_nothing(self) -> None:
        good = HABITS[0]
        cases = [("category", {**good, "category": "tone"}), ("category", {**good, "category": []}),
                 ("pattern", {**good, "pattern": "两\n行"}), ("pattern", {**good, "pattern": ""}),
                 ("pattern", {**good, "pattern": "auto-start [section 标记"}),
                 ("pattern", {**good, "pattern": "<!-- szw 标记"}),
                 ("source", {k: v for k, v in good.items() if k != "source"}),
                 ("extra", {**good, "extra": 1})]
        cases += [("source", {**good, "source": source}) for source in
                  ("/tmp/draft.md", "notes/draft.md", "~draft", "a\\b", "C:draft.md", "d:", "", "两\n行")]
        for field, item in cases:
            with self.subTest(item=item):
                self.init(style_patterns=[HABITS[1], item], code=9)
                for word in ("style_patterns", "第 2 项", field):
                    self.assertIn(word, self.message)
        for value in ({}, None, "习惯", ["习惯"]):
            with self.subTest(value=value):
                self.init(style_patterns=value, code=9)
                self.assertIn("style_patterns", self.message)
        self.assertEqual(snapshot(self.root), {})

    def test_v12_interrupted_init_can_be_recovered(self) -> None:
        (self.root / "note.md").write_bytes(b"kept")
        before = snapshot(self.root)
        data = {"article_types": [{"key": "essay", "label": "随笔", "note": "写亲历。"}],
                "style_patterns": HABITS}
        with pause(self.cli, self.root, "init", ".", "--profile", at="after:link:" + STYLE,
                   data=data) as worker:
            self.assertTrue((self.root / STYLE).exists())
            worker.kill()
        self.run_cli("check", code=11)
        report = self.run_cli("recover", readonly=True)
        self.assertEqual((report["pending"], report["initial"], report["action"], report["conflicts"]),
                         (True, True, "rollback", []))
        self.assertIn(STYLE, report["paths"])
        self.assertFalse(self.run_cli("recover", "--apply")["pending"])
        self.assertEqual(snapshot(self.root), before)

    def test_v12_review_only_appends_to_pending(self) -> None:
        self.init(style_patterns=HABITS)
        self.run_cli("new", "--slug", S, "--type", "essay")
        self.through("write", S)
        before = self.text(STYLE)
        self.submit("review", S)
        after = self.text(STYLE)
        self.assertTrue(after.startswith(before))
        added = after[len(before):].splitlines()
        self.assertEqual(len(added), 1)
        self.assertIn(f"| {S} | vocab |", added[0])
