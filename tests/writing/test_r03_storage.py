"""G06。V14、V21、V30 的存储边界。真实 CLI 的进程屏障另见事务集成测试。"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_r02_scope import ARTICLE, S, STATE, WRITE, snapshot

SOURCE = f"articles/{S}"
ARCHIVE = f"articles/archived/{S}"
DRAFT = f"{SOURCE}/04-draft.md"
HISTORY = f".zero/writing-history/{S}"
SNAPSHOT = f"{HISTORY}/01-full.md"
EVIDENCE = ".zero/evidence/topic.md"
STYLE = ".zero/style-profile.md"
EXTERNAL = b"author edit\r\n"


class Interrupted(BaseException):
    """只在单元测试中跳过普通异常分支，模拟重启时丢失全部内存记录。"""


class StorageTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        installed = base / "installed"
        shutil.copytree(WRITE / "szw_core", installed, ignore=shutil.ignore_patterns("__pycache__"))
        for setup in (patch.object(sys, "path", [str(installed), *sys.path]), patch.dict(sys.modules)):
            setup.start()
            self.addCleanup(setup.stop)
        for name in ("common", "artifacts", "moves", "storage"):
            sys.modules.pop(name, None)
        self.storage = importlib.import_module("storage")
        self.root = base / "N"
        for directory in (SOURCE, ARCHIVE.rpartition("/")[0], ".zero/writing-history",
                          ".zero/evidence", f"{SOURCE}/附件/.空目录"):
            (self.root / directory).mkdir(parents=True, exist_ok=True)
        self.note = self.root / SOURCE / "附件/.备忘录"
        self.note.write_bytes(b"\x00\xff\r\n")
        for name, data in {".zero/FORMAT": b"2\n", ".zero/szw-config.json": b"{}\n",
                           ARTICLE: b"original", DRAFT: b"draft", STATE: b"active\r\n",
                           STYLE: b"style", EVIDENCE: b"evidence"}.items():
            (self.root / name).write_bytes(data)
        self.original = snapshot(self.root)
        self.journal = self.root / ".szw-journal"
        self.archive = (SOURCE, ARCHIVE)
        self.changes = {ARTICLE: b"archived", STATE: b"closed"}

    def rejected(self, code: int, call, *args, **kwargs) -> str:
        with self.assertRaises(self.storage.Problem) as error:
            call(*args, **kwargs)
        self.assertEqual(error.exception.code, code, error.exception)
        return str(error.exception)

    def restore(self) -> None:
        before = snapshot(self.root)
        info = self.storage.recover(self.root)
        self.assertEqual((info["action"], info["conflicts"]), ("rollback", []))
        self.assertEqual(snapshot(self.root), before)
        self.assertFalse(self.storage.recover(self.root, apply=True)["pending"])
        self.assertFalse(self.storage.recover(self.root, apply=True)["pending"])
        self.assertEqual(snapshot(self.root), self.original)

    def test_v21_build_and_recheck_own_the_same_lock(self) -> None:
        events = []

        def check() -> None:
            self.rejected(11, self.storage.recover, self.root)
            self.assertFalse(self.journal.exists())
            events.append("check")

        def build() -> tuple:
            self.rejected(11, self.storage.apply, self.root, {})
            events.append("build")
            return {}, (), None, check, {"updated": False}

        self.assertEqual(self.storage.transaction(self.root, build), {"updated": False})
        self.assertEqual(events, ["build", "check"])
        self.assertEqual(snapshot(self.root), self.original)

    def test_v21_all_stage_outputs_roll_back_in_reverse(self) -> None:
        targets = (DRAFT, ARTICLE, SNAPSHOT, EVIDENCE, STYLE, STATE)
        updates = {name: name.encode() for name in targets}
        for stop in targets:
            changes = []

            def publish(stage: Path, target: Path) -> None:
                (link if target == self.root / SNAPSHOT else replace)(stage, target)
                changes.append(str(target.relative_to(self.root)))
                if len(changes) == targets.index(stop) + 1:
                    raise OSError(5, "injected", str(target))

            replace, link = os.replace, os.link
            with self.subTest(target=stop), patch.object(os, "replace", publish), patch.object(os, "link", publish):
                self.rejected(11, self.storage.apply, self.root, updates, dirs=(HISTORY,))
                first = list(targets[:targets.index(stop) + 1])
                self.assertEqual(changes, first + [n for n in reversed(first) if n != SNAPSHOT])
                self.assertEqual(snapshot(self.root), self.original)

    def test_v30_next_target_replaced_with_identical_bytes(self) -> None:
        replace = os.replace
        state = self.root / STATE
        duplicate = self.root.parent / "other"
        duplicate.write_bytes(state.read_bytes())
        identity = duplicate.stat()

        def compete(stage: Path, target: Path) -> None:
            replace(stage, target)
            if target == self.root / ARTICLE and duplicate.exists():
                replace(duplicate, state)

        with patch.object(os, "replace", compete):
            self.assertIn(STATE, self.rejected(10, self.storage.apply, self.root, self.changes))
        self.assertTrue(os.path.samestat(state.stat(), identity))
        self.assertEqual(snapshot(self.root), self.original)

    def test_v30_author_replaces_new_file_after_final_check(self) -> None:
        (self.root / HISTORY).mkdir()
        actual = self.root / SNAPSHOT
        before = snapshot(self.root)
        link = os.link

        def compete(stage: Path, target: Path) -> None:
            target.write_bytes(EXTERNAL)
            link(stage, target)

        with patch.object(os, "link", compete):
            message = self.rejected(11, self.storage.apply, self.root, {ARTICLE: b"x", SNAPSHOT: b"y"})
        self.assertIn(SNAPSHOT, message)
        self.assertEqual(snapshot(self.root), {**before, actual: ("file", EXTERNAL)})

    def test_v30_unknown_child_of_created_directory_is_reported(self) -> None:
        unknown = f"{HISTORY}/notes.txt"
        extra = self.root / unknown

        def interrupt(journal) -> None:
            extra.write_bytes(EXTERNAL)
            raise Interrupted

        with patch.object(self.storage._Journal, "_verify_files", interrupt), self.assertRaises(Interrupted):
            self.storage.apply(self.root, {SNAPSHOT: b"copy"}, dirs=(HISTORY,))
        blocked = snapshot(self.root)
        self.assertEqual(self.storage.recover(self.root)["conflicts"], [unknown])
        self.rejected(11, self.storage.recover, self.root, apply=True)
        self.assertEqual(snapshot(self.root), blocked)
        extra.rename(self.root.parent / "kept")
        self.restore()

    def test_v30_conflicting_edits_block_recovery_until_resolved(self) -> None:
        draft = self.root / DRAFT
        state = self.root / STATE
        replace = os.replace

        def compete(stage: Path, target: Path) -> None:
            if target == state:
                draft.write_bytes(EXTERNAL)
                raise OSError(5, "injected", str(target))
            replace(stage, target)

        with patch.object(os, "replace", compete):
            self.rejected(11, self.storage.apply, self.root, {DRAFT: b"new", STATE: b"updated"})
        self.assertEqual(draft.read_bytes(), EXTERNAL)
        blocked = snapshot(self.root)
        self.assertEqual(self.storage.recover(self.root)["conflicts"], [DRAFT])
        self.rejected(11, self.storage.recover, self.root, apply=True)
        self.assertEqual(snapshot(self.root), blocked)
        draft.write_bytes(b"new")
        self.restore()

    def test_v30_changed_attachment_stops_archive_before_rename(self) -> None:
        def check() -> None:
            self.note.write_bytes(EXTERNAL)

        message = self.rejected(10, self.storage.apply, self.root, self.changes,
                                move=self.archive, check=check)
        self.assertIn(self.note.name, message)
        self.assertEqual(snapshot(self.root), {**self.original, self.note: ("file", EXTERNAL)})

    def interrupt_archive(self, *, moved: bool) -> None:
        rename = self.storage.moves.rename_exclusive

        def interrupt(source: Path, target: Path) -> None:
            if moved:
                rename(source, target)
            raise Interrupted

        with patch.object(self.storage.moves, "rename_exclusive", interrupt), self.assertRaises(Interrupted):
            self.storage.apply(self.root, self.changes, move=self.archive)
        self.assertEqual((self.root / ARCHIVE).exists(), moved)
        self.assertEqual((self.root / SOURCE).exists(), not moved)

    def test_v14_archive_interrupted_before_rename(self) -> None:
        self.interrupt_archive(moved=False)
        self.restore()

    def test_v30_reverse_archive_is_exclusive_even_for_empty_directory(self) -> None:
        self.interrupt_archive(moved=True)
        partial = snapshot(self.root)
        source = self.root / SOURCE
        rename = self.storage.moves.rename_exclusive

        def compete(old: Path, target: Path) -> None:
            target.mkdir()
            rename(old, target)

        with patch.object(self.storage.moves, "rename_exclusive", compete):
            message = self.rejected(11, self.storage.recover, self.root, apply=True)
        self.assertIn(SOURCE, message)
        self.assertIn(SOURCE, self.storage.recover(self.root)["conflicts"])
        self.assertEqual(snapshot(self.root), {**partial, source: ("dir", b"")})
        source.rename(self.root.parent / "kept")
        self.restore()

    def test_v30_recheck_rollback_target_after_staging_original(self) -> None:
        self.interrupt_archive(moved=True)
        stage = self.storage._Journal._stage
        state = self.root / STATE

        def compete(journal, name: str, *, restore: bool = False) -> int:
            inode = stage(journal, name, restore=restore)
            if restore and name == STATE:
                state.write_bytes(EXTERNAL)
            return inode

        with patch.object(self.storage._Journal, "_stage", compete):
            self.rejected(11, self.storage.recover, self.root, apply=True)
        self.assertEqual(state.read_bytes(), EXTERNAL)
        self.assertEqual(self.storage.recover(self.root)["conflicts"], [STATE])
        state.write_bytes(self.changes[STATE])
        self.restore()
