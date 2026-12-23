"""R12 V01–V03、V07。03 每节的必填字段和可选图位，提交与手改重验用同一套检查。"""

from __future__ import annotations

import unittest

from r12_flow import READY, S1, S2, OutlineCase, outline, section, stamped

REQUIRED = ("Reader question", "Source", "Counterargument", "Reader payoff")
KINDS = ("infographic", "scene", "flowchart", "comparison", "framework", "timeline")


class FieldTests(OutlineCase):
    def test_v01_complete_outline_is_saved_and_rechecked(self) -> None:
        for text in (outline(S1, S2), outline(S1, S2).replace("**：", "**: "),
                     outline(S1.replace("- **Reader", "* **Reader").replace("- **Source", "+ **Source"), S2)
                     .replace("要带的两份材料", "要带的两份材料 📄").replace("\n", "\r\n")):
            with self.subTest(text=text[-200:]):
                self.assertEqual(self.save(text)["status"], "outline_done")
                path = self.stage("outline", READY)
                self.assertEqual(path.read_bytes(), stamped(text).encode())
                edited = text.replace("公告只涉及部分窗口。", "公告只涉及部分窗口！")
                self.assertNotEqual(edited, text)
                self.assertEqual(self.recheck_outline(edited)["status"], "outline_done")
                self.assertEqual(path.read_bytes(), stamped(edited).encode())

    def test_v02_each_required_field_must_be_present_once_and_filled(self) -> None:
        for name in REQUIRED:
            for case, options in (("missing", {"drop": (name,)}), ("empty", {name: ""}), ("none", {name: "无"}),
                                  ("pending", {name: "（待定）"}), ("twice", {"repeat": (name,)})):
                if (name, case) == ("Source", "twice"):
                    continue
                with self.subTest(field=name, case=case):
                    self.refused_outline(outline(S1, section(2, "第二节", **options)), 9, "S2", name)

    def test_v02_counterargument_needs_a_reason(self) -> None:
        for value in ("未找到反例", "没有查。"):
            self.refused_outline(outline(section(1, "材料", Counterargument=value)), 9, "S1", "Counterargument")
        self.save(outline(section(1, "材料", Counterargument="无，个人感受不涉及外部事实。")))

    def test_v02_examples_and_the_map_do_not_count(self) -> None:
        line = "- **Reader question**：第一次去要带什么？\n"
        bare = section(1, "材料", drop=("Reader question",))
        for name, text in (("fence", outline(bare + f"```md\n{line}```\n")), ("indent", outline(bare + f"\n    {line}")),
                           ("quote", outline(bare + f"> {line}")),
                           ("map", outline(bare, head="## §1 Thesis Map\n#### S1 · C1\n" + line))):
            with self.subTest(case=name):
                self.refused_outline(text, 9, "S1", "Reader question")

    def test_v03_existing_gates_keep_their_codes_and_come_first(self) -> None:
        good = outline(S1, S2)
        self.save(good, confirmed=None, code=9)
        self.save(good, verdict="weak_section_unresolved", code=5)
        self.save(good + "SOURCE_NEEDED\n", code=5)
        short = section(1, "材料", drop=("Reader question",))
        self.save(outline(short) + "SOURCE_NEEDED\n", code=5)
        self.save(outline(section(1, "材料", Core_claim="C9")), code=9)
        self.assertEqual(self.prepare("outline", READY)["status"], "research_done")


class UnsupportedTests(OutlineCase):
    REPORT = OutlineCase.REPORT.partition("### C2")[0]

    def test_v03_claims_without_evidence_are_reported_first(self) -> None:
        self.save(outline(S1, head=""))
        for options in ({}, {"drop": ("Reader payoff",)}):
            self.refused_outline(outline(section(1, "材料", Core_claim="C1 + C2", **options), head=""), 5, "C2")


class VisualTests(OutlineCase):
    def test_v07_structures_and_purposes_are_returned(self) -> None:
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.save(outline(section(1, "材料", Visual=f"{kind} | 两份材料各从哪里来"), S2))
                found = self.sections()
                self.assertEqual(found["S1"]["visuals"], [{"structure": kind, "purpose": "两份材料各从哪里来"}])
                self.assertEqual(found["S2"]["visuals"], [])
        result = self.save(outline(section(1, "材料", Visual=("timeline | 先后", "comparison | 两类窗口")), S2))
        self.assertEqual([v["structure"] for v in self.sections()["S1"]["visuals"]], ["timeline", "comparison"])
        self.assertNotIn("Visual", str({key: value for key, value in result.items() if key != "slug"}))

    def test_v07_invalid_visuals_are_refused(self) -> None:
        for value in ("poster | 材料", "Flowchart | 材料", "flowchart", "flowchart | ", "flowchart | 待定",
                      "flowchart | 材料 | 扁平", ""):
            with self.subTest(value=value):
                self.refused_outline(outline(S1, section(2, "第二节", Visual=value)), 9, "S2", "Visual")


if __name__ == "__main__":
    unittest.main()
