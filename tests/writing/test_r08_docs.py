"""R08 V08、V09 的静态检查和对话夹具自检。对照表与建议规则从命令目录解析，不在测试里另写。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

from r08_flow import NavigationCase
from test_r02_scope import ROOT, WRITE
from test_r06_docs import paragraphs, read, section, skill

import reading  # noqa: E402  test_r06_docs 已把核心目录加入查找路径

SCRIPTS = ROOT / "skills/basic/update-skills/scripts"
FIXTURE = ROOT / "tests/writing/fixtures/r08/dialogue.json"
SPEC = ROOT / "specs/2026-12-22-navigation/validation.md"
CATALOG = WRITE / "szw-help/references/commands-catalog.md"
SCHEMA = WRITE / "szw-progress/references/state-schema.md"
ENTRIES = ("help", "progress")
NAVIGATION = "## 按说法导航"
FIND = "## 按说法找入口"
INTENTS = ("continue", "polish", "review")
CONFIRM = ("作者用标题或关键词指稿时，先用 `progress active` 查候选，报出标题和 `slug` 请作者确认，"
           "确认后才准备，零篇或多篇时列出候选。")
INTENT_HEADER = ["`key`", "说法", "现在可用", "入口", "需指明稿件", "常规状态", "说明"]
RULE_HEADER = ["原件", "`status`", "`changed`", "`stale`", "建议"]
FLAGS = {"是": True, "否": False}


def validator(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def codes(cell: str) -> list[str]:
    return re.findall(r"`([^`]+)`", cell)


def table(text: str, header: list[str]) -> list[list[str]]:
    """取表头完全相符的 Markdown 表的数据行。"""
    lines = iter(text.splitlines())
    split = lambda line: [cell.strip() for cell in line.strip().strip("|").split("|")]
    for line in lines:
        if line.startswith("|") and split(line) == header:
            next(lines)
            found = []
            for row in lines:
                if not row.startswith("|"):
                    break
                found.append(split(row))
            return found
    return []


def intents(text: str) -> list[dict]:
    result = []
    for key, label, available, entry, needs, statuses, note in table(text, INTENT_HEADER):
        result.append({"key": codes(key)[0], "label": label, "available": FLAGS[available],
                       "entry": None if entry == "无" else codes(entry)[0], "needs_article": FLAGS[needs],
                       "statuses": None if statuses == "—" else codes(statuses), "note": note})
    return result


def matches(row: list[str], detail: dict) -> bool:
    """按单元格写明的条件判断，单元格写法不认识时直接失败。"""
    original_cell, status, changed, stale, _ = row
    original = detail.get("article", {}).get("original")
    damaged = bool(original) and not original["intact"]
    checks = [
        {"任意": True, "`intact=false`": damaged, "完好或无原件": not damaged}[original_cell],
        status == "任意" or detail["status"] in codes(status),
        {"任意": True, "空": not detail["changed"]}[changed],
    ]
    if stale != "任意":
        assert stale.startswith("空或只含"), stale
        checks.append(set(detail["stale"]) <= set(codes(stale)))
    return all(checks)


def advise(rules: list[list[str]], intent: str, detail: dict, section: str | None = None) -> str:
    """按行序取第一条适用的规则。「点名润色已写的节时」还要求作者点名的节已写。"""
    for row in rules:
        advice = row[-1]
        named = advice.startswith("点名润色已写的节时")
        only_polish = named or advice.startswith("润色时")
        if named and section not in (detail["artifacts"]["sections_written"] or []):
            continue
        if not matches(row, detail) or (only_polish and intent != "polish"):
            continue
        if only_polish:
            return codes(advice)[0].replace("<slug>", detail["slug"]).replace("S1", section or "S1")
        return detail["next_action"] if "`next_action`" in advice else advice
    raise AssertionError(f"规则表没有覆盖 {intent} {detail['slug']}")


class RuleTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.case = NavigationCase()
        cls.case.setUp()
        cls.addClassCleanup(cls.case.doCleanups)
        cls.situations = cls.case.situations()
        cls.text = section(read(CATALOG), FIND)
        cls.rules = table(cls.text, RULE_HEADER)

    def mismatches(self, rules: list[list[str]]) -> list[tuple[str, str]]:
        return [(item.slug, intent) for item, detail in self.situations for intent in INTENTS
                if advise(rules, intent, detail, item.section) != item.expected(intent)]

    def test_v08_intent_table_matches_core(self) -> None:
        self.assertEqual(intents(self.text), reading.catalog()["intents"])

    def test_v08_rule_table_reproduces_the_situations(self) -> None:
        self.assertEqual(len(self.rules), 4)
        self.assertEqual(self.mismatches(self.rules), [])

    def test_v08_dropping_the_changed_condition_is_detected(self) -> None:
        loose = [[*row[:2], "任意", *row[3:]] for row in self.rules]
        self.assertNotEqual(loose, self.rules)
        self.assertIn(("draft-edited", "polish"), self.mismatches(loose))

    def test_v08_section_explains_selection(self) -> None:
        for phrase in ("`selected_by`", "`slug`", "`directory`", "`ranking`", "不是「继续写」的目标",
                       "`progress article`", "`help --next --slug`", "导入原件是否完好", "原样转述"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.text)


class NavigationEntryTests(unittest.TestCase):
    def check(self, text: str, *phrases: str) -> None:
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_v08_both_entries_share_the_rules(self) -> None:
        found = {name: section(skill(name), NAVIGATION) for name in ENTRIES}
        self.assertEqual(found["help"], found["progress"])
        self.check(found["help"], "问进度、继续写、找选题、润色、配图、审稿", "`intents`", "`available` 为 `false`",
                   "规划中", "不编造命令", "不代做", "标题或关键词", "`progress active`", "请作者确认",
                   "确认前不带该 `slug` 查询", "也不为它推荐命令", "没有找到", "列出活动稿", "`next_action`",
                   "等作者选择", "只给建议", "不进入写作入口", "`prepare`、`commit`、`handoff`、`new`、`abort`",
                   "「继续写」或「润色」", "稿件、状态、原因和可用命令", "由作者自己发起",
                   "(../szw-help/references/commands-catalog.md#按说法找入口)")
        for name in ENTRIES:
            with self.subTest(entry=name):
                text = skill(name)
                self.assertLess(text.index(NAVIGATION), text.index("## 何时使用"))
        self.assertIn(f"\n{FIND}\n", read(CATALOG))

    def test_v08_no_command_before_confirmation_or_check(self) -> None:
        for name in ENTRIES:
            with self.subTest(entry=name):
                self.check(section(skill(name), NAVIGATION), "回复里不写任何写作命令", "带 `<slug>` 占位的通用写法",
                           "确认后再给", "没有用 `progress article` 或 `help --next --slug` 核对过",
                           "不写任何阶段命令", "先核对", "润色命令的完整写法只来自建议规则表",
                           "照录 `progress` 查询为各稿返回的 `next_action` 不受本条限制", "第 2 条照旧")

    def test_v08_statuses_are_not_a_hard_limit(self) -> None:
        for text in (section(skill("help"), NAVIGATION), section(skill("progress"), NAVIGATION),
                     section(read(CATALOG), FIND)):
            self.check(text, "`statuses`", "不是硬性限制", "以该稿的状态和 `next_action` 为准")

    def test_v08_old_sentences_are_rewritten(self) -> None:
        self.assertNotIn("再进入对应技能", skill("help"))
        self.assertNotIn("即使当前在文章子目录中", skill("help"))
        self.assertNotIn("使用对应阶段入口", skill("progress"))
        self.assertNotIn("未经请求不执行", read(CATALOG))
        for text in (skill("help"), skill("progress"), read(CATALOG)):
            self.assertIn("作者自己发起", text)

    def test_v08_descriptions_name_the_questions(self) -> None:
        cases = {"help": ("which command", "polished or reviewed", "picture", "topic"),
                 "progress": ("how far", "rework", "continue", "next")}
        for name, phrases in cases.items():
            line = next(line for line in skill(name).splitlines() if line.startswith("description:"))
            with self.subTest(entry=name):
                self.check(line, "Use when", *phrases)

    def test_v08_descriptions_do_not_quote_the_dialogue(self) -> None:
        """对话验收的原话和夹具题材不进随发行包交付的说明。中文四字以上的片段相同即视为引用。"""
        cases = json.loads(read(FIXTURE))["cases"]
        quotes = [text for case in cases for text in (case["query"], case["follow_up"]) if text]
        pieces = {run[i:i + 4] for text in quotes for run in re.findall(r"[\u4e00-\u9fff]+", text)
                  for i in range(len(run) - 3)}
        for name in ENTRIES:
            line = next(line for line in skill(name).splitlines() if line.startswith("description:"))
            for banned in (*quotes, *sorted(pieces), "2026-12-", "预约", "缓存"):
                with self.subTest(entry=name, banned=banned):
                    self.assertNotIn(banned, line)

    def test_v08_state_schema(self) -> None:
        self.check(read(SCHEMA), "`selected_by`", "`directory`", "`ranking`", "`articles/<slug>/`",
                   '{"slug":null,"next_action":"/szw-new-article","selected_by":"ranking"}',
                   "由 `--slug` 或目录选出的")

    def test_v08_skills_pass_validation(self) -> None:
        quick = validator("quick_validate_skill")
        for name in (*ENTRIES, "write", "review", "discuss"):
            with self.subTest(skill=name):
                self.assertEqual(quick.validate(WRITE / f"szw-{name}")["errors"], [])

    def test_v08_trigger_evals(self) -> None:
        check = validator("validate_trigger_evals")
        positives = {}
        for name in ENTRIES:
            path = WRITE / f"szw-{name}/evals/trigger-evals.json"
            result = check.validate(path)
            with self.subTest(entry=name):
                self.assertEqual(result["errors"], [])
                self.assertEqual([w for w in result["warnings"] if "too terse" not in w], [])
                self.assertGreaterEqual(result["total"], 12)
                self.assertGreaterEqual(min(result["should_trigger"], result["should_not_trigger"]), 6)
                items = json.loads(read(path))
                rejected = "\n".join(i["query"] for i in items if not i["should_trigger"])
                self.check(rejected, "起稿", "润色", "审")
                positives[name] = {i["query"] for i in items if i["should_trigger"]}
        self.assertEqual(positives["help"] & positives["progress"], set())

    def test_v08_release_has_no_evals(self) -> None:
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            path = Path(temp) / "suite.zip"
            subprocess.run([sys.executable, "-B", ROOT / "distribution/build.py", "--version", "0.0.1",
                            "--output", path], check=True, capture_output=True, timeout=30)
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
        self.assertIn("szw-help/SKILL.md", names)
        self.assertEqual([name for name in names if "evals/" in name], [])


class StageEntryTests(unittest.TestCase):
    def test_v09_illustration_is_planned(self) -> None:
        text = section(skill("write"), "## 何时不用（When not to use）")
        for phrase in ("配图仍在规划中", "不出图", "不向 04 插入图片或链接", "不写文件", "只读准备",
                       "有效 04", "哪一节适合放图", "理由", "不是正式能力", "没有有效 04 时不给"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_v09_topic_request_names_the_gap(self) -> None:
        text = section(skill("discuss"), "## 何时使用（When to use）")
        for phrase in ("帮我找个选题", "独立选题追问", "开始追问前用一句话告诉作者",
                       "`/szw-research` 的近期选题预研", "这次只凭对话，不查近期材料"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_v09_writing_and_review_share_the_confirmation(self) -> None:
        for name in ("write", "review"):
            with self.subTest(stage=name):
                self.assertEqual(paragraphs(section(skill(name), "## 只读准备")).count(CONFIRM), 1)
        for name in ("discuss", "research", "outline"):
            with self.subTest(stage=name):
                self.assertNotIn(CONFIRM, skill(name))


class DialogueFixtureTests(unittest.TestCase):
    """对话实走前确认原话、续答与验收表一致。"""

    def test_v10_to_v15_cases(self) -> None:
        cases = json.loads(read(FIXTURE))["cases"]
        self.assertEqual([case["id"] for case in cases], [f"V{n}" for n in range(10, 16)])
        rows = {line.split("|")[1].strip(): line for line in read(SPEC).splitlines() if line.startswith("| V1")}
        for case in cases:
            with self.subTest(case=case["id"]):
                row = rows[case["id"]]
                self.assertIn(f"对话：「{case['query']}」", row)
                if case["follow_up"]:
                    self.assertIn(f"「{case['follow_up']}」", row)
                self.assertEqual(case["expected"], row.split("|")[-2].strip())
        self.assertEqual([case["id"] for case in cases if case["follow_up"]], ["V13"])


if __name__ == "__main__":
    unittest.main()
