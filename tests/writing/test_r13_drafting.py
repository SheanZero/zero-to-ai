"""R13 V01–V03。未写完的 04 可以保存和接续，写齐后自动完成，其他状态不接受缺节。"""

from __future__ import annotations

import json
import unittest

from flow import BRIEF, FAILED, RESEARCH
from r08_flow import advise
from r13_flow import (DRAFT, FILES, FOURTH, HEAD, ONE, OUTLINE, REPAIR, S, S1, S2, S3, S4, DraftCase, arguments)

ALONE = OUTLINE.partition("### §2.")[0]
NEXT = f"/szw-write {S}"


class ProgressTests(DraftCase):
    def everywhere(self, status: str, written: list[str], missing: list[str], action: str, result: dict) -> None:
        """提交结果、三种查询、准备、索引和元数据的说法一致。"""
        self.assertEqual((result["status"], result["next_action"], result["changed"]), (status, action, {}))
        detail = self.detail()
        prepared = self.prepare("write")
        for found in (detail, self.command("help", "--next"), self.command("help", "--next", "--slug", S), prepared,
                      self.command("progress", "active")["articles"][0]):
            self.assertEqual((found["status"], found["next_action"]), (status, action))
        for found in (detail, prepared):
            self.assertEqual((found["artifacts"]["sections_written"], found["artifacts"]["sections_missing"]),
                             (written, missing))
        self.assertEqual(self.meta()["status"], status)
        row, = [line for line in self.state.read_text(encoding="utf-8").splitlines() if line.startswith(f"| {S} |")]
        self.assertIn(f"| {status} |", row)
        self.assertTrue(row.endswith(f"| {action} |"), row)
        self.assertTrue(self.command("progress", "validate")["valid"])

    def modes(self, **expected: str) -> None:
        """键为 full 或节号，值为应得的方式建议。"""
        for name, mode in expected.items():
            with self.subTest(scope=name):
                context = self.prepare("write", section=None if name == "full" else name)["context"]
                self.assertEqual(context["mode_recommendation"], mode)

    def test_v01_sections_are_saved_one_by_one(self) -> None:
        artifacts = self.prepare("write")["artifacts"]
        self.assertEqual((artifacts["sections_written"], artifacts["sections_missing"]), ([], ["S1", "S2", "S3"]))
        self.modes(full="both", S2="both")
        result = self.save(ONE, partial=True)
        self.everywhere("drafting", ["S1"], ["S2", "S3"], f"{NEXT} S2", result)
        self.assertEqual(self.draft(), ONE)
        self.modes(full="both", S1="polish", S2="both")
        named = advise("polish", self.detail(), "S1")
        self.assertEqual(named, f"{NEXT} S1 --mode polish")
        self.prepare("write", section=named.split()[2])
        for section in ("S2", None):
            self.assertEqual(advise("polish", self.detail(), section), f"{NEXT} S2")
        result = self.save(S3, section="S3")
        self.everywhere("drafting", ["S1", "S3"], ["S2"], f"{NEXT} S2", result)
        self.modes(full="both", S1="polish", S2="both", S3="polish")
        result = self.save(S2, section="S2")
        self.everywhere("draft_done", ["S1", "S2", "S3"], [], f"/szw-review {S}", result)
        self.assertEqual(self.draft(), HEAD + S1 + S2 + S3)
        self.modes(full="polish", S2="polish")
        self.assertEqual(list(self.snapshots()), ["01-draft-full", "02-draft-S3", "03-draft-S2"])
        self.assertEqual(self.submit("review")["status"], "review_passed")

    def test_v01_a_complete_partial_is_done_at_once(self) -> None:
        result = self.save(DRAFT, partial=True)
        self.everywhere("draft_done", ["S1", "S2", "S3"], [], f"/szw-review {S}", result)

    def test_v01_an_outline_with_one_section_is_done_at_once(self) -> None:
        self.submit("outline", content=ALONE)
        self.everywhere("draft_done", ["S1"], [], f"/szw-review {S}", self.save(S1, section="S1"))

    def test_v01_progress_is_unknown_without_a_valid_outline_or_draft(self) -> None:
        self.save(ONE, partial=True)
        self.submit("outline", content=OUTLINE + FOURTH)
        for found in (self.detail(), self.prepare("write")):
            self.assertEqual((found["artifacts"]["sections_written"], found["artifacts"]["sections_missing"]), (None, None))
        self.modes(full="both")
        self.submit("discuss", content=BRIEF.replace("四秒", "五秒"))
        artifacts = self.detail()["artifacts"]
        self.assertEqual((artifacts["sections_written"], artifacts["sections_missing"]), (None, None))

    def test_v01_ambiguous_articles_are_listed_without_opening_the_draft(self) -> None:
        self.save(ONE, partial=True)
        other = "2026-12-another"
        self.command("new", "--slug", other, "--type", "build-notes", "--title", "另一篇", readonly=False)
        path = self.article / FILES["write"]
        saved = path.read_bytes()
        path.write_bytes(b"\xff")
        self.command("progress", "article", code=9)
        self.expect(f"/szw-progress {S}", "drafting", other)
        self.assertNotIn(f"{NEXT}", self.message)
        path.write_bytes(saved)


class RefusalTests(DraftCase):
    def test_v02_invalid_requests(self) -> None:
        self.save(ONE, code=9, words=("S2、S3", "partial"))
        for changes in ({"partial": False}, {"partial": "yes"}, {"partial": True, "advance_status_to": "draft_done"}):
            with self.subTest(changes=changes):
                self.save(ONE, code=4, words=("partial",), **changes)
        self.save(S1, section="S1", partial=True, code=4, words=("partial",))
        self.save("", partial=True, code=4)
        self.save(HEAD, partial=True, code=9, words=("04-draft.md", "一节"))
        self.save(HEAD + "## §1. 计时\n\n" + S2, partial=True, code=9, words=("S1",))
        self.save(ONE + "## §9. 多出\n正文。\n", partial=True, code=9, words=("S9",))
        self.save(S1, section="S1", advance_status_to="draft_done", code=9, words=("S2、S3", "advance_status_to"))
        for stage, fields in (("discuss", {"content": BRIEF}), ("research", {}), ("outline", {})):
            with self.subTest(stage=stage):
                self.submit(stage, partial=True, code=9, **fields)
                self.expect("partial")
        self.assertFalse((self.article / FILES["write"]).exists())
        self.save(ONE, partial=True)
        self.submit("write", action="revalidate", partial=True, code=9)
        self.expect("partial")

    def test_v02_finished_drafts_never_lose_a_section(self) -> None:
        self.save(DRAFT)
        lost = DRAFT.replace(S2, "")
        for status in ("draft_done", "review_failed", "review_passed"):
            with self.subTest(status=status):
                if status == "review_failed":
                    self.submit("review", content=FAILED, verdict=status, style_candidates=[])
                if status == "review_passed":
                    self.submit("review")
                self.assertEqual(self.meta()["status"], status)
                self.save(lost, partial=True, code=9, words=("S2", status))
                self.save(lost, code=9, words=("S2",))
                self.recheck(lost, code=9, words=("S2", status))
        path = self.article / FILES["write"]
        path.unlink()
        self.refuse_prepare("S2", section="S1")

    def test_v02_fewer_sections_are_allowed_while_drafting(self) -> None:
        self.save(HEAD + S1 + S2, partial=True)
        result = self.save(HEAD + REPAIR, partial=True)
        self.assertEqual((result["status"], result["next_action"]), ("drafting", f"{NEXT} S1"))
        self.assertEqual(self.draft(), HEAD + REPAIR)
        self.assertIn(HEAD + S1 + S2, self.snapshots().values())


class ContinueTests(DraftCase):
    def test_v03_an_unfinished_draft_cannot_be_reviewed(self) -> None:
        self.save(ONE, partial=True)
        self.refuse_prepare("S2、S3", f"{NEXT} S2", stage="review")
        self.command(*arguments("review"), data={"version": "0" * 64, "content": "x", "verdict": "review_passed"}, code=10)
        self.command(*arguments("review"), code=9, data={"version": self.issue("review"), "content": "## §1 Phase 1\n无。\n",
                                                         "verdict": "review_passed"})
        self.expect("S2、S3")

    def test_v03_hand_edits_are_checked_before_going_on(self) -> None:
        self.save(ONE, partial=True)
        path = self.article / FILES["write"]
        edited = path.read_bytes().replace("九秒".encode(), "九秒整".encode())
        path.write_bytes(edited)
        self.assertEqual(self.detail()["next_action"], f"prepare write --slug {S} --action revalidate")
        self.save(S2, section="S2", code=9, words=("手改",))
        result = self.submit("write", action="revalidate")
        self.assertEqual((result["status"], result["next_action"]), ("drafting", f"{NEXT} S2"))
        self.assertEqual(path.read_bytes(), edited)
        self.save(S2, section="S2")
        self.assertEqual(self.draft(), ONE.replace("九秒", "九秒整") + S2)

    def test_v03_upstream_changes_expire_the_unfinished_draft(self) -> None:
        for stage, content in (("research", RESEARCH.replace("只有两次记录", "只有这两次记录")),
                               ("outline", OUTLINE.replace("差值会波动", "差值可能波动"))):
            with self.subTest(stage=stage):
                self.submit("outline", content=OUTLINE)
                self.save(ONE, partial=True)
                self.submit(stage, content=content, **({"updated_claims": ["C1"]} if stage == "research" else {}))
                if stage == "research":
                    self.submit("outline")
                self.assertEqual(self.detail()["next_action"], NEXT)
                for section in ("S1", "S2"):
                    self.refuse_prepare("过期", section=section)
                result = self.save(HEAD + S2, partial=True)
                self.assertEqual((result["status"], result["next_action"]), ("drafting", f"{NEXT} S1"))
                self.submit("research", content=RESEARCH, updated_claims=["C1"])

    def test_v03_an_expired_unfinished_draft_can_be_rechecked(self) -> None:
        self.save(ONE, partial=True)
        self.submit("outline", content=OUTLINE.replace("差值会波动", "差值可能波动"))
        result = self.submit("write", action="revalidate")
        self.assertEqual((result["status"], result["next_action"]), ("drafting", f"{NEXT} S2"))
        self.assertEqual(self.save(S2, section="S2")["next_action"], f"{NEXT} S3")

    def test_v03_a_new_outline_section_reopens_the_draft(self) -> None:
        self.save(DRAFT)
        self.submit("review", content=FAILED, verdict="review_failed", style_candidates=[])
        self.submit("outline", content=OUTLINE + FOURTH)
        result = self.submit("write", action="revalidate")
        self.assertEqual((result["status"], result["next_action"], result["stale"]), ("drafting", f"{NEXT} S4", ["review"]))
        self.assertEqual(self.detail()["next_action"], f"{NEXT} S4")
        self.assertEqual(self.draft(), DRAFT)
        result = self.save(S4, section="S4")
        self.assertEqual((result["status"], result["next_action"]), ("draft_done", f"/szw-review {S}"))
        self.assertLess(self.draft().index("## §4."), self.draft().index("## 附录"))

    def test_v03_hand_written_rest_completes_the_draft(self) -> None:
        self.save(ONE, partial=True)
        self.assertEqual(self.recheck(DRAFT)["status"], "draft_done")

    def test_v03_a_lost_unfinished_draft_starts_again(self) -> None:
        self.save(ONE, partial=True)
        (self.article / FILES["write"]).unlink()
        self.assertEqual(self.save(S2, section="S2")["next_action"], f"{NEXT} S1")
        self.assertEqual(self.draft(), S2)

    def test_v03_an_unfinished_draft_can_be_abandoned(self) -> None:
        self.save(ONE, partial=True)
        self.submit("discuss", action="abort")
        self.assertFalse(self.article.exists())
        self.assertTrue((self.root / "articles/archived" / S / FILES["write"]).is_file())
        self.assertIn("status: archived", (self.root / "articles/archived" / S / "ARTICLE.md").read_text(encoding="utf-8"))

    def test_v03_the_same_unfinished_draft_is_not_saved_twice(self) -> None:
        self.save(ONE, partial=True)
        self.assertFalse(self.save(ONE, partial=True)["written"])
        self.assertEqual(json.dumps(self.meta()["stale"]), "[]")


if __name__ == "__main__":
    unittest.main()
