"""R13 V11–V13。手改和被替换的旧稿都留快照，按序号取回，恢复走普通写稿提交。"""

from __future__ import annotations

import re
import signal
import unittest

from faults import pause
from flow import REDRAFT, RESEARCH, REVIEW, snapshot
from r13_flow import (DRAFT, FILES, HEAD, ONE, OUTLINE, REPAIR, S, S1, S2, S3, DraftCase, PartialCase, arguments, stamped)

FOLDER = f".zero/writing-history/{S}"
REWRITE = HEAD + S1 + "## §2. 对照\n整篇重写的第二节。\n\n" + S3
AGAIN = REWRITE.replace("整篇重写", "再次重写")
EDITED = S1.replace("九秒", "九秒整")


class HistoryCase(DraftCase):
    def history(self, number: int | None = None, *, code: int = 0) -> dict:
        extra = () if number is None else ("--number", str(number))
        return self.command("progress", "history", "--slug", S, *extra, code=code)

    def names(self) -> list[str]:
        """核对清单、文件和索引一致，返回去掉时间的快照名。"""
        listed = self.history()
        files = self.snapshots()
        self.assertEqual((listed["slug"], listed["count"], listed["missing"]), (S, len(files), []))
        self.assertEqual([f"{row['number']:02d}-{row['mode']}-{row['target']}" for row in listed["snapshots"]], list(files))
        self.assertEqual([row["number"] for row in listed["snapshots"]], list(range(1, len(files) + 1)))
        index = (self.root / FOLDER / "INDEX.md").read_text(encoding="utf-8")
        rows = re.findall(r"(?m)^\| (\d+) \| (\S+ \S+) \| (\w+) \| (\w+) \| [^|]* \| ([^|]*) \|$", index)
        self.assertEqual([(int(n), when, mode, target, summary) for n, when, mode, target, summary in reversed(rows)],
                         [(row["number"], row["when"], row["mode"], row["target"], row["summary"]) for row in listed["snapshots"]])
        for row, content in zip(listed["snapshots"], files.values()):
            self.assertNotIn("content", row)
            self.assertTrue(row["summary"])
            shown = self.history(row["number"])
            self.assertEqual(shown, {"slug": S, "snapshot": {**row, "content": content}})
        return list(files)

    def edit(self, old: str, new: str) -> str:
        """手改 04 并重验，返回改后的正文。"""
        edited = self.draft().replace(old, new)
        self.assertNotEqual(edited, self.draft())
        self.recheck(edited)
        self.assertEqual(self.draft(), edited)
        return edited


class SequenceTests(HistoryCase):
    def test_v11_every_version_can_be_found(self) -> None:
        self.assertEqual(self.history(), {"slug": S, "count": 0, "missing": [], "snapshots": []})
        self.save(DRAFT)
        self.assertEqual(self.names(), ["01-draft-full"])
        self.save(REPAIR, section="S2", mode="polish")
        self.assertEqual(self.names()[1:], ["02-polish-S2"])
        before = self.draft()
        self.save(REWRITE)
        self.assertEqual(self.names()[2:], ["03-kept-full", "04-draft-full"])
        self.assertEqual(self.history(3)["snapshot"]["content"], before)
        edited = self.edit(S1, EDITED)
        self.assertEqual(self.names()[4:], ["05-manual-full"])
        self.assertEqual(self.history(5)["snapshot"]["content"], edited)
        self.submit("outline", content=OUTLINE.replace("差值会波动", "差值可能波动"))
        self.submit("write", action="revalidate")
        self.assertEqual(len(self.names()), 5)
        self.save(AGAIN)
        self.assertEqual(self.names()[5:], ["06-draft-full"])
        self.assertFalse(self.save(AGAIN)["written"])
        self.assertEqual(len(self.names()), 6)
        content = self.history(1)["snapshot"]["content"]
        self.assertEqual(content, DRAFT)
        self.assertNotIn("szw-format", content)
        self.assertNotIn("diff_summary", content)

    def test_v11_research_snapshots_are_not_listed(self) -> None:
        self.save(DRAFT)
        self.submit("research", content=RESEARCH.replace("只有两次记录", "只有这两次记录"), updated_claims=["C1"])
        self.assertEqual(len(list((self.root / FOLDER).glob("research-01-*.md"))), 1)
        self.assertEqual(self.names(), ["01-draft-full"])

    def test_v11_rewriting_an_unfinished_or_expired_draft_keeps_it(self) -> None:
        self.save(ONE, partial=True)
        self.save(S2, section="S2")
        self.submit("outline", content=OUTLINE.replace("差值会波动", "差值可能波动"))
        before = self.draft()
        self.save(HEAD + REPAIR, partial=True)
        self.assertEqual(self.names(), ["01-draft-full", "02-draft-S2", "03-kept-full", "04-draft-full"])
        self.assertEqual(self.history(3)["snapshot"]["content"], before)

    def test_v11_an_expired_draft_that_no_longer_parses_is_kept_as_it_is(self) -> None:
        """大纲删去 S3 后，旧稿引用了未知的节，重写仍要放行并原样留下。"""
        self.save(DRAFT)
        self.save(REPAIR, section="S2")
        self.submit("outline", content=OUTLINE.partition("### §3.")[0])
        before = self.draft()
        self.save(HEAD + S1 + S2)
        self.assertEqual(self.names()[2:], ["03-kept-full", "04-draft-full"])
        self.assertEqual(self.history(3)["snapshot"]["content"], before)

    def test_v11_the_view_follows_the_usual_selection(self) -> None:
        self.save(DRAFT)
        self.assertEqual(self.command("progress", "history", cwd=self.article), self.history())
        self.assertEqual(self.command("progress", "history"), self.history())
        self.command("progress", "history", "--slug", "2026-12-unknown", code=9)
        self.expect("2026-12-unknown", "未登记")


class RestoreTests(HistoryCase):
    def test_v12_a_hand_edited_draft_and_an_old_section_come_back(self) -> None:
        self.save(DRAFT)
        self.save(REDRAFT, section="S2")
        edited = self.edit(S1, EDITED)
        self.save(REWRITE)
        self.save(REPAIR, section="S2")
        self.assertEqual(self.names(), ["01-draft-full", "02-draft-S2", "03-manual-full", "04-draft-full", "05-draft-S2"])
        current = self.draft()
        self.save(self.history(3)["snapshot"]["content"])
        self.assertEqual(self.draft(), edited)
        self.assertEqual(self.names()[5:], ["06-kept-full", "07-draft-full"])
        self.assertEqual(self.history(6)["snapshot"]["content"], current)
        self.save(self.history(5)["snapshot"]["content"], section="S2")
        self.save(self.history(2)["snapshot"]["content"], section="S2")
        self.assertEqual(self.draft(), edited)
        self.assertEqual(self.names()[7:], ["08-draft-S2", "09-draft-S2"])

    def test_v12_an_old_draft_with_other_sections_is_only_a_reference(self) -> None:
        self.save(DRAFT)
        self.submit("outline", content=OUTLINE.partition("### §3.")[0])
        self.save(self.history(1)["snapshot"]["content"], code=9, words=("S3",))

    def test_v12_invalid_numbers_and_views(self) -> None:
        self.save(DRAFT)
        for value in ("0", "00", "-1", "1.5", "x", "", " 1", "+1", "１", "2", "9" * 40):
            with self.subTest(value=value):
                self.command("progress", "history", "--slug", S, f"--number={value}", code=9)
                self.expect("--number")
        for args in (("--number", "1", "--number", "1"), ("--number", "-1"), ("--number",)):
            with self.subTest(args=args):
                self.command("progress", "history", "--slug", S, *args, code=9)
        for view in (("active",), ("completed",), ("validate",), ("article", "--slug", S), ("--slug", S), ()):
            with self.subTest(view=view):
                self.command("progress", *view, "--number", "1", code=9)
                self.expect("history", "--number")

    def test_v12_damaged_snapshots(self) -> None:
        self.save(DRAFT)
        self.save(REPAIR, section="S2")
        first, second = sorted((self.root / FOLDER).glob("[0-9]*.md"))
        saved = second.read_bytes()
        second.unlink()
        self.history(2, code=9)
        self.expect("2", "不存在")
        self.assertEqual(self.history(1)["snapshot"]["content"], DRAFT)
        listed = self.history()
        self.assertEqual((listed["count"], listed["missing"], len(listed["snapshots"])), (1, [2], 1))
        for data in (b"", b"\xff", stamped("只有正文。\n").encode(), saved.replace(b"target: S2", b"target: S3"),
                     saved.replace(b"mode: draft", b"mode: polish"), saved.replace(b"diff_summary", b"summary"),
                     saved.partition(b"-->")[0]):
            with self.subTest(data=data[:60]):
                second.write_bytes(data)
                for number in (2, None):
                    self.history(number, code=9)
                    self.expect(second.name)
                self.assertEqual(self.history(1)["snapshot"]["content"], DRAFT)
        second.unlink()
        second.symlink_to(first)
        self.history(2, code=9)
        second.unlink()
        second.write_bytes(saved)
        copy = second.with_name(second.name.replace("02-draft-S2", "2-polish-full"))
        copy.write_bytes(saved)
        for number in (1, 2, None):
            self.history(number, code=9)
            self.expect("重复")


class ComparisonTests(HistoryCase):
    def compare(self) -> dict:
        return self.prepare("review")["context"]["comparison"]

    def test_v13_hand_edits_stay_visible_after_rechecking(self) -> None:
        self.save(DRAFT)
        self.edit(S2, REPAIR)
        context = self.prepare("review")["context"]
        self.assertTrue(context["history"]["latest"].startswith("02-manual-full-"))
        found = context["comparison"]
        self.assertEqual((found["target"], found["skip_reason"]), ("full", None))
        self.assertIn("--- 01-draft-full-", found["diff"])
        self.assertIn("+第二次构建命中了缓存", found["diff"])
        for path in (self.root / FOLDER).glob("02-manual-*.md"):
            path.unlink()
        self.assertEqual(self.compare(), found)

    def test_v13_kept_snapshots_are_skipped_too(self) -> None:
        self.save(DRAFT)
        self.save(REPAIR, section="S2")
        self.save(REWRITE)
        self.edit(S1, EDITED)
        self.assertEqual(self.names()[2:], ["03-kept-full", "04-draft-full", "05-manual-full"])
        self.assertIn("--- 04-draft-full-", self.compare()["diff"])
        for path in (self.root / FOLDER).glob("*-draft-*.md"):
            path.unlink()
        self.assertEqual(self.compare(), {"skip_reason": "尚无写稿快照"})

    def test_v13_writing_the_same_text_twice_reviews_as_before(self) -> None:
        self.save(DRAFT)
        self.edit(S1, EDITED)
        self.submit("review", content=REVIEW)
        self.assertEqual(self.meta()["status"], "review_passed")
        self.assertEqual(self.names(), ["01-draft-full", "02-manual-full"])


class FaultTests(HistoryCase):
    def interrupted(self, args: tuple[str, ...], data: dict, *points: str) -> None:
        """每个边界各失败一次、中断一次，都回到提交前的全树。最后正常提交。"""
        before = snapshot(self.root)
        for point in points:
            with self.subTest(point=point):
                with pause(self.cli, self.root, *args, data=data, at=point) as worker:
                    self.assertNotEqual(snapshot(self.root), before)
                    self.check(worker.resume(fail=True), 11)
                self.assertEqual(snapshot(self.root), before)
                with pause(self.cli, self.root, *args, data=data, at=point) as worker:
                    self.check(worker.kill(), -signal.SIGKILL)
                self.command("progress", "history", "--slug", S, code=11)
                self.assertEqual(self.command("recover")["conflicts"], [])
                self.command("recover", "--apply", readonly=False)
                self.assertEqual(snapshot(self.root), before)
        self.command(*args, data=data, readonly=False)

    def test_v13_two_snapshots_are_saved_or_rolled_back_together(self) -> None:
        self.save(DRAFT)
        self.save(REPAIR, section="S2")
        args, data = self.request("write", content=REWRITE)
        self.interrupted(args, data, f"after:replace:articles/{S}/{FILES['write']}",
                         f"after:link:{FOLDER}/03-kept-full-*.md", f"before:link:{FOLDER}/04-draft-full-*.md",
                         f"after:link:{FOLDER}/04-draft-full-*.md", f"after:replace:{FOLDER}/INDEX.md", "before:commit")
        self.assertEqual(self.names()[2:], ["03-kept-full", "04-draft-full"])

    def test_v13_a_manual_snapshot_is_saved_or_rolled_back_with_the_record(self) -> None:
        self.save(DRAFT)
        path = self.article / FILES["write"]
        path.write_bytes(path.read_bytes().replace(S1.encode(), EDITED.encode()))
        args, data = self.request("write", action="revalidate")
        self.interrupted(args, data, f"after:replace:articles/{S}/ARTICLE.md", f"after:link:{FOLDER}/02-manual-full-*.md",
                         f"after:replace:{FOLDER}/INDEX.md", "before:commit")
        self.assertEqual(self.names(), ["01-draft-full", "02-manual-full"])


class GuardTests(HistoryCase):
    """flow 的写入范围检查本身也要能抓住多写的快照。"""

    def paths(self, *args: str, extra: tuple[str, ...]) -> None:
        folder = self.root / FOLDER
        self._check_paths(("commit", "write", "--slug", S, *args), {},
                          {self.state, folder, *(folder / f"{name}-2026-12-16T09-13.md" for name in extra)})

    def test_v11_extra_snapshots_would_be_caught(self) -> None:
        self.paths(extra=("03-kept-full", "04-draft-full"))
        self.paths("--action", "revalidate", extra=("03-manual-full",))
        self.paths("--section", "S2", extra=("03-draft-S2",))
        for args, extra in (((), ("03-kept-full", "04-kept-full")), ((), ("03-manual-full",)), ((), ("03-kept-S2",)),
                            (("--section", "S2"), ("03-kept-full",)), (("--section", "S2"), ("03-manual-full",)),
                            (("--action", "revalidate"), ("03-manual-full", "04-manual-full")),
                            (("--action", "revalidate"), ("03-kept-full",)),
                            (("--action", "revalidate"), ("03-draft-full",)),
                            (("--action", "revalidate"), ("03-manual-S1",))):
            with self.subTest(args=args, extra=extra), self.assertRaises(AssertionError):
                self.paths(*args, extra=extra)


class ImportedTests(PartialCase):
    def test_v12_an_old_imported_draft_is_checked_like_any_other(self) -> None:
        """取回的旧稿也要符合当前记录的衔接改动。"""
        bridge = {"before": "上面说的三样东西都带了。", "after": "上面说的两样东西都带了。"}
        first = self.whole()
        self.save(first)
        self.save(first.replace(*bridge.values()), bridges=[bridge], confirmed=True)
        old = self.command("progress", "history", "--slug", S, "--number", "1")["snapshot"]["content"]
        self.assertEqual(old, first)
        self.save(old, code=9, words=("S4",))
        self.save(old, bridges=[], confirmed=True)
        self.assertEqual(self.draft(), first)


if __name__ == "__main__":
    unittest.main()
