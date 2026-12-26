"""R12 V12–V14。局部修改稿只发全部要改的节，其他文章的材料除 03 的新字段外不变。期望材料在本文件手写。"""

from __future__ import annotations

import json
import subprocess
import unittest

from flow import BRIEF, DRAFT, FILES, S, SECTIONS, titled_outline
from output_fixture import KIND, body_digest
from r05_flow import HandoffCase
from test_r02_scope import ROOT, WRITE
from test_r06_docs import paragraphs, read, rows

ORIGINAL = "TITLE_TOP\nKEEP_LEAD\n\n# TITLE_ONE\nKEEP_1\n## TITLE_TWO\n旧二\n## TITLE_THREE\nKEEP_3\n### TITLE_SUB\n旧三\n## TITLE_FOUR\n旧四\n"
CLAIMS = ["第二次构建快了四秒。", "两次运行的缓存状态不同。", "CLAIM_THREE 复测要固定条件。"]


def card(number: int, mark: str) -> str:
    return (f"### C{number} — 说明\n- **Claim C{number}**: {CLAIMS[number - 1]}\n- **Evidence Available**: {mark}\n"
            f"- **Source**: 构建记录 | 第 {number} 行 | 2026-12-10 | unknown | 2026-12-10 | author\n"
            "- **Counter Evidence**: 只有两次记录。\n- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L")


CARDS = [card(1, "CARD_ONE"), card(2, "CARD_TWO"), card(3, "CARD_THREE")]
REPORT = "## §1 Evidence Cards\n" + "\n".join(CARDS) + "\n"


def full(number: int, title: str, claims: tuple[int, ...], mark: str, original: str = "") -> str:
    """original 单独放在中间，便于核对只删去这几行。"""
    sources = "".join(f"- **Source**：C{n} | 构建记录 | 第 {n} 行\n" for n in claims)
    return (f"### §{number}. {title}\n- **Reader question**：QUESTION_{mark}？\n"
            f"- **Core claim**：{' + '.join(f'C{n}' for n in claims)}\n{original}{sources}"
            f"- **Counterargument**：COUNTER_{mark}。\n- **Reader payoff**：PAYOFF_{mark}。\n"
            f"- **Visual**：comparison | VISUAL_{mark}\n")


TWO, FOUR = full(2, "对照", (1, 2), "TWO"), full(4, "收尾", (1,), "FOUR")
OUTLINE = ("## §1 Thesis Map\nMAP_ONLY\n## §2 Section Slices\n### §1. 计时\n- **Original**：TITLE_ONE | keep\n"
           + full(2, "对照", (1, 2), "TWO", "- **Original**：TITLE_TWO | edit\n")
           + full(3, "复测", (1, 3), "THREE", "- **Original**：TITLE_THREE | keep\n- **Original**：TITLE_SUB | edit\n")
           + full(4, "收尾", (1,), "FOUR", "- **Original**：TITLE_FOUR | edit\n"))
DRAFTS = {"S1": "## §1. 计时\n### TITLE_ONE\nKEEP_1\n\n", "S2": "## §2. 对照\n第二次只用了五秒。\n\n",
          "S3": "## §3. 复测\n#### TITLE_THREE\nKEEP_3\n##### 新的小题\nDRAFT_THREE\n\n", "S4": "## §4. 收尾\n照着复测。\n\n"}
# 文首照抄原稿。局部修改稿的 04 不另加文章标题和附录。
WHOLE = "TITLE_TOP\nKEEP_LEAD\n\n" + "".join(DRAFTS.values())
SENT = DRAFTS["S2"] + DRAFTS["S4"]


def issue(number: int, place: str, text: str) -> str:
    return f"#### I{number} · MEDIUM · `fact` · `{place}`\n{text}"


OVERALL = issue(1, "overall", "原句「KEEP_1」与第二节矛盾，ISSUE_OVERALL。")
ISSUES = [issue(2, "S1", "ISSUE_ONE"), issue(3, "S2", "请补一句条件。"), issue(4, "S3", "ISSUE_THREE")]
FAILED = "## §1 Phase 1 — Skeptical Review\n" + "\n".join([OVERALL, *ISSUES]) + "\n"
PRIVATE = ("KEEP_", "TITLE_", "THREE", "MAP_ONLY", "HEAD_", "TAIL_NOTE", "ISSUE_", "旧二", "旧四", "Original")
THESIS = "把构建耗时拆开看，才能解释两次运行的差异。"
AIM = {"promise": "开头说明两次运行差在哪里，读完能照着记录自己的构建。", "payoff": "读者下次看到构建变快时，会先核对缓存状态。"}


class PartialCase(HandoffCase):
    SCOPE = ("TITLE_TWO", "TITLE_SUB", "TITLE_FOUR")

    def command(self, *args: str, **options) -> dict:
        if args[0] == "new":
            source = self.base / "draft.md"
            source.write_text(ORIGINAL, encoding="utf-8")
            args = (*args, "--from-file", str(source), "--approach", "partial_edit",
                    *(f"--scope={title}" for title in self.SCOPE))
        return super().command(*args, **options)

    def setUp(self) -> None:
        super().setUp()
        self.submit("discuss", content=BRIEF.partition("## Supporting Claims")[0] + "## Supporting Claims\n"
                    + "".join(f"- {claim}\n" for claim in CLAIMS))
        self.submit("research", content=REPORT, evidence_bank_writes=[])
        self.submit("outline", content=OUTLINE)

    def compare(self, stage: str, **expected) -> None:
        message = dict(self.received)
        task = message.pop("task")
        self.assertEqual(message, {"stage": stage, "writing_lang": "zh", "article_type": KIND, "intent": THESIS,
                                   "outline": {"S2": TWO.strip(), "S4": FOUR.strip()}, "evidence": CARDS[:2],
                                   "claims": {"C1": CLAIMS[0], "C2": CLAIMS[1]}, **AIM, **expected})
        sent = json.dumps(self.received, ensure_ascii=False)
        for private in PRIVATE:
            self.assertNotIn(private, sent)
        self.assertIn("Visual", task)
        self.assertEqual("不加文章标题、开头或附录" in task, "section" not in expected)

    def check(self, result: subprocess.CompletedProcess, code: int) -> dict:
        """共用的 handoff 只认 content 一个键，这里先取下 local_sections，由 send 放回。"""
        output = super().check(result, code)
        self.local_sections = output.pop("local_sections", None)
        return output

    def send(self, stage: str, content: str, *, section: str | None = None, **options) -> dict:
        output = self.handoff(self.prepare(stage, section=section), reply=json.dumps({"content": content}), **options)
        return output if self.local_sections is None else {**output, "local_sections": self.local_sections}


class SelectionTests(PartialCase):
    def test_v12_only_fully_edited_sections_are_sent(self) -> None:
        self.configure("write")
        self.assertEqual(self.send("write", SENT), {"content": SENT, "local_sections": ["S1", "S3"]})
        self.compare("write", mode="draft")
        self.submit("write", content=WHOLE)
        self.configure("review")
        passed = "## §1 Phase 1 — Skeptical Review\n没有问题。\n"
        self.assertEqual(self.send("review", passed), {"content": passed, "local_sections": ["S1", "S3"]})
        message = dict(self.received)
        self.assertEqual(message["draft"], SENT)
        for private in PRIVATE:
            self.assertNotIn(private, json.dumps(message, ensure_ascii=False))
        located = "## §1 Phase 1 — Skeptical Review\n" + issue(1, "S4", "补条件") + "\n" + issue(2, "overall", "缺衔接") + "\n"
        self.assertEqual(self.send("review", located)["content"], located)
        self.submit("review", content=FAILED, verdict="review_failed")
        self.assertEqual(self.send("write", SENT)["local_sections"], ["S1", "S3"])
        self.compare("write", mode="polish", draft=SENT, feedback=[ISSUES[1]])
        self.assertEqual(self.send("write", DRAFTS["S2"], section="S2"), {"content": DRAFTS["S2"]})
        self.compare("write", mode="polish", section="S2", draft=DRAFTS["S2"], feedback=[ISSUES[1]], outline={"S2": TWO.strip()})

    def test_v13_kept_and_mixed_sections_stay_local(self) -> None:
        self.submit("write", content=WHOLE)
        self.configure("write")
        for section in ("S1", "S3"):
            with self.subTest(section=section):
                self.send("write", DRAFTS[section], section=section, code=9, sent=False)
                self.assertIn(section, self.message)
                self.assertIn("手动", self.message)
        for name, content in (("extra", DRAFTS["S1"] + SENT), ("missing", DRAFTS["S2"]), ("whole", WHOLE),
                              ("lead", "# 新标题\n编出来的开头。\n\n" + SENT), ("appendix", SENT + "## 附录\n编出来的附录。\n")):
            with self.subTest(case=name):
                self.send("write", content, code=9, sent=True)
                self.assertIn("S1、S3 含保留的原稿，留在本地处理", self.message)
        self.configure("review")
        self.send("review", "## §1 Phase 1 — Skeptical Review\n" + issue(1, "S3", "LEAK") + "\n", code=9, sent=True)
        self.assertNotIn("LEAK", self.message)

    def test_v13_shared_merged_card_stops_before_sending(self) -> None:
        merged = REPORT.replace(CARDS[1], CARDS[1].replace("### C2", "### C2 + C3").replace(
            "- **Evidence", f"- **Claim C3**: {CLAIMS[2]}\n- **Evidence")).replace(CARDS[2] + "\n", "")
        self.submit("research", content=merged, evidence_bank_writes=[], updated_claims=["C2", "C3"])
        self.submit("outline", content=OUTLINE.replace("C3 | 构建记录 | 第 3 行", "C3 | 构建记录 | 第 2 行"))
        self.configure("write")
        self.send("write", SENT, code=9, sent=False)
        self.assertIn("手动", self.message)


class UnclearMarkTests(PartialCase):
    def test_v13_unclear_marks_are_never_sent(self) -> None:
        """直接写盘的旧 03 标记不合规时，按不能发送处理。"""
        self.submit("write", content=WHOLE)
        path, article = self.article / FILES["outline"], self.article / "ARTICLE.md"
        old = body_digest(path.read_bytes())
        path.write_text(path.read_text(encoding="utf-8").replace("TITLE_FOUR | edit", "TITLE_FOUR | Edit"), encoding="utf-8")
        article.write_text(article.read_text(encoding="utf-8").replace(old, body_digest(path.read_bytes())), encoding="utf-8")
        self.configure("write")
        self.send("write", DRAFTS["S4"], section="S4", code=9, sent=False)
        self.assertEqual(self.send("write", DRAFTS["S2"])["local_sections"], ["S1", "S3", "S4"])
        self.assertNotIn("FOUR", json.dumps(self.received, ensure_ascii=False))


class AllEditedTests(PartialCase):
    """标题全部要改时没有留在本地的节，但第一个标题之前的文字和附录仍然没有发送。"""

    SCOPE = ("TITLE_ONE",)

    def setUp(self) -> None:
        HandoffCase.setUp(self)
        self.submit("discuss")
        self.submit("research")
        titles = ("TITLE_ONE", "TITLE_TWO", "TITLE_THREE", "TITLE_SUB", "TITLE_FOUR")
        self.submit("outline", content=titled_outline(
            *((f"{title} | edit",) for title in titles[:2]), tuple(f"{title} | edit" for title in titles[2:])))

    def test_v13_lead_and_appendix_cannot_be_made_up(self) -> None:
        body = "".join(SECTIONS.values())
        self.configure("write")
        self.assertEqual(self.send("write", body), {"content": body})
        self.assertIn("只写 outline 列出的节，不加文章标题、开头或附录", self.received["task"])
        self.send("write", DRAFT, code=9, sent=True)


class NothingToSendTests(PartialCase):
    SCOPE = ("TITLE_SUB",)

    def setUp(self) -> None:
        HandoffCase.setUp(self)
        self.submit("discuss")
        self.submit("research")
        source = "- **Source**：C1 | 作者的构建记录 | 用时两行\n"
        self.submit("outline", content="### §1. 计时\n- **Original**：TITLE_ONE | keep\n- **Original**：TITLE_TWO | keep\n"
                    + full(2, "复测", (), "X", "- **Original**：TITLE_THREE | keep\n- **Original**：TITLE_SUB | edit\n" + source)
                    .replace("**Core claim**：", "**Core claim**：C1")
                    + "### §3. 收尾\n- **Original**：TITLE_FOUR | keep\n")

    def test_v13_no_section_can_be_sent(self) -> None:
        self.configure("write")
        self.send("write", DRAFT, code=9, sent=False)
        self.assertIn("手动", self.message)


class OrdinaryTests(HandoffCase):
    def test_v14_overall_feedback_and_the_whole_draft_are_still_sent(self) -> None:
        self.through("write")
        report = "## §1 Phase 1 — Skeptical Review\n" + issue(1, "overall", "全篇少一句交代。") + "\n" + issue(2, "S2", "补条件") + "\n"
        self.submit("review", content=report, verdict="review_failed")
        self.configure("write")
        self.assertEqual(self.handoff(self.prepare("write")), {"content": DRAFT})
        self.assertEqual(self.received["draft"], DRAFT)
        self.assertNotIn("不加文章标题", self.received["task"])
        self.assertEqual(self.received["feedback"], [issue(1, "overall", "全篇少一句交代。"), issue(2, "S2", "补条件")])
        self.assertEqual(set(self.received["outline"]), set(SECTIONS))
        self.assertTrue((self.article / FILES["write"]).exists())


class ScopeDocTests(unittest.TestCase):
    """发送范围的说明分散在七份技能文档里，任一处漏改都会让作者误判外发内容。"""

    def test_v14_every_description_names_the_new_scope(self) -> None:
        table = read(WRITE / "szw-config/SKILL.md")
        found = {f"config {stage}": rows(table, stage) for stage in ("写稿", "审稿")}
        for name, mark in (("szw-config/references/config-schema.md", "**核对发送范围。**"),
                           ("szw-write/SKILL.md", "核心仅取"), ("szw-write/references/section-naming.md", "只交接 S2"),
                           ("szw-review/SKILL.md", "核心发送")):
            found[name] = [p for p in paragraphs(read(WRITE / name)) if mark in p]
        for name, lines in found.items():
            with self.subTest(place=name):
                self.assertEqual(len(lines), 1)
                for phrase in ("读者问题", "图位", "保留"):
                    self.assertIn(phrase, lines[0])

    def test_v14_entries_explain_the_rest(self) -> None:
        both = ("`local_sections`", "`Original`", "`overall`", "升级后第一次交接前")
        for name, phrases in (
            ("szw-write/SKILL.md", (*both, "补齐后才能提交全文", "04 的文首和附录也没有发送，要在本地原样带回", "先用 `/szw-outline <slug>` 补齐",
                                    "交接前看一遍要发的返修意见和证据，引用了保留的原文就改为手动")),
            ("szw-write/references/write-schema.md", ("`local_sections`", "补齐后才能提交全文", "先用 `/szw-outline <slug>` 补齐")),
            ("szw-review/SKILL.md", (*both, "结论不覆盖没有送审的节", "补审后才能定结论")),
            ("szw-review/references/review-schema.md", ("`local_sections`", "结论不覆盖没有送审的节", "补审后才能定结论")),
            ("szw-config/SKILL.md", both), ("szw-config/references/config-schema.md", ("`local_sections`", "`overall`")),
        ):
            text = read(WRITE / name)
            for phrase in phrases:
                with self.subTest(file=name, phrase=phrase):
                    self.assertIn(phrase, text)
        self.assertTrue((ROOT / "specs/adr/ADR-20261223-handoff-sections.md").is_file())


if __name__ == "__main__":
    unittest.main()
