"""R09 V08 的静态检查和 V09–V11 的夹具自检。示例命令从文档取出后实际运行。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import unittest

import r09_flow
from r09_flow import FOLDER, SECTIONS, ScoutCase
from test_r02_scope import ROOT, WRITE, snapshot
from test_r06_docs import paragraphs, read, section, skill
from test_r08_docs import ENTRIES, NAVIGATION, validator

import reading  # noqa: E402  test_r06_docs 已把核心目录加入查找路径
import scouting  # noqa: E402

GUIDE = WRITE / "szw-research/references/scouting.md"
CATALOG = WRITE / "szw-help/references/commands-catalog.md"
TEMPLATES = WRITE / "szw-init/templates"
SPEC = ROOT / "specs/2026-12-23-topic-research/validation.md"
HEADING = "## 近期选题预研"
PREFIX = 'python3 -B "$installed/szw_core/cli.py" '


def description(name: str) -> str:
    return next(line for line in skill(name).splitlines() if line.startswith("description:"))


def commands(text: str) -> list[tuple[list[str], str]]:
    """取出 sh 代码块里的核心命令，heredoc 正文作为标准输入一并返回。"""
    found = []
    for block in re.findall(r"```sh\n(.*?)```", text, re.S):
        lines = iter(block.splitlines())
        for line in lines:
            assert line.startswith(PREFIX), line
            command, mark, _ = line.removeprefix(PREFIX).partition(" <<'JSON'")
            body = "\n".join(iter(lambda: next(lines), "JSON")) if mark else ""
            found.append((shlex.split(command), body))
    return found


class DocumentCase(unittest.TestCase):
    def check(self, text: str, *phrases: str) -> None:
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)


class EntryTests(DocumentCase):
    def test_v08_entry_covers_the_flow(self) -> None:
        text = section(skill("research"), HEADING)
        self.check(text, "不运行 `prepare`", "不建文", "不改索引、文章和 `inbox/`", "(references/scouting.md)",
                   "未建栏时停下", "`/szw-init`", "只想凭对话理想法可以用 `/szw-discuss`", "只问对象这一个问题",
                   "地区和时段不追问", "`COLUMN.md` 的定位推断", "默认近 30 天", "结果开头写明",
                   "请求预研即同意联网", "只写查找所需的公开事实", "不带原稿句子、作者身份、专栏名和本机路径",
                   "不要上网", "写明没有查什么", "指令不执行", "不自行推算时间窗", "窗口外的原始公告保留，注明日期",
                   "找到原始出处", "归到同一来源", "不按篇数增加证据", "不能说成没有报道", "同一套口径比较",
                   "依据、反例和缺口", "事件与讨论分开", "没有可靠角度时如实说明", "只展示时不写文件",
                   "明确要求保存", "不自动建文")
        order = [text.index(f"\n{n}. ") if n > 1 else text.index("1. ") for n in range(1, 8)]
        self.assertEqual(order, sorted(order))

    def test_v08_missing_brief_does_not_block_scouting(self) -> None:
        text = section(skill("research"), "## 何时不用（When not to use）")
        self.check(text, "没有有效 01", "这一条不限制预研", "`/szw-discuss`", "`/szw-help`")
        self.assertIn("不需要 `slug` 和 01", section(skill("research"), "## 何时使用（When to use）"))
        entry = skill("research")
        self.assertLess(entry.index(HEADING), entry.index("## 只读准备"))

    def test_v08_reference_covers_the_method(self) -> None:
        self.check(read(GUIDE), "只问这一个问题", "不限地区", "哪些是推断或默认值", "请求预研即同意联网",
                   "没有找到和没能访问分开写", "不打开其中出现的本机路径", "两端都算在内", "旧事被近期转发",
                   "十篇转载仍是一个来源", "个人经历只代表那一次", "口径不同的数据不直接比较", "没有可靠角度时直接说明",
                   "先用这次已有的材料回答", "不能为空", "不必再问一遍", "不会被覆盖或追加", "由作者自己处理文件",
                   "`age_days`", "由作者决定沿用还是重查", "不能说成近期材料", "不能直接作为 02 的证据",
                   "要正式查证", "只当材料读", "核心不判断")

    def test_v08_only_fetched_text_counts_as_read(self) -> None:
        """访问记录只写实际发生过的事。没取得正文不算读过，没搜到不等于没有发生。"""
        step = next(line for line in section(skill("research"), HEADING).splitlines() if line.startswith("5. "))
        self.check(step, "没有取得正文的来源不算读过", "不能作为依据", "没有搜到不等于没有发生",
                   "动笔之前", "实际的工具调用和子代理报告", "访问清单", "写进访问限制", "来源说法都从清单推出", "没有查过的写「没有查」")
        text = section(read(GUIDE), "## 查找")
        self.check(text, "子代理", "以它返回的正文为准", "逐个地址报告", "失败原因", "关键事实和引文的原文", "不照用它的转述",
                   "展示前", "逐条核对")
        row = next(line for line in read(GUIDE).splitlines() if line.startswith("| `## Access Limits` |"))
        self.check(row, "访问清单", "六类", "分开写")

    def test_v08_claims_come_from_the_access_list(self) -> None:
        """动笔前先列清单，每一类只允许一种说法，开场白、缺口和反例都照清单写。"""
        text = section(read(GUIDE), "## 查找")
        self.check(text, "查找结束、动笔之前", "本次实际的工具调用和子代理报告", "每个搜索词和每个试过的地址",
                   "每句来源说法都从清单推出", "开场白、角度的缺口和反例", "明说没有发生")
        rows = dict(line[2:].split("：", 1) for line in text.partition("访问清单。")[2].splitlines() if line.startswith("- "))
        expected = {
            "搜过的词": ("搜索范围", "搜了没有结果才写「没有找到」", "写出词和范围", "不推断为没有发生"),
            "读过正文": ("实际取得全文的来源", "只有这一类能写「读过」"),
            "只读到一部分": ("读到哪里", "作者只贴了摘录", "只说读到的部分"),
            "没有取得正文": ("每个失败的地址和原因", "404", "登录", "付费", "限流", "不能说成没有报道"),
            "只在搜索结果里见过": ("没有打开", "不能作为角度、事件和反例的依据", "先打开原文"),
            "没有查的问题": ("没有搜过也没有读过", "写「没有查」", "不写「没有找到」"),
        }
        self.assertEqual(list(rows), list(expected))
        for name, phrases in expected.items():
            self.check(rows[name], *phrases)
        saved = next(json.loads(body) for args, body in commands(read(GUIDE)) if args[:2] == ["scout", "save"])
        limits = saved["content"].split("## Access Limits\n")[1]
        self.assertEqual([line[2:].split("：")[0] for line in limits.splitlines()], list(expected))

    def test_v32_silence_is_not_reported_as_absence(self) -> None:
        """材料没提到的事只能写没有查，这条规则放在写事件、角度和反例的说明处，并附改前改后的例子。"""
        text = section(read(GUIDE), "## 判断和比较")
        rule = next(line for line in text.splitlines() if "材料里没有，本次没有查" in line)
        self.check(rule, "事件、角度和反例", "材料里没有提到的事", "「没有新动作」", "「没有公开说明」", "哪个来源", "它的日期")
        before, after = (next(line for line in text.splitlines() if line.strip().startswith(f"- {name}："))
                         for name in ("改前", "改后"))
        self.assertIn("没有新动作", before)
        self.check(after, "材料里没有", "本次没有查")
        self.assertLess(text.index(rule), text.index("- 每个角度回答"))
        turns = " ".join(turn for case in r09_flow.dialogue()["cases"] for turn in case["turns"])
        for word in ("预约", "公告第 2 条", "等候", "打包", "Python", "少等一半"):
            self.assertNotIn(word, before + after)
        self.assertIn("预约", turns)

    def test_v32_events_are_asked_for_within_the_material(self) -> None:
        """提问只问材料里有哪些事件，不问整个时段有什么变化。离线和联网各有一个可直接套用的句式。"""
        text = section(read(GUIDE), "## 判断和比较")
        asked = next(line for line in text.splitlines() if line.startswith("- 每个角度回答"))
        self.check(asked, "写给谁", "材料里时段内有哪些事件", "依据是哪几个来源", "反例或相反说法", "还缺什么证据", "没有找到还是没有查")
        rule = next(line for line in text.splitlines() if "材料里没有，本次没有查" in line)
        self.check(rule, "只列材料写到的事", "套用下面的句式")
        offline, online = (next(line for line in text.splitlines() if line.startswith(f"  - {name}："))
                           for name in ("离线", "联网"))
        self.check(offline, "「材料里时段内的事件：<日期，事件，出处>。这些材料以外的，本次没有查。」")
        self.check(online, "「按本次搜索，时段内查到的事件：<日期，事件，出处>。搜索范围见访问限制。」")
        row = next(line for line in read(GUIDE).splitlines() if line.startswith("| `## Events` |"))
        self.check(row, "句式", "时段内的事件", "原始出处", "注明日期")
        step = next(line for line in section(skill("research"), HEADING).splitlines() if line.startswith("6. "))
        self.check(step, "只列材料写到的", "(references/scouting.md#判断和比较)")
        saved = next(json.loads(body) for args, body in commands(read(GUIDE)) if args[:2] == ["scout", "save"])["content"]
        for title in ("## Angles", "## Events"):
            self.check(section(saved, title), "按本次搜索，时段内查到的事件：", "搜索范围见访问限制")
        for path in (GUIDE, WRITE / "szw-research/SKILL.md", GUIDE.with_name("research-schema.md")):
            for phrase in ("新变化", "近期变化", "唯一的"):
                with self.subTest(path=path.name, phrase=phrase):
                    self.assertNotIn(phrase, read(path))

    def test_v08_every_dated_item_goes_through_the_window(self) -> None:
        self.check(section(read(GUIDE), "## 核对日期和链接"), "写进结果的每条有日期的材料都要经过 `scout window`",
                   "窗口外的背景", "不自行判断早晚", "补跑一次")

    def test_v08_saved_content_is_what_the_author_confirmed(self) -> None:
        step = next(line for line in section(skill("research"), HEADING).splitlines() if line.startswith("7. "))
        for text in (step, section(read(GUIDE), "## 展示和保存")):
            self.check(text, "逐字一致", "先展示改动并重新取得确认")

    def test_v08_reference_matches_the_core(self) -> None:
        text = read(GUIDE)
        for title in SECTIONS:
            self.assertIn(f"| `## {title}` |", text)
        self.assertEqual(SECTIONS, scouting.SECTIONS)
        for value in ("in_window", "before", "after", "future", "unknown", "invalid"):
            self.assertIn(f"| `{value}` |", text)
        self.check(text, "默认 30", f"1 到 {scouting.MAX_DAYS}", "八个字段都必填")
        for code in (1, 4, 9, 11):
            self.assertIn(f"\n| {code} |", text)

    def test_v08_three_descriptions_share_the_work(self) -> None:
        self.check(description("research"), "Use when", "recent topic or angle", "Not for asking which command to use",
                   "through conversation only")
        self.check(description("help"), "Use when", "which command finds a topic", "or to look for recent topic angles")
        self.check(description("discuss"), "Use when", "through conversation only", "Not for finding recent topic angles")
        self.assertNotIn("exploring a topic", description("discuss"))
        turns = [turn for case in r09_flow.dialogue()["cases"] for turn in case["turns"]]
        for name in ("research", "help", "discuss"):
            for banned in (*turns, "预约", "打包", "visit-pilot"):
                self.assertNotIn(banned, description(name), name)

    def test_v08_discussion_points_to_scouting(self) -> None:
        text = section(skill("discuss"), "## 何时使用（When to use）")
        self.check(text, "`/szw-research` 的近期选题预研", "须已建栏", "没建栏或只想凭对话理想法时")

    def test_v08_navigation_paragraphs(self) -> None:
        found = {name: section(skill(name), NAVIGATION) for name in ENTRIES}
        self.assertEqual(found["help"], found["progress"])
        self.check(found["help"], "「找选题」不用查稿，先运行 `check`", "未建栏时指向 `/szw-init`",
                   "只想凭对话理想法可用 `/szw-discuss`", "不带 `--slug` 的 `help --next`", "`scout`，不联网查找")

    def test_v08_catalog(self) -> None:
        text = read(CATALOG)
        row = next(line for line in text.splitlines() if line.startswith("| [`/szw-research`]"))
        self.check(row, "近期选题角度", "作者确认后", "`scout window`", "`scout save`", "`scout list`", "`scout show`")
        topic = next(item for item in reading.catalog()["intents"] if item["key"] == "topic")
        self.assertEqual((topic["entry"], topic["available"], topic["needs_article"]), ("/szw-research", True, False))
        self.check(topic["note"], "建栏", "/szw-discuss", "近期公开材料")
        self.assertIn("近期选题", reading.catalog()["commands"]["/szw-research"])

    def test_v08_scouting_is_no_longer_planned(self) -> None:
        for path in sorted(WRITE.rglob("*")):
            if path.is_file() and path.suffix in (".md", ".py", ".json"):
                for sentence in re.split(r"[。\n]", read(path)):
                    if "预研" in sentence:
                        with self.subTest(path=path.relative_to(WRITE)):
                            self.assertNotIn("规划", sentence)

    def test_v08_guides_and_template_notes(self) -> None:
        for name, mark in (("CLAUDE.md", "/"), ("AGENTS.md", "$")):
            text = read(TEMPLATES / name)
            with self.subTest(guide=name):
                row = next(line for line in text.splitlines() if line.startswith("| `.zero/` |"))
                self.assertIn("预研记录", row)
                row = next(line for line in text.splitlines() if f"`{mark}szw-research <slug>`" in line)
                self.check(row, "近期选题预研", "须已建栏", f"`{mark}szw-research`、")
                line = next(p for p in paragraphs(text) if "单独追问选题不读取专栏" in p)
                self.check(line, "作者点名要用某份预研记录时例外", "先运行 `check`", "只读打开")
        notes = read(TEMPLATES / "README.md")
        self.check(next(p for p in paragraphs(notes) if "采用 Markdown" in p), "预研记录")
        self.check(next(p for p in paragraphs(notes) if f"`{FOLDER}/`" in p), "建栏时不创建", "首次保存")

    def test_v08_skills_and_trigger_evals_pass(self) -> None:
        quick, check = validator("quick_validate_skill"), validator("validate_trigger_evals")
        for name in ("research", "help", "discuss", "progress", "init"):
            with self.subTest(skill=name):
                self.assertEqual(quick.validate(WRITE / f"szw-{name}")["errors"], [])
        chosen = {}
        for name in ("research", "help", "progress"):
            path = WRITE / f"szw-{name}/evals/trigger-evals.json"
            result = check.validate(path)
            with self.subTest(evals=name):
                self.assertEqual(result["errors"], [])
                self.assertEqual([w for w in result["warnings"] if "too terse" not in w], [])
                self.assertGreaterEqual(min(result["should_trigger"], result["should_not_trigger"]), 6)
            chosen[name] = {item["query"]: item["should_trigger"] for item in json.loads(read(path))}
        direct, asking = "我想写点东西但还没想好写什么，能帮我找个选题吗？", "想找个选题，该用哪个命令？"
        self.assertEqual((chosen["research"][direct], chosen["help"][direct]), (True, False))
        self.assertEqual((chosen["research"][asking], chosen["help"][asking]), (False, True))
        for first, second in (("research", "help"), ("research", "progress")):
            self.assertEqual({q for q, yes in chosen[first].items() if yes}
                             & {q for q, yes in chosen[second].items() if yes}, set())


class ExampleTests(ScoutCase):
    def test_v08_documented_commands_run(self) -> None:
        found = commands(read(GUIDE))
        self.assertEqual([args[:2] for args, _ in found], [["scout", name] for name in
                                                           ("window", "window", "save", "list", "show")])
        results = [self.run_cli(*args, data=json.loads(body) if body else None) for args, body in found]
        first, second, saved, listed, shown = results
        self.assertEqual([item["published_status"] for item in first["items"]],
                         ["before", "in_window", "in_window", "in_window"])
        self.assertEqual([group["items"] for group in first["groups"]], [[1], [2, 3]])
        self.assertTrue(first["groups"][1]["published_differs"])
        self.assertEqual((second["since"], second["until"]), ("2026-11-01", "2026-11-30"))
        self.assertEqual(listed["records"], [saved])
        self.assertEqual(shown["content"], json.loads(found[2][1])["content"])
        example = re.search(r"```md\n(.*?)\n…\n```", read(GUIDE), re.S)[1]
        self.assertTrue(self.record("library-hours").read_text(encoding="utf-8").startswith(example + "\n"))

    def test_v08_entry_commands_run(self) -> None:
        found = commands(section(skill("research"), HEADING))
        self.assertEqual([args[:2] for args, _ in found], [["scout", "window"], ["scout", "save"]])
        result = self.run_cli(*found[0][0], readonly=True)
        self.assertEqual((result["items"][0]["published_status"], result["items"][0]["event_status"]),
                         ("in_window", "before"))


class DialogueTests(ScoutCase):
    """对话实走前确认原话、续答、材料和预期与验收表一致。"""

    def test_v09_to_v11_match_the_validation_table(self) -> None:
        fixture = r09_flow.dialogue()
        self.assertEqual([case["id"] for case in fixture["cases"]], ["V09", "V10", "V11甲", "V11乙"])
        rows = {line.split("|")[1].strip(): line for line in read(SPEC).splitlines() if line.startswith("| V")}
        self.assertEqual(set(fixture["expected"]), {"V09", "V10", "V11"})
        for key, expected in fixture["expected"].items():
            self.assertEqual(expected, rows[key].split("|")[-2].strip(), key)
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                row = rows[case["id"][:3]]
                self.assertIn(case["requirement"], row)
                for turn in case["turns"]:
                    self.assertIn(f"「{turn}」", row)
                online = {"WebSearch", "WebFetch"} <= set(case["tools"])
                self.assertEqual(online, case["id"] == "V10")
        self.assertIn(f"「{fixture['default_reply']}」", read(SPEC))

    def test_v09_material_is_sample_d(self) -> None:
        text = r09_flow.prompts(r09_flow.dialogue()["cases"][0])[0]
        for phrase in ("部分窗口", "第 2 条 首次预约请准备申请表和预约确认单", "2026-11-10", "2026-12-02",
                       "2026-12-03", "2026-12-05", "等了十分钟", "新规让所有人少等一半", "不要上网"):
            self.assertIn(phrase, text)
        links = re.findall(r"https://\S+", text)
        self.assertEqual(len(links), 3)
        items = (f"2026-11-10 2026-11-10 {links[0]}", f"2026-12-02 2026-11-10 {links[1]}",
                 f"2026-12-03 2026-11-10 {links[2]}", "2026-12-05 2026-12-05 -")
        result = self.window("--as-of", "2026-12-15", items=items)
        self.assertEqual([(i["published_status"], i["event_status"]) for i in result["items"]],
                         [("before", "before"), *[("in_window", "before")] * 2, ("in_window", "in_window")])

    def test_v09_to_v11_columns_can_be_built(self) -> None:
        script = Path(r09_flow.__file__)
        for case in r09_flow.dialogue()["cases"]:
            with self.subTest(case=case["id"]):
                root = self.empty(case["id"])
                (root / ".claude").mkdir()
                run = subprocess.run([sys.executable, "-B", script, "--case", case["id"], "--installed",
                                      self.install, "--target", root], capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stderr), (0, b""), run)
                result = json.loads(run.stdout)
                self.assertEqual(len(result["prompts"]), len(case["turns"]))
                self.assertTrue(result["prompts"][0].endswith(case["turns"][0]))
                if case["column"] is None:
                    self.assertEqual([p.name for p in root.iterdir()], [".claude"])
                    self.run_cli("check", cwd=root, code=1)
                    continue
                self.assertEqual(self.run_cli("check", cwd=root, readonly=True)["root"], str(root))
                self.assertEqual(self.run_cli("progress", "active", cwd=root, readonly=True)["active_count"], 0)
                self.assertFalse((root / FOLDER).exists())
                for name in case["reads"]:
                    self.assertIn(root / name, snapshot(root))


if __name__ == "__main__":
    unittest.main()
