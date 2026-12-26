"""R11 V27。查证候选按新字段检查，写稿和审稿整段带出 02 的诊断。期望材料在本文件手写，不从夹具取。"""

from __future__ import annotations

import json
import re
import unittest

from flow import BRIEF, FILES, HISTORY, OUTLINE, S, SECTIONS, STYLE
from output_fixture import KIND
from r05_flow import HandoffCase
from test_r02_scope import WRITE
from test_r06_docs import paragraphs, read, rows

FIELDS = ("Claim C1", "Evidence Available", "Source", "Counter Evidence", "Confidence", "Conflict", "Risk")
CLAIMS = {"C1": "第二次构建快了四秒。", "C2": "两次运行的缓存状态不同。"}
CANDIDATE = """## §1 Evidence Cards
### C1 — 耗时
- **Claim C1**: 第二次构建快了四秒。
- **Evidence Available**: 摘录写着首次九秒，第二次五秒。
- **Source**: 构建对照 https://example.org/build-time | unknown | unknown | 2026-12-09 | unknown | excerpt
- **Counter Evidence**: 未找到。只看过所给的一条摘录。
- **Confidence**: medium
- **Conflict**: none
- **Risk**: M
- **Safer Rewrite**: 摘录记录的两次构建相差四秒，原因还要核对。
### C2 — 缓存
- **Claim C2**: 两次运行的缓存状态不同。
- **Evidence Available**: 所给材料没有这条主张的证据。
- **Source**: 未提供出处 | unknown | unknown | unknown | unknown | unavailable
- **Counter Evidence**: 没有查，所给材料没有提到缓存。
- **Confidence**: low
- **Conflict**: none
- **Risk**: H
- **Safer Rewrite**: 两次运行的缓存状态还没有核对。
"""
RECORD = """### 构建对照 (2026-12-09)
- **URL**: https://example.org/build-time
- **Quote**: > 首次九秒，第二次五秒。
- **Confidence**: high
- **Used in**: `2026-12-sample` (claim C1, added 2026-12-10)
"""
REPORT = """## §1 Evidence Cards
### C1 — 耗时
构建记录第一行写九秒，第二行写五秒。
### C2 — 缓存
UNSELECTED_CARD 记录写着先未命中后命中。

## §2 Claim Diagnosis
### C1 — 耗时
- **Claim C1**: 第二次构建快了四秒。
- **Evidence Available**: 首次九秒，第二次五秒。
- **Source**: 构建对照 https://example.org/build-time | PLACE_71 第 3 段 | 2026-12-08 | 2026-12-09 | 2026-12-10 | original
- **Source**: 另一份报告 | 表 2 | unknown | unknown | unknown | unavailable
- **Counter Evidence**: 差值也可能来自并行任务。
- **Confidence**: high
- **Conflict**: author_decided：DECISION_72 只用第一份记录
- **Risk**: L
### C2 — 缓存
- **Claim C2**: 两次运行的缓存状态不同。
- **Evidence Available**: 记录先未命中后命中。
- **Source**: 作者的构建记录 | UNSELECTED_PLACE | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 未找到。看过全部记录。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L

## §3 Recommended Action
- **High-Risk Claims**: _（无）_
"""
FIRST = ["### C1 — 耗时\n构建记录第一行写九秒，第二行写五秒。",
         "### C1 — 耗时\n- **Claim C1**: 第二次构建快了四秒。\n- **Evidence Available**: 首次九秒，第二次五秒。\n"
         "- **Source**: 构建对照 https://example.org/build-time | PLACE_71 第 3 段 | 2026-12-08 | 2026-12-09 "
         "| 2026-12-10 | original\n"
         "- **Source**: 另一份报告 | 表 2 | unknown | unknown | unknown | unavailable\n"
         "- **Counter Evidence**: 差值也可能来自并行任务。\n- **Confidence**: high\n"
         "- **Conflict**: author_decided：DECISION_72 只用第一份记录\n- **Risk**: L"]
SECOND = ["### C2 — 缓存\nUNSELECTED_CARD 记录写着先未命中后命中。",
          "### C2 — 缓存\n- **Claim C2**: 两次运行的缓存状态不同。\n- **Evidence Available**: 记录先未命中后命中。\n"
          "- **Source**: 作者的构建记录 | UNSELECTED_PLACE | 2026-12-10 | unknown | 2026-12-10 | author\n"
          "- **Counter Evidence**: 未找到。看过全部记录。\n- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L"]
# 默认大纲的出处换成本文件 REPORT 里的。
SLICES = (OUTLINE.replace("C1 | 作者的构建记录 | 用时两行", "C1 | 构建对照 https://example.org/build-time | PLACE_71 第 3 段")
          .replace("C2 | 作者的构建记录 | 缓存两行", "C2 | 作者的构建记录 | UNSELECTED_PLACE"))
MARKERS = ("PLACE_71", "| 2026-12-10 | original", "DECISION_72")
SCOUTED = "".join(f"## {title}\nPRIVATE_SCOUTING\n" for title in
                  ("Angles", "Events", "Discussion", "Counterexamples", "Access Limits"))


class CandidateTests(HandoffCase):
    def setUp(self) -> None:
        super().setUp()
        self.submit("discuss")
        self.configure("research")
        path = self.root / ".zero/evidence/facts.md"
        path.write_text(RECORD, encoding="utf-8")
        self.prepared = self.prepare("research")

    def refused(self, content: str) -> None:
        self.assertNotEqual(content, CANDIDATE)
        self.handoff(self.prepared, code=9, sent=True, reply=json.dumps({"content": content}))
        self.assertIn("请手动核对 C1、C2", self.message)
        for text in ("摘录写着", "PRIVATE", "example.org", "author_decided"):
            self.assertNotIn(text, self.message)
        self.assertFalse((self.article / FILES["research"]).exists())

    def test_v27_candidate_in_the_new_format_is_returned_unwritten(self) -> None:
        self.assertEqual(self.handoff(self.prepared, reply=json.dumps({"content": CANDIDATE})), {"content": CANDIDATE})
        self.assertFalse((self.article / FILES["research"]).exists())
        task = self.received.pop("task")
        self.assertEqual(self.received, {
            "stage": "research", "writing_lang": "zh", "article_type": KIND, "claims": CLAIMS,
            "evidence": [{"claim": "C1", "title": "构建对照 (2026-12-09)", "url": "https://example.org/build-time",
                          "quote": "首次九秒，第二次五秒。", "confidence": "high"}]})
        # 接收方看不到仓库文档，格式、取值和限制都要在任务说明里写全。
        for phrase in ("## §1 Evidence Cards", "### C编号 — 说明", "- **字段名**: 内容", "Claim C编号", *FIELDS[1:],
                       "Safer Rewrite", "照抄", " | ", "来源、原文位置、事件日、发文日、核验日、状态", "YYYY-MM-DD",
                       "unknown", "excerpt", "unavailable", "author", "不能写 original", "high、medium 或 low", "none",
                       "unresolved：", "不替作者决定", "L、M 或 H", "未提供出处", "Confidence 就不能选 high"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, task)
        self.assertNotIn("author_decided", task)
        self.assertLess(len(task), 1100)

    def test_v27_candidate_cannot_claim_checks_or_decisions(self) -> None:
        self.refused(CANDIDATE.replace("| unknown | unknown | 2026-12-09 | unknown | excerpt",
                                       "| 第 3 段 | unknown | 2026-12-09 | 2026-12-10 | original"))
        self.refused(CANDIDATE.replace("**Conflict**: none", "**Conflict**: author_decided：用第一份", 1))
        self.refused(CANDIDATE.replace("第二次构建快了四秒。", "第二次构建快了五秒。"))
        self.refused(CANDIDATE.replace("**Confidence**: medium", "**Confidence**: high"))
        self.refused(CANDIDATE.replace("**Risk**: M", "**Risk**: L"))
        self.refused(re.sub(r"(?m)^- \*\*Safer Rewrite\*\*: 摘录.*\n", "", CANDIDATE))
        for field in FIELDS:
            with self.subTest(field=field):
                self.refused(re.sub(rf"(?m)^- \*\*{field}\*\*: .*\n", "", CANDIDATE, count=1))

    def test_v27_candidate_may_report_an_open_conflict_but_not_submit_it(self) -> None:
        content = CANDIDATE.replace("**Conflict**: none", "**Conflict**: unresolved：两份记录的起点不同", 1)
        candidate = self.handoff(self.prepared, reply=json.dumps({"content": content}))
        self.local(self.prepared, **candidate, verdict="passed_with_high_risk", high_risk_claims=["C2"],
                   user_decision="accept", evidence_bank_writes=[], code=5)
        self.assertFalse((self.article / FILES["research"]).exists())

    def test_v27_missing_module_stops_every_command(self) -> None:
        self.cli.with_name("diagnosis.py").rename(self.base / "diagnosis.py")
        for args in (("check",), ("help",), ("prepare", "research", "--slug", S)):
            with self.subTest(args=args):
                self.command(*args, code=9)


class DiagnosisDeliveryTests(HandoffCase):
    """主稿由初稿导入，另有预研记录和旧 02 快照，三者都不应外发。"""

    def command(self, *args: str, **options) -> dict:
        if args[0] == "new":
            source = self.base / "draft.md"
            source.write_text("## 计时\n\nPRIVATE_ORIGINAL。\n", encoding="utf-8")
            args = (*args, "--from-file", str(source), "--approach", "keep_stance")
        return super().command(*args, **options)

    def setUp(self) -> None:
        super().setUp()
        self.command("scout", "save", readonly=False, data={
            "name": "builds", "object": "构建耗时", "region": "不限地区", "since": "2026-11-11", "until": "2026-12-10",
            "as_of": "2026-12-10", "confirmed": True, "content": SCOUTED})
        history = self.root / HISTORY
        history.mkdir(parents=True)
        (history / "research-01-2026-12-10T09-00.md").write_text("PRIVATE_SNAPSHOT\n", encoding="utf-8")
        self.submit("discuss")

    def finish(self, report: str, outline: str = SLICES) -> None:
        update = {"updated_claims": ["C1"]} if (self.article / FILES["research"]).exists() else {}
        for stage, changes in (("research", {"content": report, **update}), ("outline", {"content": outline}),
                               ("write", {})):
            self.submit(stage, **changes)

    def test_v27_drafting_and_review_receive_whole_diagnoses(self) -> None:
        self.finish(REPORT)
        for stage, section, expected in (("write", "S1", FIRST), ("write", None, [FIRST[0], SECOND[0], FIRST[1], SECOND[1]]),
                                         ("review", None, [FIRST[0], SECOND[0], FIRST[1], SECOND[1]])):
            with self.subTest(stage=stage, section=section):
                self.configure(stage)
                reply = json.dumps({"content": SECTIONS[section]}) if section else None
                self.handoff(self.prepare(stage, section=section), reply=reply)
                self.assertEqual(self.received["evidence"], expected)
                sent = json.dumps(self.received, ensure_ascii=False)
                for marker in MARKERS:
                    self.assertIn(marker, sent)
                self.assertEqual("UNSELECTED" in sent, section is None)
                keys = {"task", "stage", "writing_lang", "article_type", "intent", "outline", "claims", "evidence", "draft"}
                writing = {"promise", "payoff", "mode"} if stage == "write" else set()
                self.assertEqual(set(self.received), keys | writing | ({"section"} if section else set()))
                self.assertFalse((self.root / STYLE).exists())
                for private in ("PRIVATE_", "scouting", "research-01", "00-original"):
                    self.assertNotIn(private, sent)

    def test_v27_links_with_parameters_or_fragments_stay_local(self) -> None:
        url = "https://example.org/build-time"
        for tail in ("?id=1", "#s2"):
            self.submit("discuss", content=BRIEF + f"\n## Notes\n核对 {tail}。\n", rerun=True)
            self.finish(REPORT.replace(url, url + tail), SLICES.replace(url, url + tail))
            for stage, section in (("write", None), ("write", "S1"), ("review", None)):
                with self.subTest(tail=tail, stage=stage, section=section):
                    self.configure(stage)
                    self.handoff(self.prepare(stage, section=section), code=9, sent=False)
                    self.assertIn("手动", self.message)
                    self.assertNotIn(url, self.message)


class ScopeDocTests(unittest.TestCase):
    NEW = ("主张原文", "来源", "位置", "日期", "核验状态", "反证", "冲突", "作者的决定")

    def test_v27_scope_descriptions_name_the_new_content(self) -> None:
        table = read(WRITE / "szw-config/SKILL.md")
        found = {f"config {stage}": rows(table, stage) for stage in ("写稿", "审稿")}
        for name, mark in (("szw-config/references/config-schema.md", "**核对发送范围。**"),
                           ("szw-write/SKILL.md", "核心仅取"), ("szw-write/references/section-naming.md", "只交接 S2"),
                           ("szw-review/SKILL.md", "核心发送")):
            found[name] = [p for p in paragraphs(read(WRITE / name)) if mark in p]
        for name, lines in found.items():
            self.assertEqual(len(lines), 1, name)
            for phrase in self.NEW:
                with self.subTest(place=name, phrase=phrase):
                    self.assertIn(phrase, lines[0])
        for name in ("szw-config/SKILL.md", "szw-write/SKILL.md", "szw-review/SKILL.md"):
            with self.subTest(place=name, notice=True):
                notice = [p for p in paragraphs(read(WRITE / name)) if "升级后第一次" in p]
                self.assertEqual(len(notice), 1)
                for phrase in ("告诉作者", "不同意", "手动"):
                    self.assertIn(phrase, notice[0])
        research = rows(table, "查证")[0]
        for phrase in ("位置", "核验日", "作者的决定"):
            self.assertNotIn(phrase, research.split("|")[2])


if __name__ == "__main__":
    unittest.main()
