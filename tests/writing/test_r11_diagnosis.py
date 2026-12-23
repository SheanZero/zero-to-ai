"""R11 V23–V26。02 的诊断字段在普通提交和手改重验时同样检查，拒绝时专栏零变化。"""

from __future__ import annotations

import unittest

from r11_flow import (CLAIMS, CLOSED, EXCERPT, NEW, NOTICE, OWN, READY, REPORT, TODAY, ResearchCase, brief,
                      entry, report, stamped)

ONE = {"C1": CLAIMS[0]}
REST = entry({"C2": CLAIMS[1]}) + entry({"C3": CLAIMS[2]}, Source=OWN, Confidence="medium")
SAFER = "公告摘录里写着要带申请表和预约确认单，出门前请再核对原文。"


def whole(**fields) -> str:
    """只有 C1 不合格，C2 和 C3 始终合格，拒绝只能来自 C1。"""
    return report(entry(ONE, **fields), REST)


def source(*, name="办事大厅公告", place="第 2 条", event="2026-11-10", published="2026-11-10",
           checked=TODAY, state="original") -> str:
    return " | ".join((name, place, event, published, checked, state))


class FieldTests(ResearchCase):
    def test_v23_complete_report_is_accepted(self) -> None:
        self.accepted("2026-12-full", REPORT)

    def test_v23_combined_and_multi_source_entries(self) -> None:
        """跨行主张在 02 写成一行，换行处写一个空格。合并诊断为每个编号各写一行原文。"""
        wrapped = "第一次预约要带申请表\n  和预约确认单，\n  两样都不能少。"
        line = "第一次预约要带申请表 和预约确认单， 两样都不能少。"
        content = report(entry({"C1": line, "C2": CLAIMS[1]}, Source=(NOTICE, EXCERPT, OWN)))
        self.accepted("2026-12-pair", content, wrapped, CLAIMS[1])
        self.start(NEW, wrapped, CLAIMS[1])
        self.start(READY, wrapped, CLAIMS[1])
        self.research(READY, content)
        self.refused(content.replace(f"- **Claim C2**: {CLAIMS[1]}\n", ""), 4, "C1 + C2", "Claim C2")
        self.refused(content.replace("和预约确认单，", "和确认单，"), 9, "C1")

    def test_v24_each_field_is_required_once_with_content(self) -> None:
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        names = ("Claim C1", "Source", "Counter Evidence", "Confidence", "Conflict", "Risk")
        for name in names:
            cases = {"缺少": whole(drop=(name,)), "为空": whole(**{name: ""}), "只写无": whole(**{name: "无"})}
            if name != "Source":
                cases["重复"] = whole(repeat=(name,))
            for reason, content in cases.items():
                with self.subTest(field=name, reason=reason):
                    self.refused(content, 4, "C1", name)
        for reason, content in {"缺少": whole(drop=("Evidence Available",)), "为空": whole(Evidence_Available=""),
                                "只写无": whole(Evidence_Available="（无）"), "待补": whole(Evidence_Available="待补"),
                                "缺证": whole(Evidence_Available="缺证")}.items():
            with self.subTest(field="Evidence Available", reason=reason):
                self.refused(content, 5, "C1", "Evidence Available")
        self.refused(whole(repeat=("Evidence Available",)), 4, "C1", "Evidence Available")
        self.refused(whole(**{"Claim C2": CLAIMS[1]}), 4, "C1", "Claim C2")

    def test_v24_field_values(self) -> None:
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        bad = {
            "Source": (source() + " | 备注", " | ".join(source().split(" | ")[:5]), source(name=" "),
                       source(place=""), source(event=""), source(published="无"), source(checked=""),
                       source(event="2026-02-30"), source(published="12/02"), source(checked="20261202"),
                       source(event="2026-11"), source(published="2026-12-14", checked="2026-12-13"),
                       source(checked="2026-12-16"), source(state="checked"), source(state="Original"),
                       source(state=""), source(place="unknown"), source(checked="unknown"),
                       (NOTICE, source(event="2026-02-30", state="excerpt"))),
            "Confidence": ("High", "certain", "`high`", "medium，还要再查"),
            "Risk": ("A", "l", "LL"),
            "Counter Evidence": ("（无）", "未找到", "未找到。", "（未找到）", "未查", "未查，未找到", "没有找到", "待定"),
            "Conflict": ("unresolved", "author_decided", "unresolved：", "author_decided: 无", "None", "无", "没有冲突",
                         "Unresolved：两组口径不同", "none，暂时没有", "none。", "尚未解决 unresolved：两组口径不同",
                         "两组口径不同，还没定", "unresolved 两组口径不同", "Author_Decided：用第一组"),
        }
        for name, values in bad.items():
            for value in values:
                with self.subTest(field=name, value=value):
                    self.refused(whole(**{name: value}), 4, "C1", name)

    def test_v24_explained_and_unknown_values_are_accepted(self) -> None:
        cases = {
            "2026-12-a": dict(Counter_Evidence="未找到，查过公告全文和两篇转述。"),
            "2026-12-b": dict(Counter_Evidence="没有查，作者要求不上网，手里只有公告。"),
            "2026-12-c": dict(Source=source(event="unknown", published="unknown")),
            "2026-12-d": dict(Source=source(published=TODAY), Risk="🟢 L"),
            "2026-12-e": dict(Conflict="author_decided: 用公告的说法，转述只作背景"),
        }
        for slug, fields in cases.items():
            with self.subTest(fields=fields):
                self.accepted(slug, whole(**fields))

    def test_v24_other_list_marks_are_counted(self) -> None:
        """用 * 或 + 开头的字段同样计数。另写一行 none 不能盖过未解决的冲突，重复的结论也能认出。"""
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        for mark in ("*", "+", "  *", "-  ", "*\t"):
            split = f"{mark} **Conflict**: unresolved：两份材料说法不同\n".replace("\t ", "\t")
            none = "- **Conflict**: none\n"
            for pair in (none + split, split + none) if mark == "*" else (none + split,):
                content = whole().replace(none, pair, 1)
                with self.subTest(mark=mark):
                    self.refused(content, 4, "C1", "Conflict")
            with self.subTest(mark=mark, field="Claim"):
                extra = f"{mark} **Claim C2**: {CLAIMS[1]}\n- **Risk**: L\n".replace("\t ", "\t")
                self.refused(whole().replace("- **Risk**: L\n", extra, 1), 4, "C1", "Claim C2")
        for mark in ("*", "+"):
            content = REPORT.replace("- **", f"{mark} **")
            stated = f"{mark} **Verdict**: passed"
            with self.subTest(mark=mark, case="整份改用"):
                self.accepted(f"2026-12-mark-{'*+'.index(mark)}", content)
                self.assertEqual(content.count(stated), 1)
                self.refused(content.replace(stated, stated + "_with_high_risk"), 5)

    def test_v24_none_takes_no_continuation(self) -> None:
        """none 后面缩进续写的内容属于同一字段，不能当作没有冲突。其他字段照常可以写多行。"""
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        none = "- **Conflict**: none\n"
        for more in ("  两组口径不同，还没定", " 还没定", "\t还没定", "    还没定", "还没定", "\n  还没定", "  - 还没定",
                     "  - **说明**: 还没定", "    - **Conflict**: unresolved：还没定", "  > 还没定"):
            with self.subTest(more=more):
                self.refused(whole().replace(none, f"{none}{more}\n", 1), 4, "C1", "Conflict")
        last = whole().replace(none, "", 1).replace("- **Risk**: L\n", f"- **Risk**: L\n{none}  还没定\n", 1)
        self.refused(last, 4, "C1", "Conflict")
        decided = "- **Conflict**: author_decided：用公告的说法\n  转述只作背景\n"
        fine = {"同级条目": f"{none}- 另一条说明\n", "其他字段": f"{none}- **备注**: 复核过\n", "缩进的字段": f"{none}  - **Type**: fact\n",
                "空行后的正文": f"{none}\n另起一段说明。\n\n", "作者的决定": decided}
        for number, (case, text) in enumerate(fine.items()):
            with self.subTest(case=case):
                self.accepted(f"2026-12-more-{number}", whole().replace(none, text, 1))
        wrapped = whole(Counter_Evidence="未找到。\n  看过公告全文和两篇转述", Evidence_Available="公告第 2 条\n  的原话。")
        self.refused(wrapped, 4, "C1", "Counter Evidence")
        self.accepted("2026-12-wrapped", whole(Counter_Evidence="看过公告全文，\n  没有不同说法。",
                                               Evidence_Available="公告第 2 条\n  的原话。"))

    def test_v24_bare_not_found_counts_as_empty(self) -> None:
        """只说没找到，不管怎样修饰，都没有交代查过什么。写明范围或原因的照常通过。"""
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        for value in ("未找到反证。", "暂未找到", "暂未查到", "暂未找到反证。", "目前没有找到任何反证。", "没有反证", "暂无反例。",
                      "尚未发现相反的说法。", "未找到。没有反例。", "本次没有查反证。", "（暂未找到反证）", "没有找到不同说法，也没有反例。",
                      "查过，没有找到。", "经查未见反证。"):
            with self.subTest(value=value):
                self.refused(whole(Counter_Evidence=value), 4, "C1", "Counter Evidence")
        for number, value in enumerate((
                "未找到反证。查过公告全文。", "暂未找到，只看了作者给的公告。", "没有查，作者要求不上网。", "材料里没有，本次没有查。",
                "两篇转述里都没有相反的说法。", "没有反证，这是作者自己的感受。", "公告没有写例外情况。")):
            with self.subTest(value=value):
                self.accepted(f"2026-12-found-{number}", whole(Counter_Evidence=value))

    def test_v24_diagnosis_fields_outside_the_diagnosis_are_not_ignored(self) -> None:
        """证据卡里另写一个冲突，不能被诊断里的 none 盖过去。"""
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        content = REPORT.replace("### C1 — 要带的材料\n公告", "### C1 — 要带的材料\n- **Conflict**: unresolved：两份材料说法不同\n公告", 1)
        self.assertNotEqual(content, REPORT)
        self.refused(content, 4, "C1", "Evidence Available")


class LevelTests(ResearchCase):
    def test_v25_unread_originals_limit_confidence_and_risk(self) -> None:
        self.start(NEW)
        self.start(READY)
        self.research(READY)
        limited = {"excerpt": (EXCERPT,), "unavailable": (CLOSED,), "mixed": (EXCERPT, CLOSED),
                   "with-author": (EXCERPT, OWN)}
        for name, sources in limited.items():
            good = dict(Source=sources, Confidence="medium", Risk="M", Safer_Rewrite=SAFER)
            with self.subTest(sources=name, case="合格"):
                self.accepted(f"2026-12-{name}", whole(**good))
            for field, value in (("Confidence", "high"), ("Risk", "L"), ("Safer Rewrite", ""), ("Safer Rewrite", "无"),
                                 ("Safer Rewrite", "待定"), ("Safer Rewrite", "（待补）")):
                with self.subTest(sources=name, field=field, value=value):
                    self.refused(whole(**{**good, field.replace(" ", "_"): value}), 5, "C1", field)
            for change in ("drop", "repeat"):
                with self.subTest(sources=name, change=change):
                    self.refused(whole(**good, **{change: ("Safer Rewrite",)}), 5, "C1", "Safer Rewrite")

    def test_v25_originals_or_only_the_author_are_not_limited(self) -> None:
        for name, sources in {"original": (EXCERPT, CLOSED, NOTICE), "author": (OWN, OWN)}.items():
            for number, fields in enumerate(({}, dict(Safer_Rewrite=SAFER), dict(Safer_Rewrite="无"),
                                             dict(Confidence="medium", Risk="M"))):
                with self.subTest(sources=name, fields=fields):
                    self.accepted(f"2026-12-{name}-{number}", whole(Source=sources, **fields))


class DecisionTests(ResearchCase):
    """样例 A。同一个指标有两组口径不同的数据。"""

    A = ("甲渠道的退货率比乙渠道低。", "两个渠道都从 2026 年 10 月开始统计。")
    SOURCES = (source(name="甲渠道月报", place="表 2"), source(name="乙渠道月报", place="第 3 页"))
    SPLIT = "unresolved：甲按订单数统计，乙按金额统计"

    def pair(self, conflict: str, **fields) -> str:
        return report(entry({"C1": self.A[0]}, Source=self.SOURCES, Conflict=conflict, **fields),
                      entry({"C2": self.A[1]}, Source=self.SOURCES))

    def test_v26_conflict_waits_for_the_author(self) -> None:
        for slug in (NEW, READY):
            self.start(slug, *self.A)
        self.research(READY, self.pair("none"))
        self.refused(self.pair(self.SPLIT), 5, "C1", "冲突")
        risk = dict(verdict="passed_with_high_risk", high_risk_claims=["C1"], user_decision="accept")
        self.refused(self.pair(self.SPLIT, Risk="H"), 5, "C1", "冲突", **risk)
        self.refused(self.pair(self.SPLIT, Risk="H"), 5, "C1", "冲突",
                     **{**risk, "verdict": "needs_rework"})
        self.assertFalse(self.stage("research", NEW).exists())
        decided = self.pair("author_decided：只写甲渠道自己的变化，不比较两个渠道")
        self.accepted("2026-12-decided", decided, *self.A)
        self.assertIn("author_decided：只写甲渠道自己的变化", self.stage("research", "2026-12-decided").read_text("utf-8"))
        self.accepted("2026-12-risky", self.pair("none", Risk="H"), *self.A, **risk)

    def test_v26_changed_claim_needs_a_new_check(self) -> None:
        self.start(READY)
        self.research(READY)
        path = self.stage("research", READY)
        saved = path.read_bytes()
        self.discuss(READY, content=brief("第一次预约只带身份证就够了。", *CLAIMS[1:]), rerun=True)
        self.research(READY, code=9)
        for part in (READY, "C1", "主张"):
            self.assertIn(part, self.message)
        self.assertNotIn("C2", self.message)
        self.research(READY, action="revalidate", code=9)
        self.assertIn("C1", self.message)
        self.assertEqual(path.read_bytes(), saved)
        # C1 改回原意后，三条都沿用旧诊断。只改排版空白不算改了含义。
        self.discuss(READY, content=brief(CLAIMS[0], CLAIMS[1].replace("，", "，\n  "), CLAIMS[2]), rerun=True)
        self.research(READY, code=9)
        self.assertIn("C2", self.message)
        self.discuss(READY, content=brief(*CLAIMS[:2], CLAIMS[2].replace("在试行", " 在试行")), rerun=True)
        self.research(READY, code=9)
        self.discuss(READY, content=brief(*CLAIMS[:2], CLAIMS[2].replace("作者 12", "作者\n  12")), rerun=True)
        self.assertEqual(self.research(READY)["status"], "research_done")
        self.assertEqual(path.read_bytes(), saved)

    def test_v26_unchanged_claims_keep_their_diagnosis(self) -> None:
        """只引用 C2 的旧 02 不受 C1 改动影响。"""
        self.start(READY)
        content = report(entry({"C2": CLAIMS[1]}))
        self.research(READY, content)
        self.discuss(READY, content=brief("换成另一条主张。", *CLAIMS[1:]), rerun=True)
        self.assertEqual(self.research(READY, content)["status"], "research_done")
        self.assertEqual(self.stage("research", READY).read_bytes(), stamped(content).encode())

    def test_v26_old_report_is_still_readable_downstream(self) -> None:
        """旧 02 缺新字段时不拦大纲准备，再次提交或重验才检查。"""
        self.start(READY)
        self.research(READY)
        path = self.stage("research", READY)
        old = "## §1 Evidence Cards\n### C1 — 旧写法\n- **Evidence Available**: 公告原话。\n- **Risk**: L\n"
        article = self.folder(READY) / "ARTICLE.md"
        from hashlib import sha256
        digests = [sha256(text.encode()).hexdigest() for text in (REPORT, old)]
        article.write_bytes(article.read_bytes().replace(*(d.encode() for d in digests)))
        path.write_bytes(stamped(old).encode())
        self.assertEqual(self.prepare("outline", READY)["changed"], {})
        self.research(READY, old, code=4)
        self.research(READY, action="revalidate", code=4)


if __name__ == "__main__":
    unittest.main()
