"""R01 V04–V08 建文、只读进度和非法推进请求。"""

from __future__ import annotations

import unittest
from typing import Any

from support import (
    ARTICLE_DIR, NEW, PAYLOAD, PROGRESS, S, STATE, WRITE, BaselineCase, created_row,
)


class WorkflowTests(BaselineCase):
    def test_V04_create_and_repeat(self) -> None:
        self.column()
        self.new_article(setup=False)
        with self.step(*NEW, code=2) as run:
            self.assertIn(f"{ARTICLE_DIR}/ already exists", run.stderr)

    def test_V05_missing_or_broken_column(self) -> None:
        self.column("empty", empty=True)
        with self.step(*NEW, code=1) as run:
            self.assertIn(f"szw-config.json not found in {self.root} or any parent", run.stderr)

        self.column("missing-index")
        (self.root / STATE).unlink()
        with self.step(*NEW, code=8) as run:
            self.assertEqual(run.stderr, f"ERROR: STATE.md not found at {self.root / STATE}\n")

        self.column("broken-index")
        (self.root / STATE).write_bytes(b"Broken index")
        with self.step(*NEW, code=8) as run:
            self.assertIn("'## Active Articles' heading not found in STATE.md", run.stderr)
        # 基线漏检，无标题的索引仍被当作有效空表。
        with self.step(*PROGRESS, "validate") as run:
            self.assertEqual(run.data, {
                "valid": True, "active_count": 0, "completed_count": 0, "issues": [],
            })

    def progress(self, cwd: str) -> dict[str, Any]:
        """逐条核对四个子命令，每次调用都必须独立保持只读。"""
        start = len(self.steps)
        with self.step(*PROGRESS, "active", cwd=cwd) as active:
            self.assertEqual(active.data["column_root"], str(self.root))
            self.assertEqual(active.data["active_count"], 1)
            self.assertEqual(len(active.data["articles"]), 1)
            row = active.data["articles"][0]
            self.assertEqual(row["slug"], S)
            self.assertEqual(row["status"], "created")
            self.assertEqual(row["last_touched"], self.created)
            self.assertEqual(row["article_dir"], ARTICLE_DIR)
            self.assertIs(row["article_md_exists"], True)
            self.assertEqual(row["state_md_hint"], "/szw-discuss")
            self.assertEqual(row["next_command"], "/szw-discuss")
            self.assertEqual(row["next_command_full"], f"/szw-discuss {S}")
            recommendation = active.data["global_recommendation"]
            self.assertEqual(recommendation["slug"], S)
            self.assertEqual(recommendation["status"], "created")
            self.assertEqual(recommendation["command"], f"/szw-discuss {S}")
            self.assertEqual(recommendation["priority_bucket"], "most_recent")
        with self.step(*PROGRESS, "article", S, cwd=cwd) as detail:
            self.assertEqual(detail.data["artifacts"], [
                {"file": "ARTICLE.md", "exists": True, "status_required": True},
            ])
        with self.step(*PROGRESS, "completed", cwd=cwd) as completed:
            self.assertEqual(completed.data, {
                "column_root": str(self.root), "completed_count": 0, "articles": [],
            })
        with self.step(*PROGRESS, "validate", cwd=cwd) as valid:
            self.assertEqual(valid.data, {
                "valid": True, "active_count": 1, "completed_count": 0, "issues": [],
            })
        # 调用可能跨午夜。每步都先按本次真实日期核对日龄和排序，再比较语义。
        results = {step["command"][1]: step["stdout"] for step in self.steps[start:]}
        self.assertEqual(results["article"], {
            **results["active"]["articles"][0], "artifacts": detail.data["artifacts"],
        })
        return results

    def test_V06_progress_from_both_directories(self) -> None:
        self.column()
        self.new_article()
        self.assertEqual(self.progress("."), self.progress(ARTICLE_DIR))

    def test_V07_progress_errors(self) -> None:
        self.column("missing-index")
        (self.root / STATE).unlink()
        with self.step(*PROGRESS, "active", code=1) as run:
            self.assertIn(f"STATE.md not found in {self.root} or any parent", run.stderr)

        self.column("missing-article")
        self.new_article()
        with self.step(*PROGRESS, "article", "missing", code=2) as run:
            self.assertEqual(run.data["column_root"], str(self.root))
            self.assertEqual(run.data["slug"], "missing")
            self.assertIsNone(run.data["found_in"])
            self.assertIn("Slug 'missing' not found in STATE.md", run.data["error"])

        state = self.root / STATE
        state.write_bytes(state.read_bytes().replace(
            created_row(self.created).encode(), created_row("bad-date").encode(),
        ))
        with self.step(*PROGRESS, "validate", code=3) as run:
            self.assertEqual(run.data, {
                "valid": False, "active_count": 1, "completed_count": 0,
                "issues": [f"invalid Last touched date for slug '{S}'"],
            })

    def test_V08_reject_illegal_advance(self) -> None:
        self.column()
        self.new_article()
        payload = {**PAYLOAD, "advance_status_to": "published"}
        with self.step(*WRITE, code=4, payload=payload) as run:
            self.assertIn("advance_status_to must be 'draft_done' or null; got 'published'",
                          run.stderr)


if __name__ == "__main__":
    unittest.main()
