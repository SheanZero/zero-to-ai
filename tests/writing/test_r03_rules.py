"""R03 G05。V11 独立状态矩阵，V12 阶段摘要、手改和重验。全程仅用内存。"""

from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path
import sys
import unittest

from output_fixture import TYPE

CORE = Path(__file__).resolve().parents[2] / "skills" / "write" / "szw_core"
sys.path.insert(0, str(CORE))
try:
    from column import ACTIVE, DISPOSITIONS, parse_article, render_article, update_article
    from common import Problem
    from rules import advance, inspect_stages, require_stage, transition
finally:
    sys.path.pop(0)

SLUG = "2026-12-sample"
PLATFORMS = ["blog", "wechat"]
SECTIONS = "## Reader Payoff\n看懂两份记录\n## Promise\n说明差异来自哪里\n## Evidence Needed\n两份原始记录\n## Out of Scope\n不谈成本\n"
BODY = {
    "discuss": "## Thesis\n对照两份记录。\n" + SECTIONS + "## Supporting Claims\n- 甲\n- 乙\n",
    "research": "### C1 + C2 — 已核对原文\n- **Source**: 记录 | 全文 | unknown | unknown | unknown | author\n",
    "outline": "".join(f"### §{n}. {title}\n- **Core claim**：C{n}\n- **Reader question**：问题\n"
                       f"- **Source**：C{n} | 记录 | 全文\n- **Counterargument**：只有一份记录。\n"
                       "- **Reader payoff**：看懂记录。\n" for n, title in ((1, "开头"), (2, "展开"))),
    "write": "引言\r\n## §1. 开头\r\n甲\r\n\r\n## §2. 展开\r\n乙\r\n",
    "review": "## §1 Phase 1 — 通过\n",
}
FAIL = "#### I1 · HIGH · `fact` · `S2 §3`\n"
ORDER = ("created", "brief_done", "research_done", "outline_done", "drafting", "draft_done",
         "review_failed", "review_passed", "paused", "published", "completed", "archived")

# 列的顺序同 ORDER。+ 表示存在满足条件的操作，含同阶段重做。暂停行逐一保存原状态。
MATRIX = {
    "created":       ".+......+..+",
    "brief_done":    ".++.....+..+",
    "research_done": ".+++....+..+",
    "outline_done":  ".+++++..+..+",
    "drafting":      ".+++++..+..+",
    "draft_done":    ".+++.++++..+",
    "review_failed": ".+++.++++..+",
    "review_passed": ".+++.+++++.+",
    "paused":        "++++++++....",
    "published":     "..........+.",
    "completed":     "............",
    "archived":      "............",
}
# 没写齐的 04 只有第一节。每个状态进入时已有的稿件数，未列出的五份都有。
PART = BODY["write"].partition("## §2.")[0]
WRITTEN = {"created": 0, "brief_done": 1, "research_done": 2, "outline_done": 3, "drafting": 4, "draft_done": 4}
STAGE = dict(zip(ORDER[1:8], ("discuss", "research", "outline", "write", "write", "review", "review")))


def digest(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def fixture(status: str, original: str = "draft_done") -> tuple[dict, dict]:
    """直接构造已登记的输入，避免调用待测推进函数生成预期。"""
    meta = {"slug": SLUG, "status": status, "title": "合成文章", "type": TYPE,
            "created_at": "2026-12-01", "target_platforms": PLATFORMS}
    if status == "paused":
        meta["paused_from"] = original
        status = original
    files, records, hashes = {}, {}, {}
    for name in tuple(BODY)[:WRITTEN.get(status, 5)]:
        raw = FAIL if name == "review" and status == "review_failed" else BODY[name]
        if name == "write" and status == "drafting":
            raw = PART
        files[name] = raw
        records[name] = {"sha256": digest(raw), "dependencies": dict(hashes)}
        hashes[name] = digest(raw)
        if name == "review":
            records[name]["passed"] = status != "review_failed"
    if records:
        meta.update(stages=records, stale=[])
    return meta, files


def attempt(meta: dict, files: dict, target: str) -> dict:
    """每条边均尝试实际操作。重做时改变候选，防止被幂等分支掩盖。"""
    if meta["status"] != "paused" and target in STAGE:
        stage = STAGE[target]
        raw = {"review_failed": FAIL, "drafting": PART}.get(target, BODY[stage])
        return advance(meta, files, stage, raw + "补充\n", confirmed=True, partial=target == "drafting",
                       passed=(target == "review_passed") if stage == "review" else None)
    return transition(meta, files, target, confirmed=True, ready_platforms=PLATFORMS)


class RulesTests(unittest.TestCase):
    def rejected(self, code: int, operation, *args, **kwargs) -> None:
        with self.assertRaises(Problem) as caught:
            operation(*args, **kwargs)
        self.assertEqual(caught.exception.code, code, str(caught.exception))
        self.assertIn(SLUG, str(caught.exception))

    def test_v11_matrix(self) -> None:
        self.assertEqual(ACTIVE, set(ORDER[:10]))
        self.assertEqual(DISPOSITIONS, {"completed": "published", "archived": "archived"})
        self.assertEqual(tuple(MATRIX), ORDER)
        for source, row in MATRIX.items():
            self.assertEqual(len(row), 12)
            for target, symbol in zip(ORDER, row):
                with self.subTest(source=source, target=target):
                    meta, files = fixture(source, target if target in ORDER[:8] else "draft_done")
                    before = deepcopy((meta, files))
                    if symbol == "+":
                        self.assertEqual(attempt(meta, files, target)["status"], target)
                    else:
                        self.rejected(9, attempt, meta, files, target)
                    self.assertEqual((meta, files), before)

    def test_v11_pause_resume_prerequisites(self) -> None:
        for source in ORDER[:8]:
            meta, files = fixture(source)
            pause = transition(meta, files, "paused")
            self.assertEqual(pause, {"status": "paused", "paused_from": source})
            meta.update(pause)
            for target in ORDER[:8]:
                if target != source:
                    self.rejected(9, transition, meta, files, target)
            for stage in BODY:
                self.rejected(9, require_stage, meta, files, stage)
            self.assertIsNone(transition(meta, files, source)["paused_from"])
            if files:
                self.rejected(9, transition, meta, {**files, "discuss": "已修改"}, source)
                self.rejected(9, transition, meta, {}, source)
            del meta["paused_from"]
            self.rejected(9, transition, meta, files, source)

    def test_r13_v03_a_paused_unfinished_draft_only_returns_to_drafting(self) -> None:
        meta, files = fixture("paused", "drafting")
        self.assertEqual(files["write"], PART)
        for target in ORDER:
            if target != "drafting":
                self.rejected(9, transition, meta, files, target, confirmed=True, ready_platforms=PLATFORMS)
        self.assertEqual(transition(meta, files, "drafting"), {"status": "drafting", "paused_from": None})
        for changed in (BODY["write"], PART + "补一句\n"):
            self.rejected(9, transition, meta, {**files, "write": changed}, "drafting")

    def test_v11_publishing_requires_current_review_approval_and_all_platforms(self) -> None:
        meta, files = fixture("review_passed")
        for approval, platforms in ((False, PLATFORMS), (1, PLATFORMS), (True, []),
                                    (True, ["blog"]), (True, ["x", "blog"])):
            self.rejected(9, transition, meta, files, "published", confirmed=approval,
                          ready_platforms=platforms)
        for stage in files:
            self.rejected(9, attempt, meta, {**files, stage: files[stage] + "修改"}, "published")
            self.rejected(9, attempt, meta, {s: v for s, v in files.items() if s != stage}, "published")
        meta["stages"]["review"]["dependencies"]["write"] = "0" * 64
        self.rejected(9, attempt, meta, files, "published")
        self.assertIn("review", inspect_stages(meta, files)["stale"])

    def test_v11_gates_cannot_be_skipped_with_files_or_flags(self) -> None:
        for status, stage in (("created", "discuss"), ("research_done", "outline")):
            meta, files = fixture(status)
            self.rejected(9, advance, meta, files, stage, BODY[stage])
        meta, files = fixture("review_passed")
        for stage in ("discuss", "research", "outline"):
            partial = {s: v for s, v in files.items() if s != stage}
            self.rejected(9, require_stage, meta, partial, "write")
            self.rejected(9, require_stage, meta, partial, "write", section="S2")
        self.rejected(9, require_stage, {**meta, "status": "created"}, files, "review")
        self.rejected(9, require_stage, meta, files, "review", "abort")
        self.rejected(9, require_stage, meta, files, "research", section="S2")
        self.rejected(5, advance, meta, files, "review", FAIL, passed=True)
        self.rejected(6, advance, meta, files, "write", BODY["write"], advance_status_to="draft_done")
        with self.assertRaises(Problem) as caught:
            advance(meta, files, "write", BODY["write"], advance_status_to="published")
        self.assertEqual(caught.exception.code, 4)

    def test_v12_full_chain_hashes_and_idempotency(self) -> None:
        meta, files = fixture("created")
        article = render_article(meta, b"\n## Status Log\n2026-12-16\n")
        expected, hashes = {}, {}
        for name, raw in BODY.items():
            delta = advance(meta, files, name, raw, confirmed=True, passed=name == "review")
            article = update_article(article, delta)
            meta = parse_article(article)
            expected[name] = {"sha256": digest(raw), "dependencies": dict(hashes)}
            if name == "review":
                expected[name]["passed"] = True
            self.assertEqual(meta["stages"], expected)
            self.assertEqual(meta["stale"], [])
            files[name] = raw
            hashes[name] = digest(raw)
        self.assertEqual(meta["status"], "review_passed")
        updated = parse_article(article.replace(b"2026-12-16", b"2027-01-01"))
        for name, raw in files.items():
            self.assertEqual(advance(updated, files, name, raw, confirmed=True, passed=True), {})
        self.assertEqual(inspect_stages(updated, files)["changed"], {})

    def test_v12_rerun_invalidates_all_later_files_until_each_is_checked(self) -> None:
        for name, status, stale in (
            ("discuss", "brief_done", ["research", "outline", "write", "review"]),
            ("research", "research_done", ["outline", "write", "review"]),
            ("outline", "outline_done", ["write", "review"]),
            ("write", "draft_done", ["review"]),
        ):
            with self.subTest(stage=name):
                meta, files = fixture("review_passed")
                new = files[name] + "新增文本\n"
                meta.update(advance(meta, files, name, new, confirmed=True))
                self.assertEqual(files, BODY)
                self.assertEqual((meta["status"], meta["stale"]), (status, stale))
                files[name] = new
                self.assertEqual(inspect_stages(meta, files)["stale"], stale)
                self.assertEqual(advance(meta, files, name, new, confirmed=True), {})
                for later in stale[1:]:
                    self.rejected(9, require_stage, meta, files, later)
                for idx, later in enumerate(stale):
                    meta.update(advance(meta, files, later, files[later], confirmed=True, passed=True))
                    self.assertEqual(meta["stale"], stale[idx + 1:])
                    self.assertEqual(meta["stages"][later]["dependencies"][name], digest(new))
                self.assertEqual(meta["status"], "review_passed")

    def test_v12_hand_edit_is_read_only_until_confirmed_and_revalidated(self) -> None:
        for name, filename, status, following in (
            ("discuss", "01-brief.md", "brief_done", "research"),
            ("write", "04-draft.md", "draft_done", "review"),
        ):
            meta, files = fixture("review_passed")
            files[name] += "手改\r\n"
            before = deepcopy((meta, files))
            info = inspect_stages(meta, files)
            self.assertEqual(info["changed"], {
                name: {"file": filename, "old": digest(BODY[name]), "new": digest(files[name])}})
            self.assertIn("review", info["stale"])
            self.assertIn("revalidate", info["next_action"])
            require_stage(meta, files, name, preparing=True)
            self.rejected(9, require_stage, meta, files, following)
            self.rejected(9, advance, meta, files, name, BODY[name], confirmed=True)
            self.rejected(9, advance, meta, files, name, action="revalidate")
            self.rejected(9, advance, meta, files, name, BODY[name], action="revalidate", confirmed=True)
            delta = advance(meta, files, name, action="revalidate", confirmed=True)
            self.assertEqual((meta, files), before)
            meta.update(delta)
            self.assertEqual(meta["status"], status)
            self.assertEqual(meta["stages"][name]["sha256"], digest(files[name]))
            self.assertEqual(inspect_stages(meta, files)["next_action"], f"/szw-{following} {SLUG}")
            require_stage(meta, files, following)

    def test_v12_strict_target_and_stale_references(self) -> None:
        meta, files = fixture("review_passed")
        files["discuss"] = "## Thesis\n核对一份记录。\n" + SECTIONS + "## Supporting Claims\n- 仅此主张\n"
        meta.update(advance(meta, files, "discuss", action="revalidate", confirmed=True))
        require_stage(meta, files, "research")
        with self.assertRaisesRegex(Problem, "C2"):
            advance(meta, files, "research", action="revalidate", confirmed=True)
        self.assertEqual(inspect_stages(meta, files)["stale"], ["research", "outline", "write", "review"])

    def test_v12_partial_repair_and_draft_shape(self) -> None:
        meta, files = fixture("review_failed")
        self.assertEqual(inspect_stages(meta, files)["next_action"], f"/szw-write {SLUG} S2 --mode polish")
        updated = files["write"].replace("乙", "已补证据")
        self.rejected(9, advance, meta, files, "write", updated.replace("甲", "其他"), section="S2")
        delta = advance(meta, files, "write", updated, section="S2")
        self.assertEqual((delta["status"], delta["stale"]), ("draft_done", ["review"]))
        for invalid in ("无章节", updated.split("## §2.")[0], updated.replace("已补证据", " ")):
            with self.assertRaisesRegex(Problem, "04-draft"):
                advance(meta, files, "write", invalid)

    def test_v12_missing_or_damaged_record_is_not_approval(self) -> None:
        meta, files = fixture("review_passed")
        del meta["stages"]["research"]
        self.rejected(9, attempt, meta, files, "published")
        self.rejected(9, require_stage, meta, files, "outline")
        for field, value in (("stale", [None]), ("stages", []), ("stages", {"write": {}})):
            self.rejected(9, inspect_stages, {**meta, field: value}, files)

    def test_v12_restore_exact_missing_bytes_and_preserve_current_review(self) -> None:
        meta, files = fixture("review_passed")
        raw = files.pop("discuss")
        self.rejected(9, require_stage, meta, files, "discuss", "revalidate")
        self.rejected(9, attempt, meta, files, "published")
        update = advance(meta, files, "discuss", raw, confirmed=True)
        self.assertTrue(update)
        files["discuss"] = raw
        self.assertEqual({**meta, **update}, meta)
        self.assertEqual(attempt(meta, files, "published"), {"status": "published"})

    def test_v12_partial_edit_and_old_verdict_cannot_clear_stale_results(self) -> None:
        meta, files = fixture("review_passed")
        outline = files["outline"].replace("展开", "论证")
        meta.update(advance(meta, files, "outline", outline, confirmed=True))
        files["outline"] = outline
        self.rejected(9, require_stage, meta, files, "write", section="S2")
        meta.update(advance(meta, files, "write", action="revalidate", confirmed=True))
        self.rejected(9, advance, meta, files, "review", action="revalidate", confirmed=True, passed=True)
        self.assertEqual(advance(meta, files, "review", files["review"], passed=True)["status"],
                         "review_passed")
