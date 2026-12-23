"""R11 V28–V30。更新 02 须声明主张编号，未声明的段落逐字保留，旧报告在同一事务里留快照。"""

from __future__ import annotations

import signal
import unittest

from faults import pause
from flow import DRAFT, FILES
from flow import OUTLINE as BUILD_OUTLINE
from r11_flow import CLAIMS, OWN, READY, REPORT, ResearchCase, brief, entry, report, snapshot, stamped

PLACE = "办事大厅公告 https://hall.example.org/notice/20261110 | 第"
OUTLINE = (BUILD_OUTLINE.replace("作者的构建记录 | 用时两行", f"{PLACE} 2 条")
           .replace("作者的构建记录 | 缓存两行", f"{PLACE} 1 条"))
HISTORY = f".zero/writing-history/{READY}"
NAME = r"research-{:02d}-\d{{4}}-\d\d-\d\dT\d\d-\d\d\.md"
FIRST = (REPORT.replace("公告第 2 条写明「首次预约请准备", "更新版公告第 2 条仍写明「首次预约请准备")
         .replace("公告第 2 条的原话。", "更新版公告第 2 条的原话。"))
BY_ID = {cid: [part for part in REPORT.split("### ") if part.startswith(cid)] for cid in ("C1", "C2", "C3")}


class UpdateCase(ResearchCase):
    def setUp(self) -> None:
        super().setUp()
        self.start(READY)
        self.research(READY)
        self.path = self.stage("research", READY)

    def kept(self) -> list[str]:
        """历史目录里的查证快照，按名字排序。"""
        folder = self.root / HISTORY
        return sorted(p.name for p in folder.iterdir() if p.name.startswith("research-")) if folder.exists() else []

    def update(self, content: str, claims: list[str] | None, *, code: int = 0, **changes) -> dict:
        extra = {} if claims is None else {"updated_claims": claims}
        return self.research(READY, content, code=code, **extra, **changes)

    def refused(self, content: str, claims: list[str], code: int, *phrases: str, absent: tuple[str, ...] = ()) -> None:
        self.update(content, claims, code=code)
        for phrase in (READY, *phrases):
            self.assertIn(phrase, self.message)
        for phrase in absent:
            self.assertNotIn(phrase, self.message)


class ProtectionTests(UpdateCase):
    def test_v28_only_the_declared_claim_changes(self) -> None:
        self.assertNotEqual(FIRST, REPORT)
        before = self.tree()
        result = self.update(FIRST, ["C1"])
        self.assertEqual((result["status"], result["written"]), ("research_done", True))
        text = self.path.read_bytes().decode()
        self.assertEqual(text, stamped(FIRST))
        for cid in ("C2", "C3"):
            self.assertEqual([part for part in text.split("### ") if part.startswith(cid)], BY_ID[cid])
        snapshot_name, = self.kept()
        self.assertRegex(snapshot_name, "^" + NAME.format(1) + "$")
        self.assertEqual((self.root / HISTORY / snapshot_name).read_bytes(), stamped(REPORT).encode())
        # 同一天、状态不变，索引行也不变。
        self.assertEqual(self.changed(before), {
            f"articles/{READY}/ARTICLE.md", f"articles/{READY}/{FILES['research']}", HISTORY,
            f"{HISTORY}/{snapshot_name}"})

    def test_v28_undeclared_passages_must_stay_identical(self) -> None:
        evidence, diagnosis = BY_ID["C2"]
        cases = {
            "证据段": FIRST.replace("公告第 1 条写明只在部分窗口试行", "公告写明只在部分窗口试行"),
            "诊断段": FIRST.replace("12 月 3 日的帖子说所有人都受影响，只转发公告，没有给出数据。", "有帖子不同意。"),
            "证据段标题": FIRST.replace("### " + evidence, "### " + evidence.replace("试行范围", "范围")),
            "诊断段标题": FIRST.replace("### " + diagnosis, "### " + diagnosis.replace("试行范围", "范围")),
            "整条删去": FIRST.replace("### " + evidence, "").replace("### " + diagnosis, ""),
            "只删证据段": FIRST.replace("### " + evidence, ""),
            "行尾空格": FIRST.replace("其余窗口照常现场取号。\n### C3", "其余窗口照常现场取号。  \n### C3"),
            "换行符": FIRST.replace("### " + evidence, "### " + evidence.replace("\n", "\r\n")),
        }
        for reason, content in cases.items():
            with self.subTest(reason=reason):
                self.assertNotEqual(content, FIRST)
                self.refused(content, ["C1"], 9, "C2", "updated_claims", absent=("C1", "C3"))
        self.refused(FIRST, [], 9, "C1", absent=("C2", "C3"))
        self.refused(cases["诊断段"], ["C3"], 9, "C1", "C2", absent=("C3",))
        self.assertEqual(self.kept(), [])

    def test_v28_summary_text_and_trailing_blank_lines_are_free(self) -> None:
        content = ("# 说明\n本次只改汇总。\n\n" + REPORT.replace("### C3 — 等候时间\n作者", "\n \n### C3 — 等候时间\n作者")
                   + "- **说明**：三条都可以进大纲。\n")
        self.update(content, [])
        self.assertEqual(self.path.read_bytes(), stamped(content).encode())
        self.assertEqual(len(self.kept()), 1)
        # 最后一段在文末，有没有结尾换行都算同一段。
        tail = REPORT.partition("\n## §3")[0]
        self.update(tail, [])
        self.update(tail.rstrip("\n"), [])
        self.assertEqual(len(self.kept()), 3)

    def test_v28_combined_passage_needs_every_claim(self) -> None:
        pair = report(entry({"C1": CLAIMS[0], "C2": CLAIMS[1]}), entry({"C3": CLAIMS[2]}, Source=OWN))
        self.update(pair, ["C1", "C2", "C3"])
        changed = pair.replace("公告第 2 条的原话。", "公告第 1 条和第 2 条的原话。", 1)
        self.refused(changed, ["C1"], 9, "C2", absent=("C3",))
        split = report(entry({"C1": CLAIMS[0]}), entry({"C2": CLAIMS[1]}), entry({"C3": CLAIMS[2]}, Source=OWN))
        self.refused(split, ["C1"], 9, "C2", absent=("C3",))
        self.update(changed, ["C1", "C2"])
        self.update(split, ["C2", "C1"])

    def test_v28_new_claims_are_declared_too(self) -> None:
        extra = "首次预约须本人到场。"
        self.discuss(READY, content=brief(*CLAIMS, extra), rerun=True)
        self.research(READY)
        content = REPORT.replace("\n## §3", entry({"C4": extra}) + "\n## §3")
        self.refused(content, [], 9, "C4", absent=("C1", "C2", "C3"))
        self.update(content, ["C4"])


class RequestTests(UpdateCase):
    def test_v29_shape_of_updated_claims(self) -> None:
        self.update(FIRST, None, code=4)
        self.assertIn("updated_claims", self.message)
        for bad in ("C1", None, {"C1": True}, ["C1", "C1"], ["C0"], ["c1"], ["1"], [1], [["C1"]]):
            with self.subTest(value=bad):
                self.research(READY, FIRST, updated_claims=bad, code=4)
                self.assertIn("updated_claims", self.message)
        self.refused(FIRST, ["C1", "C9"], 9, "C9")
        self.research(READY, action="revalidate", updated_claims=[], code=9)
        self.assertIn("updated_claims", self.message)
        self.assertEqual(self.kept(), [])

    def test_v29_first_submission_and_replay(self) -> None:
        self.start("2026-12-first")
        for value in ([], ["C1"]):
            self.research("2026-12-first", updated_claims=value, code=4)
            self.assertIn("updated_claims", self.message)
        self.assertTrue(self.research("2026-12-first")["written"])
        for value in (None, [], ["C1"]):
            with self.subTest(value=value):
                before = self.tree()
                self.assertFalse(self.update(REPORT, value)["written"])
                self.assertEqual(self.tree(), before)
        self.update(REPORT, ["C9"], code=9)
        self.assertEqual(list((self.root / ".zero/writing-history").glob("*/*")), [])

    def test_v29_same_text_after_a_new_brief_needs_no_declaration(self) -> None:
        """01 变过而 02 仍成立时，原样重交只更新状态，不留快照。"""
        self.discuss(READY, content=brief(*CLAIMS) + "\n## Notes\n换了平台。\n", rerun=True)
        self.assertEqual(self.research(READY)["status"], "research_done")
        self.assertEqual(self.kept(), [])

    def test_v29_reordered_and_removed_claims(self) -> None:
        """C1 与 C2 对调后都要声明。再删去 C3，声明后可以消失。"""
        self.discuss(READY, content=brief(CLAIMS[1], CLAIMS[0], CLAIMS[2]), rerun=True)
        swapped = REPORT.replace("C1", "C9").replace("C2", "C1").replace("C9", "C2")
        self.refused(swapped, ["C1"], 9, "C2", absent=("C3",))
        self.update(swapped, ["C1", "C2"])
        self.discuss(READY, content=brief(CLAIMS[1], CLAIMS[0]), rerun=True)
        shorter = swapped
        for part in BY_ID["C3"]:
            shorter = shorter.replace("### " + part.split("## §")[0], "")
        self.assertNotIn("C3", shorter)
        self.refused(shorter, [], 9, "C3", absent=("C1", "C2"))
        self.update(shorter, ["C3"])
        self.assertEqual(len(self.kept()), 2)


class SnapshotTests(UpdateCase):
    def test_v30_snapshots_do_not_mix_with_drafts(self) -> None:
        second = FIRST.replace("公告第 1 条的原话。", "更新版公告第 1 条的原话。")
        self.update(FIRST, ["C1"])
        self.update(second, ["C2"])
        names = self.kept()
        for number, (name, body) in enumerate(zip(names, (REPORT, FIRST)), 1):
            self.assertRegex(name, "^" + NAME.format(number) + "$")
            self.assertEqual((self.root / HISTORY / name).read_bytes(), stamped(body).encode())
        self.assertEqual(len(names), 2)
        self.submit("outline", READY, content=OUTLINE)
        self.assertEqual(self.prepare("write", READY)["context"]["history"], {"index": None, "latest": None, "count": 0})
        self.submit("write", READY)
        prepared = self.prepare("review", READY)["context"]
        history = prepared["history"]
        self.assertEqual(history["count"], 1)
        self.assertTrue(history["latest"].startswith("01-draft-full-"))
        self.assertNotIn("research-", history["index"])
        self.assertEqual((prepared["comparison"]["target"], prepared["comparison"]["diff"]), ("full", ""))
        draft = self.root / HISTORY / history["latest"]
        self.assertTrue(draft.read_bytes().endswith(DRAFT.encode()))
        # 起稿后再更新 02，写稿快照、索引和对比都不变。
        index = (self.root / HISTORY / "INDEX.md").read_bytes()
        self.update(REPORT, ["C1", "C2"])
        self.assertRegex(self.kept()[-1], "^" + NAME.format(3) + "$")
        self.assertEqual((self.root / HISTORY / "INDEX.md").read_bytes(), index)
        self.submit("outline", READY, content=OUTLINE)
        self.submit("write", READY, content=DRAFT + "补一句。\n", sections_changed=[])
        latest = self.prepare("review", READY)["context"]["history"]
        self.assertEqual(latest["count"], 2)
        self.assertTrue(latest["latest"].startswith("02-draft-full-"))

    def test_v30_failure_rolls_back_the_snapshot(self) -> None:
        version = self.prepare("research", READY)["version"]
        data = {"version": version, "content": FIRST, "verdict": "passed", "high_risk_claims": [],
                "updated_claims": ["C1"]}
        args = ("commit", "research", "--slug", READY)
        before = snapshot(self.base)
        name = f"articles/{READY}/{FILES['research']}"
        for at in (f"before:link:{HISTORY}/research-01-*.md", f"after:link:{HISTORY}/research-01-*.md",
                   f"before:replace:{name}", f"after:replace:{name}", "before:commit"):
            with self.subTest(at=at):
                with pause(self.cli, self.root, *args, at=at, data=data) as process:
                    result = process.resume(fail=True)
                self.assertEqual((result.returncode, result.stdout), (11, b""), result)
                self.assertEqual(snapshot(self.base), before)
        for at in (f"after:link:{HISTORY}/research-01-*.md", f"after:replace:{name}"):
            with self.subTest(at=at, killed=True):
                with pause(self.cli, self.root, *args, at=at, data=data) as process:
                    self.assertEqual(process.kill().returncode, -signal.SIGKILL)
                self.research(READY, FIRST, version=version, updated_claims=["C1"], code=11)
                found = self.run_cli("recover", readonly=True)
                self.assertEqual((found["pending"], found["action"], found["conflicts"]), (True, "rollback", []))
                self.run_cli("recover", "--apply")
                self.assertEqual(snapshot(self.base), before)
        self.assertEqual(self.run_cli(*args, data=data)["status"], "research_done")
        self.assertEqual(len(self.kept()), 1)

    def test_v30_revalidation_and_restored_files_leave_no_snapshot(self) -> None:
        self.recheck(READY, REPORT + "\n## 备注\n手改一句。\n")
        self.assertEqual(self.kept(), [])
        self.path.unlink()
        self.update(FIRST, ["C1"], code=4)
        self.assertEqual(self.update(FIRST, None)["status"], "research_done")
        self.assertEqual(self.path.read_bytes(), stamped(FIRST).encode())
        self.path.unlink()
        self.assertTrue(self.update(FIRST, None)["written"])
        self.assertEqual(self.kept(), [])

    def test_v30_numbers_continue_and_links_are_refused(self) -> None:
        folder = self.root / HISTORY
        folder.mkdir(parents=True)
        (folder / "research-07-2026-12-01T08-00.md").write_text("作者留下的旧快照\n", encoding="utf-8")
        (folder / "research-notes.md").write_text("不是快照\n", encoding="utf-8")
        self.update(FIRST, ["C1"])
        self.assertRegex(self.kept()[1], "^" + NAME.format(8) + "$")
        link = folder / "research-09-2026-12-01T08-00.md"
        link.symlink_to(self.outside / "elsewhere.md")
        self.update(REPORT, ["C1"], code=9)


if __name__ == "__main__":
    unittest.main()
