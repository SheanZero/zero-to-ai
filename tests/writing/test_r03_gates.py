"""R03 V10、V18、V31。正式提交和确认手改均须通过同一套原文检查。"""

from __future__ import annotations

import re

from flow import (BRIEF, DRAFT, FILES, RESEARCH, SECTIONS, T, PipelineCase, arguments,
                  new, snapshot)
from output_fixture import stamped

C1_ONLY = RESEARCH.partition("### C2")[0]
SLICE = ("## §2 Section Slices\n### §1. 计时\n- **Core claim**：C1\n- **Reader question**：差了多少？\n"
         "- **Source**：C1 | 作者的构建记录 | 用时两行\n- **Counterargument**：只有两次记录。\n"
         "- **Reader payoff**：知道差值从哪来。\n")
MAP = "## §1 Thesis Map\n### Supporting\n#### S1 · C2\n未经查证的主张\n"
EXAMPLES = "~~~md\n## Thesis\n#### S1 · C9\n依据为SOURCE_NEEDED。\n~~~\n> #### S1 · C9\n"


class ContentGateTests(PipelineCase):
    """真实 CLI。每次准备及拒绝时由 PipelineCase 比较所有文件、隐藏项与目录。"""

    def setUp(self) -> None:
        super().setUp()
        self.command("check")
        self.command(*new(T), readonly=False)
        other = self.root / "articles" / T
        (other / FILES["write"]).write_bytes(b"Keep this draft")
        state = self.state.read_bytes()
        row = next(line for line in state.splitlines() if line.startswith(f"| {T} |".encode()))
        dated = re.sub(rb"\d{4}-\d\d-\d\d", b"2026-12-01", row)
        self.state.write_bytes(state.replace(row, dated))
        saved = snapshot(other)
        self.addCleanup(lambda: self.assertEqual(snapshot(other), saved))
        self.addCleanup(lambda: self.assertIn(dated, self.state.read_bytes().splitlines()))

    def rejected_both(self, stage: str, candidate: str, code: int) -> None:
        """先提交候选，再把同一份原文作为手改重验，验证拒绝时不认领也不覆盖。"""
        path = self.article / FILES[stage]
        original = path.read_bytes()
        self.submit(stage, content=candidate, code=code)
        try:
            path.write_bytes(candidate.encode())
            self.submit(stage, action="revalidate", code=code)
        finally:
            path.write_bytes(original)

    def test_v31_f04_thesis_required_unique_and_nonempty(self) -> None:
        self.submit("discuss")
        claims = BRIEF[BRIEF.index("## Reader Payoff"):]
        for name, candidate in (
            ("missing", claims),
            ("empty", "## Thesis\n  \t\r\n" + claims),
            ("duplicate", "## Thesis\n相反结论。\n" + BRIEF),
            ("example_only", EXAMPLES + claims),
        ):
            with self.subTest(case=name):
                self.rejected_both("discuss", candidate, 9)

    def test_v31_f04_revalidate_preserves_the_confirmed_original_and_source(self) -> None:
        self.submit("discuss", content=EXAMPLES + BRIEF)
        original = (self.article / "ARTICLE.md").read_bytes()
        path = self.article / FILES["discuss"]
        edited = EXAMPLES + BRIEF.replace(BRIEF.splitlines()[1], "作者保留的新结论。")
        raw = edited.replace("\n", "\r\n").encode()
        path.write_bytes(raw)
        result = self.submit("discuss", action="revalidate")
        self.assertEqual((result["status"], result["changed"]), ("brief_done", {}))
        self.assertEqual(path.read_bytes(), raw)
        article = (self.article / "ARTICLE.md").read_bytes()
        self.assertEqual(article.split(b"## Status Log")[0].split(b"---\n", 2)[2],
                         original.split(b"## Status Log")[0].split(b"---\n", 2)[2])
        self.assertEqual(self.prepare("research")["artifacts"]["files"]["discuss"].encode(), raw)

    def test_v18_f05_source_needed_adjacent_to_chinese_and_english(self) -> None:
        self.through("review")
        for marker in ("SOURCE_NEEDED", "待补SOURCE_NEEDED出处", "依据为SOURCE_NEEDED。", "needSource_NeededHere"):
            for stage, candidate in (
                ("research", RESEARCH.replace("首次九秒，第二次五秒。", marker)),
                ("outline", SLICE + marker),
                ("write", DRAFT + marker),
            ):
                with self.subTest(marker=marker, stage=stage):
                    self.rejected_both(stage, candidate, 5)
        self.submit("write", section="S2", content=SECTIONS["S2"] + "依据为SOURCE_NEEDED。", code=5)

    def test_v10_v18_f06_map_and_section_references_all_need_evidence(self) -> None:
        self.submit("discuss")
        self.submit("research", content=C1_ONLY)
        self.submit("outline", content=MAP + SLICE, code=5)
        self.command(*arguments("write", prepare=True), code=9)
        self.submit("outline", content=SLICE)
        for name, candidate, code in (
            ("map_only", MAP + SLICE, 5),
            ("map_combination", MAP.replace("C2", "C1 + C2") + SLICE, 5),
            ("section_only", SLICE.replace("C1", "C1 + C2"), 5),
            ("unknown", MAP.replace("C2", "C9") + SLICE, 9),
            ("duplicate", MAP.replace("C2", "C1 + C1") + SLICE, 9),
        ):
            with self.subTest(case=name):
                self.rejected_both("outline", candidate, code)

    def test_v10_v18_f05_f06_ignore_examples_and_allow_verified_map_combinations(self) -> None:
        self.submit("discuss")
        self.submit("research", content=RESEARCH + EXAMPLES)
        outline = MAP.replace("C2", "C1 + C2").replace("未经查证", "已查证") + EXAMPLES + SLICE
        self.submit("outline", content=outline)
        path = self.article / FILES["outline"]
        raw = outline.replace("S1 ·", "S9 ·").encode()
        path.write_bytes(raw)
        self.assertEqual(self.submit("outline", action="revalidate")["status"], "outline_done")
        self.assertEqual(path.read_bytes(), raw)
        sections = self.prepare("write")["artifacts"]["outline"]
        self.assertEqual(sections, {"S1": {
            "title": "计时", "claims": ["C1"], "question": "差了多少？", "counter": "只有两次记录。",
            "sources": [{"claim": "C1", "name": "作者的构建记录", "place": "用时两行", "event": "2026-12-10",
                         "published": "unknown", "checked": "2026-12-10", "state": "author"}],
            "payoff": "知道差值从哪来。", "visuals": [], "original": [], "part": None}})
        draft = SECTIONS["S1"] + EXAMPLES
        self.assertEqual(self.submit("write", content=draft)["status"], "draft_done")
        self.assertEqual((self.article / FILES["write"]).read_bytes(), stamped(draft).encode())
