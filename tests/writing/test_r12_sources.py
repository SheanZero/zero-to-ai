"""R12 V04–V06。每节的出处逐条对照 02，返回结果能从 S 编号追到 C 编号和来源。"""

from __future__ import annotations

import unittest

from r12_flow import (C1, C1_POST, C2, C3, CLAIMS, NAME, NOTICE, OWN, POST, READY, S2, SECOND, OutlineCase,
                      entry, outline, report, section, stamped)

KEYS = ("event", "published", "checked", "state")


def traced(claim: str, source: str) -> dict:
    """按 02 的六段手写期望，不调用核心解析。"""
    parts = source.split(" | ")
    return {"claim": claim, "name": parts[0], "place": parts[1], **dict(zip(KEYS, parts[2:]))}


class TraceTests(OutlineCase):
    def test_v04_sections_keep_their_sources_after_reordering(self) -> None:
        first = section(1, "要带的两份材料", Source=C1_POST)
        for order in ((first, S2), (S2, first)):
            self.save(outline(*order))
            reads = [self.sections(), self.prepare("write", READY)["artifacts"]["outline"]]
            for found in reads:
                self.assertEqual(list(found), ["S1", "S2"] if order[0] is first else ["S2", "S1"])
                self.assertEqual(found["S1"], {
                    "title": "要带的两份材料", "claims": ["C1"], "question": "第一次去要带什么？",
                    "sources": [traced("C1", POST)], "counter": "公告只涉及部分窗口。",
                    "payoff": "出门前能备齐两份材料。", "visuals": [], "original": [], "part": None})
                self.assertEqual(found["S2"]["claims"], ["C2", "C3"])
                self.assertEqual(found["S2"]["sources"], [traced("C2", SECOND), traced("C3", OWN)])
        listed = self.prepare("outline", READY)["artifacts"]["research_sources"]
        self.assertEqual(listed, {"C1": [without(NOTICE), without(POST)], "C2": [without(SECOND), without(OWN)],
                                  "C3": [without(SECOND), without(OWN)]})

    def test_v05_sources_must_belong_to_the_claim(self) -> None:
        for name, options, phrases in (
            ("name", {"Source": C1.replace("公告", "通知")}, ("S1", "C1")),
            ("place", {"Source": f"C1 | {NAME} | unknown"}, ("S1", "C1")),
            ("claim outside", {"Source": (C1, C2)}, ("S1", "C2")),
            ("claim left out", {"Core_claim": "C1 + C2"}, ("S1", "C2")),
            ("two parts", {"Source": "C1 | 论坛转述帖"}, ("S1", "Source")),
            ("four parts", {"Source": C1 + " | original"}, ("S1", "Source")),
            ("not a claim", {"Source": C1.replace("C1 |", "公告 |")}, ("S1", "Source")),
            ("other claim", {"Source": C2.replace("C2", "C1")}, ("S1", "C1")),
            ("merged claim", {"Source": C3.replace("C3", "C1")}, ("S1", "C1")),
        ):
            with self.subTest(case=name):
                self.refused_outline(outline(section(1, "材料", **options)), 9, *phrases)
        self.save(outline(section(1, "材料", Source=(C1.replace("公告 ", "公告  "), C1_POST))))
        self.assertEqual([item["place"] for item in self.sections()["S1"]["sources"]], ["第 2 条", "unknown"])

    def test_v05_report_without_sources_is_updated_first(self) -> None:
        old = report(*(entry({cid: claim}, drop=("Source",)) for cid, claim in zip(("C1", "C2", "C3"), CLAIMS)))
        self.adopt("research", old)
        for options in ({}, {"drop": ("Reader question",)}):
            self.refused_outline(outline(section(1, "材料", **options)), 5, "C1", "02", "Source")

    def test_v06_older_outline_is_still_readable(self) -> None:
        self.save(outline(section(1, "材料"), S2))
        old = outline("### §1. 材料\n- **Core claim**：C1\n- **Source**：公告里的清单\n- **Visual**：画个流程\n"
                      "- **Reader payoff**：能备齐材料。\n")
        self.adopt("outline", old)
        for args in (("progress", "article", "--slug", READY), ("prepare", "outline", "--slug", READY)):
            found = self.run_cli(*args, readonly=True)["artifacts"]["outline"]
            self.assertEqual(found["S1"], {"title": "材料", "claims": ["C1"], "question": None, "sources": [],
                                           "counter": None, "payoff": "能备齐材料。", "visuals": [], "original": [],
                                           "part": None})
        self.run_cli("progress", "active", readonly=True)
        # 02 里找不到对应出处时照样列出，日期和状态为空值。
        self.adopt("outline", old.replace("公告里的清单", "C1 | 旧公告 | 第 9 条"))
        source, = self.sections()["S1"]["sources"]
        self.assertEqual(source, {"claim": "C1", "name": "旧公告", "place": "第 9 条", **dict.fromkeys(KEYS)})


def without(source: str) -> dict:
    return {key: value for key, value in traced("", source).items() if key != "claim"}


if __name__ == "__main__":
    unittest.main()
