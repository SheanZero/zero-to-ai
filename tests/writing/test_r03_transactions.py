"""R03 V14–V16。隔离安装版 CLI 的失效、转文顺序、排他移动与中断恢复。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

from faults import pause
from output_fixture import PROFILE, TYPE
from test_r02_scope import S, STATE, T, WRITE, snapshot
from test_r03_reading import ACTIVE, BRIEF, OUTLINE, RESEARCH, ROW_T, metadata

CONFIG = ".zero/szw-config.json"
SET = ("config", "set", "writing_lang", "en")
NEW = ("new", "--slug", S, "--type", TYPE, "--title", "一条想法")
ABORT = ("abort", "discuss", "--slug", S)
SERIES = "series/practice/INDEX.md"
PENDING = "inbox/pending/idea.md"
DONE = "inbox/done/idea.md"
ARCHIVE = f"articles/archived/{S}"
JOURNAL = ".szw-journal"
SOURCE = "一个原始想法  \r\n\r\n还有第二段。\r\n".encode()
EXTERNAL = "来自另一工具的新内容。\r\n".encode()
PREFIX = "# 工程实践\r\n\r\n已有条目  \r\n".encode()
ALTERNATE = "2026-12-alternate"


def convert(slug: str = S) -> tuple[str, ...]:
    return ("new", "--slug", slug, "--type", TYPE, "--title", "一条想法",
            "--series", "practice", "--from-inbox", "idea")


class TransactionTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "N"
        self.root.mkdir()
        install = self.base / "installed"
        shutil.copytree(WRITE, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = install / "szw_core/cli.py"
        self.command("init", str(self.root), "--profile", data=PROFILE, readonly=False)
        self.assertEqual(self.command("check")["root"], str(self.root))
        self.state = self.root / STATE
        self.pending = self.root / PENDING
        self.done = self.root / DONE
        self.series = self.root / SERIES
        self.article = self.root / "articles" / S
        self.archive = self.root / ARCHIVE
        self.pending.write_bytes(SOURCE)
        self.series.parent.mkdir()
        self.series.write_bytes(PREFIX)

        # 旁稿和已有活动行均为独立夹具，不能被本次操作重排或清空。
        other = self.root / "articles" / T
        other.mkdir()
        for name, body in (("ARTICLE.md", metadata(T, "draft_done")), ("01-brief.md", BRIEF),
                           ("02-research.md", RESEARCH), ("03-outline.md", OUTLINE),
                           ("04-draft.md", "Keep this draft")):
            (other / name).write_bytes(body.encode())
        index = self.state.read_bytes().replace(ACTIVE.encode(), f"{ACTIVE}\n{ROW_T}".encode(), 1)
        self.state.write_bytes(index.replace(b"Articles in progress: 0", b"Articles in progress: 1"))

    def check(self, result: subprocess.CompletedProcess, code: int) -> dict:
        self.assertEqual(result.returncode, code, result)
        if code:
            self.assertEqual(result.stdout, b"")
            if code == -signal.SIGKILL:
                self.assertEqual(result.stderr, b"")
            else:
                self.assertIn("请", result.stderr.decode())
                self.assertNotIn(b"Traceback", result.stderr)
            return {}
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def command(self, *args: str, data: dict | None = None, code: int = 0,
                readonly: bool = True, cwd: Path | None = None) -> dict:
        before = snapshot(self.root)
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=cwd or self.root,
                                input=json.dumps(data or {}).encode(), capture_output=True, timeout=10)
        if readonly:
            self.assertEqual(before, snapshot(self.root), args)
        return self.check(result, code)

    def assert_changed(self, before: dict, *names: str) -> None:
        after = snapshot(self.root)
        changed = {str(p.relative_to(self.root)) for p in before.keys() | after.keys()
                   if before.get(p) != after.get(p)}
        self.assertEqual(changed, set(names))

    def assert_registered(self, before: dict, *, slug: str = S,
                          moved: bool = True, writing: bool = False) -> None:
        """在父进程读磁盘。不使用核心解析器、子进程响应或恢复日志判定是否已登记。"""
        article = f"articles/{slug}"
        changes = [article, f"{article}/ARTICLE.md", STATE, SERIES]
        if moved:
            changes.extend((PENDING, DONE))
            self.assertFalse(self.pending.exists())
            self.assertEqual(self.done.read_bytes(), before[self.pending][1])
        else:
            self.assertEqual(self.pending.read_bytes(), before[self.pending][1])
            self.assertFalse(self.done.exists())
        if writing:
            changes.append(JOURNAL)
        self.assert_changed(before, *changes)
        header = (self.root / article / "ARTICLE.md").read_bytes().split(b"---\n")[1].splitlines()
        for field in (f"slug: {slug}", "status: created", "linked_series: practice", "linked_inbox: idea"):
            self.assertEqual(header.count(field.encode()), 1, field)
        active, completed = self.state.read_text(encoding="utf-8").split("## Recently Completed")
        self.assertEqual(active.count(ROW_T), 1)
        self.assertEqual(active.count(f"| {slug} |"), 1)
        self.assertIn(f"| {slug} | created |", active)
        self.assertNotIn(slug, completed)
        series = self.series.read_bytes()
        self.assertTrue(series.startswith(PREFIX))
        self.assertEqual(series.count(slug.encode()), 1)
        self.assertIn(f"`{slug}` — 一条想法".encode(), series)
        self.assertIn(before[self.pending][1], (self.root / article / "ARTICLE.md").read_bytes())

    def retry(self) -> None:
        before = snapshot(self.root)
        self.command(*convert(), readonly=False)
        self.assert_registered(before)

    def archive_request(self) -> dict:
        if not self.article.exists():
            self.command(*NEW, readonly=False)
            (self.article / "notes/empty").mkdir(parents=True)
            (self.article / "notes/.original").write_bytes(b"\xff\x00\x01\r\n")
            (self.article / "draft.txt").write_bytes(b"Unpublished draft\r\n")
        prepared = self.command("prepare", "discuss", "--slug", S, "--action", "abort")
        return {"version": prepared["version"], "reason": "与旧文章重复", "confirmed": True}

    def assert_archived(self, before: dict) -> None:
        """允许稿件整体移动，仅文章元数据和索引可以改变字节。"""
        expected = {}
        for path, info in before.items():
            if path.is_relative_to(self.article):
                path = self.archive / path.relative_to(self.article)
            expected[path] = info
        meta = self.archive / "ARTICLE.md"
        actual = snapshot(self.root)
        for path in (meta, self.state):
            self.assertNotEqual(expected.pop(path), actual.pop(path))
        self.assertEqual(actual, expected)
        self.assertIn(b"status: archived", meta.read_bytes())
        active, completed = self.state.read_text(encoding="utf-8").split("## Recently Completed")
        self.assertNotIn(S, active)
        self.assertEqual(active.count(ROW_T), 1)
        self.assertEqual(completed.count(f"| {S} |"), 1)
        self.assertRegex(completed, rf"\| {S} \| \d{{4}}-\d{{2}}-\d{{2}} \| archived \|")

    def recover(self, expected: dict, action: str = "rollback") -> None:
        status = self.command("recover")
        self.assertTrue(status["pending"])
        self.assertEqual((status["action"], status["conflicts"]), (action, []))
        self.assertFalse(self.command("recover", "--apply", readonly=False)["pending"])
        self.assertEqual(snapshot(self.root), expected)
        self.assertFalse(self.command("recover", "--apply")["pending"])

    def test_v14_configuration_and_creation_rollback(self) -> None:
        before = snapshot(self.root)
        for args, name in ((SET, CONFIG), (NEW, STATE)):
            for side in ("before", "after"):
                with self.subTest(file=name, side=side):
                    with pause(self.cli, self.root, *args, at=f"{side}:replace:{name}") as worker:
                        self.assertEqual((self.root / name).read_bytes() == before[self.root / name][1],
                                         side == "before")
                        self.check(worker.resume(fail=True), 11)
                    self.assertEqual(snapshot(self.root), before)
            self.assertFalse(self.command("recover")["pending"])

    def test_v14_archive_rollback_then_single_success(self) -> None:
        data = self.archive_request()
        before = snapshot(self.root)
        for point in (f"after:replace:{STATE}", f"after:move:{ARCHIVE}", "before:commit"):
            with self.subTest(point=point):
                with pause(self.cli, self.root, *ABORT, at=point, data=data) as worker:
                    if point != f"after:replace:{STATE}":
                        self.assertFalse(self.article.exists())
                        self.assertTrue((self.archive / "notes/.original").exists())
                    self.check(worker.resume(fail=True), 11)
                self.assertEqual(snapshot(self.root), before)
        self.command(*ABORT, data=data, readonly=False)
        self.assert_archived(before)
        self.command(*ABORT, data=data, code=10)

    def test_v14_archive_occupied_before_and_after_prepare(self) -> None:
        prepared = self.archive_request()
        self.archive.mkdir()
        (self.archive / "draft.txt").write_bytes(EXTERNAL)
        self.command(*ABORT, data=prepared, code=10)
        self.command(*ABORT, data=self.archive_request(), code=6)

    def test_v14_archive_directory_claimed_after_last_check(self) -> None:
        """普通 rename 可覆盖空目录，特意留空并比较目录身份。"""
        data = self.archive_request()
        before = snapshot(self.root)
        with pause(self.cli, self.root, *ABORT, at=f"before:move:{ARCHIVE}", data=data) as worker:
            self.archive.mkdir()
            claimed = self.archive.stat()
            result = worker.resume()
        self.check(result, 11)
        self.assertIn(ARCHIVE.encode(), result.stderr)
        self.assertTrue(os.path.samestat(claimed, self.archive.stat()))
        self.assertEqual(snapshot(self.root), {**before, self.archive: ("dir", b"")})
        self.archive.rename(self.base / "kept")
        self.command(*ABORT, data=self.archive_request(), readonly=False)
        self.assert_archived(before)

    def test_v14_archive_content_changed_after_kill(self) -> None:
        data = self.archive_request()
        before = snapshot(self.root)
        with pause(self.cli, self.root, *ABORT, at=f"after:move:{ARCHIVE}", data=data) as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        external = self.archive / "notes/.original"
        original = external.read_bytes()
        external.write_bytes(EXTERNAL)
        self.assertIn(f"{ARCHIVE}/notes/.original", self.command("recover")["conflicts"])
        self.command("recover", "--apply", code=11)
        self.command(*SET, code=11)
        self.assertEqual(external.read_bytes(), EXTERNAL)
        external.write_bytes(original)
        self.recover(before)

    def test_v15_preflight_preserves_material(self) -> None:
        self.command(*convert(), code=1, cwd=self.base)
        self.command(*convert(T), code=2)
        self.series.rename(self.base / "index")
        self.command(*convert(), code=7)
        (self.base / "index").rename(self.series)
        self.done.write_bytes(EXTERNAL)
        self.command(*convert(), code=9)
        self.done.rename(self.base / "saved")
        self.state.write_bytes(self.state.read_bytes().replace(ACTIVE.encode(), b"invalid"))
        self.command(*convert(), code=8)
        self.assertEqual(self.pending.read_bytes(), SOURCE)

    def test_v15_reject_external_links(self) -> None:
        outside = self.base / "outside"
        self.pending.rename(outside)
        for link in (os.link, os.symlink):
            with self.subTest(link=link.__name__):
                link(outside, self.pending)
                self.command(*convert(), code=9)
                self.assertEqual(outside.read_bytes(), SOURCE)
                self.pending.unlink()
        outside.rename(self.pending)
        self.done.parent.rename(outside)
        self.done.parent.symlink_to(outside, target_is_directory=True)
        self.command(*convert(), code=9)
        self.assertEqual(list(outside.iterdir()), [])

    def test_v15_source_identity_survives_retries(self) -> None:
        self.retry()
        self.command(*convert(), code=2)
        self.command(*convert(ALTERNATE), code=9)
        self.pending.write_bytes(EXTERNAL)
        self.command(*convert(ALTERNATE), code=9)
        self.done.rename(self.base / "preserved.md")
        # 再次出现同名素材时，已登记来源仍有效，不能只看 done 是否存在。
        self.command(*convert(ALTERNATE), code=9)
        self.assertEqual(self.pending.read_bytes(), EXTERNAL)
        self.assertEqual((self.base / "preserved.md").read_bytes(), SOURCE)
        self.command(*ABORT, data=self.archive_request(), readonly=False)
        self.command(*convert(ALTERNATE), code=9)

    def test_v15_two_processes_one_source(self) -> None:
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at="before:lock") as first, \
             pause(self.cli, self.root, *convert(ALTERNATE), at="before:lock") as second:
            first.release()
            second.release()
            results = {S: first.result(), ALTERNATE: second.result()}
        self.assertIn(sorted(p.returncode for p in results.values()), ([0, 9], [0, 11]), results)
        winner, = (slug for slug, p in results.items() if p.returncode == 0)
        loser, = (slug for slug in results if slug != winner)
        self.check(results[winner], 0)
        # 竞争者可能在锁已释放后才得到调度，届时应拒绝已使用的来源。
        self.check(results[loser], results[loser].returncode)
        self.assert_registered(before, slug=winner)
        self.command(*convert(loser), code=9)

    def test_v16_registrations_on_disk_before_rename(self) -> None:
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at=f"before:move:{DONE}") as worker:
            self.assert_registered(before, moved=False, writing=True)
            self.command(*convert(ALTERNATE), code=11)
            self.command("recover", "--apply", code=11)
            self.check(worker.resume(), 0)
        self.assert_registered(before)

    def test_v16_series_edited_after_state_publication(self) -> None:
        """前两个写入已生效，下一份索引被人手改时只能撤销自己的前两项。"""
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at=f"after:replace:{STATE}") as worker:
            self.series.write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 10)
        self.assertIn(SERIES.encode(), result.stderr)
        self.assertEqual(snapshot(self.root), {**before, self.series: ("file", EXTERNAL)})

    def test_v16_series_and_move_failures(self) -> None:
        before = snapshot(self.root)
        for point in (f"before:replace:{SERIES}", f"after:replace:{SERIES}",
                      f"before:move:{DONE}", f"after:move:{DONE}", "before:commit"):
            with self.subTest(point=point):
                with pause(self.cli, self.root, *convert(), at=point) as worker:
                    self.check(worker.resume(fail=True), 11)
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.command("recover")["pending"])
        self.retry()

    def compete(self, point: str, path: str, code: int) -> None:
        """锁外用不同 inode 和字节抢占一端，另一端以及三份登记均需按原件核验。"""
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at=point) as worker:
            self.assert_registered(before, moved=False, writing=True)
            replacement = self.base / "replacement"
            replacement.write_bytes(EXTERNAL)
            external = self.root / path
            replacement.replace(external)
            identity = external.stat()
            result = worker.resume()
        self.check(result, code)
        self.assertIn(path.encode(), result.stderr)
        self.assertTrue(os.path.samestat(identity, external.stat()))
        self.assertEqual(snapshot(self.root), {**before, external: ("file", EXTERNAL)})
        if path == DONE:
            self.done.rename(self.base / "kept")
        self.retry()  # 若 pending 已更换，必须重新取材。

    def test_v16_done_created_before_final_check(self) -> None:
        self.compete("before:move-check", DONE, 10)

    def test_v16_pending_replaced_before_final_check(self) -> None:
        self.compete("before:move-check", PENDING, 10)

    def test_v16_done_created_after_final_check(self) -> None:
        self.compete(f"before:move:{DONE}", DONE, 11)

    def test_v16_external_change_immediately_after_move(self) -> None:
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at=f"after:move:{DONE}") as worker:
            self.assert_registered(before, writing=True)
            self.done.write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 11)
        self.assertIn(DONE.encode(), result.stderr)
        self.assertIn(DONE, self.command("recover")["conflicts"])
        self.command("recover", "--apply", code=11)
        self.assertFalse(self.pending.exists())
        self.assertEqual(self.done.read_bytes(), EXTERNAL)
        self.done.write_bytes(SOURCE)
        self.recover(before)
        self.retry()

    def kill_conversion(self) -> dict:
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at=f"after:move:{DONE}") as worker:
            self.assert_registered(before, writing=True)
            self.assertFalse((self.root / JOURNAL).read_bytes().endswith(b' "commit"\n'))
            self.check(worker.kill(), -signal.SIGKILL)
        self.command(*SET, code=11)
        self.command(*convert(ALTERNATE), code=11)
        self.command("progress", code=11)
        return before

    def test_v16_kill_after_move_before_commit(self) -> None:
        before = self.kill_conversion()
        self.recover(before)
        self.retry()

    def test_v16_kill_during_reverse_move(self) -> None:
        before = self.kill_conversion()
        with pause(self.cli, self.root, "recover", "--apply", at=f"after:move:{PENDING}") as worker:
            self.assert_registered(before, moved=False, writing=True)
            self.check(worker.kill(), -signal.SIGKILL)
        self.command(*SET, code=11)
        self.recover(before)
        self.retry()

    def test_v16_recovery_cannot_replace_new_pending(self) -> None:
        before = self.kill_conversion()
        partial = snapshot(self.root)
        with pause(self.cli, self.root, "recover", "--apply", at=f"before:move:{PENDING}") as worker:
            self.pending.write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 11)
        self.assertIn(PENDING.encode(), result.stderr)
        self.assertEqual(snapshot(self.root), {**partial, self.pending: ("file", EXTERNAL)})
        self.assertIn(PENDING, self.command("recover")["conflicts"])
        self.command("recover", "--apply", code=11)
        self.pending.rename(self.base / "kept")
        self.recover(before)
        self.retry()

    def test_v16_kill_after_commit_only_cleans_up(self) -> None:
        before = snapshot(self.root)
        with pause(self.cli, self.root, *convert(), at="after:commit") as worker:
            self.assert_registered(before, writing=True)
            self.check(worker.kill(), -signal.SIGKILL)
        committed = snapshot(self.root)
        committed.pop(self.root / JOURNAL)
        self.recover(committed, "cleanup")
        self.assert_registered(before)
        self.command(*convert(ALTERNATE), code=9)
