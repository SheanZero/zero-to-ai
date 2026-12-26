"""在专栏目录上短暂互斥。发布前落盘原件，失败逆序撤销，中断后仅显式恢复。"""

from __future__ import annotations

import base64
import fcntl
import hashlib
import io
import json
import os
import re
import stat
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import BinaryIO, Callable, Iterator, Optional

import moves
from common import (JOURNAL_NAME, ORIGINAL, SCOUTING, Problem, has_journal as pending, nearest_root,
                    require_format, safe_path)


def _problem(target: object) -> Problem:
    return Problem(11, f"{target} 写入或恢复冲突，请保留原件并用 recover 检查现场。")


@contextmanager
def _lock(root: Path) -> Iterator[None]:
    """目录本身就是锁对象。进程退出后由内核释放，无须写锁文件或猜测 PID。"""
    try:
        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)
    except BlockingIOError as exc:
        raise Problem(11, f"{root} 正在写入，请稍后用 recover 检查。") from exc
    except OSError as exc:
        raise _problem(exc.filename or root) from exc


def _sync(directory: Path) -> None:
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _stat(path: Path) -> os.stat_result | None:
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def _target(root: Path, name: str, *, staged: Path | None = None) -> Path:
    try:
        return safe_path(root, name, staged=staged)
    except Problem as exc:
        raise _problem(name) from exc


def _snapshot(root: Path, name: str, *, staged: Path | None = None) -> tuple[bytes | None, int, int]:
    """不存在、空文件和特殊文件必须区分。记录 inode 供恢复时确认归属。"""
    path = _target(root, name, staged=staged)
    info = _stat(path)
    if info is None:
        return None, 0o600, 0
    if not stat.S_ISREG(info.st_mode):
        raise _problem(name)
    return path.read_bytes(), info.st_mode & 0o777, info.st_ino


def _allowed(name: str, *, directory: bool = False) -> bool:
    """恢复只认业务实际使用的相对路径，不能借日志处理作者的其他资料。"""
    if directory:
        return (name in (".zero/evidence", ".zero/writing-history", SCOUTING)
                or bool(re.fullmatch(r"(articles|\.zero/writing-history)/[a-z0-9][a-z0-9-]*", name)))
    if name in {"CLAUDE.md", "AGENTS.md", ".zero/guides.json", ".zero/szw-config.json",
                ".zero/STATE.md", ".zero/style-profile.md"}:
        return True
    from artifacts import FILES

    parent, _, filename = name.rpartition("/")
    if re.fullmatch(r"articles/[a-z0-9][a-z0-9-]*", parent):
        return filename in ("ARTICLE.md", ORIGINAL) or filename in FILES.values()
    if parent == SCOUTING:
        return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]*\.md", filename))
    if re.fullmatch(r"series/[^/\\]+", parent):
        return filename == "INDEX.md"
    return bool((parent == ".zero/evidence" or re.fullmatch(
        r"\.zero/writing-history/[a-z0-9][a-z0-9-]*", parent)) and filename.endswith(".md"))


def _encode(data: bytes | None) -> str | None:
    return None if data is None else base64.b64encode(data).decode("ascii")


def _decode(data: str | None) -> bytes | None:
    return None if data is None else base64.b64decode(data, validate=True)


class _Journal:
    """第一行保存完整写入计划，随后按顺序追加目录和文件的 inode，最后追加提交标记。

    校验链绑定根目录、记录自身与行序。恢复还必须独立核对操作范围及目标现状。
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.path = root / JOURNAL_NAME
        self.plan: dict = {}
        self.sent: dict[str, int] = {}
        self.committed = False
        self.moving = False
        self.originals: dict[str, int] = {}
        self.staged: tuple[str, int, bytes] | None = None

    @property
    def stage(self) -> Path:
        return self.root / (".szw-" + self.plan["id"])

    def _identity(self) -> bytes:
        info = self.path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.geteuid() or info.st_mode & 0o077):
            raise _problem(self.path)
        self.inode = info.st_ino
        root = self.root.stat()
        identity = f"szw/2:{root.st_dev}:{root.st_ino}:{self.inode}:{self.root.resolve()}"
        return hashlib.sha256(os.fsencode(identity)).digest()

    def _open_log(self) -> BinaryIO:
        if self.path.lstat().st_ino != self.inode:
            raise _problem(self.path)
        return self.path.open("ab", buffering=0)

    def append(self, event: object) -> None:
        with self._open_log() as stream:
            self._append(stream, event)

    def _record(self, event: object) -> tuple[bytes, bytes]:
        body = json.dumps(event, separators=(",", ":")).encode()
        digest = hashlib.sha256(self.digest + body).digest()
        return digest, digest.hex().encode() + b" " + body + b"\n"

    def _append(self, stream: BinaryIO, event: object) -> None:
        digest, line = self._record(event)
        fd = stream.fileno()
        before = os.fstat(fd)
        if before.st_ino != self.inode or before.st_nlink != 1:
            raise _problem(self.path)
        try:
            if stream.write(line) != len(line):
                raise _problem(self.path)
        except Exception:
            # 空间不足可能只追加了前缀。仅截去可验证的本次半行，完整记录留给恢复判定。
            with self.path.open("rb") as check:
                if not os.path.samestat(before, os.fstat(check.fileno())):
                    raise _problem(self.path)
                check.seek(before.st_size)
                tail = check.read()
            if 0 < len(tail) < len(line) and line.startswith(tail):
                os.ftruncate(fd, before.st_size)
                os.fsync(fd)
            raise
        os.fsync(fd)
        self.digest = digest

    def start(self) -> None:
        """业务发布前，保留独占创建的描述符，关闭流失败时仍可核验本次写入。"""
        fd = None
        line = b""
        complete = None

        def create(path: str, flags: int) -> int:
            nonlocal fd
            # 从创建起仅本人可读写。两个流共享实际偏移，核验不重新打开路径。
            fd = os.open(path, (flags & ~os.O_WRONLY) | os.O_RDWR | os.O_APPEND, 0o600)
            return os.dup(fd)

        try:
            with io.open(self.path, "xb", opener=create) as stream:
                info = os.fstat(stream.fileno())
                if info.st_nlink != 1 or info.st_size or stat.S_IMODE(info.st_mode) != 0o600:
                    raise _problem(self.path)
                os.fchmod(stream.fileno(), 0o600)
            with io.open(self.path, "ab", buffering=0, opener=lambda *_: os.dup(fd)) as stream:
                self.digest = self._identity()
                self._verify_unpublished(self.path, fd, b"")
                self.digest, line = self._record(self.plan)
                if stream.write(line) != len(line):
                    raise _problem(self.path)
                os.fsync(fd)
            _sync(self.root)
            info = self._verify_unpublished(self.path, fd, line)
            if info.st_size != len(line):
                raise _problem(self.path)
            complete = info
        except Exception:
            if fd is not None:
                self._verify_unpublished(self.path, fd, line)
                self.path.unlink()
            raise
        finally:
            if fd is not None:
                try:
                    os.close(fd)
                except OSError as exc:
                    # 描述符可能已经释放并被复用。只有完整首行核验成功才可另行检查。
                    if complete is not None:
                        self._discard_closed_start(complete, line)
                    raise _problem(self.path) from exc

    def _discard_closed_start(self, original: os.stat_result, line: bytes) -> None:
        """关闭报错时只清除身份、元数据与完整计划均未变的初始日志。"""
        def verify(info: os.stat_result) -> None:
            if (not os.path.samestat(original, info) or info.st_ctime_ns != original.st_ctime_ns
                    or info.st_mode != original.st_mode or info.st_mode != stat.S_IFREG | 0o600
                    or info.st_uid != original.st_uid or info.st_nlink != 1
                    or info.st_size != len(line)):
                raise _problem(self.path)

        verify(self.path.lstat())
        with io.open(self.path, "rb", opener=lambda path, flags: os.open(
                path, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as check:
            verify(os.fstat(check.fileno()))
            if check.read(len(line) + 1) != line:
                raise _problem(self.path)
            verify(self.path.lstat())
            self.path.unlink()

    def load(self) -> None:
        """未完成建栏可没有 FORMAT。只有完整、同根且可验证的建栏计划才有此例外。"""
        try:
            digest = self._identity()
            events = []
            with self.path.open("rb") as stream:
                for line in stream:
                    if not line.endswith(b"\n"):
                        raise ValueError
                    checksum, body = line[:-1].split(b" ", 1)
                    digest = hashlib.sha256(digest + body).digest()
                    if checksum != digest.hex().encode():
                        raise ValueError
                    events.append(json.loads(body))
            self.digest = digest
            self.plan = events.pop(0)
            self.validate()
            names = [*self.plan["dirs"], *self.plan["files"]]
            self.committed = events[-1:] == ["commit"]
            if self.committed:
                events.pop()
            while events and isinstance(events[-1], list):
                action, name, inode = events.pop()
                if action != "restore" or self.committed or name not in self.plan["files"]:
                    raise ValueError
                if self.staged is None:
                    self.staged = name, inode, _decode(self.plan["files"][name][0])
            self.moving = events[-1:] == ["move"]
            if self.moving:
                events.pop()
                if not self.plan.get("move") or len(events) != len(names):
                    raise ValueError
            if self.committed and (len(events) != len(names)
                                   or self.moving != bool(self.plan.get("move"))):
                raise ValueError
            if len(events) > len(names) or any(type(n) is not int or n <= 0 for n in events):
                raise ValueError
            self.sent = dict(zip(names, events))
            if self.staged is None and len(events) > len(self.plan["dirs"]):
                name = names[len(events) - 1]
                self.staged = name, events[-1], _decode(self.plan["files"][name][1])
        except (ValueError, TypeError, KeyError, IndexError, RecursionError) as exc:
            raise _problem(self.path) from exc

    def validate(self) -> None:
        plan = self.plan
        if not re.fullmatch("[0-9a-f]{32}", plan["id"]) or type(plan["initial"]) is not bool:
            raise _problem(self.path)
        files, dirs = plan["files"], plan["dirs"]
        if not isinstance(files, dict) or not isinstance(dirs, list) or len(dirs) != len(set(dirs)):
            raise _problem(self.path)
        if plan["initial"]:
            from initialize import DIRS, FILES, OPTIONAL

            required = {name for name in FILES if not name.startswith("editorial-adr/")}
            if (plan.get("move") is not None or not required <= set(files) <= {*FILES, *OPTIONAL}
                    or not set(dirs) <= set(DIRS) or not isinstance(plan["before"], list)
                    or set(dirs).intersection(plan["before"])
                    or ".zero" not in dirs
                    or _decode(files[".zero/FORMAT"][1]) != b"2\n"):
                raise _problem(self.path)
        else:
            if (any(not _allowed(name, directory=True) for name in dirs)
                    or not all(map(_allowed, files))):
                raise _problem(self.path)
            if plan.get("move") is not None:
                moves.validate(plan["move"])
        for name, (old, new, mode) in files.items():
            if new is None or type(mode) is not int or not 0 <= mode <= 0o777:
                raise _problem(name)
            before, after = _decode(old), _decode(new)
            if plan["initial"] and before is not None:
                if (name not in {"CLAUDE.md", "AGENTS.md", ".gitignore"}
                        or name not in plan["before"] or not after.startswith(before)):
                    raise _problem(name)

    def _verify_unpublished(self, path: Path, fd: int, data: bytes) -> os.stat_result:
        """仅在本次排他创建的描述符仍打开时，核对文件身份和实际写入的前缀。"""
        info = os.fstat(fd)
        written = os.lseek(fd, 0, os.SEEK_CUR)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or (path == self.path and (info.st_uid != os.geteuid() or info.st_mode & 0o077))
                or info.st_size != written or written > len(data)
                or os.pread(fd, written, 0) != data[:written]):
            raise _problem(path)
        current = path.lstat()
        if (not os.path.samestat(info, current) or current.st_nlink != 1
                or current.st_size != written or current.st_ctime_ns != info.st_ctime_ns):
            raise _problem(path)
        return info

    def _stage(self, name: str, *, restore: bool = False) -> int:
        old, new, mode = self.plan["files"][name]
        data = _decode(old if restore else new)
        self.staged = None
        # 无法打开收据日志时，不创建缺少归属记录的暂存件。原始备份和现有文件均保留。
        with self._open_log() as receipt:
            fd = os.open(self.stage, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                inode = os.fstat(fd).st_ino
                # 关闭写入流时也可能报错。原描述符由本层持有，不让缓冲区延后重写。
                with os.fdopen(fd, "wb", buffering=0, closefd=False) as stream:
                    if stream.write(data) != len(data):
                        raise _problem(self.stage)
                    stream.flush()
                    os.fchmod(fd, mode)
                    os.fsync(fd)
                self._append(receipt, ["restore", name, inode] if restore else inode)
                self.staged = name, inode, data
            except Exception:
                self._verify_unpublished(self.stage, fd, data)
                self.stage.unlink()
                raise
            finally:
                os.close(fd)
        if not self._ours():
            raise _problem(self.stage)
        return inode

    def _ours(self) -> bool:
        info = _stat(self.stage)
        if not info or not self.staged or not stat.S_ISREG(info.st_mode):
            return False
        name, inode, data = self.staged
        if info.st_ino != inode:
            return False
        if info.st_nlink != 1:
            # 排他新建后、清除暂存名前只有这对路径可以指向同一个文件。
            if (info.st_nlink != 2 or self.sent.get(name) != inode
                    or self.plan["files"][name][0] is not None):
                return False
            target = _stat(_target(self.root, name, staged=self.stage))
            if not target or not os.path.samestat(info, target):
                return False
        return self.stage.read_bytes() == data

    def clear_stage(self) -> None:
        if _stat(self.stage) is not None:
            if not self._ours():
                raise _problem(self.stage)
            self.stage.unlink()
        self.staged = None

    def _parent(self, name: str) -> None:
        """已存在目录和本次新建目录均按原身份使用，避免换目录后写入或撤销。"""
        parent = str(Path(name).parent)
        inode = self.sent.get(parent, self.plan.get("parents", {}).get(parent))
        if inode is not None and _target(self.root, parent).lstat().st_ino != inode:
            raise _problem(parent)

    def publish(self) -> None:
        for name in self.plan["dirs"]:
            path = _target(self.root, name)
            self._parent(name)
            path.mkdir()
            self.sent[name] = path.lstat().st_ino
            self.append(self.sent[name])
            _sync(path.parent)
        for name, (old, _, mode) in self.plan["files"].items():
            path = self.root / name
            inode = self._stage(name)
            self._parent(name)
            if _snapshot(self.root, name) != (_decode(old), mode, self.originals[name]):
                raise Problem(10, f"{name} 已改变，请重新准备或预览后提交。")
            try:
                if old is None:
                    os.link(self.stage, path)  # 新建必须排他，不能覆盖抢先出现的同名文件。
                else:
                    os.replace(self.stage, path)
            except Exception:
                # 系统调用实际生效后才抛异常时，也要撤销本次发布。
                if (info := _stat(path)) and info.st_ino == inode:
                    self.sent[name] = inode
                raise
            self.sent[name] = inode
            self.clear_stage()
            _sync(path.parent)
        self._verify_files()
        if self.plan.get("move"):
            self.publish_move()

    def _verify_files(self, *, moved: bool = False) -> None:
        for name, (_, new, mode) in self.plan["files"].items():
            if moved and name.startswith(self.plan["move"]["source"] + "/"):
                continue  # 归档件在目标目录按完整清单复核。
            self._parent(name)
            if _snapshot(self.root, name) != (_decode(new), mode, self.sent[name]):
                raise _problem(name)

    def _move_conflicts(self, *, moved: bool) -> list[str]:
        """清单来自操作开始时。只用日志中已发布的文章元数据替换清单对应项。"""
        move = self.plan["move"]
        entries = move["entries"].copy()
        name = move["source"] + "/ARTICLE.md"
        if name in self.sent:
            _, new, mode = self.plan["files"][name]
            entries["ARTICLE.md"] = [entries[""][0], self.sent[name], mode,
                                     hashlib.sha256(_decode(new)).hexdigest()]
        self._parent(move["source"])
        self._parent(move["target"])
        return moves.conflicts(self.root, move, entries, moved=moved)

    def _rename(self, *, reverse: bool) -> None:
        move = self.plan["move"]
        source, target = self.root / move["source"], self.root / move["target"]
        if reverse:
            source, target = target, source
        moves.rename_exclusive(source, target)
        _sync(target.parent)
        _sync(source.parent)
        conflicts = self._move_conflicts(moved=not reverse)
        if conflicts:
            raise _problem(", ".join(conflicts))

    def publish_move(self) -> None:
        """先落盘意图，再核对两端并排他移动。中断后按原始 inode 判定是否已移动。"""
        self.append("move")
        conflicts = self._move_conflicts(moved=False)
        if conflicts:
            raise Problem(10, f"{', '.join(conflicts)} 已改变，请重新准备。")
        self.moving = True
        self._rename(reverse=False)
        self._verify_files(moved=True)

    def conflicts(self) -> list[str]:
        """mkdir 与追加收据之间中断时，不凭空目录猜归属，也不读取未知的 .zero。"""
        conflicts = []
        if _stat(self.stage) is not None and not self._ours():
            conflicts.append(self.stage.name)
        if self.committed:
            return conflicts
        known = {*self.plan["files"], *self.plan["dirs"]}
        for name in self.plan["dirs"]:
            try:
                path = _target(self.root, name)
                info = _stat(path)
                if info is None:
                    continue
                if not stat.S_ISDIR(info.st_mode) or info.st_ino != self.sent.get(name):
                    conflicts.append(name)
                    break  # 不进入来源不明的目录，包括未签收的 .zero。
                conflicts.extend(f"{name}/{entry}" for entry in sorted(os.listdir(path))
                                 if f"{name}/{entry}" not in known)
            except (OSError, Problem):
                conflicts.append(name)
                break
        if conflicts:
            return conflicts
        for name, (old, _, _) in self.plan["files"].items():
            if name not in self.sent:
                try:
                    if _snapshot(self.root, name)[0] != _decode(old):
                        conflicts.append(name)
                except (OSError, Problem):
                    conflicts.append(name)
        return conflicts + self.undo(inspect=True)

    def undo(self, *, inspect: bool = False) -> list[str]:
        """只撤销仍为本操作所发布的内容。原件已在位说明该项未生效或已撤销。"""
        conflicts = []
        archived = None
        if self.moving and not moves.at_source(self.root, self.plan["move"]):
            conflicts = self._move_conflicts(moved=True)
            if conflicts:
                return conflicts
            if inspect:
                archived = self.plan["move"]["source"] + "/"
            else:
                self._rename(reverse=True)
        for name, inode in reversed(self.sent.items()):
            if archived and name.startswith(archived):
                continue  # 已在归档目的地检查该文件。
            if name in self.plan["dirs"]:
                path = _target(self.root, name)
                info = _stat(path)
                if info is None:
                    continue
                if not stat.S_ISDIR(info.st_mode) or info.st_ino != inode:
                    conflicts.append(name)
                elif not inspect:
                    self._parent(name)
                    path.rmdir()  # 从不递归删除意外出现的资料。
                    _sync(path.parent)
                continue
            old, new, mode = self.plan["files"][name]
            staged = None
            if inspect and old is None and self.staged and self.staged[:2] == (name, inode):
                staged = self.stage  # conflicts 已核实这对路径，实际撤销前先清除暂存名。
            try:
                current, permissions, found = _snapshot(self.root, name, staged=staged)
            except (OSError, Problem):
                conflicts.append(name)
                continue
            if current == _decode(old):
                continue
            if found != inode or current != _decode(new) or permissions != mode:
                conflicts.append(name)
                continue
            if inspect:
                continue
            path = _target(self.root, name)
            if old is not None:
                self._stage(name, restore=True)
            self._parent(name)
            if _snapshot(self.root, name) != (current, mode, inode):
                raise _problem(name)
            if old is None:
                path.unlink()
            else:
                os.replace(self.stage, path)
            _sync(path.parent)
        return conflicts

    def finish(self) -> None:
        if self.path.lstat().st_ino != self.inode:
            raise _problem(self.path)
        self.path.unlink()
        _sync(self.root)


def _preflight(root: Path, initial: bool = False) -> None:
    if pending(root):
        raise _problem(root)
    if initial:
        if nearest_root(root) is not None:
            raise Problem(9, f"{root} 已在专栏内，请换到专栏以外的目录建栏。")
    else:
        require_format(root)


def apply(root: Path, updates: dict[str, bytes], *, dirs: tuple[str, ...] = (),
          initial: bool = False, check: Callable[[], None] | None = None,
          move: tuple[str, str] | None = None) -> None:
    """先取原件，后在锁内复核准备版本，避免两次读取间外部手改被当作提交依据。"""
    with _lock(root):
        _preflight(root, initial)
        _apply(root, updates, dirs, move, check, initial=initial)


Build = Callable[[], tuple[dict[str, bytes], tuple[str, ...], Optional[tuple[str, str]],
                           Optional[Callable[[], None]], dict]]


def transaction(root: Path, build: Build) -> dict:
    """持同一把锁读取最新数据、构造计划、复核并发布。只在全部成功后返回结果。"""
    with _lock(root):
        _preflight(root)
        updates, dirs, move, check, result = build()
        _apply(root, updates, dirs, move, check)
        return result


def _apply(root: Path, updates: dict[str, bytes], dirs: tuple[str, ...],
           move: tuple[str, str] | None, check: Callable[[], None] | None,
           *, initial: bool = False) -> None:
    missing = []
    for name in dirs:
        path = safe_path(root, name)
        info = _stat(path)
        if info is None:
            missing.append(name)
        elif not stat.S_ISDIR(info.st_mode):
            raise _problem(name)
    before = sorted(os.listdir(root)) if initial else []
    journal = _Journal(root)
    parents = {}
    for name in (*missing, *updates, *(move or ())):
        parent = str(Path(name).parent)
        if parent != "." and parent not in missing and parent not in parents:
            parents[parent] = safe_path(root, parent).lstat().st_ino
    movement = moves.prepare(root, *move) if move else None
    files = {}
    for name, data in updates.items():
        old, mode, journal.originals[name] = _snapshot(root, name)
        files[name] = [_encode(old), _encode(data), mode]
    if check:
        check()
    if not files and not missing and not move:
        return
    journal.plan = {"id": uuid.uuid4().hex, "initial": initial, "parents": parents,
                    "before": before, "dirs": missing, "files": files, "move": movement}
    journal.validate()
    journal.start()
    try:
        journal.publish()
        journal.append("commit")
    except Exception as exc:
        # 写入或同步报错时，完整的提交标记可能已生效。与重启恢复使用同一判据。
        saved = _Journal(root)
        saved.load()
        if saved.inode != journal.inode or saved.plan != journal.plan or saved.committed:
            raise _problem(journal.path) from exc
        # 收据先于文件发布。保留内存中的实际发布清单，撤销记录接在已落盘的摘要之后。
        journal.digest = saved.digest
        journal.clear_stage()
        conflicts = journal.undo()
        if conflicts:
            raise _problem(", ".join(conflicts)) from exc
        journal.finish()
        if isinstance(exc, Problem):
            raise
        target = getattr(exc, "filename2", None) or getattr(exc, "filename", None) or root
        raise _problem(target) from exc
    # 提交后清理失败只保留现场，供 recover 重试，不再撤销已提交的文件。
    journal.finish()


def recover(root: Path, *, apply: bool = False) -> dict:
    """默认只读。未提交则撤销，已提交只清理记录，重复恢复没有副作用。"""
    with _lock(root):
        if not pending(root):
            if _stat(root / ".zero") is not None:
                require_format(root)
            return {"pending": False}
        journal = _Journal(root)
        journal.load()
        if not journal.plan["initial"]:
            require_format(root)
        conflicts = journal.conflicts()
        result = {"pending": True, "id": journal.plan["id"], "initial": journal.plan["initial"],
                  "action": "cleanup" if journal.committed else "rollback",
                  "paths": list(journal.sent), "conflicts": conflicts}
        if journal.moving:
            move = journal.plan["move"]
            result["paths"].extend([move["source"], move["target"]])
        if apply:
            if conflicts:
                raise _problem(", ".join(conflicts))
            journal.clear_stage()
            if not journal.committed:
                conflicts = journal.undo()
                if conflicts:
                    raise _problem(", ".join(conflicts))
            journal.finish()
            result["pending"] = False
        return result
