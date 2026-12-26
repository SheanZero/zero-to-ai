"""R13 V06–V08。局部修改稿的原标题统一下移，文首和保留段须与原稿相同，其他稿件不受影响。"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import sys
import unittest

from flow import OUTLINE
from r13_flow import (DRAFT, EDITED, FILES, LEAD, MAPPED, ORIGINAL, S, S1, S2, S3, SCOPE, DraftCase, PartialCase, fields)

CORE = Path(__file__).resolve().parents[2] / "skills/write/szw_core"
sys.path.insert(0, str(CORE))
try:
    import artifacts
finally:
    sys.path.pop(0)

REMEDIES = ("还原", "bridges", f"/szw-discuss {S}")
OPENING = """### 办证记
旧的开场。  

#### 背景
旧的背景。
```md
## 围栏里的标题
```
####
空标题下面的一句。
"""
REST = "#### 示例\n甲。\n\n#### 感受\n上面说的三样东西都带了。\n#### 示例\n乙。\n"


class RouteTests(PartialCase):
    """四条保存路径都接受照抄的保留段。换行和编码标记由子类改变。"""

    def test_v06_every_route_accepts_copied_text(self) -> None:
        given = self.given()
        plain = lambda text: text.replace("\r\n", "\n")
        self.assertEqual(plain(given["preface"]), LEAD + "\n")
        self.assertEqual([(sid, part["title"], part["mark"]) for sid, parts in given["sections"].items() for part in parts], [
            ("S1", "办证记", "keep"), ("S1", "背景", "keep"), ("S2", "带什么", "keep"), ("S2", "材料", "edit"),
            ("S3", "费用", "edit"), ("S4", "示例", "keep"), ("S4", "感受", "keep"), ("S4", "示例", "keep")])
        texts = {sid: "".join(plain(part["text"]) for part in parts) for sid, parts in given["sections"].items()}
        self.assertEqual(texts, {"S1": OPENING, "S2": "#### 带什么\n先带材料。\n##### 材料\n旧的申请表。\n\n",
                                 "S3": "#### 费用\n都不清楚。\n", "S4": REST})
        parts = self.composed()
        full = "".join(parts.values())
        # 缺节、按节、重验，再写齐，最后整篇重写。
        self.assertEqual(self.save(parts[""] + parts["S1"], partial=True)["status"], "drafting")
        for section in ("S4", "S2", "S3"):
            result = self.save(parts[section], section=section)
        self.assertEqual(result["status"], "draft_done")
        self.assertEqual(self.draft().split(), full.split())
        self.assertEqual(self.recheck(self.draft().replace("不用花钱", "不用交钱"))["status"], "draft_done")
        self.assertEqual(self.save(full)["written"], True)
        self.assertEqual(self.draft(), full)
        self.save(parts["S2"].replace("确认单", "预约确认单"), section="S2", mode="polish")
        for part in (part for items in given["sections"].values() for part in items if part["mark"] == "keep"):
            self.assertIn(part["text"].rstrip("\r\n"), self.draft())

    def test_v06_the_first_section_brings_the_preface(self) -> None:
        parts = self.composed()
        self.save(parts["S3"], section="S3")
        lead = self.TEXT.removeprefix("\ufeff")
        lead = lead[:lead.index("# 办证记")]
        self.assertEqual(self.draft(), lead + parts["S3"])
        for section in ("S1", "S2", "S4"):
            self.save(parts[section], section=section)
        self.assertEqual(self.meta()["status"], "draft_done")
        self.assertEqual(list(self.detail()["artifacts"]["draft"]), ["S1", "S2", "S3", "S4"])


class WindowsRouteTests(RouteTests):
    TEXT = ORIGINAL.replace("\n", "\r\n")

    def test_v06_plain_newlines_are_the_same_text(self) -> None:
        self.save(self.whole().replace("\r\n", "\n"))


class MarkedRouteTests(RouteTests):
    TEXT = "\ufeff" + ORIGINAL


class LevelTests(PartialCase):
    """最高级为二级，含五、六级标题。"""

    TEXT = "## 甲\n一。\n### 乙\n二。\n##### 丙 ##\n三。\n###### 丁\n四。\n"
    SCOPE = ("丁",)
    MAPPED = fields(1, "全部", "甲 | keep", "乙 | keep", "丙 | keep", "丁 | edit")
    LOWERED = ["### 甲", "#### 乙", "###### 丙 ##", "###### 丁"]

    def test_v06_levels_move_together(self) -> None:
        given = self.given()
        self.assertEqual(given["preface"], "")
        self.assertEqual([part["text"].split("\n")[0] for part in given["sections"]["S1"]], self.LOWERED)
        parts = self.composed({"S1": "###### 换个题目\n改写。\n"})
        self.save(parts["S1"], section="S1")
        self.assertEqual(self.draft(), parts["S1"])


class ThirdLevelTests(LevelTests):
    TEXT = LevelTests.TEXT.replace("## 甲", "### 甲", 1).replace("\n### 乙", "\n#### 乙")
    LOWERED = ["### 甲", "#### 乙", "##### 丙 ##", "###### 丁"]


class EmptyTopTests(LevelTests):
    """唯一的一级标题没有文字，仍然计入最高级。"""

    TEXT = "## 甲\n一。\n#\n### 乙\n二。\n#### 丙 ##\n三。\n## 丁\n四。\n"
    LOWERED = ["#### 甲", "##### 乙", "###### 丙 ##", "#### 丁"]

    def test_v06_the_empty_title_stays_with_its_text(self) -> None:
        self.assertEqual(self.given()["sections"]["S1"][0]["text"], "#### 甲\n一。\n###\n")


class HeadingRuleTests(unittest.TestCase):
    def test_v06_reading_titles_is_unchanged(self) -> None:
        """期望值按改动前的规则手写。"""
        self.assertEqual(artifacts.draft_headings(ORIGINAL), [
            (1, "办证记"), (2, "背景"), (2, "带什么"), (3, "材料"), (2, "费用"), (2, "示例"), (2, "感受"), (2, "示例")])
        for text, expected in (
            ("", []), ("\ufeff# 甲\r\n#\r## 乙 ##\n", [(1, "甲"), (2, "乙")]), ("# #\n#丙\n    # 丁\n   ## 戊", [(2, "戊")]),
            ("~~~\n# 甲\n```\n~~~\n# 乙\n```a`b\n# 丙\n```\n# 丁", [(1, "乙"), (1, "丙")]),
            ("> # 甲\n\t# 乙\n####### 丙\n###### 丁", [(6, "丁")]),
        ):
            with self.subTest(text=text):
                self.assertEqual(artifacts.draft_headings(text), expected)


class RefusalTests(PartialCase):
    def setUp(self) -> None:
        super().setUp()
        self.parts = self.composed()
        self.full = "".join(self.parts.values())

    def damaged(self) -> tuple[tuple[str, str, str, str, tuple[str, ...]], ...]:
        """名称、所在的节、原句、新句和诊断里应有的字样。"""
        return (
            ("one character", "S1", "旧的背景。", "旧的背境。", ("背景", "旧的背景。", "旧的背境。")),
            ("lost line", "S1", "空标题下面的一句。\n", "", ("背景", "空标题下面的一句。")),
            ("trailing space", "S4", "都带了。", "都带了。 ", ("感受", "都带了。 ")),
            ("lost trailing space", "S1", "旧的开场。  ", "旧的开场。", ("办证记", "旧的开场。  ")),
            ("swapped", "S4", "#### 示例\n甲。\n\n#### 感受\n上面说的三样东西都带了。\n",
             "#### 感受\n上面说的三样东西都带了。\n#### 示例\n甲。\n\n", ("示例", "#### 感受")),
            ("between kept parts", "S4", "甲。\n\n", "甲。\n\n多出来的一句。\n\n", ("感受", "多出来的一句。")),
            ("after the last part", "S4", "乙。\n", "乙。\n多出来的一句。\n", ("示例", "多出来的一句。")),
            ("before the first part", "S1", "## §1. 开场\n", "## §1. 开场\n多出来的一句。\n", ("办证记", "多出来的一句。")),
            ("level not lowered", "S4", "#### 感受", "### 感受", ("感受", "#### 感受")),
            ("edited text in a kept part", "S2", "先带材料。\n", "申请表和确认单。\n", ("带什么", "先带材料。")),
            ("sentence after a kept part", "S2", "先带材料。\n", "先带材料。\n\n再说一句。\n", ("带什么", "再说一句。", "标题")),
            ("no title for the edited part", "S2", "##### 只带两份\n", "", ("带什么", "申请表和确认单。", "标题")),
            ("nothing left of the edited part", "S2", EDITED["S2"], "", ("带什么", "标题")),
        )

    def test_v07_every_route_refuses_changed_text(self) -> None:
        for name, section, old, new, words in self.damaged():
            changed = self.parts[section].replace(old, new)
            self.assertNotEqual(changed, self.parts[section], name)
            full = self.full.replace(self.parts[section], changed)
            words = (section, *words, *REMEDIES)
            with self.subTest(case=name, route="full"):
                self.save(full, code=9, words=words)
            with self.subTest(case=name, route="partial"):
                self.save(full.replace(self.parts["S3"], ""), partial=True, code=9, words=words)
            with self.subTest(case=name, route="section"):
                self.save(changed, section=section, code=9, words=words)
        self.save(self.full)
        for name, section, old, new, words in self.damaged():
            changed = self.parts[section].replace(old, new)
            words = (section, *words, *REMEDIES)
            with self.subTest(case=name, route="revalidate"):
                self.recheck(self.full.replace(self.parts[section], changed), code=9, words=words)
            with self.subTest(case=name, route="replace"):
                self.save(changed, section=section, code=9, words=words)

    def test_v07_preface_and_extra_titles(self) -> None:
        cases = (("changed", self.full.replace("带哪三样", "带哪两样", 1), ("文首", "带哪三样", "带哪两样")),
                 ("missing", self.full[len(self.parts[""]):], ("文首", "开头一句")),
                 ("extended", self.full.replace(LEAD, LEAD + "多一句。\n"), ("文首", "多一句。")),
                 ("article title", "# 新标题\n\n" + self.full, ("文首", "# 新标题")),
                 ("appendix", self.full + "## 附录\n说明。\n", ("S4", "## 附录")),
                 ("title not lowered", self.full.replace("### 办证记", "# 办证记"), ("S1", "# 办证记")),
                 ("second level not lowered", self.full.replace("#### 带什么", "## 带什么"), ("S2", "## 带什么")),
                 ("sections swapped", self.parts[""] + "".join(self.parts[sid] for sid in ("S1", "S2", "S4", "S3")),
                  ("S3", "顺序")))
        for name, text, words in cases:
            with self.subTest(case=name, route="full"):
                self.save(text, code=9, words=(*words, *REMEDIES))
            with self.subTest(case=name, route="partial"):
                self.save(text.replace(self.parts["S2"], "") if "S2" not in words else text, partial=True, code=9,
                          words=(*words, *REMEDIES))
        self.save(self.full)
        for name, text, words in cases:
            with self.subTest(case=name, route="revalidate"):
                self.recheck(text, code=9, words=(*words, *REMEDIES))
        for content in (self.parts["S3"] + "## 附录\n说明。\n", self.parts["S3"] + "# 新标题\n说明。\n"):
            self.save(content, section="S3", code=5)

    def test_v07_edited_parts_are_free(self) -> None:
        """要改的部分可以换标题、加标题、不写标题，也可以引用保留段的标题和字句。"""
        for number, text in enumerate(("#### 新题\n一段。\n##### 小题\n又一段。\n", "没有标题也行。\n", "#### 示例\n甲。\n",
                                       "```md\n#### 示例\n```\n说明。\n")):
            with self.subTest(text=text):
                parts = {**self.parts, "S3": f"## §3. 要花多少\n{text}第 {number} 稿。\n"}
                self.assertEqual(self.save("".join(parts.values()))["status"], "draft_done")


class SurroundedTests(PartialCase):
    """改写的文字里再次出现保留段的标题。"""

    TEXT = "# 总题\n一。\n## 示例\n旧甲。\n## 示例\n乙。\n## 尾声\n完。\n"
    MAPPED = fields(1, "全部", "总题 | edit", "示例 | edit", "示例 | edit", "尾声 | edit")
    SCOPE = ("总题",)

    def test_v07_a_kept_title_can_reappear_in_the_edited_text(self) -> None:
        self.submit("discuss", edit_scope=["尾声"])
        self.submit("research")
        self.submit("outline", content=fields(1, "全部", "总题 | keep", "示例 | keep", "示例 | keep", "尾声 | edit"))
        parts = self.composed({"S1": "#### 示例\n乙。\n#### 尾声\n改写。\n"})
        self.save(parts["S1"], section="S1")


class MiddleTests(PartialCase):
    TEXT = "# 总题\n一。\n## 开头\n旧。\n## 示例\n乙。\n## 尾声\n旧。\n## 结语\n完。\n"
    SCOPE = ("开头", "尾声")
    MAPPED = fields(1, "全部", "总题 | keep", "开头 | edit", "示例 | keep", "尾声 | edit", "结语 | keep")

    def text(self, first: str, second: str) -> str:
        return f"## §1. 全部\n### 总题\n一。\n{first}#### 示例\n乙。\n{second}#### 结语\n完。\n"

    def test_v07_kept_parts_hold_their_places(self) -> None:
        new, tail = "#### 开头\n新。\n", "#### 尾声\n新。\n"
        self.save(self.text(new + "#### 示例\n另一个例子。\n", tail), section="S1")
        for first, second, words in ((new, "", ("示例", "标题")), ("", tail, ("总题", "标题")),
                                     (new, "多一句。\n" + tail, ("示例", "多一句。")),
                                     (new, "#### 示例\n乙。\n", ())):
            with self.subTest(first=first, second=second):
                if words:
                    self.save(self.text(first, second), section="S1", code=9, words=("S1", *words, *REMEDIES))
                else:
                    self.save(self.text(first, second), section="S1")
        self.save(self.text(new, tail).replace("#### 结语\n完。\n", ""), section="S1", code=9, words=("S1", "结语", *REMEDIES))


class RepeatedTests(PartialCase):
    """保留段与改写段反复交替，标题和文字全都相同，对不上时也要很快给出诊断。"""

    TEXT = "".join(f"# 示例\n甲。\n# 改写{n}\n旧。\n" for n in range(24))
    SCOPE = tuple(f"改写{n}" for n in range(24))
    MAPPED = fields(1, "全部", *(row for n in range(24) for row in ("示例 | keep", f"改写{n} | edit")))

    def test_v07_repeated_titles_do_not_hang(self) -> None:
        part = "### 示例\n甲。\n### 新\n### 示例\n甲。\n新。\n"
        self.save("## §1. 全部\n" + part * 24, section="S1")
        self.save("## §1. 全部\n" + part * 25, section="S1")
        self.save("## §1. 全部\n" + part * 23, section="S1", code=9, words=("S1", "示例", *REMEDIES))
        self.save("## §1. 全部\n" + part * 24 + "### 示例\n甲。", section="S1")
        self.save("## §1. 全部\n" + part.replace("甲。", "乙。") * 24, section="S1", code=9, words=("甲。", "乙。"))


class OpenFenceTests(PartialCase):
    TEXT = "# 甲\n一。\n## 乙\n二。\n```\n没有结束的代码\n"
    SCOPE = ("甲",)
    MAPPED = fields(1, "全部", "甲 | edit", "乙 | edit")

    def test_v07_an_open_fence_can_be_edited_away_but_not_kept(self) -> None:
        self.save("## §1. 全部\n改写。\n", section="S1")
        self.submit("discuss", edit_scope=["乙"])
        self.submit("research")
        self.submit("outline", content=fields(1, "全部", "甲 | keep", "乙 | edit"))
        self.save("## §1. 全部\n### 甲\n一。\n#### 乙\n改写。\n", partial=True)


class KeptFenceTests(PartialCase):
    TEXT = "# 甲\n一。\n## 丙\n三。\n## 乙\n二。\n```\n没有结束的代码\n"
    SCOPE = ("丙",)
    MAPPED = fields(1, "全部", "甲 | keep", "丙 | edit") + fields(2, "其余", "乙 | keep")

    def test_v07_a_kept_open_fence_cannot_be_saved(self) -> None:
        first = "## §1. 全部\n### 甲\n一。\n#### 丙\n改写。\n"
        last = "## §2. 其余\n#### 乙\n二。\n```\n没有结束的代码\n"
        for content, options in ((first + last, {}), (first + last + "```\n", {}), (first, {"partial": True}),
                                 (first, {"section": "S1"})):
            with self.subTest(content=content):
                self.save(content, code=9, words=("围栏", "乙", f"/szw-discuss {S}", "重新导入"), **options)


class OtherArticlesTests(DraftCase):
    def setUp(self) -> None:
        super().setUp()
        self.slugs = {}
        text = ORIGINAL
        for number, (approach, options) in enumerate((("partial_edit", ("--scope-whole",)), ("keep_stance", ()),
                                                      ("from_scratch", ()))):
            slug = f"2026-12-other-{number}"
            source = self.base / f"{approach}.md"
            source.write_text("没有标题的一段。\n" if options else text + approach, encoding="utf-8")
            self.command("new", "--slug", slug, "--type", "build-notes", "--title", approach, "--from-file", str(source),
                         "--approach", approach, *options, readonly=False)
            self.slugs[slug] = source.read_bytes()

    def test_v08_other_approaches_are_not_compared(self) -> None:
        for slug in (*self.slugs, S):
            with self.subTest(slug=slug):
                if slug != S:
                    for stage in ("discuss", "research", "outline"):
                        self.submit(stage, slug=slug)
                prepared = self.prepare("write", slug=slug)
                self.assertNotIn("original_draft", prepared["artifacts"])
                self.assertNotIn("bridges", prepared["article"])
                for content in (DRAFT, "# 另一个标题\n\n" + S3 + S1 + S2 + "## 附录\n说明。\n"):
                    self.assertEqual(self.submit("write", slug=slug, content=content)["status"], "draft_done")
                self.submit("write", slug=slug, section="S1", content=S1)
        for slug, data in self.slugs.items():
            self.assertEqual((self.root / "articles" / slug / "00-original.md").read_bytes(), data)


class ReturnTests(PartialCase):
    def test_v06_only_writing_returns_the_lowered_original(self) -> None:
        for stage, action in (("discuss", "commit"), ("research", "commit"), ("outline", "commit")):
            self.assertNotIn("original_draft", self.prepare(stage, action=action)["artifacts"])
        self.assertNotIn("original_draft", self.detail()["artifacts"])
        self.assertEqual(self.prepare("write")["article"]["bridges"], [])
        given = self.given()
        self.save(self.whole())
        self.assertNotIn("original_draft", self.prepare("review")["artifacts"])
        for scope in ({}, {"section": "S2"}, {"action": "revalidate"}):
            self.assertEqual(self.prepare("write", **scope)["artifacts"]["original_draft"], given)

    def test_v06_the_original_never_changes(self) -> None:
        path = self.article / "00-original.md"
        self.save(self.whole())
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), self.meta()["original_sha256"])
        self.assertEqual((MAPPED, SCOPE, OUTLINE == MAPPED), (self.MAPPED, self.SCOPE, False))
        self.assertTrue((self.article / FILES["write"]).is_file())


if __name__ == "__main__":
    unittest.main()
