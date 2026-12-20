"""V23。两套独立安装对照批准样本，另验真实时间、引用及五个独立反例。"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
import json
from pathlib import Path
import re
import tempfile
import unittest

from flow import DRAFT, EVIDENCE, FILES, HISTORY, REDRAFT, REPAIR, S, STATE, STYLE, T
from output_fixture import body_digest, stamped
from snapshots import (DONE, DRAFT as DRAFT_PATH, FIXTURE, IDEA, OTHER, PENDING, SERIES,
                       Step, expected, replay, tree, verify)


class SnapshotTests(unittest.TestCase):
    """正常情况从零建栏。反例只在一次性副本注入，复原后重跑同一个比较器。"""

    @classmethod
    def setUpClass(cls) -> None:
        cls.original = FIXTURE.read_bytes()
        cls.sample = replay(fixed=True)

    def tearDown(self) -> None:
        self.assertEqual(FIXTURE.read_bytes(), self.original)

    def test_v23_two_fresh_installs(self) -> None:
        second = replay(fixed=True)
        versions = set()
        for trace in (self.sample, second):
            verify(trace)
            self.assertEqual(len(trace), 22)
            self.assertEqual(sum(step.result is not None for step in trace), 21)
            self.assertEqual(sum(b is None for b in trace[-1].after.values()), 19)
            self.assertEqual(len(trace[-1].after), 45)
            for i in range(5, 21, 2):
                version = trace[i].output()["version"]
                self.assertRegex(version, r"^[0-9a-f]{64}$")
                self.assertEqual(json.loads(trace[i + 1].stdin)["version"], version)
                versions.add(version)
        self.assertNotEqual(self.sample[0].output()["root"], second[0].output()["root"])
        self.assertEqual(len(versions), 16)

    def test_v23_real_clock(self) -> None:
        """不装时钟探针。逐次以实际子进程起止时间为界，核对索引、阶段引用及历史。"""
        trace = replay(fixed=False)
        self.assertEqual([s.name for s in trace], list(expected()))
        final = trace[-1].after
        self.assertNotIn(b"> Updated:", final[STATE])
        self.assertIn(b"| Last touched |", final[STATE])
        self.assertIn(f"| {T} | created | 2026-12-01 |".encode(), final[STATE])
        self.assertEqual(final[OTHER], b"Keep this draft")
        self.assertNotIn(PENDING, final)
        self.assertEqual(final[DONE], IDEA)
        self.assertEqual(final[SERIES].count(f"`{S}`".encode()), 1)
        self.assertEqual(trace[5].output()["article"]["source_material"], IDEA.decode().strip())
        self.assertEqual(trace[-1].output()["status"], "review_passed")
        self.assertEqual(trace[-1].output()["article"]["linked_inbox"], "idea")
        self.assertEqual(trace[-1].output()["article"]["linked_series"], "build")

        for step in trace:
            if step.result is None:
                continue
            result = step.output()
            days = {time.date().isoformat() for time in (step.start, step.end)}
            if step.name == "01-init":
                initialized = re.search(rb"^- Initialized: (.+)$", step.after[STATE], re.M)
                self.assertIn(initialized[1].decode(), days)
            if "new-" in step.name:
                self.assertIn(result["created_at"], days)
                self.assertIn(f"created_at: {result['created_at']}\n".encode(), step.after[result["article"]])
            if "-commit-" in step.name:
                row = next(line for line in step.after[STATE].decode().splitlines()
                           if line.startswith(f"| {S} |"))
                self.assertIn(row.split(" | ")[2], days)
                self.assertIn(f"| {result['status']} |", row)
                self.assertTrue(row.endswith(f"| {result['next_action']} |"))
                stage = result["stage"]
                meta = step.after[f"articles/{S}/ARTICLE.md"].decode()
                record = json.loads(next(line[8:] for line in meta.splitlines() if line.startswith("stages: ")))
                self.assertIn(meta.splitlines()[-1][2:12], days)
                self.assertEqual(record[stage]["sha256"],
                                 body_digest(step.after[f"articles/{S}/{FILES[stage]}"]))
                if stage == "research":
                    self.assertTrue(any(f"`{S}` (claim C1, added {day})".encode() in final[EVIDENCE]
                                        for day in days))
                if result["status"] == "review_passed":
                    self.assertTrue(any(f"| {day} | {S} | vocab |".encode() in final[STYLE] for day in days))

        history = trace[19].output()["context"]["history"]
        self.assertEqual(history["count"], 3)
        self.assertEqual(stamped(history["index"]).encode(), final[f"{HISTORY}/INDEX.md"])
        for i, prefix, content in ((12, "01-draft-full", DRAFT), (14, "02-draft-S2", REDRAFT),
                                   (18, "03-polish-S2", REPAIR)):
            step = trace[i]
            path, = [p for p in step.after if p.startswith(f"{HISTORY}/{prefix}-")]
            stamp = Path(path).stem[len(prefix) + 1:]
            minute = datetime.strptime(stamp, "%Y-%m-%dT%H-%M")
            self.assertLessEqual(step.start.replace(second=0, microsecond=0), minute)
            self.assertLessEqual(minute, step.end)
            header, body = final[path].split(b"-->\n\n", 1)
            self.assertIn(f"timestamp: {stamp}\n".encode(), header)
            self.assertEqual(body, content.encode())
            number, mode, target = prefix.split("-")
            row = f"| {number} | {minute:%Y-%m-%d %H:%M} | {mode} | {target} |"
            self.assertEqual(history["index"].count(row), 1)
            self.assertEqual(trace[i + 1].output()["context"]["history"]["latest"], Path(path).name)

        article = final[f"articles/{S}/ARTICLE.md"]
        records = json.loads(next(line[8:] for line in article.splitlines() if line.startswith(b"stages: ")))
        dependencies = {}
        for stage, filename in FILES.items():
            self.assertEqual(records[stage]["dependencies"], dependencies)
            dependencies[stage] = body_digest(final[f"articles/{S}/{filename}"])
            self.assertEqual(records[stage]["sha256"], dependencies[stage])
        self.assertIs(records["review"]["passed"], True)

    def check_variant(self, name: str, path: str, replacement: bytes | None) -> None:
        """用真实运行记录还原该步全树，单独改一个文件或删一条记录。"""
        trace = self.sample.copy()
        index = next(i for i, step in enumerate(trace) if step.name == name)
        original = trace[index]
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp)
            for relative, data in sorted(original.after.items()):
                target = root / relative
                if data is None:
                    target.mkdir()
                else:
                    target.write_bytes(data)
            target = root / path
            saved = target.read_bytes()
            if replacement is None:
                target.unlink()
            else:
                self.assertNotEqual(saved, replacement)
                target.write_bytes(replacement)
            trace[index] = replace(original, after=tree(root))
            with self.assertRaisesRegex(AssertionError, re.escape(name) + " .*" + re.escape(path)):
                verify(trace)
            target.write_bytes(saved)
            trace[index] = replace(original, after=tree(root))
            verify(trace)

    def test_v23_changed_newline(self) -> None:
        self.check_variant("13-commit-write", DRAFT_PATH, stamped(DRAFT).encode().replace(b"\r\n", b"\n", 1))

    def test_v23_changed_draft(self) -> None:
        original = self.sample[18].after[DRAFT_PATH]
        self.check_variant("19-commit-repair-S2", DRAFT_PATH, original.replace("五秒".encode(), "六秒".encode(), 1))

    def test_v23_removed_history(self) -> None:
        self.check_variant("21-commit-approve", f"{HISTORY}/02-draft-S2-2026-12-16T09-15.md", None)

    def test_v23_changed_other(self) -> None:
        self.check_variant("09-commit-research", OTHER, b"Keep this draft!")

    def test_v23_skipped_case(self) -> None:
        # 跳过没有改文件的一步，即使前后树完全相同，步骤清单也必须定位缺失。
        trace = self.sample.copy()
        omitted = trace.pop(15)
        with self.assertRaisesRegex(AssertionError, r"缺少步骤 \['16-prepare-reject'\]"):
            verify(trace)
        trace.insert(15, omitted)
        verify(trace)
