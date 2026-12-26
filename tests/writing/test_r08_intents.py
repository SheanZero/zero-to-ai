"""R08 V01、V02。静态帮助的意图表只增不改，位置不影响输出，规划中的意图不带命令。"""

from __future__ import annotations

import sys
import unittest

from r06_flow import CONFIG, WRITE, ColumnCase

sys.path.insert(0, str(WRITE / "szw_core"))
import column  # noqa: E402

S = "2026-12-river"
FIELDS = {"key", "label", "available", "entry", "needs_article", "statuses", "note"}
DRAFTED = ["drafting", "draft_done", "review_failed", "review_passed"]
INTENTS = [
    ("progress", "问进度", True, "/szw-progress", False, None),
    ("continue", "继续写", True, None, True, None),
    ("topic", "找选题", True, "/szw-research", False, None),
    ("polish", "润色", True, "/szw-write", True, DRAFTED),
    ("illustrate", "配图", False, None, False, None),
    ("review", "审稿", True, "/szw-review", True, ["draft_done"]),
]
COMMANDS = {
    "/szw-init": "建栏，或单独预览和刷新专栏指引",
    "/szw-config": "查看、校验、修改或重置配置",
    "/szw-new-article": "新建文章，可导入已有初稿、关联已有系列",
    "/szw-progress": "查看进度与下一步建议",
    "/szw-help": "查看入口和规划",
    "/szw-discuss": "讨论选题、确认意图或弃稿，也可单独追问选题",
    "/szw-research": "找近期选题角度，核对论点和证据",
    "/szw-outline": "编排论证顺序并确认大纲",
    "/szw-write": "全文或分节起稿、润色",
    "/szw-review": "审稿并整理待确认的风格候选",
}
PLANNED = [
    "专栏统计", "专栏总结", "系列创建", "系列管理", "平台交付", "完结", "灵感收集", "短文",
    "编辑规则维护", "编辑决定管理", "术语管理", "证据库管理", "暂停", "恢复写作", "复盘", "一致性审计",
]


class IntentTests(ColumnCase):
    def catalog(self, **options) -> dict:
        return self.run_cli("help", readonly=True, **options)

    def test_v01_same_catalog_everywhere(self) -> None:
        outside = self.catalog(cwd=self.base)
        self.init()
        self.run_cli("new", "--slug", S, "--type", "essay", "--title", "雨后的河堤")
        old = self.empty("O")
        (old / ".zero").mkdir()
        (old / CONFIG).write_text("{}", encoding="utf-8")
        self.run_cli("check", cwd=old, code=1)
        for cwd in (self.root, self.root / "articles" / S, old):
            with self.subTest(cwd=cwd):
                self.assertEqual(self.catalog(cwd=cwd), outside)
        self.assertEqual(set(outside), {"commands", "planned", "intents"})

    def test_v01_intents_are_exact(self) -> None:
        intents = self.catalog()["intents"]
        for item in intents:
            self.assertEqual(item.keys(), FIELDS, item)
        keys = ("key", "label", "available", "entry", "needs_article", "statuses")
        self.assertEqual([tuple(item[key] for key in keys) for item in intents], INTENTS)

    def test_v01_commands_and_planned_are_unchanged(self) -> None:
        catalog = self.catalog()
        self.assertEqual((catalog["commands"], catalog["planned"]), (COMMANDS, PLANNED))
        self.assertEqual((len(COMMANDS), len(PLANNED)), (10, 16))

    def test_v02_notes_and_planned_intents(self) -> None:
        catalog = self.catalog()
        intents = {item["key"]: item for item in catalog["intents"]}
        for key, item in intents.items():
            with self.subTest(intent=key):
                self.assertTrue(item["note"].strip())
                self.assertEqual(len(item["note"].splitlines()), 1)
                self.assertRegex(item["note"], r"[\u4e00-\u9fff]")
                if item["entry"] is not None:
                    self.assertIn(item["entry"], catalog["commands"])
                if not item["available"]:
                    self.assertIsNone(item["entry"])
                    self.assertNotIn("/szw-", item["note"])
        for key in ("continue", "illustrate"):
            self.assertIn("规划", intents[key]["note"], key)
        self.assertIn("next_action", intents["continue"]["note"])
        for phrase in ("从近期公开材料里找角度", "须已建栏", "没建栏或只想凭对话理想法时用 /szw-discuss"):
            self.assertIn(phrase, intents["topic"]["note"])

    def test_v02_statuses_are_active(self) -> None:
        for item in self.catalog()["intents"]:
            if item["statuses"] is not None:
                self.assertTrue(item["statuses"], item)
                self.assertLessEqual(set(item["statuses"]), column.ACTIVE, item)


if __name__ == "__main__":
    unittest.main()
