"""R12 V08、V09。局部修改的大纲逐个对应原稿标题，普通提交、重验和原样重交都核对。"""

from __future__ import annotations

import unittest

from r12_flow import (CLAIMS, NEW, READY, REPORT, S1, S2, ORIGINAL_TEXT, ORIGINALS, OutlineCase, brief, kept, outline,
                      section, stamped)

LEAF = "2026-12-leaf"
BRANCH = "2026-12-branch"


def marked(section_text: str, *titles: str) -> str:
    """在一节末尾补上 Original。"""
    return section_text + "".join(f"- **Original**：{title}\n" for title in titles)


# 范围为三级标题「材料」，它与保留的「带什么」同在 S2。
MIXED_OUTLINE = outline(
    kept(1, "背景", "办证记", "背景"),
    marked(section(2, "要带的两份材料"), "带什么 | keep", "材料 | edit"), kept(3, "其余", *ORIGINALS[4:]), head="")
# 范围为二级标题「带什么」：它和两个子标题都要改，另一节下的同名「示例」保留。
BRANCH_OUTLINE = outline(
    kept(1, "背景", "办证记", "背景"),
    marked(section(2, "要带的两份材料"), "带什么 | edit", "材料 | edit", "示例 | edit"),
    kept(3, "其余", *ORIGINALS[5:]), head="")


class OriginalCase(OutlineCase):
    def bring_in(self, slug: str, approach: str, *options: str, text: str = ORIGINAL_TEXT) -> bytes:
        data = self.import_as(approach, *options, slug=slug, data=text.encode())
        self.discuss(slug, content=brief(*CLAIMS))
        self.research(slug, REPORT)
        return data

    def setUp(self) -> None:
        super().setUp()
        self.leaf = self.bring_in(LEAF, "partial_edit", "--scope=材料")
        self.branch = self.bring_in(BRANCH, "partial_edit", "--scope=带什么")

    def original(self, slug: str) -> bytes:
        return (self.folder(slug) / "00-original.md").read_bytes()


class MappingTests(OriginalCase):
    def test_v08_every_title_is_mapped_in_order(self) -> None:
        for slug, text, parts in ((LEAF, MIXED_OUTLINE, ["keep", "mixed", "keep"]),
                                  (BRANCH, BRANCH_OUTLINE, ["keep", "edit", "keep"])):
            with self.subTest(slug=slug):
                self.assertEqual(self.save(text, slug=slug)["status"], "outline_done")
                self.assertEqual(self.recheck_outline(text.replace("部分窗口。", "部分窗口！"), slug=slug)["status"],
                                 "outline_done")
                found = self.sections(slug)
                self.assertEqual([item["part"] for item in found.values()], parts)
                self.assertEqual([item["title"] for part in found.values() for item in part["original"]], ORIGINALS)
                self.assertEqual((found["S1"]["claims"], found["S1"]["sources"]), ([], []))
                self.assertEqual(found["S2"]["claims"], ["C1"])
        self.assertEqual([item["mark"] for item in self.sections(BRANCH)["S2"]["original"]], ["edit"] * 3)
        self.assertEqual((self.original(LEAF), self.original(BRANCH)), (self.leaf, self.branch))

    def test_v08_other_approaches_need_no_titles(self) -> None:
        self.bring_in("2026-12-whole", "partial_edit", "--scope-whole", text="没有标题的一段。\n")
        self.bring_in("2026-12-stance", "keep_stance", text=ORIGINAL_TEXT + "甲\n")
        self.bring_in("2026-12-scratch", "from_scratch", text=ORIGINAL_TEXT + "乙\n")
        for slug in ("2026-12-whole", "2026-12-stance", "2026-12-scratch", READY):
            with self.subTest(slug=slug):
                self.save(outline(S1, S2), slug=slug)
                self.assertEqual({item["part"] for item in self.sections(slug).values()}, {None})
                self.refused_outline(outline(marked(S1, "办证记 | edit"), S2), 9, "Original", slug=slug)
                self.refused_outline(outline(S1, kept(2, "背景", "背景")), 9, "S2", "Original", slug=slug)

    def test_v09_any_difference_is_refused(self) -> None:
        rest = [f"{title} | keep" for title in ORIGINALS[4:]]
        two = marked(section(2, "要带的两份材料"), "带什么 | keep", "材料 | edit")
        first = kept(1, "背景", "办证记", "背景")

        def body(*tail: str, head: str = first, middle: str = two) -> str:
            return outline(head, middle, marked("### §3. 其余\n", *tail), head="")

        self.assertEqual(body(*rest), MIXED_OUTLINE)
        for name, text, phrases in (
            ("missing", body(*rest[:-1]), ("示例",)),
            ("extra", body(*rest, "尾声 | keep"), ("S3", "尾声")),
            ("swapped", body(*rest[1:2], *rest[:1], *rest[2:]), ("S3", "待定")),
            ("scope kept", body(*rest, middle=marked(S2, "带什么 | edit", "材料 | keep")), ("S2", "带什么")),
            ("outside edited", body("示例 | edit", *rest[1:]), ("S3",)),
            ("outside edited in full", outline(first, two, marked(section(3, "其余"), "示例 | edit", *rest[1:]), head=""),
             ("S3", "示例")),
            ("mark case", body(*rest, middle=marked(section(2, "材料"), "带什么 | keep", "材料 | Edit")), ("S2", "Original")),
            ("no mark", body(*rest, middle=marked(section(2, "材料"), "带什么 | keep", "材料")), ("S2", "Original")),
            ("fenced title", body(*rest[:3], "围栏里的标题 | keep", *rest[3:]), ("S3", "围栏里的标题")),
            ("kept with claim", body(*rest, head=first + "- **Core claim**：C1\n"), ("S1", "Core claim")),
            ("kept with source", body(*rest, head=first + f"- **Source**：C1 | 甲 | 乙\n"), ("S1", "Source")),
            ("kept with visual", body(*rest, head=first + "- **Visual**：flowchart | 步骤\n"), ("S1", "Visual")),
            *((f"kept with {name}", body(*rest, head=first + f"- **{name}**：多写的一行。\n"), ("S1", name))
              for name in ("Reader question", "Counterargument", "Reader payoff")),
            ("kept mark case", body(*rest, head=first.replace("背景 | keep", "背景 | Keep")), ("S1", "Original", "keep")),
            ("kept without mark", body(*rest, head=first.replace("背景 | keep", "背景")), ("S1", "Original", "keep")),
            ("section without titles", outline(first, two, S1.replace("§1", "§4"), marked("### §3. 其余\n", *rest), head=""),
             ("S4", "Original")),
            ("title in two sections", outline(first, two, marked(section(4, "再讲材料"), "材料 | edit"),
                                              marked("### §3. 其余\n", *rest), head=""), ("S4", "材料")),
            ("mixed without question", body(*rest, middle=marked(section(2, "材料", drop=("Reader question",)),
                                                                "带什么 | keep", "材料 | edit")), ("S2", "Reader question")),
        ):
            with self.subTest(case=name):
                self.refused_outline(text, 9, *phrases, slug=LEAF)
        self.refused_outline(BRANCH_OUTLINE.replace("材料 | edit", "材料 | keep"), 9, "S2", "材料", slug=BRANCH)
        self.assertEqual((self.original(LEAF), self.original(BRANCH)), (self.leaf, self.branch))

    def test_v09_a_changed_scope_is_checked_even_when_the_text_is_the_same(self) -> None:
        self.save(MIXED_OUTLINE, slug=LEAF)
        self.discuss(LEAF, content=brief(*CLAIMS), edit_scope=["背景"])
        self.research(LEAF, REPORT)
        self.save(MIXED_OUTLINE, slug=LEAF, code=9)
        self.assertIn("背景", self.message)
        self.discuss(LEAF, content=brief(*CLAIMS), approach="keep_stance")
        self.research(LEAF, REPORT)
        self.save(MIXED_OUTLINE, slug=LEAF, code=9)
        self.assertIn("Original", self.message)
        self.assertEqual(self.stage("outline", LEAF).read_bytes(), stamped(MIXED_OUTLINE).encode())

    def test_v09_original_changed_after_preparing(self) -> None:
        version = self.prepare("outline", LEAF)["version"]
        path = self.folder(LEAF) / "00-original.md"
        path.write_bytes(self.leaf.replace("## 背景".encode(), "## 背 景".encode()))
        self.run_cli("commit", "outline", "--slug", LEAF, code=10, data={
            "version": version, "content": MIXED_OUTLINE, "confirmed": True, "verdict": "passed"})
        self.prepare("outline", LEAF, code=9)
        self.assertFalse(self.stage("outline", LEAF).exists())


if __name__ == "__main__":
    unittest.main()
