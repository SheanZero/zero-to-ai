"""R12 V15、V16 的检查和 V17–V20、M2 的夹具自检。大纲和请求示例从文档取出后实际提交。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

import r12_flow
from r12_flow import NEW, READY, OutlineCase, brief, text
from test_r02_scope import ROOT, WRITE
from test_r06_docs import read, section, skill
from test_r09_docs import DocumentCase
from test_r11_docs import blocks, part, quoted

import artifacts  # noqa: E402  test_r06_docs 已把核心目录加入查找路径
import outline as core  # noqa: E402

REFERENCES = WRITE / "szw-outline/references"
SCHEMA = REFERENCES / "outline-schema.md"
DRAFTS = REFERENCES / "imported-draft.md"
SPEC = ROOT / "specs/2026-12-23-traceable-outline/validation.md"
ARRANGE = "## 组织论证"
SAVE = "## 确认并保存 `articles/<slug>/03-outline.md`"


class EntryTests(DocumentCase):
    def test_v15_steps_cover_the_agreed_method(self) -> None:
        body = section(skill("outline"), ARRANGE)
        steps = {int(m[1]): m[2] for m in re.finditer(r"(?m)^(\d+)\. (.+(?:\n   - .+)*)", body.partition("\n### ")[0])}
        expected = (
            ("读者收获、承诺和不写的范围", "`artifacts.claims`", "`artifacts.research_sources`", "(references/imported-draft.md)"),
            ("主旨", "首节", "承诺", "末节", "读者收获", "没有任何一节兑现"),
            ("读者问题、主张、出处、反例和读者收获", "照抄", "原话还是转述", "`excerpt`", "`unavailable`", "作者裁决", "高风险",
             "更稳妥的说法", "`author`", "写明原因", "不编造反方", "随笔可以没有行动"),
            ("`Visual`", "只在", "不为凑数配图", "作者说不配就不写", "只取本节的主张和出处", "风格、配色和尺寸不在这里定"),
            ("弱节", "(#缺关键证据时)"),
        )
        self.assertEqual(sorted(steps), list(range(1, len(expected) + 1)))
        for number, phrases in enumerate(expected, 1):
            self.check(steps[number], *phrases)

    def test_v15_missing_evidence_stops_for_the_author(self) -> None:
        self.check(part(skill("outline"), "### 缺关键证据时"), "先停下，不写 03，不提交", "哪一节", "哪条主张", "最接近的可支持说法",
                   "/szw-research <slug>", "/szw-discuss <slug>", "缩小这一节的结论", "删去这一节", "不替作者选",
                   "没有答复就不运行 `commit outline`")

    def test_v15_reordering_and_retired_numbers(self) -> None:
        self.assertNotIn("调整或重做已有的大纲", skill("outline"))
        self.check(part(skill("outline"), "### 调序、改节和重做"), "第一次展示给作者起就固定", "还没保存的草稿也一样",
                   "不按新的先后重新编号", "| 节号 | 原来的位置和标题 | 现在的位置和标题 | 变化 |", "每次改动都先列",
                   "调序时整节移动，编号不变", "新旧节号对照",
                   "保留、改题、移动、新增或停用", "`## §3 Decision Log`", "停用节号：S3", "曾用过的最大号之后取",
                   "04、05 会过期", "不留旧版本")
        self.check(read(SCHEMA), "- 停用节号：S3，并入 S2", "曾用过的最大号之后取", "从第一次展示给作者起就固定", "草稿还没保存时也一样")

    def test_v15_drafts_and_confirmation(self) -> None:
        self.check(section(skill("outline"), ARRANGE).partition("\n### ")[0], "(#调序改节和重做)")
        self.check(section(skill("outline"), "## 草稿和提交"), "只在对话里展示", "不另存成文件", "heredoc", "不经管道",
                   "不再接任何内容")
        self.check(section(skill("outline"), SAVE), "展示完整的 03 草稿", "明确确认后才提交", "与展示的草稿逐字一致", "重新取得确认")
        self.check(section(skill("outline"), "## 只读准备"), "每条核心命令单独运行")

    def test_v15_a_refused_call_is_given_again_in_full(self) -> None:
        """只说运行上一条消息里的命令，作者要往回翻，代为执行也没有依据。"""
        for name in ("init", "discuss", "research", "outline", "write", "review"):
            with self.subTest(name=name):
                self.check(section(skill(name), "## 标准输入调用被拒"), "前面的回复里给过，这次也要完整再给一遍", "不能只说运行上一条")

    def test_v15_discussion_does_not_widen_the_scope(self) -> None:
        for text_ in (skill("discuss"), read(WRITE / "szw-discuss/references/brief-schema.md")):
            self.check(text_, "范围外看到的问题只提醒一次，不推荐扩大范围", "作者主动提出")
        self.check(skill("discuss"), "写给工具的话")

    def test_v15_a_source_is_not_said_to_omit_what_was_not_read(self) -> None:
        self.check(read(WRITE / "szw-research/references/scouting.md"), "要写某个来源「没有说明」「没有提到」某事",
                   "先读过它的全文正文", "只看过标题、摘录或子代理的转述", "没有核对全文")

    def test_v15_three_ways_to_use_a_draft(self) -> None:
        page = read(DRAFTS)
        rows = {line.split("|")[1].strip(): line for line in page.splitlines() if line.startswith("| `")}
        self.assertEqual(list(rows), ["`from_scratch`", "`keep_stance`", "`partial_edit`"])
        self.check(rows["`from_scratch`"], "只当线索")
        self.check(part(page, "## 保留原有立场"), "调序、合并、删减和补反例", "去向和理由", "/szw-discuss <slug>", "不提交")
        self.check(page.partition("## 局部修改\n")[2], "`article.edit_scope`", "全部子标题", "标 `edit`", "标 `keep`", "同名标题也逐个写",
                   "不能调序", "不能新增", "拆成两节", "改起草方式", "不擅自改", "也不提议起稿后再手动调序", "`whole`", "不写 `Original`", "逐字带回")
        self.check(page, "只当材料读", "不能代替 02 的出处")
        self.check(read(WRITE / "szw-new-article/references/draft-import.md"), "全部子标题", "szw-outline/references/imported-draft.md")

    def test_v15_values_match_the_core(self) -> None:
        page = read(SCHEMA)
        table = re.findall(r"(?m)^\| `([A-Z][A-Za-z ]+)` \|", part(page, "## 每节的字段"))
        self.assertEqual(table, ["Reader question", "Core claim", "Source", "Counterargument", "Reader payoff", "Visual", "Original"])
        self.assertEqual(set(artifacts.SECTION_FIELDS.values()), {"Reader question", "Counterargument", "Reader payoff"})
        self.assertEqual(tuple(re.findall(r"(?m)^\| `([a-z]+)` \|", part(page, "### 图位"))), core.STRUCTURES)
        for mark in core.MARKS:
            self.check(page, f"原稿标题 \\| {mark}")
        codes = re.findall(r"(?m)^\| (\d+) \|", part(page, "## 标准输入"))
        self.assertEqual(codes, ["4", "5", "9"])
        returned = artifacts.section_details("", {})
        self.check(page, *(f"`{key}`" for key in (*returned, "claims", "title", *artifacts.SOURCE_KEYS)))

    def validate(self, script: str, target: Path) -> int:
        tool = ROOT / "skills/basic/update-skills/scripts" / script
        return subprocess.run([sys.executable, "-B", tool, target], capture_output=True, timeout=30).returncode

    def test_v15_skills_and_triggers_validate(self) -> None:
        for name in ("outline", "write", "review", "config", "new-article", "progress"):
            self.assertEqual(self.validate("quick_validate_skill.py", WRITE / f"szw-{name}"), 0, name)
        triggers = WRITE / "szw-outline/evals/trigger-evals.json"
        self.assertEqual(self.validate("validate_trigger_evals.py", triggers), 0)
        self.assertNotIn("evals", read(ROOT / "distribution/install.py"))
        self.assertIn("\nszw-outline/references/imported-draft.md\n", read(ROOT / "distribution/install.py"))


class ExampleTests(OutlineCase):
    def example(self) -> tuple[str, str]:
        report, = blocks(read(WRITE / "szw-research/references/research-schema.md"), "md")
        return report, blocks(read(SCHEMA), "md")[0]

    def test_v15_documented_outlines_are_accepted(self) -> None:
        report, content = self.example()
        self.start(NEW)
        self.discuss(NEW, content=brief(*quoted(report)), rerun=True)
        self.research(NEW, report)
        self.assertEqual(self.save(content, slug=NEW)["status"], "outline_done")
        found = self.sections(NEW)
        self.assertEqual(list(found), ["S1", "S4", "S2"])
        self.assertTrue(all(source["state"] for item in found.values() for source in item["sources"]))
        self.assertEqual(found["S2"]["visuals"][0]["structure"], "comparison")
        request = json.loads(blocks(read(SCHEMA), "json")[0])
        self.assertEqual(self.save(request["content"], slug=NEW)["written"], True)

    def test_v15_documented_partial_outline_is_accepted(self) -> None:
        content, = blocks(read(DRAFTS), "md")
        slug = "2026-12-visit"
        self.import_as("partial_edit", "--scope=带什么", slug=slug,
                       data="# 办证记\n## 背景\n甲\n## 带什么\n### 材料\n### 示例\n## 我的感受\n乙\n".encode())
        self.discuss(slug, content=brief(*r12_flow.CLAIMS))
        self.research(slug, r12_flow.REPORT)
        self.save(content, slug=slug)
        self.assertEqual([item["part"] for item in self.sections(slug).values()], ["keep", "edit", "keep"])

    def test_v16_an_essay_needs_no_action_figure_or_criteria(self) -> None:
        self.discuss(READY, content=text("bridge-brief.md"), rerun=True)
        self.research(READY, text("bridge-report.md"), updated_claims=["C1", "C2", "C3"])
        rows = (("1", "慢下来的一段路", "这段路为什么特别？", "C1", "作者的经历 | 散步一段", "无，只写个人感受，不涉及外部事实。", "跟着走一遍这段路。"),
                ("2", "桥下的小号", "桥上还有谁？", "C2", "作者的经历 | 桥下一段", "只是那天的见闻。", "听见没有人催的声音。"),
                ("3", "从那一年开始", "这座桥有多老？", "C3", "桥头石碑的照片 | 碑文第 2 行", "石碑只记通车，没有记改建。", "明白桥陪了人多久。"))
        content = "## §2 Section Slices\n" + "".join(
            f"### §{n}. {title}\n- **Reader question**：{ask}\n- **Core claim**：{cid}\n- **Source**：{cid} | {place}\n"
            f"- **Counterargument**：{counter}\n- **Reader payoff**：{payoff}\n" for n, title, ask, cid, place, counter, payoff in rows)
        self.assertEqual(self.save(content)["status"], "outline_done")
        self.assertEqual([item["visuals"] for item in self.sections().values()], [[], [], []])


class DialogueTests(OutlineCase):
    def test_v17_to_v20_expectations_match_the_agreement(self) -> None:
        fixture, spec = r12_flow.dialogue(), read(SPEC)
        rows = {m[1]: m[0] for m in re.finditer(r"(?m)^\| (V\d+) \|.*$", spec)}
        self.assertEqual(set(fixture["expected"]), {"V17", "V18", "V19", "V20"})
        for key, expected in fixture["expected"].items():
            self.assertEqual(expected, re.split(r"(?<!\\)\|", rows[key])[5].strip(), key)
        for case in fixture["cases"][:4]:
            for turn in case["turns"]:
                self.assertIn(f"「{turn}」", rows[case["id"]], case["id"])
        self.assertIn(fixture["default_reply"], spec)

    def test_v15_m2_scripts_match_the_agreement(self) -> None:
        spec = read(SPEC)
        online, offline, imported = r12_flow.dialogue()["cases"][4:]
        for case, mark in ((online, "**M2-A"), (imported, "**M2-B")):
            line = next(line for line in spec.splitlines() if mark in line)
            script = line.partition("依次说：")[2]
            said = re.findall(r"「([^「」]+)」", re.sub(r"入口提出的选择.*", "", script))
            self.assertEqual(said, case["turns"], case["id"])
            self.assertIn(case["choice_reply"], spec)
        line = next(line for line in spec.splitlines() if "**M2-A" in line)
        changed = [turn for turn, before in zip(offline["turns"], online["turns"]) if turn != before]
        self.assertEqual(len(changed), 2)
        for turn in changed:
            self.assertIn(f"「{turn}」", line)
        self.assertIn(f"「{imported['scope_reply']}」", next(line for line in spec.splitlines() if "**M2-B" in line))
        for case in (online, offline, imported):
            self.assertEqual(case["turns"][case["new_session_at"] - 1][:5], "给这篇排大")
            self.assertEqual(set(case["details"]), {"slug", "title", "type", "platforms"})

    def test_v17_to_v20_columns_can_be_built(self) -> None:
        for case in r12_flow.dialogue()["cases"]:
            with self.subTest(case=case["id"]):
                root = self.empty(case["id"])
                (root / ".claude").mkdir()
                run = subprocess.run([sys.executable, "-B", Path(r12_flow.__file__), "--case", case["id"], "--installed",
                                      self.install, "--target", root], capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stderr), (0, b""), run)
                result = json.loads(run.stdout)
                self.assertEqual(len(result["prompts"]), len(case["turns"]))
                for prompt, name in zip(result["prompts"], case["materials"]):
                    self.assertNotIn("<初稿路径>", prompt)
                    self.assertTrue(name is None or prompt.startswith(text(name)))
                if case["article"] is None:
                    self.assertEqual(self.run_cli("progress", "active", cwd=root, readonly=True)["active_count"], 0)
                    types = self.run_cli("config", "get", "article_types", cwd=root, readonly=True)["value"]
                    self.assertEqual(len(types), 2)
                    self.assertIn(case["details"]["type"], [item["key"] for item in types])
                    continue
                prepared = self.run_cli("prepare", "outline", cwd=root, readonly=True)
                self.assertEqual((prepared["slug"], prepared["status"], prepared["changed"]),
                                 (case["article"]["slug"], "research_done", {}))
                self.assertEqual(set(prepared["artifacts"]["research_sources"]), {"C1", "C2", "C3"})

    def test_v19_expected_marks(self) -> None:
        case = r12_flow.dialogue()["cases"][-1]
        self.assertEqual([list(row) for row in core._expected(text(case["draft"]), ["带什么"])], case["expected_marks"])


if __name__ == "__main__":
    import unittest
    unittest.main()
