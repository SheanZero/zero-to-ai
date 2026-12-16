"""R01 V09–V13 锁定旧脚本的五个缺陷，正确预期与后续处理见 known-issues.md。"""

from __future__ import annotations

import re
import unittest
from datetime import date, datetime, timedelta

from support import (
    ARTICLE, ARTICLE_DIR, DRAFT, NEW, PAYLOAD, PROGRESS, RESEARCH, S, STATE, WRITE,
    BaselineCase, Step, article_text, created_row,
)

BRIEF = f"{ARTICLE_DIR}/01-brief.md"
REPORT = f"{ARTICLE_DIR}/02-research.md"
HISTORY = f".zero/writing-history/{S}"
T = "2026-12-other"
PUBLISH = f"/szw-publish {S}"


class KnownIssueTests(BaselineCase):
    def prepare(self, status: str) -> None:
        """先实跑建文，再按给定状态准备 S 和索引。仅 V11 另有一篇活动稿。"""
        self.column()
        self.new_article()
        article = article_text(self.created).replace("status: created", f"status: {status}")
        (self.root / ARTICLE).write_text(article, encoding="utf-8")
        (self.root / BRIEF).write_text(
            "## Thesis\nSample\n\n## Supporting Claims\n- Test claim\n", encoding="utf-8",
        )

        day = self.created
        preceding = ""
        if status == "brief_done":
            action = f"/szw-research {S}"
            other = self.root / "articles" / T
            other.mkdir()
            text = article_text("2026-12-01", T, "Other")
            (other / "ARTICLE.md").write_text(
                text.replace("status: created", "status: draft_done"), encoding="utf-8",
            )
            (other / "04-draft.md").write_bytes(b"Keep this draft")
            preceding = f"| {T} | draft_done | 2026-12-01 | /szw-review {T} |\n"
        elif status == "research_done":
            action = f"/szw-outline {S}"
            (self.root / REPORT).write_bytes(b"Evidence")
        else:
            self.assertEqual(status, "review_passed")
            action = PUBLISH
            # 预留可观察的日期刷新，即使建文与改稿跨午夜，V13 也有相同的变化集合。
            day = (date.fromisoformat(self.created) - timedelta(days=1)).isoformat()
            (self.root / REPORT).write_bytes(b"Evidence\n")
            (self.root / ARTICLE_DIR / "03-outline.md").write_bytes(b"Outline\n")
            (self.root / DRAFT).write_text("## §1. Sample\nOld text\n", encoding="utf-8")
            (self.root / ARTICLE_DIR / "05-review.md").write_bytes(b"review_passed\n")

        self.row = f"| {S} | {status} | {day} | {action} |"
        index = self.root / STATE
        text = index.read_text(encoding="utf-8")
        self.assertEqual(text.count(created_row(self.created)), 1)
        index.write_text(text.replace(created_row(self.created), preceding + self.row),
                         encoding="utf-8")

    def check_history(self, run: Step, mode: str) -> str:
        """核对首次写稿的正文、快照、历史表与调用时间，返回本次写入的活动日期。"""
        self.assertIn(f"Committed write for {S}", run.stdout)
        self.assertIn(f"mode: {mode} · target: full", run.stdout)
        self.assertIn(f"wrote: {DRAFT}", run.stdout)
        self.assertIn(f"updated: {ARTICLE}", run.stdout)
        prefix = f"{HISTORY}/01-{mode}-full-"
        snapshot = re.search(r"snapshot: (.+)-(\d{4}-\d\d-\d\dT\d\d-\d\d)\.md \(#01\)$",
                             run.stdout, re.M)
        self.assertIsNotNone(snapshot, run.stdout)
        self.assertEqual(snapshot[1] + "-", prefix)
        stamp = snapshot[2]
        touched = re.search(r"STATE\.md: row updated \(last_touched=(\d{4}-\d\d-\d\d)\)$",
                            run.stdout, re.M)
        self.assertIsNotNone(touched, run.stdout)
        day = touched[1]
        index = f"{HISTORY}/INDEX.md"
        self.assertIn(index, run.actual)
        entry = re.search(r"^\| 01 \| (\d{4}-\d\d-\d\d \d\d:\d\d) \| ",
                          run.actual[index].decode("utf-8"), re.M)
        self.assertIsNotNone(entry, index)
        human = entry[1]

        # 源码分三次取时，快照与历史表之间可能正好跨分钟。
        snap_time = datetime.strptime(stamp, "%Y-%m-%dT%H-%M")
        index_time = datetime.strptime(human, "%Y-%m-%d %H:%M")
        self.assertLessEqual(run.started.date(), date.fromisoformat(day))
        self.assertLessEqual(date.fromisoformat(day), snap_time.date())
        self.assertLessEqual(run.started.replace(second=0, microsecond=0), snap_time)
        self.assertLessEqual(snap_time, index_time)
        self.assertLessEqual(index_time, run.finished)

        run.put(DRAFT, PAYLOAD["content"])
        run.expected[".zero/writing-history"] = None
        run.expected[HISTORY] = None
        run.put(f"{prefix}{stamp}.md", (
            f"<!--\nmode: {mode}\ntarget: full\ntimestamp: {stamp}\n"
            "sections_changed: S1\ndiff_summary: sample\n-->\n\n" + PAYLOAD["content"]
        ))
        run.put(index, (
            f"# Writing History — {S}\n\n"
            "> Auto-maintained by `/szw-write`. Latest first.\n\n"
            "| # | When | Mode | Target | Sections | Diff summary |\n"
            "|---|---|---|---|---|---|\n"
            f"| 01 | {human} | {mode} | full | S1 | sample |\n"
        ))
        run.tokens.update({
            stamp: "<timestamp>", human: "<minute>", f"last_touched={day}": "last_touched=<date>",
        })
        return day

    def test_V09_D1_failed_promotion_loses_original(self) -> None:
        self.column("broken-index")
        (self.root / STATE).write_bytes(b"Broken index")
        (self.root / "inbox").mkdir()
        (self.root / "inbox/idea.md").write_bytes(b"only copy")
        with self.step(*NEW, "--from-inbox", "idea", code=8) as run:
            self.assertIn("'## Active Articles' heading not found in STATE.md", run.stderr)
            del run.expected["inbox/idea.md"]

    def test_V10_D2_rejected_transition_overwrites_draft(self) -> None:
        self.prepare("review_passed")
        payload = {**PAYLOAD, "mode": "polish", "advance_status_to": "draft_done"}
        with self.step(*WRITE, payload=payload, code=6) as run:
            self.assertIn("explicit advance_status_to='draft_done' rejected: "
                          "current_status='review_passed'", run.stderr)
            run.put(DRAFT, PAYLOAD["content"])

    def test_V11_D3_draft_without_research_or_outline(self) -> None:
        self.prepare("brief_done")
        with self.step(*WRITE, payload=PAYLOAD) as run:
            self.assertIn("status: brief_done → draft_done", run.stdout)
            self.assertIn(f"Next: /szw-review {S}", run.stdout)
            day = self.check_history(run, "draft")
            article = run.expected[ARTICLE].decode("utf-8")
            run.put(ARTICLE, article.replace("status: brief_done", "status: draft_done")
                    + f"- {day}: draft_done via /szw-write (mode=draft, target=full)\n")
            state = run.expected[STATE].decode("utf-8")
            run.put(STATE, state.replace(self.row, f"| {S} | draft_done | {day} | /szw-review |"))

    def test_V12_D4_rerun_deletes_previous_report(self) -> None:
        self.prepare("research_done")
        evidence = self.root / ".zero/evidence/sample.md"
        evidence.parent.mkdir()
        evidence.write_bytes(b"Keep evidence")
        modified = datetime.fromtimestamp(evidence.stat().st_mtime).date().isoformat()
        for mode, args, warning in (
            ("first_round", (), "will overwrite 02-research.md"),
            ("rerun", ("--rerun",), f"deleted previous {REPORT}"),
        ):
            with self.step(*RESEARCH, *args) as run:
                self.assertEqual(run.data["mode"], mode)
                self.assertEqual(run.data["slug"], S)
                self.assertEqual(run.data["current_status"], "research_done")
                warnings = run.data.get("warnings")
                self.assertIsInstance(warnings, list, f"D4 {mode}: {warning}")
                self.assertTrue(any(isinstance(w, str) and warning in w for w in warnings),
                                f"D4 {mode} 缺少完整警告 {warning!r}，实际为 {warnings!r}")
                topics = run.data["existing_evidence_topics"]
                self.assertEqual(topics, [{
                    "topic": "sample", "path": ".zero/evidence/sample.md",
                    "size_bytes": len(b"Keep evidence"), "modified": modified,
                }])
                topics[0]["modified"] = "<date>"
                if mode == "rerun":
                    del run.expected[REPORT]

    def test_V13_D5_changed_draft_still_recommended_for_publication(self) -> None:
        self.prepare("review_passed")
        with self.step(*WRITE, payload={**PAYLOAD, "mode": "polish"}) as run:
            self.assertIn("status: review_passed (unchanged)", run.stdout)
            day = self.check_history(run, "polish")
            article = run.expected[ARTICLE].decode("utf-8")
            run.put(ARTICLE, article + f"- {day}: write iteration via /szw-write "
                    "(mode=polish, target=full; status unchanged=review_passed)\n")
            state = run.expected[STATE].decode("utf-8")
            run.put(STATE, state.replace(self.row, f"| {S} | review_passed | {day} | {PUBLISH} |"))

        with self.step(*PROGRESS, "active") as query:
            self.assertEqual(query.data["active_count"], 1)
            self.assertEqual(len(query.data["articles"]), 1)
            row = query.data["articles"][0]
            self.assertEqual(row["slug"], S)
            self.assertEqual(row["status"], "review_passed")
            self.assertEqual(row["last_touched"], day)
            self.assertEqual(row["state_md_hint"], PUBLISH)
            self.assertEqual(row["next_command_full"], PUBLISH)
            recommendation = query.data["global_recommendation"]
            self.assertEqual(recommendation["slug"], S)
            self.assertEqual(recommendation["status"], "review_passed")
            self.assertEqual(recommendation["command"], PUBLISH)


if __name__ == "__main__":
    unittest.main()
