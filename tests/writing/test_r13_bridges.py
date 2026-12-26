"""R13 V09、V10。衔接改动逐处声明，经作者确认后记入 ARTICLE.md，以后按原稿加改动比较。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unittest

from flow import BRIEF
from output_fixture import body_digest, stamped
from r13_flow import DRAFT, FILES, S, DraftCase, PartialCase, fields

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/write/szw_core"))
try:
    import column
    from common import Problem
finally:
    sys.path.pop(0)

THREE = {"before": "上面说的三样东西", "after": "上面说的两份材料"}
LEAD = {"before": "带哪三样", "after": "带哪两份"}
SPLITS = ("\n", "\r", "\t", "\x0b", "\x0c", "\x1c", "\x85", "\u2028", "\u2029")


def swapped(text: str, *bridges: dict) -> str:
    for bridge in bridges:
        assert text.count(bridge["before"]) == 1, bridge
        text = text.replace(bridge["before"], bridge["after"])
    return text


class AcceptedTests(PartialCase):
    def recorded(self, *bridges: dict) -> None:
        self.assertEqual(self.meta()["bridges"], list(bridges))
        prepared = self.prepare("write")
        self.assertEqual(prepared["article"]["bridges"], list(bridges))
        given = json.dumps(prepared["artifacts"]["original_draft"], ensure_ascii=False)
        for bridge in (THREE, LEAD):
            self.assertEqual(bridge["after"] in given, bridge in bridges)
            self.assertEqual(bridge["before"] in given, bridge not in bridges)

    def test_v09_declared_changes_are_kept_for_later(self) -> None:
        parts = self.composed()
        plain = "".join(parts.values())
        fixed = {key: value for key, value in self.meta().items() if key in (
            "slug", "title", "approach", "edit_scope", "original_source", "original_sha256", "created_at", "type")}
        changed = swapped(plain, THREE, LEAD)
        self.save(changed, code=9, words=("文首", LEAD["before"]))
        self.assertEqual(self.save(changed, bridges=[THREE, LEAD], confirmed=True)["status"], "draft_done")
        self.assertEqual(self.draft(), changed)
        self.recorded(THREE, LEAD)
        # 以后的提交沿用记录，改回原句反而不符。
        self.save(plain, code=9, words=("文首", LEAD["after"], LEAD["before"]))
        self.save(parts["S2"].replace("确认单", "预约单"), section="S2", mode="polish")
        self.recorded(THREE, LEAD)
        self.save(parts["S4"], section="S4", code=9, words=("S4", THREE["after"]))
        # 整份替换：只声明一条，另一条的正文须还原。
        self.save(swapped(plain, THREE, LEAD), bridges=[THREE], confirmed=True, code=9, words=("文首",))
        self.save(swapped(plain, THREE), bridges=[THREE], confirmed=True)
        self.recorded(THREE)
        self.assertIn(json.dumps([THREE, LEAD], ensure_ascii=False),
                      (self.article / "ARTICLE.md").read_text(encoding="utf-8").splitlines()[-1])
        self.save(plain, bridges=[], confirmed=True)
        self.recorded()
        self.assertEqual({key: self.meta()[key] for key in fixed}, fixed)

    def test_v09_sections_and_rechecks_can_declare(self) -> None:
        parts = self.composed()
        self.save("".join(parts.values()))
        self.save(swapped(parts["S4"], THREE), section="S4", bridges=[THREE], confirmed=True)
        self.recorded(THREE)
        text = swapped(self.draft(), LEAD)
        self.recheck(text, code=9, words=("文首", LEAD["before"]))
        result = self.recheck(text, bridges=[THREE, LEAD])
        self.assertEqual((result["status"], result["changed"]), ("draft_done", {}))
        self.recorded(THREE, LEAD)
        self.recheck(text, bridges=[THREE], code=9)
        self.recorded(THREE, LEAD)

    def test_v09_the_first_section_brings_the_declared_preface(self) -> None:
        parts = self.composed()
        self.save(parts["S3"], section="S3", bridges=[LEAD, THREE], confirmed=True)
        self.assertEqual(self.draft(), swapped(parts[""], LEAD) + parts["S3"])
        self.recorded(LEAD, THREE)
        self.save(parts["S4"], section="S4", code=9, words=("S4",))
        self.save(swapped(parts["S4"], THREE), section="S4")

    def test_v09_only_the_record_changes_when_the_text_does_not(self) -> None:
        """改动在还没写的节里，正文不变也要更新记录，不留快照。"""
        parts = self.composed()
        text = parts[""] + parts["S1"]
        self.save(text, partial=True)
        before = self.snapshots()
        result = self.save(text, partial=True, bridges=[THREE], confirmed=True)
        self.assertEqual((result["written"], result["status"]), (True, "drafting"))
        self.recorded(THREE)
        self.assertEqual(self.snapshots(), before)
        self.assertFalse(self.save(text, partial=True, bridges=[THREE], confirmed=True)["written"])

    def test_v10_changing_the_scope_clears_the_record(self) -> None:
        for fields in ({"edit_scope": ["费用"]}, {"approach": "keep_stance"}):
            with self.subTest(fields=fields):
                self.save(swapped(self.whole(), THREE), bridges=[THREE], confirmed=True)
                stages = self.meta()["stages"]
                self.submit("discuss", content=BRIEF)
                self.assertEqual(self.meta()["bridges"], [THREE])
                result = self.submit("discuss", **fields)
                self.assertEqual((result["status"], result["stale"]), ("brief_done", ["research", "outline", "write"]))
                self.assertEqual((self.meta()["bridges"], self.meta()["stages"]), ([], stages))
                log = (self.article / "ARTICLE.md").read_text(encoding="utf-8").splitlines()[-1]
                self.assertIn(f"bridges {json.dumps([THREE], ensure_ascii=False)} -> none", log)
                self.assertNotIn(THREE["after"], json.dumps(self.detail()["article"], ensure_ascii=False))
                if "edit_scope" in fields:
                    self.submit("discuss", edit_scope=list(self.SCOPE))
                    self.submit("research")
                    self.submit("outline", content=self.MAPPED)
                    (self.article / FILES["write"]).unlink()


class ChainTests(PartialCase):
    TEXT = "先想好三样。\n# 总题\n带上两样。\n## 尾声\n旧。\n"
    SCOPE = ("尾声",)
    MAPPED = fields(1, "总题", "总题 | keep") + fields(2, "尾声", "尾声 | edit")
    CHAIN = [{"before": "三样", "after": "两样"}, {"before": "两样", "after": "几样"}]

    def test_v09_changes_apply_to_the_original_not_to_each_other(self) -> None:
        for chain in (self.CHAIN, self.CHAIN[::-1]):
            for first, second, code in (("几样", "几样", 9), ("三样", "几样", 9), ("两样", "两样", 9), ("两样", "几样", 0)):
                with self.subTest(first=first, second=second, chain=chain):
                    (self.article / FILES["write"]).unlink(missing_ok=True)
                    self.save(f"先想好{first}。\n## §1. 总题\n### 总题\n带上{second}。\n## §2. 尾声\n新。\n", code=code,
                              bridges=chain, confirmed=True)


class RefusedTests(PartialCase):
    def setUp(self) -> None:
        super().setUp()
        self.full = self.whole()

    def refuse(self, code: int, bridges: object, *words: str, content: str | None = None, **changes) -> None:
        with self.subTest(bridges=bridges, **changes):
            self.save(content or self.full, code=code, words=words, **{"bridges": bridges, "confirmed": True, **changes})
            self.assertNotIn("元数据", self.message)

    def test_v10_types_and_values(self) -> None:
        for value in ({}, "三样", None, 1, True, ["三样"], [None], [{}], [{"before": "三样东西"}], [{"after": "两份"}],
                      [{**THREE, "note": "多余"}], [{**THREE, "after": 2}], [{**THREE, "before": None}],
                      [{**THREE, "before": ""}], [{**THREE, "after": ""}], [{**THREE, "after": "  "}],
                      [{**THREE, "after": THREE["before"]}]):
            self.refuse(4, value, "bridges")
        for split in SPLITS:
            self.refuse(4, [{**THREE, "after": f"上面{split}两份"}], "bridges")
            self.refuse(4, [{**THREE, "before": f"上面{split}三样"}], "bridges")

    def test_v10_places(self) -> None:
        for before, after, *words in (
            ("没有这句话", "改成别的", "没有这句话"), ("示例", "例子", "示例"), ("一", "二", "多次"),
            ("办证记", "取证记", "标题"), ("### 办证记", "办证记", "标题"), ("围栏里的", "代码里的", "围栏"),
            ("```md", "```", "围栏"), ("旧的申请表", "新的申请表", "修改范围"), ("都不清楚。", "都清楚。", "修改范围"),
            ("旧的背景。", "### 背景", "标题"), ("旧的背景。", "## §3. 背景", "标题"), ("旧的背景。", "```", "围栏"),
            ("旧的背景。", "~~~", "围栏"), ("旧的背景。", "#", "标题"),
        ):
            self.refuse(9, [{"before": before, "after": after}], *words)
        self.refuse(9, [{"before": "上面说的三样", "after": "上面说的两份"}, {"before": "三样东西", "after": "两份材料"}], "重叠")
        self.refuse(9, [THREE, THREE], "重叠")

    def test_v10_adjacent_changes_do_not_overlap(self) -> None:
        pair = [{"before": "三样东西", "after": "两份材料"}, {"before": "上面说的", "after": "前面写的"}]
        self.save(self.full.replace("上面说的三样东西", "前面写的两份材料"), bridges=pair, confirmed=True)

    def test_v10_the_text_must_match_the_declaration(self) -> None:
        self.refuse(9, [THREE], "S4", THREE["after"], "bridges")
        self.refuse(9, [THREE], "S1", "旧的背境", content=swapped(self.full, THREE).replace("旧的背景", "旧的背境"))

    def test_v10_confirmation_is_required(self) -> None:
        for bridges, content in (([THREE], swapped(self.full, THREE)), ([], self.full)):
            for confirmed in (False, None, "yes", 1):
                self.refuse(9, bridges, "确认", content=content, confirmed=confirmed)

    def test_v10_other_stages_do_not_accept_the_field(self) -> None:
        for stage in ("discuss", "research", "outline"):
            for bridges in ([THREE], "三样"):
                with self.subTest(stage=stage, bridges=bridges):
                    self.submit(stage, bridges=bridges, code=9)
                    self.expect("bridges")
        self.save(self.full)
        self.submit("review", bridges=[THREE], confirmed=True, code=9)
        self.expect("bridges")


class MetadataTests(PartialCase):
    def test_v10_only_writing_may_change_the_field(self) -> None:
        self.save(swapped(self.whole(), THREE), bridges=[THREE], confirmed=True)
        path = self.article / "ARTICLE.md"
        data = path.read_bytes()
        updated = column.update_article(data, {"bridges": [LEAD]}, bridging=True)
        self.assertEqual(column.parse_article(updated)["bridges"], [LEAD])
        self.assertEqual(column.update_article(updated, {"bridges": [THREE]}, bridging=True), data)
        self.assertEqual(column.parse_article(column.update_article(data, {"bridges": []}, reframing=True))["bridges"], [])
        for changes, options in (({"bridges": [LEAD]}, {}), ({"bridges": []}, {}), ({"bridges": [LEAD]}, {"reframing": True}),
                                 ({"bridges": [{"before": "一"}]}, {"bridging": True}),
                                 ({"approach": "keep_stance", "edit_scope": None}, {"reframing": True})):
            with self.subTest(changes=changes, options=options), self.assertRaises(Problem) as caught:
                column.update_article(data, changes, **options)
            self.assertEqual(caught.exception.code, 9)
        path.write_bytes(data.replace(b'"after"', b'"note"'))
        self.command("progress", "article", "--slug", S, code=9)
        self.expect("bridges")
        path.write_bytes(data)


class OrdinaryTests(DraftCase):
    def test_v10_ordinary_articles_do_not_accept_the_field(self) -> None:
        for bridges in ([THREE], []):
            self.save(DRAFT, bridges=bridges, confirmed=True, code=9, words=("bridges", "局部修改"))
        self.save(DRAFT)
        self.submit("write", action="revalidate", bridges=[THREE], code=9)
        self.expect("bridges", "局部修改")


class OlderOutlineTests(PartialCase):
    """升级前确认的 03 没有 Original。"""

    def test_v10_an_outline_without_titles_cannot_place_changes(self) -> None:
        self.save(self.whole())
        path, article = self.article / FILES["outline"], self.article / "ARTICLE.md"
        old = body_digest(path.read_bytes())
        older = re.sub(r"(?m)^- \*\*Original\*\*.*\n", "", self.MAPPED)
        for title in ("### §1. 开场\n", "### §4. 其余\n"):
            older = older.replace(title, title + "- **Core claim**：C1\n")
        path.write_text(stamped(older), encoding="utf-8")
        article.write_text(article.read_text(encoding="utf-8").replace(old, body_digest(path.read_bytes())), encoding="utf-8")
        prepared = self.prepare("write")
        self.assertNotIn("original_draft", prepared["artifacts"])
        text = self.draft()
        self.save(text.replace("旧的背景", "改过的背景"), mode="polish")
        self.save(text, bridges=[THREE], confirmed=True, code=9, words=("Original", f"/szw-outline {S}"))


if __name__ == "__main__":
    unittest.main()
