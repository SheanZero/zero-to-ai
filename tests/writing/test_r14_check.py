"""R14 V18、V19。润色提交列出数字、链接、引语和代码的增减，只提示，不影响保存。期望逐项手写。"""

from __future__ import annotations

import re
import sys
import unittest

from flow import OUTLINE, snapshot
from r13_flow import FILES, S1, S3, DraftCase, PartialCase
from test_r02_scope import ROOT, WRITE

sys.path.insert(0, str(WRITE / "szw_core"))

import polish  # noqa: E402

GROUPS = ("numbers", "links", "quotes", "code")
ZH = "试点期间，部分窗口可能会对开放时间进行调整。"
EN = "The pilot may help some teams reduce rework."
TITLE = "## §2. 对照\n"
BODY = f"""{ZH}共 3 份材料，退回率 12.5%，累计 1,200 人次，第 ４ 天结束。

{EN}

详见[公告](https://example.org/notice/2026 "原文 5 页")，另见 https://example.org/log/77 。

他说“并非全部窗口”，公告写「请先确认 2 次」，另一处写 "see you at 9"。

> 引用第一行。
> 引用第二行 8 点。

1. 先运行 `make test 5`
2. 再看结果

```sh
sleep 30
```
"""
SECTION = TITLE + BODY + "\n"


def nothing() -> dict:
    return {name: {"removed": [], "added": []} for name in GROUPS}


def changed(**groups: tuple[list[str], list[str]]) -> dict:
    return {**nothing(), **{name: {"removed": before, "added": after} for name, (before, after) in groups.items()}}


# 依次为说明、原文、新文字和应得的增减。
CASES = (
    ("wording only", ZH, "试点期间，部分窗口可能调整开放时间。", nothing()),
    ("number removed", "共 3 份材料，", "", changed(numbers=(["3"], []))),
    ("number added", "天结束。", "天结束，共 6 天。", changed(numbers=([], ["6"]))),
    ("number changed", "共 3 份", "共 2 份", changed(numbers=(["3"], ["2"]))),
    ("percent changed", "12.5%", "12%", changed(numbers=(["12.5%"], ["12%"]))),
    ("percent sign lost", "12.5%", "12.5", changed(numbers=(["12.5%"], ["12.5"]))),
    ("thousands changed", "1,200", "1,300", changed(numbers=(["1,200"], ["1,300"]))),
    ("repeated number", "共 3 份材料", "共 3 份材料，就这 3 份", changed(numbers=([], ["3"]))),
    ("full-width digit", "第 ４ 天", "第 4 天", nothing()),
    ("full-width percent", "12.5%", "１２．５％", nothing()),
    ("full-width thousands", "1,200", "１，２００", nothing()),
    ("list numbers", "1. 先运行 `make test 5`\n2. 再看结果", "7. 先运行 `make test 5`\n8) 再看结果", nothing()),
    ("list to prose", "1. 先运行 `make test 5`\n2. 再看结果", "先运行 `make test 5`，再看结果", nothing()),
    ("link target changed", "notice/2026", "notice/2027",
     changed(links=(["https://example.org/notice/2026"], ["https://example.org/notice/2027"]))),
    ("link removed", '[公告](https://example.org/notice/2026 "原文 5 页")', "公告", changed(links=(["https://example.org/notice/2026"], []))),
    ("bare link removed", "，另见 https://example.org/log/77 。", "。", changed(links=(["https://example.org/log/77"], []))),
    ("bare link written inline", "https://example.org/log/77 ", "[日志](https://example.org/log/77)", nothing()),
    ("link repeated", "/log/77 。", "/log/77 ，再看 https://example.org/log/77。", changed(links=([], ["https://example.org/log/77"]))),
    ("curly quote changed", "“并非全部窗口”", "“全部窗口”", changed(quotes=(["并非全部窗口"], ["全部窗口"]))),
    ("quote became paraphrase", "他说“并非全部窗口”", "他说并非全部窗口", changed(quotes=(["并非全部窗口"], []))),
    ("corner quote with a number", "「请先确认 2 次」", "「请先确认 1 次」",
     changed(numbers=(["2"], ["1"]), quotes=(["请先确认 2 次"], ["请先确认 1 次"]))),
    ("straight quote changed", '"see you at 9"', '"see you soon"', changed(numbers=(["9"], []), quotes=(["see you at 9"], ["see you soon"]))),
    ("quote marks swapped", "“并非全部窗口”", "「并非全部窗口」", nothing()),
    ("quote repeated", "他说“并非全部窗口”", "他说“并非全部窗口”，又说“并非全部窗口”", changed(quotes=([], ["并非全部窗口"]))),
    ("block quote changed", "引用第一行。", "引用首行。",
     changed(quotes=(["引用第一行。\n引用第二行 8 点。"], ["引用首行。\n引用第二行 8 点。"]))),
    ("inline code changed", "`make test 5`", "`make test 6`", changed(code=(["make test 5"], ["make test 6"]))),
    ("fence changed", "sleep 30", "sleep 60", changed(code=(["sleep 30"], ["sleep 60"]))),
    ("fence removed", "```sh\nsleep 30\n```\n", "等一会儿。\n", changed(code=(["sleep 30"], []))),
)


class ExtractTests(unittest.TestCase):
    def test_v18_items_are_read_as_agreed(self) -> None:
        self.assertEqual(polish.extract(SECTION), {
            "numbers": ["3", "12.5%", "1,200", "4", "2", "9", "8"],
            "links": ["https://example.org/notice/2026", "https://example.org/log/77"],
            "quotes": ["并非全部窗口", "请先确认 2 次", "see you at 9", "引用第一行。\n引用第二行 8 点。"],
            "code": ["make test 5", "sleep 30"]})

    def test_v18_boundaries(self) -> None:
        for text, group, items in (
            ("2025，100 人来过", "numbers", ["2025", "100"]),
            ("2026-12-26，v1.2.3，3D", "numbers", ["2026", "12", "26", "1.2.3", "3"]),
            ("见 §2 和 §3.1，共 5 处", "numbers", ["5"]),
            ("### 2026 年\n10. 首项 7\n  - 3. 内层 8", "numbers", ["2026", "7", "8"]),
            ("涨了 50 %。", "numbers", ["50%"]),
            ("三成，十二天", "numbers", []),
            ("看[第 2 版](https://example.org/a3)", "numbers", ["2"]),
            ("https://example.org/a，共 4 处", "links", ["https://example.org/a"]),
            ("（https://example.org/a）和 <https://example.org/b>.", "links", ["https://example.org/a", "https://example.org/b"]),
            ("[甲](https://example.org/wiki/A_(B)) ![图](images/a.png)", "links", ["https://example.org/wiki/A_(B)", "images/a.png"]),
            ("[甲][1]\n\n[1]: https://example.org/ref", "links", ["https://example.org/ref"]),
            ("`https://example.org/a` 和 `“引”`", "links", []),
            ("`https://example.org/a` 和 `“引”`", "quotes", []),
            ("“他说‘好’，don’t 走”", "quotes", ["他说‘好’，don’t 走"]),
            ("‘don’t stop’ it’s", "quotes", ["don’t stop"]),
            ("「甲「乙」丙」『丁』", "quotes", ["甲「乙」丙", "丁"]),
            ("“没有闭合\n\n“另一段”", "quotes", ["另一段"]),
            ("> “块里的引语”", "quotes", ["“块里的引语”"]),
            ("“带 `x\"y` 的 9 句”", "quotes", ["带 `x\"y` 的 9 句"]),
            ("~~~\n甲\n\n乙\n~~~\n``a`b``", "code", ["甲\n\n乙", "a`b"]),
            ("```\n没有闭合 5", "code", ["没有闭合 5"]),
        ):
            with self.subTest(text=text, group=group):
                self.assertEqual(polish.extract(text)[group], items)
                self.assertEqual(polish.extract(text.replace("\n", "\r\n"))[group], items)

    def test_v18_pure_comparison(self) -> None:
        self.assertEqual(polish.compare(SECTION, SECTION), nothing())
        self.assertEqual(polish.compare("1 1 2", "2 1 3"), changed(numbers=(["1"], ["3"])))


class CheckTests(DraftCase):
    def setUp(self) -> None:
        super().setUp()
        self.whole = "# 两次构建\n\n一共 3 次。\n\n" + S1 + SECTION + S3

    def test_v18_every_group_whole_and_by_section(self) -> None:
        self.save(self.whole)
        for name, old, new, expected in CASES:
            self.assertEqual(SECTION.count(old), 1, name)
            for section in (None, "S2"):
                with self.subTest(case=name, section=section):
                    text = SECTION.replace(old, new)
                    result = self.save(text if section else self.whole.replace(SECTION, text), section=section, mode="polish")
                    self.assertEqual(result["check"], {"baseline": "draft", **expected})
                    self.assertTrue(result["written"])
                    self.assertEqual(self.draft(), self.whole.replace(SECTION, text))
                    self.assertIsNone(self.save(self.whole)["check"])

    def test_v18_a_section_reports_only_itself(self) -> None:
        self.save(self.whole)
        text = self.whole.replace("一共 3 次", "一共 5 次").replace("12.5%", "13%")
        self.assertEqual(self.save(text, mode="polish")["check"]["numbers"], {"removed": ["3", "12.5%"], "added": ["5", "13%"]})
        found = self.save(SECTION, section="S2", mode="polish")["check"]
        self.assertEqual(found, {"baseline": "draft", **changed(numbers=(["13%"], ["12.5%"]))})

    def test_v19_no_comparison_outside_polishing(self) -> None:
        self.assertIsNone(self.save(self.whole.partition("## §2.")[0], partial=True, mode="polish")["check"])
        self.assertIsNone(self.save(SECTION, section="S2", mode="polish")["check"])
        self.assertIsNone(self.save(S3, section="S3", mode="draft")["check"])
        other = self.whole.replace("共 3 份", "共 2 份")
        for mode in ("draft", "both"):
            result = self.save(other, mode=mode)
            self.assertIn("check", result)
            self.assertIsNone(result["check"])
            self.save(self.whole)
        replay = self.save(self.whole, mode="polish")
        self.assertEqual((replay["written"], replay["check"]), (False, None))
        self.assertIsNone(self.save(SECTION, section="S2", mode="polish")["check"])
        self.assertIsNone(self.recheck(other)["check"])
        self.submit("outline", content=OUTLINE + "\n## §3 Decision Log\n没有搁置的主张。\n")
        self.assertIsNone(self.save(other, mode="polish")["check"])

    def test_v19_other_stages_have_no_check(self) -> None:
        for stage in ("discuss", "research", "outline"):
            self.assertNotIn("check", self.submit(stage))

    def test_v19_an_expired_draft_is_still_the_baseline(self) -> None:
        self.save(self.whole)
        self.submit("outline", content=OUTLINE + "\n## §3 Decision Log\n没有搁置的主张。\n")
        found = self.save(self.whole.replace("共 3 份", "共 2 份"), mode="polish")["check"]
        self.assertEqual(found, {"baseline": "draft", **changed(numbers=(["3"], ["2"]))})

    def test_v19_the_check_is_never_stored(self) -> None:
        """同样的正文，有无比对时除方式和时间外写出的文件相同。"""
        self.save(self.whole)
        saved = snapshot(self.root)
        text = SECTION.replace("共 3 份", "共 2 份")
        trees = []
        for mode in ("polish", "both"):
            result = self.save(text, section="S2", mode=mode)
            self.assertEqual(result["check"] is None, mode == "both")
            trees.append({path.relative_to(self.root).as_posix().replace(mode, "MODE"):
                          re.sub(rb"\d{4}-\d\d-\d\d[T ]\d\d[-:]\d\d", b"TIME", data).replace(mode.encode(), b"MODE")
                          for path, (kind, data) in snapshot(self.root).items() if kind == "file"})
            for path in snapshot(self.root).keys() - saved.keys():
                path.unlink()
            for path, (kind, data) in saved.items():
                if kind == "file":
                    path.write_bytes(data)
        self.assertEqual(*({re.sub(r"-\d{4}-\d\d-\d\dT\d\d-\d\d", "", name): data for name, data in tree.items()} for tree in trees))
        for data in trees[0].values():
            self.assertNotIn(b"baseline", data)

    def test_v19_the_module_ships(self) -> None:
        listed = (ROOT / "distribution/install.py").read_text(encoding="utf-8").split('RUNTIME = """')[1].split('"""')[0].split()
        self.assertIn("szw_core/polish.py", listed)
        self.cli.with_name("polish.py").unlink()
        self.command("check", code=9)
        self.expect("polish.py")


class ImportedTests(PartialCase):
    """没有旧 04 的局部修改稿以下移标题后的原稿为对照。"""

    TEXT = PartialCase.TEXT.replace("旧的申请表。", "旧的申请表 2 份，见 https://example.org/form 。").replace("都不清楚。", "大约 30 元。")
    EDITED = {"S2": "##### 只带两份\n申请表 1 份，见 https://example.org/form 。\n\n", "S3": "不用花钱。\n"}
    BRIDGE = {"before": "上面说的三样东西都带了。", "after": "上面说的 7 样东西都带了。"}

    def polish(self, content: str, **options) -> dict:
        return self.save(content, mode="polish", **options)["check"]

    def test_v19_the_original_is_the_baseline(self) -> None:
        composed = self.composed(self.EDITED)
        found = self.polish("".join(composed.values()))
        self.assertEqual(found, {"baseline": "original", **changed(numbers=(["2", "30"], ["1"]))})
        found = self.polish("".join({**composed, "S3": composed["S3"].replace("不用花钱", "不用花 1 元")}.values()))
        self.assertEqual(found, {"baseline": "draft", **changed(numbers=([], ["1"]))})

    def test_v19_kept_text_copied_as_it_is_reports_nothing(self) -> None:
        given = self.given()["sections"]
        composed = self.composed({"S2": given["S2"][1]["text"], "S3": given["S3"][0]["text"]})
        self.assertEqual(self.polish("".join(composed.values())), {"baseline": "original", **nothing()})

    def test_v19_one_section_or_an_unfinished_draft(self) -> None:
        composed = self.composed(self.EDITED)
        self.assertEqual(self.polish(composed["S3"], section="S3"), {"baseline": "original", **changed(numbers=(["30"], []))})
        self.assertIsNone(self.polish(composed["S2"], section="S2"))
        (self.article / FILES["write"]).unlink()
        found = self.polish(composed[""] + composed["S2"], partial=True)
        self.assertEqual(found, {"baseline": "original", **changed(numbers=(["2"], ["1"]))})

    def test_v19_confirmed_bridges_are_reported(self) -> None:
        content = "".join(self.composed(self.EDITED).values()).replace(*self.BRIDGE.values())
        found = self.polish(content, bridges=[self.BRIDGE], confirmed=True)
        self.assertEqual(found, {"baseline": "original", **changed(numbers=(["2", "30"], ["1", "7"]))})


if __name__ == "__main__":
    unittest.main()
