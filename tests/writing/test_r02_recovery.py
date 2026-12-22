"""R02 V06、V29，R03 V14、V21。在 /tmp 的真实安装副本上暂停、强杀、恢复，逐字节核对全树。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

from output_fixture import init_input
from test_r02_scope import WRITE, snapshot


# 仅在临时副本的子进程注入。没有依赖业务代码中的测试开关。
PROBE = r'''
import io
import os
from pathlib import Path

root = Path.cwd()
journal = root / ".szw-journal"
target = os.environ["BOUNDARY"]
original_fsync = os.fsync
original_open = io.open
original_fdopen = os.fdopen
synced = set()


def stage_stream(fd, mode, *args, **kwargs):
    """在第一份已发布、第二份尚未发布时，向真实的暂存描述符注入故障。"""
    global target
    stream = original_fdopen(fd, mode, *args, **kwargs)
    if (mode != "wb" or not target or not target.startswith("stage-")
            or b"replacement\n" not in (root / "CLAUDE.md").read_bytes()):
        return stream
    assert b"replacement\n" not in (root / "AGENTS.md").read_bytes()
    stage, = root.glob(".szw-" + "?" * 32)
    assert os.path.samestat(stage.lstat(), os.fstat(fd))
    fault = target
    if fault not in ("stage-persistent", "stage-kill"):
        target = None

    def fail():
        raise OSError(28, "No space left on device", str(stage))

    if fault == "stage-close":
        close = stream.close

        def fail_close():
            close()
            fail()

        stream.close = fail_close
        return stream

    write = stream.write

    def fail_write(data):
        length = 0 if fault in ("stage-zero", "stage-empty-error") else 20
        count = write(data[:length])
        stream.flush()
        if fault in ("stage-zero", "stage-short"):
            return count
        if fault == "stage-replaced":
            stage.unlink()
            stage.write_bytes(data[:length])
        if fault == "stage-linked":
            os.link(stage, root.parent / "extra")
        if fault == "stage-edited":
            stage.write_bytes(b"x" * length)
        if fault == "stage-truncated":
            os.truncate(stage, 10)
        if fault == "stage-kill":
            hit(fault)
        fail()

    stream.write = fail_write
    return stream


def start_stream(mode, *args, **kwargs):
    """F08。只在真实日志描述符或第一行上触发一次，并单独报告命中。"""
    fault = target.removeprefix("start-")

    def mark():
        global target
        (root.parent / "hit").write_text(target)
        target = None

    def fail():
        mark()
        raise OSError(5, "journal start failure", str(journal))

    if fault == "occupied":
        journal.touch(mode=0o600, exist_ok=False)
        mark()
    stream = original_open(journal, mode, *args, **kwargs)
    fd = stream.fileno()
    assert os.fstat(fd).st_mode & 0o777 == 0o600
    if mode == "xb" and fault in ("fchmod", "fstat"):
        original = getattr(os, fault)

        def inject(number, *params):
            if number == fd:
                setattr(os, fault, original)
                fail()
            return original(number, *params)

        setattr(os, fault, inject)
    elif mode == "xb" and fault in ("close", "replaced", "linked", "symlink", "edited"):
        close = stream.close

        def fail_close():
            close()
            if fault == "replaced":
                journal.unlink()
                journal.touch(mode=0o600)
            if fault == "linked":
                os.link(journal, root.parent / "extra")
            if fault == "symlink":
                journal.unlink()
                journal.symlink_to(root / "我的笔记.md")
            if fault == "edited":
                journal.write_bytes(b"external")
            fail()

        stream.close = fail_close
    elif mode == "ab":
        write = stream.write

        def fail_write(line):
            if fault == "foreign-prefix":
                journal.write_bytes(line[:20])  # 原描述符并没有写过这些字节。
                (root.parent / "prefix").write_bytes(line[:20])
                fail()
            count = write(line[:{"empty": 0, "full": len(line)}.get(fault, 20)])
            if fault == "short":
                mark()
                return count
            if fault == "overwritten":
                journal.write_bytes(b"x" * count)
            fail()

        stream.write = fail_write
    return stream


def start_descriptor(path, flags, *args, **kwargs):
    """F09。在首次计划写完、原始独占描述符实际关闭后，再报告一次 EIO。"""
    fd = raw_open(path, flags, *args, **kwargs)
    if Path(path) != journal or not flags & os.O_EXCL:
        return fd
    os.open = raw_open
    close = os.close

    def fail_close(number):
        if number != fd:
            return close(number)
        close(number)
        # 让同号描述符立即被别的文件占用，重试 close 会误关它。
        reused = raw_open(os.devnull, os.O_RDONLY)
        assert reused == fd

        def detect_retry(other):
            if other == reused:
                (root.parent / "retried").touch()
            close(other)

        os.close = detect_retry
        line = journal.read_bytes()
        assert line.endswith(b"\n") and line.count(b"\n") == 1
        (root.parent / "line").write_bytes(line)
        if target == "start-fdclose-replaced":
            journal.rename(root.parent / "original")
            journal.write_bytes(line)
            journal.chmod(0o600)
        if target == "start-fdclose-linked":
            os.link(journal, root.parent / "extra")
        if target == "start-fdclose-mode":
            journal.chmod(0o400)
        if target == "start-fdclose-edited":
            journal.write_bytes(b"!" + line[1:])
        (root.parent / "hit").write_text(target)
        raise OSError(5, "journal descriptor close failure", str(journal))

    os.close = fail_close
    return fd


def open_file(path, mode="r", *args, **kwargs):
    global target
    if mode in ("xb", "ab") and path == journal and target and target.startswith("start-"):
        return start_stream(mode, *args, **kwargs)
    if (mode == "ab" and path == journal
            and target in ("commit-error", "commit-short", "commit-then-undo", "disk-full")):
        records = journal.read_bytes().splitlines()
        if len(records) == 4:  # 计划和三份收据已落盘。只让下一次追加失败。
            assert all(b"replacement\n" in (root / name).read_bytes()
                       for name in ("CLAUDE.md", "AGENTS.md"))
            if target == "commit-short":
                stream = original_open(path, mode, *args, **kwargs)
                write = stream.write
                stream.write = lambda record: write(record[:20])
                target = None
                return stream
            if target != "disk-full":
                target = "restoring" if target == "commit-then-undo" else None
            raise OSError(28, "No space left on device", str(path))
    return original_open(path, mode, *args, **kwargs)


def fsync(fd):
    original_fsync(fd)
    synced.add(os.fstat(fd).st_ino)
    if (target == "commit-synced" and journal.stat().st_ino == os.fstat(fd).st_ino
            and journal.read_bytes().endswith(b' "commit"\n')):
        hit("commit-synced")


def hit(name):
    global target
    if name != target:
        return
    target = None
    if name == "failure":
        raise OSError(5, "write failure", "AGENTS.md")
    if name in ("commit-synced", "cleanup-error"):
        raise OSError(5, "journal failure", str(journal))
    # 只有恢复记录和专栏根目录都已完成 fsync 才通知父进程。
    assert journal.stat().st_ino in synced
    if name != "undo":
        assert root.stat().st_ino in synced
    os.write(int(os.environ["READY"]), b"1")
    os.read(int(os.environ["RESUME"]), 1)


def observe(operation, function):
    def call(path, *args, **kwargs):
        dest = Path(args[0] if operation in ("link", "replace") else path)
        if dest == root / "published" and operation == "mkdir":
            hit("first-directory")
        if dest == root / "AGENTS.md" and operation == "replace":
            hit("failure")
        if dest == root / ".zero/FORMAT" and operation == "link":
            hit("before-format")
        if dest == journal and operation == "unlink":
            hit("committed")
            hit("cleanup-error")
        result = function(path, *args, **kwargs)
        if dest == root / ".zero/guides.json" and operation == "replace":
            hit("restoring")
        if dest == root / "CLAUDE.md" and operation == "replace":
            hit("first-guide")
            hit("undo")
        if dest == root / "published" and operation == "mkdir":
            hit("mkdir-without-receipt")
        if dest == root / ".gitignore" and operation == "link":
            hit("first-file")
        return result
    return call


if target.startswith("start-fdclose"):
    raw_open = os.open
    os.open = start_descriptor
else:
    io.open = open_file
os.fdopen = stage_stream
os.fsync = fsync
for name in ("replace", "link"):
    setattr(os, name, observe(name, getattr(os, name)))
# Python 3.9 的 pathlib 在导入时缓存 os 函数。直接拦截事务实际调用的 Path 方法。
for name in ("mkdir", "unlink"):
    setattr(Path, name, observe(name, getattr(Path, name)))
'''


class RecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.install = base / "installed"
        shutil.copytree(WRITE, self.install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = self.install / "szw_core/cli.py"
        self.root = base / "N"
        self.root.mkdir()
        self.journal = self.root / ".szw-journal"
        self.note = self.root / "我的笔记.md"
        self.note.write_bytes(b"note\r\n\x00\xff")
        (self.root / "glossary").mkdir()
        (self.root / "glossary/term.md").write_bytes(b"kept")
        self.probe = base / "probe"
        self.probe.mkdir()
        (self.probe / "sitecustomize.py").write_text(PROBE, encoding="utf-8")

    def command(self, *args: str, data: dict | None = None, code: int = 0,
                boundary: str | None = None, readonly: bool = False) -> dict:
        args, data = init_input(args, data)
        env = os.environ.copy()
        if boundary:
            env.update(BOUNDARY=boundary, PYTHONPATH=str(self.probe))
        before = snapshot(self.root)
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=self.root, env=env,
                                capture_output=True, input=json.dumps(data or {}).encode(), timeout=10)
        if readonly:
            self.assertEqual(before, snapshot(self.root))
        self.assertEqual(result.returncode, code, result)
        if code:
            self.assertEqual(result.stdout, b"")
            self.assertIn("请", result.stderr.decode())
            self.assertNotIn(b"Traceback", result.stderr)
            return {}
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def interrupt(self, boundary: str, *args: str, data: dict | None = None,
                  edit_next: bool = False) -> None:
        """子进程到达指定边界才发信号。父进程独立读取磁盘，随后杀进程或追加手改。"""
        args, data = init_input(args, data)
        ready, notify = os.pipe()
        resume, release = os.pipe()
        env = dict(os.environ, BOUNDARY=boundary, PYTHONPATH=str(self.probe),
                   READY=str(notify), RESUME=str(resume))
        with tempfile.TemporaryFile(dir="/tmp") as source:
            source.write(json.dumps(data or {}).encode())
            source.seek(0)
            process = subprocess.Popen([sys.executable, "-B", self.cli, *args], cwd=self.root,
                                       env=env, stdin=source, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, pass_fds=(notify, resume))
            os.close(notify)
            os.close(resume)
            try:
                self.assertTrue(select.select([ready], [], [], 10)[0], boundary)
                if os.read(ready, 1) != b"1":
                    self.fail(f"未到达 {boundary}，子进程输出 {process.communicate(timeout=10)}")
                self.assertTrue(self.journal.is_file())
                if boundary == "first-directory":
                    header = self.journal.read_bytes().splitlines()[0]
                    checksum, record = header.split(b" ", 1)
                    self.assertRegex(checksum, b"^[0-9a-f]{64}$")
                    plan = json.loads(record)
                    self.assertEqual(plan["before"], ["glossary", self.note.name])
                    self.assertIn(".zero/FORMAT", plan["files"])
                    self.assertRegex(plan["id"], "^[0-9a-f]{32}$")
                    self.assertFalse((self.root / ".zero").exists())
                self.command("recover", "--apply", code=11, readonly=True)
                if edit_next:
                    (self.root / "AGENTS.md").write_bytes(b"changed elsewhere")
                    os.write(release, b"1")
                else:
                    process.kill()
                out, err = process.communicate(timeout=10)
                self.assertEqual(out, b"")
                if edit_next:
                    self.assertEqual(process.returncode, 10, err)
                    self.assertIn(b"AGENTS.md", err)
                else:
                    self.assertEqual((process.returncode, err), (-signal.SIGKILL, b""))
            finally:
                os.close(ready)
                os.close(release)
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=10)

    def prepare_guides(self) -> dict:
        self.command("init", ".")
        for name in ("CLAUDE.md", "AGENTS.md"):
            path = self.root / name
            path.write_bytes(b"user notes\r\n" + path.read_bytes() + b"\r\ntail")
            template, = self.install.glob("*/templates/" + name)
            raw = template.read_bytes()
            index = raw.index(b"\n", raw.index(b"<!-- szw-init:auto-start")) + 1
            template.write_bytes(raw[:index] + b"replacement\n" + raw[index:])
        preview = self.command("guides", readonly=True)
        self.assertEqual(preview["required"], [])
        return {"version": preview["version"], "confirm": []}

    def start_failure(self, fault: str, *args: str) -> None:
        boundary = "start-" + fault
        self.command(*args, boundary=boundary, code=11)
        hit = self.root.parent / "hit"
        self.assertEqual(hit.read_text(), boundary)
        hit.unlink()

    def test_v14_v21_f08_journal_creation_and_first_write_failure(self) -> None:
        """两种写入均能回到原树，恢复无待办，随后可直接重试。"""
        for args in (("init", "."), ("config", "set", "writing_lang", "en")):
            before = snapshot(self.root)
            for fault in ("fchmod", "fstat", "close", "empty", "short", "partial", "full"):
                with self.subTest(command=args[0], fault=fault):
                    self.start_failure(fault, *args)
                    self.assertEqual(snapshot(self.root), before)
                    self.assertFalse(self.command("recover", readonly=True)["pending"])
                    self.assertFalse(self.command("recover", "--apply", readonly=True)["pending"])
            self.command(*args)
            self.command("check", readonly=True)

    def test_v14_v21_f08_unverified_journal_is_never_removed(self) -> None:
        """空文件、相同前缀及同 inode 的外部改动均不能代替实际写入凭据。"""
        before = snapshot(self.root)
        for fault in ("occupied", "replaced", "linked", "symlink", "edited",
                      "foreign-prefix", "overwritten"):
            with self.subTest(fault=fault):
                self.start_failure(fault, "init", ".")
                expected = ("file", b"")
                if fault == "linked":
                    self.assertTrue(self.journal.samefile(self.root.parent / "extra"))
                if fault == "symlink":
                    expected = ("link", os.fsencode(self.note))
                if fault == "edited":
                    expected = ("file", b"external")
                if fault == "foreign-prefix":
                    expected = ("file", (self.root.parent / "prefix").read_bytes())
                if fault == "overwritten":
                    expected = ("file", b"x" * 20)
                self.assertEqual(snapshot(self.root), {**before, self.journal: expected})
                self.command("recover", "--apply", code=11, readonly=True)
                self.command("init", ".", code=11, readonly=True)
                self.journal.rename(self.root.parent / fault)

    def test_v14_v21_f09_close_error_removes_only_our_initial_plan(self) -> None:
        """实际关闭后报错，不重试描述符，清除本次完整记录，允许原命令直接重试。"""
        for args in (("init", "."), ("config", "set", "writing_lang", "en")):
            with self.subTest(command=args[0]):
                before = snapshot(self.root)
                self.start_failure("fdclose", *args)
                self.assertFalse((self.root.parent / "retried").exists())
                self.assertEqual(snapshot(self.root), before)
                self.assertEqual(self.command("recover", readonly=True), {"pending": False})
                self.command(*args)
                self.command("check", readonly=True)

    def test_v14_v21_f09_close_error_preserves_external_changes(self) -> None:
        """相同字节的替换、额外链接、权限变化和同长度改写都须保留。"""
        before = snapshot(self.root)
        for fault in ("replaced", "linked", "mode", "edited"):
            with self.subTest(fault=fault):
                self.start_failure("fdclose-" + fault, "init", ".")
                self.assertFalse((self.root.parent / "retried").exists())
                line = (self.root.parent / "line").read_bytes()
                expected = b"!" + line[1:] if fault == "edited" else line
                self.assertEqual(snapshot(self.root), {**before, self.journal: ("file", expected)})
                if fault == "replaced":
                    self.assertFalse(self.journal.samefile(self.root.parent / "original"))
                if fault == "linked":
                    self.assertTrue(self.journal.samefile(self.root.parent / "extra"))
                mode = 0o400 if fault == "mode" else 0o600
                self.assertEqual(self.journal.stat().st_mode & 0o777, mode)
                self.command("init", ".", code=11, readonly=True)
                self.journal.rename(self.root.parent / fault)

    def test_v06_second_publication_error_and_external_edit(self) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.command("guides", "--apply", data=payload, boundary="failure", code=11)
        self.assertEqual(before, snapshot(self.root))
        self.interrupt("first-guide", "guides", "--apply", data=payload, edit_next=True)
        before[self.root / "AGENTS.md"] = ("file", b"changed elsewhere")
        self.assertEqual(before, snapshot(self.root))

    def test_v06_incomplete_second_stage_rolls_back_first_guide(self) -> None:
        """F03。未返回完整长度、写入报错、关闭报错都须原样撤销。"""
        payload = self.prepare_guides()
        before = snapshot(self.root)
        for boundary in ("stage-short", "stage-zero", "stage-empty-error",
                         "stage-partial-error", "stage-close"):
            with self.subTest(boundary=boundary):
                self.command("guides", "--apply", data=payload, boundary=boundary, code=11)
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.command("recover", readonly=True)["pending"])
        self.command("guides", "--apply", data=payload)

    def test_v06_persistent_stage_error_allows_later_recovery(self) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.command("guides", "--apply", data=payload, boundary="stage-persistent", code=11)
        status = self.command("recover", readonly=True)
        self.assertEqual((status["paths"], status["conflicts"]), (["CLAUDE.md"], []))
        self.command("guides", "--apply", data=payload, code=11, readonly=True)
        self.command("recover", "--apply")
        self.assertEqual(snapshot(self.root), before)

    def test_v06_unverified_prefix_must_be_preserved(self) -> None:
        """只凭路径或内容前缀不能证明暂存件归属。强杀后也没有存活的写入描述符。"""
        payload = self.prepare_guides()
        before = snapshot(self.root)
        prefix = before[self.root / "AGENTS.md"][1][:20]
        for boundary in ("stage-replaced", "stage-linked", "stage-edited",
                         "stage-truncated", "stage-kill"):
            with self.subTest(boundary=boundary):
                if boundary == "stage-kill":
                    self.interrupt(boundary, "guides", "--apply", data=payload)
                else:
                    self.command("guides", "--apply", data=payload, boundary=boundary, code=11)
                status = self.command("recover", readonly=True)
                stage = self.root / (".szw-" + status["id"])
                self.assertEqual(status["conflicts"], [stage.name])
                expected = {"stage-edited": b"x" * 20, "stage-truncated": prefix[:10]}
                self.assertEqual(stage.read_bytes(), expected.get(boundary, prefix))
                self.command("recover", "--apply", code=11, readonly=True)
                if boundary == "stage-linked":
                    self.assertTrue(stage.samefile(self.root.parent / "extra"))
                stage.rename(self.root.parent / boundary)  # 人工移走冲突原件，再显式撤销。
                self.command("recover", "--apply")
                self.assertEqual(snapshot(self.root), before)

    def test_v06_commit_error_rolls_back_all_three_files(self) -> None:
        """F02。计划和三份收据已写成，提交标记未写成。"""
        payload = self.prepare_guides()
        before = snapshot(self.root)
        for boundary in ("commit-error", "commit-short"):
            with self.subTest(boundary=boundary):
                self.command("guides", "--apply", data=payload, boundary=boundary, code=11)
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse(self.command("recover", readonly=True)["pending"])
        self.command("guides", "--apply", data=payload)

    def test_v06_interrupted_rollback_after_commit_error(self) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.interrupt("commit-then-undo", "guides", "--apply", data=payload)
        partial = snapshot(self.root)
        record = self.root / ".zero/guides.json"
        self.assertEqual(partial[record], before[record])
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.assertNotEqual(partial[self.root / name], before[self.root / name])
        status = self.command("recover", readonly=True)
        self.assertEqual((status["action"], status["conflicts"]), ("rollback", []))
        self.command("recover", "--apply")
        self.assertEqual(snapshot(self.root), before)

    def test_v06_unavailable_rollback_log_preserves_recovery(self) -> None:
        """故障持续到撤销阶段。不能安全记录撤销时保留原件并允许显式重试。"""
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.command("guides", "--apply", data=payload, boundary="disk-full", code=11)
        status = self.command("recover", readonly=True)
        self.assertEqual((status["action"], status["conflicts"]), ("rollback", []))
        self.assertEqual(status["paths"], ["CLAUDE.md", "AGENTS.md", ".zero/guides.json"])
        self.command("guides", "--apply", data=payload, code=11, readonly=True)
        self.command("recover", "--apply")
        self.assertEqual(snapshot(self.root), before)

    def check_cleanup(self, boundary: str) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.command("guides", "--apply", data=payload, boundary=boundary, code=11)
        status = self.command("recover", readonly=True)
        self.assertEqual((status["action"], status["conflicts"]), ("cleanup", []))
        committed = snapshot(self.root)
        committed.pop(self.journal)
        for name in ("CLAUDE.md", "AGENTS.md", ".zero/guides.json"):
            self.assertNotEqual(committed[self.root / name], before[self.root / name])
        self.command("guides", "--apply", data=payload, code=11, readonly=True)
        self.command("recover", "--apply")
        self.assertEqual(snapshot(self.root), committed)
        self.assertFalse(self.command("recover", "--apply", readonly=True)["pending"])

    def test_v06_error_after_marker_fsync(self) -> None:
        self.check_cleanup("commit-synced")

    def test_v06_error_during_cleanup(self) -> None:
        self.check_cleanup("cleanup-error")

    def test_v06_kill_after_first_guide_and_retry(self) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.interrupt("first-guide", "guides", "--apply", data=payload)
        inspection = self.command("recover", readonly=True)
        self.assertEqual(inspection["action"], "rollback")
        self.assertEqual(inspection["paths"], ["CLAUDE.md"])
        self.assertEqual(inspection["conflicts"], [])
        self.command("guides", "--apply", data=payload, code=11, readonly=True)
        self.command("recover", "--apply")
        self.assertEqual(before, snapshot(self.root))
        self.assertFalse(self.command("recover", "--apply", readonly=True)["pending"])
        self.command("guides", "--apply", data=payload)
        for name in ("CLAUDE.md", "AGENTS.md"):
            actual = (self.root / name).read_bytes()
            self.assertTrue(actual.startswith(b"user notes\r\n") and actual.endswith(b"\r\ntail"))
            self.assertEqual(actual.count(b"replacement\n"), 1)

    def test_v06_external_change_and_interrupted_cleanup(self) -> None:
        payload = self.prepare_guides()
        before = snapshot(self.root)
        self.interrupt("first-guide", "guides", "--apply", data=payload)
        first = self.root / "CLAUDE.md"
        ours = first.read_bytes()
        backup = self.root.parent / "original"
        first.rename(backup)
        first.symlink_to(self.note)
        self.command("recover", "--apply", code=11, readonly=True)
        backup.replace(first)
        first.write_bytes(b"new author version")
        self.assertEqual(self.command("recover", readonly=True)["conflicts"], ["CLAUDE.md"])
        self.command("recover", "--apply", code=11, readonly=True)
        first.write_bytes(ours)
        self.interrupt("undo", "recover", "--apply")
        self.command("recover", "--apply")
        self.assertEqual(before, snapshot(self.root))
        self.interrupt("committed", "guides", "--apply", data=payload)
        self.assertEqual(self.command("recover", readonly=True)["action"], "cleanup")
        committed = snapshot(self.root)
        committed.pop(self.journal)
        self.command("recover", "--apply")
        self.assertEqual(committed, snapshot(self.root))

    def test_v29_init_kill_before_and_after_first_publication(self) -> None:
        before = snapshot(self.root)
        for boundary in ("first-directory", "first-file", "before-format"):
            with self.subTest(boundary=boundary):
                self.interrupt(boundary, "init", ".")
                self.assertFalse((self.root / ".zero/FORMAT").exists())
                self.assertEqual((self.root / ".zero/szw-config.json").exists(),
                                 boundary == "before-format")
                status = self.command("recover", readonly=True)
                self.assertTrue(status["initial"] and status["pending"])
                self.assertEqual(status["action"], "rollback")
                self.command("init", ".", code=11, readonly=True)
                self.command("recover", ".", "--apply")
                self.assertEqual(before, snapshot(self.root))
                self.assertFalse(self.command("recover", ".", "--apply", readonly=True)["pending"])
        self.command("init", ".")
        self.assertEqual((self.root / ".zero/FORMAT").read_bytes(), b"2\n")
        self.assertEqual(self.note.read_bytes(), before[self.note][1])

    def test_v29_only_the_staged_new_file_may_have_two_links(self) -> None:
        before = snapshot(self.root)
        self.interrupt("first-file", "init", ".")
        status = self.command("recover", readonly=True)
        stage = self.root / (".szw-" + status["id"])
        target = self.root / ".gitignore"
        self.assertTrue(stage.samefile(target))
        self.assertEqual(stage.stat().st_nlink, 2)
        extra = self.root.parent / "outside"
        os.link(stage, extra)
        self.command("recover", "--apply", code=11, readonly=True)
        self.assertTrue(extra.samefile(target))
        extra.unlink()
        self.command("recover", "--apply")
        self.assertEqual(before, snapshot(self.root))

    def test_v29_unattributed_directory_and_replaced_stage(self) -> None:
        before = snapshot(self.root)
        self.interrupt("mkdir-without-receipt", "init", ".")
        self.assertEqual(self.command("recover", readonly=True)["conflicts"], ["published"])
        self.command("recover", "--apply", code=11, readonly=True)
        (self.root / "published").rmdir()
        self.command("recover", "--apply")
        self.assertEqual(before, snapshot(self.root))

        self.interrupt("before-format", "init", ".")
        status = self.command("recover", readonly=True)
        stage = self.root / (".szw-" + status["id"])
        saved = self.root.parent / "saved"
        stage.rename(saved)
        stage.write_bytes(saved.read_bytes())  # 即使字节相同，也没有本次操作的 inode 凭据。
        self.assertEqual(self.command("recover", readonly=True)["conflicts"], [stage.name])
        self.command("recover", "--apply", code=11, readonly=True)
        saved.replace(stage)
        self.command("recover", "--apply")
        self.assertEqual(before, snapshot(self.root))

    def test_v29_wrong_root_old_directory_and_tampering(self) -> None:
        self.interrupt("first-file", "init", ".")
        original = self.root
        self.root = original.parent / "O"
        shutil.copytree(original, self.root)
        copied = self.root / ".szw-journal"
        self.command("recover", code=11, readonly=True)
        self.command("recover", "--apply", code=11, readonly=True)
        copied.unlink()
        self.command("recover", "--apply", code=1, readonly=True)
        copied.symlink_to(self.journal)
        self.command("recover", "--apply", code=11, readonly=True)
        self.root = original
        raw = self.journal.read_bytes()
        forged = raw.replace(b"COLUMN.md", b"../bad.md")
        self.assertNotEqual(forged, raw)
        self.journal.write_bytes(forged)
        self.command("recover", "--apply", code=11, readonly=True)
        self.journal.write_bytes(raw)
        self.command("recover", "--apply")
        self.assertFalse(self.journal.exists())
