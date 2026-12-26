"""R06 V16–V17。交接材料只多带当前题材，外发检查指明未通过的部分。"""

from __future__ import annotations

import json

from flow import FILES, S, STYLE
from r05_flow import HandoffCase
from r06_flow import ANALYSIS, ESSAY

HABITS = [{"category": "sentence", "pattern": "先写动作，再写感受。", "source": "2025 年终随笔"},
          {"category": "rhythm", "pattern": "每段只讲一件事。", "source": "旧稿节选"}]
STAGES = ("research", "write", "review")
FIELDS = {"task", "stage", "writing_lang", "article_type", "claims", "evidence"}
FULL = FIELDS | {"intent", "outline"}


class TypeHandoffTests(HandoffCase):
    def command(self, *args: str, **options) -> dict:
        """建栏改用两个题材和两条样稿习惯，主稿使用第二个题材。"""
        if args[0] == "init":
            options["data"] = {"article_types": [ANALYSIS, ESSAY], "style_patterns": HABITS,
                               "positioning": "PRIVATE_POSITION", "principles": ["PRIVATE_RULE"]}
        if args[0] == "new":
            args = (*args[:args.index("--type") + 1], ESSAY["key"], *args[args.index("--type") + 2:])
        return super().command(*args, **options)

    def before(self, stage: str) -> None:
        if stage == "research":
            self.submit("discuss")
        if stage == "write":
            self.submit("outline")

    def test_v16_current_type_and_confirmed_style_only(self) -> None:
        for stage in STAGES:
            with self.subTest(stage=stage):
                self.before(stage)
                self.configure(stage)
                prepared = self.prepare(stage)
                self.handoff(prepared)
                self.assertEqual(self.received["article_type"],
                                 {"label": ESSAY["label"], "note": ESSAY["note"]})
                self.assertIn("article_type", self.received["task"])
                self.assertIn("题材", self.received["task"])
                sent = json.dumps(self.received, ensure_ascii=False)
                for private in (ANALYSIS["note"], ANALYSIS["key"], "PRIVATE_", "Editorial Principles",
                                "3.1", str(self.root)):
                    self.assertNotIn(private, sent)
                expected = {"research": FIELDS, "write": FULL | {"style", "promise", "payoff", "mode"}, "review": FULL | {"draft"}}
                self.assertEqual(set(self.received), expected[stage])
                if stage == "write":
                    self.assertEqual(self.received["style"], prepared["context"]["confirmed_style"])
                    for habit in HABITS:
                        self.assertIn(habit["pattern"], self.received["style"])
                        self.assertIn(habit["source"], self.received["style"])
                    self.assertNotIn("/", self.received["style"])
                self.submit(stage)

    def test_v17_unauthorized_or_prepare_only_sends_nothing(self) -> None:
        for stage in STAGES:
            with self.subTest(stage=stage):
                self.before(stage)
                prepared = self.prepare(stage)
                self.assertNotEqual(prepared["context"].get("execution"), "handoff")
                self.handoff(prepared, code=9)
                self.assertIn("手动", self.message)
                self.configure(stage)
                self.assertEqual(self.prepare(stage)["context"]["execution"], "handoff")
                self.submit(stage)

    def test_v17_rejection_names_the_failing_part(self) -> None:
        for stage in STAGES:
            self.before(stage)
            self.configure(stage)
            saved = self.config.read_bytes()
            config = json.loads(saved)
            for note in ("参照 /Users/PRIVATE_NAME/notes 的写法。", "见 https://example.org/a?token=TEST_SECRET"):
                with self.subTest(stage=stage, note=note):
                    config["article_types"] = [ANALYSIS, {**ESSAY, "note": note}]
                    self.config.write_text(json.dumps(config), encoding="utf-8")
                    self.handoff(self.prepare(stage), code=9)
                    self.assertIn("题材说明", self.message)
                    self.assertNotIn("已确认风格未通过", self.message)
                    self.assertIn("手动", self.message)
            self.config.write_bytes(saved)
            if stage == "write":
                profile = self.root / STYLE
                original = profile.read_bytes()
                profile.write_bytes(original.replace("每段只讲".encode(), b"/Users/PRIVATE_NAME "))
                self.handoff(self.prepare(stage), code=9)
                self.assertIn("已确认风格未通过", self.message)
                self.assertNotIn("题材说明", self.message)
                self.assertIn("手动", self.message)
                profile.write_bytes(original)
                self.handoff(self.prepare(stage))
            self.submit(stage)
        self.assertTrue((self.article / FILES["review"]).exists())
        self.assertEqual(self.command("progress", "--slug", S)["status"], "review_passed")
