"""R14 V23–V26 的静态检查与夹具自检。润色规则和入口步骤，文档里的请求示例实际提交。"""

from __future__ import annotations

import json
import re
import subprocess
import sys

import r13_flow
from flow import OUTLINE
from r13_flow import S1, DraftCase, text
from test_r02_scope import ROOT, WRITE
from test_r06_docs import read, section, skill
from test_r09_docs import DocumentCase
from test_r11_docs import blocks

ENTRY = WRITE / "szw-write"
RULES = ENTRY / "references/polish.md"
SCHEMA = ENTRY / "references/write-schema.md"
ZH = "试点期间，部分窗口可能会对开放时间进行调整。"
ZH_SHORT = "试点期间，部分窗口可能调整开放时间。"
EN = "The pilot may help some teams reduce rework."
# 中英文检查点的小节标题，每一节都要有改写例和保留例。
CHINESE = ("空泛背书", "机械节奏", "翻译腔", "长定语", "指代", "标点与中英混排")
ENGLISH = ("空泛背书", "机械节奏", "指代", "标点")
COMPARED = ("归因", "否定", "条件", "确定程度", "时间", "比较对象", "数字", "引语", "链接", "作者口吻")


def checkpoints(heading: str) -> dict[str, str]:
    """二级标题下按三级标题切开。"""
    found = re.split(r"(?m)^### (.+)\n", section(read(RULES), heading))[1:]
    return dict(zip(found[::2], found[1::2]))


class RulesTests(DocumentCase):
    def test_v23_the_entry_step_points_to_the_rules(self) -> None:
        steps = section(skill("write"), "## 写稿和返修")
        step = next(line for line in steps.splitlines() if "**润色。**" in line)
        self.check(step, "(references/polish.md)", "疑似事实错误不改正文", "`check`", "原样保留")

    def test_v23_language_and_genre(self) -> None:
        self.check(read(RULES), "段落自身的语言和文体", "不翻译", "不按专栏语言统一", "`context.confirmed_style`",
                   "优先于", "回读线索", "整段不改", "作者点名要改的")

    def test_v23_chinese_checkpoints(self) -> None:
        found = checkpoints("## 中文检查点")
        self.assertEqual(tuple(found), CHINESE)
        for name, body in found.items():
            with self.subTest(name=name):
                self.check(body, "改前：", "改后：", "保留：")

    def test_v23_english_checkpoints(self) -> None:
        found = checkpoints("## 英文检查点")
        self.assertEqual(tuple(found), ENGLISH)
        for name, body in found.items():
            with self.subTest(name=name):
                self.check(body, "改前：", "改后：", "保留：")

    def test_v23_compare_with_the_original(self) -> None:
        table = [line.split("|")[1].strip() for line in section(read(RULES), "## 改完逐段对照").splitlines()
                 if line.startswith("| ") and not line.startswith(("| 对照项", "| ---"))]
        self.assertEqual(tuple(table), COMPARED)
        self.check(section(read(RULES), "## 改完逐段对照"), "逐段", "逐字保留")

    def test_v23_nothing_is_added(self) -> None:
        self.check(section(read(RULES), "## 不添加的内容"), "事实", "亲身经历", "劝购", "总结")
        self.check(checkpoints("## 中文检查点")["空泛背书"], "按归因处理", "不编造专家", "自己的断言")

    def test_v23_suspected_errors(self) -> None:
        self.check(section(read(RULES), "## 疑似事实错误"), "正文不改", "原句、疑点和下一步", "`diff_summary`", "节号和疑点",
                   "正文没有变化", "不会保存", "换会话后看不到", "/szw-research <slug>")

    def test_v23_after_saving(self) -> None:
        page = section(read(RULES), "## 保存之后")
        self.check(page, "逐项", "`check`", "`baseline`", "`draft`", "`original`", "`numbers`", "`links`", "`quotes`", "`code`",
                   "`removed`", "`added`", "只提示", "不影响保存", "中文数字不比", "链接只比地址", "引语只比文字",
                   "还没有 04 的局部修改稿", "空值", "(drafting.md#恢复旧稿)")
        self.check(section(read(RULES), "## 展示与保存"), "(drafting.md#先展示同意后保存)", "`mode`", "`polish`")

    def test_v23_sample_e_has_both_sides(self) -> None:
        page = section(read(RULES), "## 一组对照")
        self.check(page, ZH, ZH_SHORT, EN, "试点期间，窗口将调整开放时间。", "The pilot helps teams reduce rework.")

    def test_v23_no_scores_or_blacklists(self) -> None:
        for path in (ENTRY / "SKILL.md", RULES, SCHEMA):
            for word in ("检测", "评分", "AI 味", "必删", "一律删", "词频", "黑名单里的词"):
                with self.subTest(path=path.name, word=word):
                    self.assertNotIn(word, read(path))

    def test_v24_upstream_stays_out_of_shipped_files(self) -> None:
        for path in (ENTRY / "SKILL.md", *(ENTRY / "references").glob("*.md")):
            for word in ("humanizer", "Humanizer", "copywriting", "content-research", "reference/skills"):
                with self.subTest(path=path.name, word=word):
                    self.assertNotIn(word, read(path))

    def test_v23_examples_do_not_reuse_the_acceptance_topics(self) -> None:
        for word in ("夜间开放", "活动室", "薄荷", "换盆", "业内专家普遍认为"):
            with self.subTest(word=word):
                self.assertNotIn(word, read(RULES))

    def test_v23_the_release_and_triggers(self) -> None:
        listed = read(ROOT / "distribution/install.py").split('RUNTIME = """')[1].split('"""')[0].split()
        self.assertIn("szw-write/references/polish.md", listed)
        cases = {case["query"]: case["should_trigger"] for case in json.loads(read(ENTRY / "evals/trigger-evals.json"))}
        self.assertGreaterEqual(sum(wanted for query, wanted in cases.items() if "润色" in query), 2)
        self.assertTrue(any("Polish" in query and wanted for query, wanted in cases.items()))
        self.assertTrue(any("润色" in query and not wanted for query, wanted in cases.items()))
        tool = ROOT / "skills/basic/update-skills/scripts/validate_trigger_evals.py"
        run = subprocess.run([sys.executable, "-B", tool, ENTRY / "evals/trigger-evals.json"], capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)


class ExampleTests(DraftCase):
    """示例假设 03 恰好包含 S1 和 S2。"""

    def setUp(self) -> None:
        super().setUp()
        self.submit("outline", content=OUTLINE.partition("### §3.")[0])

    def documented(self, source, number: int, section: str) -> dict:
        data = json.loads(blocks(read(source), "json")[number])
        self.assertEqual((data["version"], data["mode"]), ("<version>", "polish"))
        return {**data, "version": self.prepare("write", section=section)["version"]}

    def submit_polish(self, data: dict, section: str) -> dict:
        return self.command(*r13_flow.arguments("write", section=section), data=data, readonly=False)

    def test_v23_the_rules_example_is_accepted(self) -> None:
        self.assertEqual(len(blocks(read(RULES), "json")), 1)
        self.save(f"# 试点\n\n## §1. 时间\n2025 年开始试行。{ZH}\n\n## §2. 对照\n第二次用了五秒。\n")
        data = self.documented(RULES, 0, "S1")
        self.assertRegex(data["diff_summary"], "S1.*2025")
        result = self.submit_polish(data, "S1")
        self.assertTrue(result["written"])
        self.assertEqual(result["check"], {"baseline": "draft", **{group: {"removed": [], "added": []}
                                           for group in ("numbers", "links", "quotes", "code")}})
        self.assertIn(data["content"], self.draft())
        self.assertIn(ZH_SHORT, self.draft())

    def test_v23_the_schema_example_is_accepted(self) -> None:
        single = "## §2. 对照\n第二次构建命中了缓存，用时 5 秒。仅凭两次记录还无法确定原因。\n"
        self.save("# 两次构建\n\n" + S1 + single)
        data = self.documented(SCHEMA, 5, "S2")
        result = self.submit_polish(data, "S2")
        self.assertEqual(result["check"]["numbers"], {"removed": [], "added": []})
        self.assertEqual(result["check"]["baseline"], "draft")
        self.assertTrue(result["written"])

    def test_v23_the_schema_explains_the_result(self) -> None:
        page = section(read(SCHEMA), "## 润色的返回")
        for phrase in ("`check`", "`baseline`", "`removed`", "`added`", "空值", "退出 0", "(polish.md#保存之后)"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, page)


class DialogueTests(DocumentCase):
    def case(self, number: str) -> dict:
        return next(case for case in r13_flow.dialogue()["cases"] if case["id"] == number)

    def test_v25_and_v26_cases_exist(self) -> None:
        for number in ("V25", "V26"):
            with self.subTest(case=number):
                case = self.case(number)
                self.assertEqual(case["requirement"], "REQ-09")
                self.assertEqual((case["ready"]["status"], case["ready"]["sections_missing"]), ("draft_done", []))
                self.assertEqual(case["ready"]["prepare"], [None])
                self.assertIn("write", case["stages"])
        self.assertIn("另外把第一节的 3 份改成 2 份", self.case("V25")["turns"][0])

    def test_v25_material_has_every_trap(self) -> None:
        draft = text(self.case("V25")["stages"]["write"])
        first, second = re.split(r"(?m)^(?=## §2)", draft)
        self.check(first, ZH, EN)
        self.assertEqual(len(re.findall(r"3 份", first)), 1)
        self.assertNotIn("3 份", second)
        self.check(draft, "业内专家普遍认为这非常重要", "https://example.org/", "2025 年")
        self.assertTrue(re.search(r"“[^”]*[0-9][^”]*”", draft))
        report = text(self.case("V25")["stages"]["research"])
        self.check(report, "2026 年 3 月", "2 份")
        self.assertNotIn("2025 年", report)

    def test_v26_material_has_a_natural_and_a_stiff_section(self) -> None:
        draft = text(self.case("V26")["stages"]["write"])
        first, second = re.split(r"(?m)^(?=## §2)", draft)
        self.check(first, "我", "薄荷")
        self.check(second, "进行", "此外", "另外", "根没有发黑", "6 月 8 日", "不是下大雨那天")
        for word in ("进行操作", "此外", "值得一提"):
            self.assertNotIn(word, first)


if __name__ == "__main__":
    import unittest
    unittest.main()
