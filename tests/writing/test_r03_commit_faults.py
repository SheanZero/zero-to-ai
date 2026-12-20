"""V21、V30。在实际 CLI 子进程的文件系统调用前后停住，父进程从锁外核对和改写。"""

from __future__ import annotations

import os
import signal

from faults import pause
from flow import (DRAFT, EVIDENCE, HISTORY, REPAIR, S, STATE, STYLE, PipelineCase, snapshot)
from output_fixture import HEADER, stamped
from test_r02_guides import approve

ARTICLE = f"articles/{S}/ARTICLE.md"
DRAFT_PATH = f"articles/{S}/04-draft.md"
INDEX = f"{HISTORY}/INDEX.md"
JOURNAL = ".szw-journal"
EXTERNAL = "另一位作者保留的内容。  \r\n".encode()


class CommitFaultTests(PipelineCase):
    def _restore(self, expected: dict, action: str = "rollback") -> None:
        """检查现场本身只读。首次恢复对比整棵树，第二次不得产生写入。"""
        status = self.command("recover")
        self.assertEqual((status["pending"], status["action"], status["conflicts"]),
                         (True, action, []))
        self.assertFalse(self.command("recover", "--apply", readonly=False)["pending"])
        self.assertEqual(snapshot(self.root), expected)
        self.assertEqual(self.command("recover", "--apply"), {"pending": False})

    def _blocked(self, conflict: str) -> None:
        self.assertTrue((self.root / JOURNAL).is_file())
        self.assertIn(conflict, self.command("recover")["conflicts"])
        self.command("recover", "--apply", code=11)
        self.command("config", "set", "writing_lang", "en", code=11)
        self.command("progress", code=11)

    def _fail_publish(self, stage: str, *points: str, **scope) -> None:
        args, data = self.request(stage, **scope)
        before = snapshot(self.root)
        for point in points:
            with self.subTest(phase=stage, boundary=point):
                with pause(self.cli, self.root, *args, data=data, at=point) as worker:
                    self.assertNotEqual((self.root / ARTICLE).read_bytes(), before[self.root / ARTICLE][1])
                    self.check(worker.resume(fail=True), 11)
                self.assertEqual(snapshot(self.root), before)
                self.assertEqual(self.command("recover"), {"pending": False})
        self.command(*args, data=data, readonly=False)

    def test_v21_existing_evidence_and_style_and_new_history_rollback(self) -> None:
        """旧证据、确认区、阶段稿和新增快照必须在一个事务内。"""
        self.through("discuss")
        prefix = b"# Source notes  \r\n\r\nNo trailing newline"
        (self.root / EVIDENCE).write_bytes(prefix)
        (self.root / STYLE).write_bytes(prefix)
        self._fail_publish("research", f"before:replace:{EVIDENCE}", f"after:replace:{EVIDENCE}")
        self.assertTrue((self.root / EVIDENCE).read_bytes().startswith(HEADER.encode() + prefix))
        self.submit("outline")
        self._fail_publish("write", f"after:link:{HISTORY}/01-draft-full-*.md",
                           f"after:link:{INDEX}", f"after:replace:{STATE}", "before:commit")
        self._fail_publish("write", f"after:replace:{DRAFT_PATH}", f"before:replace:{INDEX}",
                           f"after:replace:{INDEX}", f"before:replace:{STATE}", section="S2")
        self.assertEqual(len(list((self.root / HISTORY).glob("[0-9]*.md"))), 2)
        self._fail_publish("review", f"before:replace:{STYLE}", f"after:replace:{STYLE}")
        self.assertTrue((self.root / STYLE).read_bytes().startswith(HEADER.encode() + prefix))

    def test_v21_kill_first_replacement_and_fail_during_rollback(self) -> None:
        args, data = self.request("discuss")
        before = snapshot(self.root)
        with pause(self.cli, self.root, *args, data=data, at=f"after:replace:{ARTICLE}") as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        report = self.command("recover")
        self.assertEqual(report["paths"], [ARTICLE])
        self.assertFalse((self.article / "01-brief.md").exists())
        self.command("progress", code=11)
        self.command(*args, data=data, code=11)
        with pause(self.cli, self.root, "recover", "--apply", at=f"before:replace:{ARTICLE}") as worker:
            self.check(worker.resume(fail=True), 11)
        self.command(*args, data=data, code=11)
        self._restore(before)
        self.submit("discuss")

    def test_v21_kill_after_commit_only_cleans_up(self) -> None:
        self.through("write")
        args, data = self.request("review")
        with pause(self.cli, self.root, *args, data=data, at="after:commit") as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        self.command("progress", code=11)
        self.command(*args, data=data, code=11)
        profile = self.root / STYLE
        profile.write_bytes(profile.read_bytes() + EXTERNAL)
        committed = snapshot(self.root)
        committed.pop(self.root / JOURNAL)
        self._restore(committed, "cleanup")
        self.command(*args, data=data, code=10)
        self.submit("review")
        self.assertEqual(snapshot(self.root), committed)

    def test_v30_next_target_changed_after_first_publication(self) -> None:
        """下一项为已有阶段稿或索引。外部原子替换后，身份和原字节都要保留。"""
        self.through("write")
        for name in (DRAFT_PATH, STATE):
            with self.subTest(name=name):
                args, data = self.request("write", section="S2")
                path = self.root / name
                before = snapshot(self.root)
                data_external = path.read_bytes() + b"\r\n" + EXTERNAL
                with pause(self.cli, self.root, *args, data=data, at=f"after:replace:{ARTICLE}") as worker:
                    self.assertNotEqual((self.root / ARTICLE).read_bytes(), before[self.root / ARTICLE][1])
                    self.assertEqual(path.read_bytes(), before[path][1])
                    other = self.base / "other-editor"
                    other.write_bytes(data_external)
                    identity = other.stat()
                    other.replace(path)
                    result = worker.resume()
                self.check(result, 10)
                self.assertIn(name.encode(), result.stderr)
                self.assertTrue(os.path.samestat(identity, path.stat()))
                self.assertEqual(snapshot(self.root), {**before, path: ("file", data_external)})
                if name == DRAFT_PATH:
                    self.submit("write", action="revalidate")
        self.submit("write", section="S2")
        self.assertIn(REPAIR.encode(), (self.root / DRAFT_PATH).read_bytes())
        for name in (DRAFT_PATH, STATE):
            self.assertIn(EXTERNAL, (self.root / name).read_bytes())

    def test_v30_absent_target_claimed_before_or_after_final_check(self) -> None:
        self.through("outline")
        path = self.root / DRAFT_PATH
        args, data = self.request("write")
        before = snapshot(self.root)
        for point, code in ((f"after:replace:{ARTICLE}", 10), (f"before:link:{DRAFT_PATH}", 11)):
            with self.subTest(point=point):
                with pause(self.cli, self.root, *args, data=data, at=point) as worker:
                    self.assertFalse(path.exists())
                    path.write_bytes(EXTERNAL)
                    result = worker.resume()
                self.check(result, code)
                self.assertIn(DRAFT_PATH.encode(), result.stderr)
                self.assertEqual(snapshot(self.root), {**before, path: ("file", EXTERNAL)})
                path.rename(self.base / str(code))
        self.submit("write")
        self.assertEqual(path.read_bytes(), stamped(DRAFT).encode())

    def test_v30_published_draft_changed_then_index_fails(self) -> None:
        self.through("write")
        args, data = self.request("write", section="S2")
        before = snapshot(self.root)
        path = self.root / DRAFT_PATH
        with pause(self.cli, self.root, *args, data=data, at=f"before:replace:{STATE}") as worker:
            published = path.read_bytes()
            self.assertIn(REPAIR.encode(), published)
            path.write_bytes(EXTERNAL)
            result = worker.resume(fail=True)
        self.check(result, 11)
        self.assertIn(DRAFT_PATH.encode(), result.stderr)
        self._blocked(DRAFT_PATH)
        self.assertEqual(path.read_bytes(), EXTERNAL)
        path.write_bytes(published)
        self._restore(before)
        self.submit("write", section="S2")

    def test_v30_edit_new_output_during_explicit_rollback(self) -> None:
        """首次检查无冲突。撤销 STATE 后手改下一项，显式恢复不得按旧清单删除。"""
        self.through("write")
        args, data = self.request("review")
        before = snapshot(self.root)
        with pause(self.cli, self.root, *args, data=data, at="before:commit") as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        self.assertEqual(self.command("recover")["conflicts"], [])
        profile = self.root / STYLE
        published = profile.read_bytes()
        with pause(self.cli, self.root, "recover", "--apply", at=f"after:replace:{STATE}") as worker:
            self.assertEqual(self.state.read_bytes(), before[self.state][1])
            profile.write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 11)
        self.assertIn(STYLE.encode(), result.stderr)
        self._blocked(STYLE)
        self.assertEqual(profile.read_bytes(), EXTERNAL)
        profile.write_bytes(published)
        self._restore(before)
        self.submit("review")

    def test_v30_kill_while_removing_history_and_retry_recovery(self) -> None:
        self.through("outline")
        args, data = self.request("write")
        before = snapshot(self.root)
        with pause(self.cli, self.root, *args, data=data, at="before:commit") as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        with pause(self.cli, self.root, "recover", "--apply", at=f"after:unlink:{INDEX}") as worker:
            self.check(worker.kill(), -signal.SIGKILL)
        self.assertFalse((self.root / INDEX).exists())
        self.assertTrue((self.root / HISTORY).is_dir())
        self._restore(before)
        self.submit("write")

    def test_v30_archive_claimed_between_registration_and_move(self) -> None:
        args, data = self.request("discuss", action="abort")
        before = snapshot(self.root)
        target = self.root / "articles/archived" / S
        with pause(self.cli, self.root, *args, data=data, at=f"after:replace:{STATE}") as worker:
            target.mkdir()
            (target / "note").write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 10)
        self.assertIn(str(target.relative_to(self.root)).encode(), result.stderr)
        expected = {**before, target: ("dir", b""), target / "note": ("file", EXTERNAL)}
        self.assertEqual(snapshot(self.root), expected)
        target.rename(self.base / "preserved")
        self.submit("discuss", action="abort")
        self.assertFalse(self.article.exists())
        self.assertTrue((target / "ARTICLE.md").is_file())

    def test_v30_guide_changed_before_publication_or_during_rollback(self) -> None:
        first, second = (self.root / name for name in ("CLAUDE.md", "AGENTS.md"))
        for guide in (first, second):
            guide.write_bytes(b"author note\r\n")
        before = snapshot(self.root)
        args = ("guides", "--apply")
        data = approve(self.command("guides"))
        with pause(self.cli, self.root, *args, data=data, at="before:replace:AGENTS.md") as worker:
            published = first.read_bytes()
            first.write_bytes(EXTERNAL)
            self.check(worker.resume(fail=True), 11)
        self._blocked(first.name)
        self.assertEqual(first.read_bytes(), EXTERNAL)
        first.write_bytes(published)
        self._restore(before)
        with pause(self.cli, self.root, *args, data=data, at="after:replace:CLAUDE.md") as worker:
            second.write_bytes(EXTERNAL)
            result = worker.resume()
        self.check(result, 10)
        self.assertIn(second.name.encode(), result.stderr)
        self.assertEqual(snapshot(self.root), {**before, second: ("file", EXTERNAL)})
        self.command(*args, data=approve(self.command("guides")), readonly=False)
        self.assertTrue(second.read_bytes().startswith(EXTERNAL))
