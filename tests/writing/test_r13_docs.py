"""R13 V16、V17 的检查和 V20–V22 的夹具自检。写稿入口说明、旧说法检索，文档里的请求示例取出后实际提交。"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

import r13_flow
from flow import OUTLINE
from r05_flow import HandoffCase
from r13_flow import FILES, S, DraftCase, PartialCase, fields, text
from r11_flow import ResearchCase
from test_r02_scope import ROOT, WRITE
from test_r06_docs import paragraphs, read, section, skill
from test_r09_docs import DocumentCase
from test_r11_docs import blocks, part

ENTRY = WRITE / "szw-write"
GUIDE = ENTRY / "references/drafting.md"
SCHEMA = ENTRY / "references/write-schema.md"
NAMING = ENTRY / "references/section-naming.md"
SPEC = ROOT / "specs/2026-12-26-drafting-polish/validation.md"
IMPORT = WRITE / "szw-new-article/references/draft-import.md"
OUTLINED = WRITE / "szw-outline/references/imported-draft.md"
STAGES = ("discuss", "research", "outline", "write", "review")
CHANGED = ("write", "new-article", "outline", "progress", "help", "review", "config")
# 基线 2d01070 里五个阶段入口逐字共用的段落，按写稿入口的先后连接。
SHARED = (9, "d7117a7eebc4b867dc4369b8904b1e42840bedc0cec9d9a6c253d633c38a7ed6")


class EntryTests(DocumentCase):
    def test_v16_the_entry_covers_the_flow(self) -> None:
        entry = skill("write")
        self.check(section(entry, "## 何时使用（When to use）"), "一节一节写", "接着写", "只点评", "先别改", "旧稿")
        ready = section(entry, "## 只读准备")
        self.check(ready, "**在准备时就选定范围。**", "03 里还没写的节", "没有 04 时", "`artifacts.sections_written`",
                   "`artifacts.sections_missing`", "04 过期时先核对并重验或重写全文")
        steps = section(entry, "## 写稿和返修")
        self.check(steps, "(references/drafting.md#写多少怎么接着写)", "默认一次写完", "(references/drafting.md#标题与承诺)",
                   "(references/drafting.md#就近引证)", "(references/drafting.md#三种起草方式)", "(references/drafting.md#只点评)")
        # 新会话的宿主可能只读入口，逐节的规则不能只写在细则里。
        scope = next(line for line in steps.splitlines() if "**定范围。**" in line)
        self.check(scope, "`status` 为 `drafting`", "「接着写」", "「继续」", "只写 `artifacts.sections_missing` 的第一节", "`--section`",
                   "准备和提交", "停住", "剩下的一次写完")
        numbers = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", steps)]
        self.assertEqual(numbers, list(range(1, len(numbers) + 1)))
        self.assertRegex(steps, r"(?m)^\d+\. \*\*润色。\*\*")
        saving = section(entry, "## 保存 `articles/<slug>/04-draft.md`")
        self.check(saving, "先在对话里展示", "作者同意后才提交", "当轮明确说", "直接保存", "`partial: true`", "`drafting`", "不用全文提交重抄",
                   "`manual`", "(references/drafting.md#恢复旧稿)")
        self.assertLess(len(entry.splitlines()), 170)

    def test_v16_section_by_section(self) -> None:
        text_ = section(read(GUIDE), "## 写多少，怎么接着写")
        self.check(text_, "默认一次写完 03 的全部章节", "每轮只写一节", "停下来听反馈", "作者同意后", "`sections_missing` 的第一节",
                   "已写的节不重写", "换会话或换工具后", "不依赖上一次对话", "只改一节时不动其他节", "影响别处", "先说明",
                   "`partial: true`", "`--section`", "留一份快照", "`drafting`", "「接着写」", "「继续」", "剩下的一次写完", "不重抄已写的节")

    def test_v16_title_and_promise(self) -> None:
        self.check(section(read(GUIDE), "## 标题与承诺"), "正文写入一个标题", "两个备选", "不写进正文", "`Promise`", "标题和首段兑现同一个承诺",
                   "展示时", "承诺自带的条件", "不能丢", "缺什么证据", "暂定标题", "不列备选")

    def test_v16_citations(self) -> None:
        self.check(section(read(GUIDE), "## 就近引证"), "同一句或同一段", "公开链接", "`Source`", "逐条自查", "转述和原话分开",
                   "逐字相同", "内部编号", "本机路径", "不强加出处", "一次经历只代表那一次", "`excerpt`", "`Safer Rewrite`")

    def test_v16_endings(self) -> None:
        self.check(section(read(GUIDE), "## 结尾"), "01 有真实的行动目标才给下一步", "随笔", "自然结束", "劝购")

    def test_v16_show_before_saving(self) -> None:
        self.check(section(read(GUIDE), "## 先展示，同意后保存"), "先在对话里展示", "作者同意后才提交", "不运行 `commit`", "当轮明确说",
                   "直接保存", "逐字一致", "再展示")

    def test_v16_comments_only(self) -> None:
        self.check(section(read(GUIDE), "## 只点评"), "只运行准备", "原句、问题和建议", "不提交", "不建议未经要求的保存",
                   "没有就近写来源", "重新准备")

    def test_v16_three_ways_to_use_a_draft(self) -> None:
        page = read(GUIDE)
        table = {line.split("|")[1].strip(): line for line in section(page, "## 三种起草方式").splitlines() if line.startswith("| `")}
        self.assertEqual(list(table), ["`from_scratch`", "`keep_stance`", "`partial_edit`"])
        self.check(table["`from_scratch`"], "只当线索")
        self.check(part(page, "### 保留原有立场"), "以原稿文字为底稿", "删去", "改变", "首稿默认在本地写", "收不到原稿", "候选只作参考")
        self.check(part(page, "### 局部修改"), "`artifacts.original_draft`", "逐字照抄", "`preface`", "`keep`", "`edit`", "标题行",
                   "不另加文章标题", "/szw-discuss <slug>")

    def test_v16_bridges(self) -> None:
        self.check(section(read(GUIDE), "## 衔接改动"), "「原句 → 新句」", "等作者确认", "确认之前", "不提交", "`bridges`", "`confirmed: true`",
                   "只出现一次", "`ARTICLE.md`", "省略", "空数组", "不借机润色")

    def test_v16_restoring(self) -> None:
        self.check(section(read(GUIDE), "## 恢复旧稿"), "progress history", "--number", "先展示", "差异", "同意后", "普通写稿提交", "只当参考")

    def test_v16_request_fields(self) -> None:
        page = read(SCHEMA)
        self.check(page, "`partial`", "只接受 `true`", "`bridges`", "`before`", "`after`", "`confirmed: true`", "退出 4", "退出 9",
                   "`kept`", "`manual`", "progress history", "`drafting`")
        self.check(read(NAMING), "`partial: true`", "第一个排在它后面的节之前", "附录之前", "下移", "最高一级成为三级", "六级",
                   "`artifacts.original_draft`", "00-original.md")

    def test_v16_import_pages_agree(self) -> None:
        row = next(line for line in read(IMPORT).splitlines() if "`partial_edit` 局部修改" in line)
        self.check(row, "只动点名的标题之下", "逐字保留", "逐句确认", "衔接改动")
        self.check(read(OUTLINED), "逐字带回", "szw-write/references/drafting.md#衔接改动", "szw-write/references/drafting.md#三种起草方式")

    def test_v16_review_pages_name_the_skipped_snapshots(self) -> None:
        for path in (WRITE / "szw-review/SKILL.md", WRITE / "szw-review/references/style-profile-schema.md",
                     WRITE / "szw-config/references/config-schema.md"):
            with self.subTest(path=path.name):
                found = [p for p in paragraphs(read(path)) if "`manual`" in p]
                self.assertEqual(len(found), 1)
                self.check(found[0], "`kept`", "跳过", "history.latest", "可能")
        self.check(section(skill("review"), "## 何时不用（When not to use）"), "`drafting`", "待写的节", "写齐")
        self.check(read(WRITE / "szw-review/references/review-schema.md"), "最近一次写稿提交")

    def test_v16_progress_and_help(self) -> None:
        self.check(skill("progress"), "progress history --slug", "--number", "只读", "`drafting`", "待写的节", "普通写稿提交")
        self.check(skill("help"), "`drafting`", "待写的节")

    def test_v16_outdated_statements_are_gone(self) -> None:
        for path in sorted(WRITE.rglob("*.md")):
            for phrase in ("衔接必需的字句", "重验不重写正文或新增快照", "重验不产生新快照", "没有全文时先完成整稿",
                           "分节仅适用于已有且有效的 04", "缺少 04、04 过期", "先写全文", "one existing section"):
                with self.subTest(path=path.relative_to(WRITE), phrase=phrase):
                    self.assertNotIn(phrase, read(path))

    def test_v16_shared_paragraphs_are_unchanged(self) -> None:
        pages = [skill(name).splitlines() for name in STAGES]
        found = [line for line in pages[STAGES.index("write")] if line.strip() and not line.startswith(("```", "---"))
                 and all(line in page for page in pages)]
        self.assertEqual((len(found), sha256("\n".join(found).encode()).hexdigest()), SHARED)

    def test_v16_links_resolve(self) -> None:
        for path in (ENTRY / "SKILL.md", *sorted((ENTRY / "references").glob("*.md")), IMPORT, OUTLINED,
                     *(WRITE / f"szw-{name}/SKILL.md" for name in ("progress", "help", "review"))):
            for name, anchor in re.findall(r"\]\((?!https?:)([^)#\s]*)(?:#([^)\s]+))?\)", read(path)):
                place = (path.parent / name).resolve() if name else path
                with self.subTest(path=path.name, target=(name, anchor)):
                    self.assertTrue(place.is_file())
                    if anchor:
                        titles = [re.sub(r"[^\w-]", "", line.strip("# ").replace(" ", "-")).lower()
                                  for line in read(place).splitlines() if line.startswith("#")]
                        self.assertIn(anchor, titles)

    def test_v16_examples_do_not_reuse_the_acceptance_topic(self) -> None:
        for path in (ENTRY / "SKILL.md", *(ENTRY / "references").glob("*.md")):
            for word in ("预约", "办事大厅", "申请表", "少等一半", "三样东西", "文件袋"):
                with self.subTest(path=path.name, word=word):
                    self.assertNotIn(word, read(path))

    def test_v17_skills_and_triggers_validate(self) -> None:
        def validate(script: str, target: Path) -> int:
            tool = ROOT / "skills/basic/update-skills/scripts" / script
            return subprocess.run([sys.executable, "-B", tool, target], capture_output=True, timeout=30).returncode

        for name in CHANGED:
            with self.subTest(skill=name):
                self.assertEqual(validate("quick_validate_skill.py", WRITE / f"szw-{name}"), 0)
        triggers = ENTRY / "evals/trigger-evals.json"
        self.assertEqual(validate("validate_trigger_evals.py", triggers), 0)
        cases = {case["query"]: case["should_trigger"] for case in json.loads(read(triggers))}
        for word in ("一节一节写", "接着写", "只点评"):
            with self.subTest(word=word):
                self.assertTrue(any(word in query and wanted for query, wanted in cases.items()))
                self.assertIn(word, skill("write").split("---")[1])
        self.assertGreaterEqual(sum(cases.values()), 6)
        self.assertGreaterEqual(len(cases) - sum(cases.values()), 6)

    def test_v17_the_release_lists_only_runtime_files(self) -> None:
        listed = read(ROOT / "distribution/install.py").split('RUNTIME = """')[1].split('"""')[0].split()
        self.assertTrue({"szw_core/drafting.py", "szw-write/references/drafting.md"} <= set(listed))
        for name in listed:
            for private in ("evals", "fixtures", "tests", "reference/"):
                self.assertNotIn(private, name)


class ExampleTests(DraftCase):
    """说明假设 03 恰好包含 S1 和 S2。"""

    def setUp(self) -> None:
        super().setUp()
        self.submit("outline", content=OUTLINE.partition("### §3.")[0])

    def example(self, number: int, **scope) -> dict:
        data = json.loads(blocks(read(SCHEMA), "json")[number])
        self.assertEqual(data["version"], "<version>")
        return {**data, "version": self.prepare("write", **scope)["version"]}

    def test_v16_documented_requests_are_accepted(self) -> None:
        self.assertEqual(len(blocks(read(SCHEMA), "json")), 6)
        self.command(*r13_flow.arguments("write"), data=self.example(1), readonly=False)
        detail = self.detail()
        self.assertEqual((detail["status"], detail["artifacts"]["sections_missing"]), ("drafting", ["S2"]))
        section_ = self.example(2, section="S2")
        self.command(*r13_flow.arguments("write", section="S2"), data=section_, readonly=False)
        self.assertEqual((self.detail()["status"], self.draft().endswith(section_["content"])), ("draft_done", True))
        whole = self.example(0)
        self.command(*r13_flow.arguments("write"), data=whole, readonly=False)
        self.assertEqual(self.draft(), whole["content"])
        path = self.article / FILES["write"]
        path.write_bytes(path.read_bytes() + "手改一句。\n".encode())
        self.command(*r13_flow.arguments("write", action="revalidate"), data=self.example(4, action="revalidate"), readonly=False)
        self.assertEqual(list(self.snapshots()), ["01-both-full", "02-draft-S2", "03-kept-full", "04-both-full", "05-manual-full"])

    def test_v16_documented_sections_are_accepted(self) -> None:
        whole, single = blocks(read(NAMING), "md")[:2]
        self.save(whole)
        self.save(single, section="S2")
        self.assertIn(single, self.draft())
        self.assertIn("## 附录", self.draft())


class PartialExampleTests(PartialCase):
    """标题下移和衔接改动的示例共用一份原稿，取自说明本身。"""

    TEXT = blocks(read(NAMING), "md")[2] if len(blocks(read(NAMING), "md")) > 2 else "# 缺示例\n## 对照\n"
    SCOPE = ("对照",)
    MAPPED = (fields(1, "计时", "构建记录 | keep", "计时 | keep") + fields(2, "对照", "对照 | edit") + fields(3, "复测", "复测 | keep"))

    def test_v16_documented_headings_and_bridges_are_accepted(self) -> None:
        draft = blocks(read(NAMING), "md")[3]
        for parts in self.given()["sections"].values():
            for item in parts:
                if item["mark"] == "keep":
                    self.assertIn(item["text"].strip(), draft)
        self.save(draft)
        request = json.loads(blocks(read(SCHEMA), "json")[3])
        for change in request["bridges"]:
            self.assertIn(change["before"], self.draft())
        self.command(*r13_flow.arguments("write"), readonly=False,
                     data={**request, "version": self.prepare("write")["version"]})
        self.assertEqual(self.draft(), request["content"])
        self.assertEqual(self.meta()["bridges"], request["bridges"])


class HandoffExampleTests(HandoffCase):
    def test_v16_documented_handoff_inputs_are_accepted(self) -> None:
        self.through("write")
        self.configure("write")
        page = read(SCHEMA)
        for request in ({"version": "<version>"}, {"version": "<version>", "mode": "polish"}):
            shown = json.dumps(request, separators=(",", ":"))
            self.assertIn(f"`{shown}`", page)
            prepared = self.prepare("write")
            self.handoff(prepared, request={**request, "version": prepared["version"]})
            self.assertEqual(self.received["mode"], "polish")


class DialogueTests(ResearchCase, DocumentCase):
    def test_v20_to_v22_expectations_match_the_agreement(self) -> None:
        fixture, spec = r13_flow.dialogue(), read(SPEC)
        rows = {m[1]: m[0] for m in re.finditer(r"(?m)^\| (V\d+) \|.*$", spec)}
        ids = [case["id"] for case in fixture["cases"]]
        self.assertEqual(ids[:3], ["V20", "V21", "V22"])
        self.assertEqual(list(fixture["expected"]), ids)
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                cells = re.split(r"(?<!\\)\|", rows[case["id"]])
                self.assertEqual(fixture["expected"][case["id"]], cells[5].strip())
                self.assertEqual(case["requirement"], cells[2].strip())
                said = [turn for turn in re.findall(r"「([^「」]+)」", cells[4]) if turn in case["turns"]]
                self.assertEqual(said, case["turns"])
                slug = case["article"]["slug"]
                self.assertEqual(case["writes"], [f"articles/{slug}/04-draft.md", f"articles/{slug}/ARTICLE.md", ".zero/STATE.md",
                                                  f".zero/writing-history/{slug}/"])
        self.assertIn(fixture["default_reply"], spec)

    def test_v20_to_v22_columns_can_be_built(self) -> None:
        for case in r13_flow.dialogue()["cases"]:
            with self.subTest(case=case["id"]):
                root = self.empty(case["id"])
                (root / ".claude").mkdir()
                run = subprocess.run([sys.executable, "-B", Path(r13_flow.__file__), "--case", case["id"], "--installed",
                                      self.install, "--target", root], capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stderr), (0, b""), run)
                result = json.loads(run.stdout)
                self.assertEqual([prompt.splitlines()[-1] for prompt in result["prompts"]], case["turns"])
                ready = case["ready"]
                for scope in ready["prepare"]:
                    prepared = self.run_cli("prepare", "write", *(("--section", scope) if scope else ()), cwd=root, readonly=True)
                    found = prepared["artifacts"]
                    self.assertEqual((prepared["slug"], prepared["status"], prepared["changed"], prepared["stale"],
                                      found["sections_written"], found["sections_missing"]),
                                     (case["article"]["slug"], ready["status"], {}, [], ready["sections_written"], ready["sections_missing"]))

    def test_v20_material_has_a_link_and_the_unsupported_claim(self) -> None:
        for name in ("pilot-note.md", "pilot-report.md"):
            self.check(text(name), "https://example.org/notice/20261110", "所有人少等一半")
        self.check(text("pilot-brief.md"), "只在部分窗口试行", "两份材料")
        self.assertEqual(r13_flow.dialogue()["cases"][0]["new_session_at"], 3)

    def test_v21_only_the_second_section_lacks_a_source(self) -> None:
        first, second, third = re.split(r"(?m)^(?=## §[23])", text("pilot-draft.md"))
        self.check(first, "https://example.org/notice/20261110", "公告")
        self.assertIn("首次预约要准备申请表和预约确认单。", second)
        for word in ("公告", "example.org", "据"):
            self.assertNotIn(word, second)
        self.assertIn("只是我那天的经历", third)

    def test_v22_the_kept_section_refers_to_the_old_count(self) -> None:
        original = text("visit-original.md")
        self.assertFalse(original.startswith("#"))
        self.assertEqual(re.findall(r"(?m)^#+", original), ["#", "##", "##", "##"])
        self.assertEqual(original.count("上面说的三样东西"), 1)
        self.assertTrue(original.partition("## 我的感受\n\n")[2].startswith("上面说的三样东西"))
        self.assertIn("两份材料", text("visit-brief.md"))
        self.check(text("visit-outline.md"), "带什么 | edit", "我的感受 | keep")


if __name__ == "__main__":
    import unittest
    unittest.main()
