"""R11 V31。证据库条目可带原文位置和核验日，省略时字节不变，两项都不进查证交接。"""

from __future__ import annotations

from datetime import date, timedelta
import json
import unittest

from flow import EVIDENCE, FILES, RESEARCH, S
from r05_flow import HandoffCase

SOURCE = {"title": "构建对照", "url": "https://example.org/build-time", "date": "2026-12-09",
          "quote": "首次九秒，第二次五秒。", "confidence": "high", "from_claim": "C1"}
PLACE = "第 3 段 | 表 2"


class BankCase(HandoffCase):
    def setUp(self) -> None:
        super().setUp()
        self.submit("discuss")
        self.path = self.root / EVIDENCE
        self.count = 0

    def append(self, *sources: dict, code: int = 0) -> None:
        """每次加一句说明，让 02 有实质变化才会追加。"""
        self.count += not code
        exists = (self.article / FILES["research"]).exists()
        self.submit("research", rerun=True, code=code, content=RESEARCH + f"\n## 备注\n第 {self.count} 次。\n",
                    evidence_bank_writes=[{"topic": "facts", "sources": list(sources)}],
                    **({"updated_claims": []} if exists else {}))

    def saved(self) -> str:
        return self.path.read_text(encoding="utf-8")


class RecordTests(BankCase):
    def test_v31_old_format_is_byte_identical(self) -> None:
        self.append(SOURCE)
        self.assertEqual(self.saved(), (
            "<!-- szw-format: 2 -->\n# Evidence: facts\n\n## Sources\n\n"
            "### 构建对照 (2026-12-09)\n- **URL**: https://example.org/build-time\n"
            "- **Quote**: > 首次九秒，第二次五秒。\n- **Confidence**: high\n"
            f"- **Used in**: `{S}` (claim C1, added {date.today().isoformat()})\n"))

    def test_v31_place_and_checked_day_are_recorded(self) -> None:
        for number, extra in enumerate(({"locator": PLACE}, {"checked": "2026-12-10"},
                                        {"locator": "第 5 段", "checked": "2026-12-10"})):
            with self.subTest(extra=extra):
                self.append({**SOURCE, "quote": f"第 {number} 条引文", **extra})
                text = self.saved().rpartition("### ")[2]
                self.assertEqual("- **Locator**: 第 5 段\n" in text, number == 2)
                self.assertEqual("- **Locator**: 第 3 段 &#124; 表 2\n" in text, number == 0)
                self.assertEqual("- **Checked**: 2026-12-10\n" in text, number > 0)

    def test_v31_dates_do_not_make_a_new_entry(self) -> None:
        self.append({**SOURCE, "locator": "第 3 段", "checked": "2026-12-09"})
        path = self.path
        path.write_text(self.saved().replace(date.today().isoformat() + ")", "2026-12-01)"), encoding="utf-8")
        saved = path.read_bytes()
        for checked in ("2026-12-10", None):
            with self.subTest(checked=checked):
                self.append({**SOURCE, "locator": "第 3 段", **({"checked": checked} if checked else {})})
                self.assertEqual(path.read_bytes(), saved)
        self.append(*({**SOURCE, "locator": "第 4 段", "checked": day} for day in ("2026-12-09", "2026-12-10")),
                    {**SOURCE, "checked": "2026-12-10"}, SOURCE)
        text = path.read_bytes()
        self.assertTrue(text.startswith(saved))
        self.assertEqual(text.count(b"### "), 3)
        self.assertEqual(text.count("第 4 段".encode()), 1)

    def test_v31_invalid_values(self) -> None:
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        for extra in ({"checked": "2026-02-30"}, {"checked": "20261202"}, {"checked": tomorrow}, {"checked": ""},
                      {"checked": None}, {"checked": 20261202}, {"locator": "第一行\n第二行"}, {"locator": " "},
                      {"locator": None}, {"locator": 3}, {"date": "20261202"}):
            with self.subTest(extra=extra):
                self.append({**SOURCE, **extra}, code=4)
        self.assertFalse(self.path.exists())
        self.append({**SOURCE, "checked": date.today().isoformat()})


class SelectionTests(BankCase):
    def test_v31_new_fields_are_selected_but_not_sent(self) -> None:
        self.append({**SOURCE, "locator": "PLACE_31", "checked": "2026-12-10"},
                    {**SOURCE, "from_claim": "C2", "quote": "先未命中后命中。", "locator": "PLACE_32"},
                    {**SOURCE, "from_claim": "C2", "quote": "两次状态不同。", "checked": "2026-12-11"})
        self.configure("research")
        self.handoff(self.prepare("research"))
        base = {"title": "构建对照 (2026-12-09)", "url": SOURCE["url"], "confidence": "high"}
        self.assertEqual(self.received["evidence"], [
            {"claim": "C1", **base, "quote": "首次九秒，第二次五秒。"},
            {"claim": "C2", **base, "quote": "先未命中后命中。"},
            {"claim": "C2", **base, "quote": "两次状态不同。"}])
        sent = json.dumps(self.received, ensure_ascii=False)
        for private in ("PLACE_3", "2026-12-10", "2026-12-11", "locator", "checked"):
            self.assertNotIn(private, sent)


if __name__ == "__main__":
    unittest.main()
