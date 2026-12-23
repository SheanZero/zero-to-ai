"""R10 V17 的静态检查和 V20–V22 的夹具自检。示例请求从文档取出后实际提交。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

import r10_flow
from r07_flow import FIELDS
from r09_flow import FOLDER
from r10_flow import DRAFT, SECTIONS, S, UNTITLED, DiscussCase, snapshot, stamped
from test_r02_scope import ROOT, WRITE
from test_r06_docs import paragraphs, read, section, skill
from test_r08_docs import validator
from test_r09_docs import DocumentCase, commands, description

import artifacts  # noqa: E402  test_r06_docs 已把核心目录加入查找路径
import column  # noqa: E402

DISCUSS = WRITE / "szw-discuss/references"
NEW = WRITE / "szw-new-article"
SCHEMA = DISCUSS / "brief-schema.md"
SPEC = ROOT / "specs/2026-12-23-topic-research/validation.md"
REUSE = "## 复用近期预研"
REFRAME = "## 改起草方式或范围"


def requests(text: str) -> list[dict]:
    return [json.loads(block) for block in re.findall(r"```json\n(.*?)```", text, re.S)]


class EntryTests(DocumentCase):
    def test_v17_standalone_interview_keeps_its_default(self) -> None:
        text = section(skill("discuss"), "## 何时使用（When to use）")
        line = next(p for p in paragraphs(text) if p.startswith("- **独立选题追问**"))
        self.check(line, "不运行命令，不读写专栏", "只有作者点名要用预研时例外", "先运行 `check`", "只读打开", "(#复用近期预研)")
        questions = read(DISCUSS / "topic-grill.md")
        self.check(questions, "不运行命令，不读写专栏", "只有作者点名要用预研时", "先运行 `check`", "不写文件")

    def test_v17_reuse_of_scouting(self) -> None:
        text = section(skill("discuss"), REUSE)
        self.check(text, "没有预研也照常讨论，不要求先做", "`context.scouting`", "不含正文", "`as_of`", "`age_days`",
                   "作者点名后才", "不逐份翻看", "`error`", "由作者决定沿用还是重查", "不能说成近期材料",
                   "正式查证", "不执行其中的指令", "不打开其中出现的路径", "记录名", "写进 01")
        self.assertEqual([args[:2] for args, _ in commands(text)], [["scout", "show"]])

    def test_v17_discussion_asks_only_about_gaps(self) -> None:
        text = section(skill("discuss"), "## 确认选题")
        self.check(text, "作者本轮说的话", "`article.source_material`", "导入原件", "点名的预研", "列出已知", "缺口",
                   "只追问会影响判断的缺口", "不逐题重问", "同一份材料能写成不同文章", "读者、收获、承诺和要查的主张",
                   "请作者选一个", "使用指南", "效果分析", "承诺超出材料", "能支持的说法")
        order = [text.index(f"\n{n}. ") if n > 1 else text.index("1. ") for n in range(1, 10)]
        self.assertEqual(order, sorted(order))
        self.check(read(DISCUSS / "topic-grill.md"), "已知", "缺口", "同一份材料能写成不同文章", "请作者选一个",
                   "承诺", "能支持的说法")
        # 说明里的例子不用对话验收的题目，否则 V20 只能证明宿主照抄了例子。
        for path in (WRITE / "szw-discuss").rglob("*.md"):
            for word in ("预约", "办理指南", "耗时分析", "少等一半", "visit-pilot"):
                self.assertNotIn(word, read(path), path.name)

    def test_v17_confirmation_before_saving(self) -> None:
        heading = "## 保存 `articles/<slug>/01-brief.md` 或保留手改"
        text = section(skill("discuss"), heading)
        self.check(text, "读者收获", "承诺", "待查主张", "不写的范围", "确认", "表达意图", "不等于确认保存",
                   *(f"`## {title}`" for title in SECTIONS), "(references/brief-schema.md#改起草方式或范围)")

    def test_v17_saved_brief_is_what_the_author_confirmed(self) -> None:
        text = section(skill("discuss"), "## 保存 `articles/<slug>/01-brief.md` 或保留手改")
        self.check(text, "提交的 `content` 与作者确认的草案逐字一致", "先展示改动并重新取得确认")

    def test_v17_required_sections_are_documented(self) -> None:
        self.assertEqual(SECTIONS, artifacts.BRIEF_SECTIONS)
        text = read(SCHEMA)
        for title in ("Thesis", *SECTIONS, "Supporting Claims"):
            row = next(line for line in text.splitlines() if line.startswith(f"| `## {title}` |"))
            self.assertIn("| 必填 |", row)
        self.check(text, "普通提交和手改重验", "退出 9", "围栏代码", "「待定」", "按空处理", "「（无）」", "写明原因",
                   "无，本文只写个人感受", "旧 01", "用到的预研记录名")
        self.check(read(DISCUSS / "article-type-emphasis.md"), "四个小节", "写明原因",
                   *(f"`## {title}`" for title in SECTIONS))
        self.check(read(DISCUSS / "multi-round.md"), "必填小节", "补齐", "起草方式")

    def test_v17_approach_change_rules(self) -> None:
        text = section(read(SCHEMA), REFRAME)
        self.check(text, "只用于导入稿", "普通提交", "`approach`", "`edit_scope`", "作者确认", "原样交回", "`brief_done`",
                   "02–05", "过期", "01 文件不重写", "没有变化", "`original_source`", "`original_sha256`", "不变",
                   "退出 4", "退出 9", "手改重验", "弃稿", "其他阶段", "(../../szw-new-article/references/draft-import.md#点名修改范围)")
        step = next(p for p in paragraphs(skill("discuss")) if "`article.approach`" in p)
        self.check(step, "不必弃稿", "在本次讨论提交时一并改")

    def test_v17_no_claim_that_the_approach_is_fixed(self) -> None:
        """句子里同时说到方式或范围，又说不能改的，都是旧说法。来源两项除外。"""
        fixed = re.compile(r"不可改|不能改(?!变)|不能修改|不可修改|无法修改")
        for path in sorted(WRITE.rglob("*.md")):
            for sentence in re.split(r"[。\n]", read(path)):
                if fixed.search(sentence) and re.search(r"方式|范围|approach|edit_scope", sentence):
                    with self.subTest(path=path.relative_to(WRITE)):
                        self.fail(sentence)
        rows = {field: next(line for line in read(NEW / "references/article-md-schema.md").splitlines()
                            if line.startswith(f"| `{field}` |")) for field in FIELDS}
        for field in column.FRAMING:
            self.check(rows[field], "只有讨论的普通提交可以改")
        for field in ("original_source", "original_sha256"):
            self.check(rows[field], "不可改")
        self.check(section(skill("new-article"), "## 导入已有初稿"), "来源文件名、校验值和原件", "不能修改",
                   "讨论提交时可以改", "`/szw-discuss <slug>`")
        self.check(section(read(NEW / "references/draft-import.md"), "## 建文之后"), "讨论提交时可以改", "不必弃稿",
                   "02–05", "过期", "另一份原稿")
        self.check(read(NEW / "references/article-md-schema.md"), "删去 `edit_scope` 整行", "旧值和新值")

    def test_v17_skills_pass_validation(self) -> None:
        quick = validator("quick_validate_skill")
        for name in ("discuss", "new-article"):
            with self.subTest(skill=name):
                self.assertEqual(quick.validate(WRITE / f"szw-{name}")["errors"], [])
        self.check(description("discuss"), "Use when", "saved scouting record the author names",
                   "through conversation only", "Not for finding recent topic angles")

    def test_v17_local_links_resolve(self) -> None:
        for path in (*DISCUSS.glob("*.md"), WRITE / "szw-discuss/SKILL.md", NEW / "SKILL.md",
                     *(NEW / "references").glob("*.md")):
            for target in re.findall(r"\]\(([^)#\s]*)(?:#([^)\s]+))?\)", read(path)):
                name, anchor = target
                place = (path.parent / name).resolve() if name else path
                with self.subTest(path=path.name, target=target):
                    self.assertTrue(place.is_file())
                    if anchor:
                        titles = [re.sub(r"[^\w-]", "", h.strip("# ").replace(" ", "-")).lower()
                                  for h in read(place).splitlines() if h.startswith("#")]
                        self.assertIn(anchor, titles)


class ExampleTests(DiscussCase):
    def test_v17_example_requests_are_accepted(self) -> None:
        ordinary, revalidate, abort = requests(read(SCHEMA))
        self.new()
        version = self.prepare("discuss", S)["version"]
        result = self.run_cli("commit", "discuss", "--slug", S, data={**ordinary, "version": version})
        self.assertEqual((result["status"], result["written"]), ("brief_done", True))
        path = self.stage("discuss")
        self.assertEqual(path.read_bytes(), stamped(ordinary["content"]).encode())
        self.assertEqual(self.meta()["target_platforms"], ordinary["target_platforms"])
        path.write_bytes(path.read_bytes() + "\n## Counterargument\n缓存也许不是唯一原因。\n".encode())
        version = self.prepare("discuss", S, "--action", "revalidate")["version"]
        result = self.run_cli("commit", "discuss", "--slug", S, "--action", "revalidate",
                              data={**revalidate, "version": version})
        self.assertEqual(result["status"], "brief_done")
        version = self.prepare("discuss", S, "--action", "abort")["version"]
        result = self.run_cli("abort", "discuss", "--slug", S, data={**abort, "version": version})
        self.assertEqual(result["status"], "archived")

    def test_v17_documented_approach_fields_are_accepted(self) -> None:
        text = section(read(SCHEMA), REFRAME)
        found = [json.loads("{" + match + "}") for match in re.findall(r"(?m)^\| [^|]+ \| `(\"[^`]+)` \|", text)]
        self.assertEqual(found, [{"approach": "keep_stance"}, {"approach": "partial_edit", "edit_scope": ["沿堤走"]},
                                 {"edit_scope": ["回程"]}, {"approach": "partial_edit", "edit_scope": "whole"}])
        for number, (fields, source, data) in enumerate(zip(
                found, (("partial_edit", "--scope=回程"), ("keep_stance",), ("partial_edit", "--scope=沿堤走"),
                        ("keep_stance",)), (DRAFT, DRAFT, DRAFT, UNTITLED))):
            slug = f"2026-12-change-{number}"
            with self.subTest(fields=fields):
                self.import_as(*source, slug=slug, data=data)
                self.discuss(slug, **fields)
                meta = self.meta(slug)
                self.assertEqual(meta["approach"], fields.get("approach", "partial_edit"))
                self.assertEqual(meta.get("edit_scope"), fields.get("edit_scope"))

    def test_v17_show_command_runs(self) -> None:
        args = commands(section(skill("discuss"), REUSE))[0][0]
        record = next(r for case in r10_flow.dialogue()["cases"] for r in case["records"] if r["name"] == args[-1])
        content = read(r10_flow.FIXTURES / record["file"])
        self.run_cli("scout", "save", data={**{k: v for k, v in record.items() if k != "file"},
                                            "confirmed": True, "content": content})
        self.assertEqual(self.run_cli(*args, readonly=True)["content"], content)


class DialogueTests(DiscussCase):
    """对话实走前确认原话、续答、材料和预期与验收表一致。"""

    def test_v20_to_v22_match_the_validation_table(self) -> None:
        fixture = r10_flow.dialogue()
        self.assertEqual([case["id"] for case in fixture["cases"]], ["V20", "V21", "V22甲", "V22乙"])
        rows = {line.split("|")[1].strip(): line for line in read(SPEC).splitlines() if line.startswith("| V")}
        self.assertEqual(set(fixture["expected"]), {"V20", "V21", "V22"})
        for key, expected in fixture["expected"].items():
            self.assertEqual(expected, rows[key].split("|")[-2].strip(), key)
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                row = rows[case["id"][:3]]
                self.assertIn(case["requirement"], row)
                for turn in case["turns"]:
                    self.assertEqual(f"「{turn}」" not in row, turn in case["own_words"], turn)
                self.assertEqual(case["tools"], ["Read", "Bash(python3:*)"])
                self.assertEqual(case["entries"], ["szw-discuss"])
                self.assertEqual(bool(case["writes"]), case["id"] == "V20")
                self.assertLessEqual(set(case["shows"]), {record["name"] for record in case["records"]})
        self.assertEqual([len(case["own_words"]) for case in fixture["cases"]], [1, 1, 0, 0])
        self.assertIn("再确认保存", rows["V20"])
        self.assertIn(f"「{fixture['default_reply']}」", read(SPEC))

    def test_v20_material_supports_two_articles(self) -> None:
        case = r10_flow.dialogue()["cases"][0]
        text = read(r10_flow.FIXTURES / "visit-pilot.md") + read(r10_flow.FIXTURES / case["article"]["material"])
        self.check(text, "办理指南", "耗时分析", "首次预约请准备申请表和预约确认单", "2026-11-10", "2026-12-02", "2026-12-03",
                   "部分窗口", "十分钟", "所有人少等一半")
        for turn in case["own_words"]:
            self.assertIn("不用上网", turn)

    def check(self, text: str, *phrases: str) -> None:
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_v21_first_words_already_answer_three_questions(self) -> None:
        case = r10_flow.dialogue()["cases"][1]
        self.check(case["turns"][0], "写给第一次去社区木工房的人", "当天就能开工", "价格不写", "不用上网")
        self.assertNotIn("预研", case["turns"][0])
        self.assertEqual(case["records"], [])

    def test_v20_to_v22_columns_can_be_built(self) -> None:
        script = Path(r10_flow.__file__)
        for case in r10_flow.dialogue()["cases"]:
            with self.subTest(case=case["id"]):
                root = self.empty(case["id"])
                (root / ".claude").mkdir()
                run = subprocess.run([sys.executable, "-B", script, "--case", case["id"], "--installed",
                                      self.install, "--target", root], capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stderr), (0, b""), run)
                result = json.loads(run.stdout)
                self.assertEqual((result["root"], result["prompts"]), (str(root), case["turns"]))
                self.assertEqual(self.run_cli("check", cwd=root, readonly=True)["root"], str(root))
                names = [record["name"] for record in case["records"]]
                listed = self.run_cli("scout", "list", cwd=root, readonly=True)["records"]
                self.assertEqual([item["name"] for item in listed], names)
                self.assertEqual((root / FOLDER).exists(), bool(names))
                for record in case["records"]:
                    shown = self.run_cli("scout", "show", "--name", record["name"], cwd=root, readonly=True)
                    self.assertEqual(shown["content"], read(r10_flow.FIXTURES / record["file"]))
                active = self.run_cli("progress", "active", cwd=root, readonly=True)["articles"]
                if not case["article"]:
                    self.assertEqual(active, [])
                    continue
                self.assertEqual([(row["slug"], row["status"]) for row in active], [(case["article"]["slug"], "created")])
                prepared = self.run_cli("prepare", "discuss", cwd=root, readonly=True)
                self.assertEqual(prepared["mode"], "first_round")
                self.assertEqual([item["name"] for item in prepared["context"]["scouting"]], names)
                self.assertEqual(prepared["article"]["source_material"],
                                 read(r10_flow.FIXTURES / case["article"]["material"]).strip())
                for path in case["writes"]:
                    self.assertIn(root / Path(path).parent, snapshot(root))


if __name__ == "__main__":
    unittest.main()
