"""仅移动已核验的单个素材或整篇文章。正向与撤销都不能覆盖同名目标。"""

from __future__ import annotations

import ctypes
import errno
from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import sys

from common import Problem, safe_path


def rename_exclusive(source: Path, target: Path) -> None:
    """同一文件系统内排他改名。系统不支持时交给事务撤销，禁止退回普通 rename。"""
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(source), os.fsencode(target)
    if sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(src, dst, 0x00000004)  # RENAME_EXCL
    elif sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, src, -100, dst, 1)  # AT_FDCWD, RENAME_NOREPLACE
    else:
        raise OSError(errno.ENOTSUP, "系统不支持排他移动", str(target))
    if result:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(target))


def _archive(source: str, target: str) -> bool:
    """恢复时只接受与原业务一致的两组相对路径。"""
    article = re.fullmatch(r"articles/([a-z0-9][a-z0-9-]*)", source)
    if (article and article[1] not in ("quick", "archived")
            and target == f"articles/archived/{article[1]}"):
        return True
    item = re.fullmatch(r"inbox/pending/([^/\\]+\.md)", source)
    if item and target == f"inbox/done/{item[1]}":
        return False
    raise Problem(11, "移动范围无效，请检查素材或归档路径。")


def _manifest(root: Path, name: str) -> dict:
    """绑定每个路径的设备、inode、权限、类型和文件摘要，连同空目录和隐藏附件。"""
    entries = {}
    todo = [""]
    while todo:
        suffix = todo.pop()
        path = safe_path(root, f"{name}/{suffix}" if suffix else name)
        info = path.lstat()
        digest = None
        if stat.S_ISDIR(info.st_mode):
            todo.extend(f"{suffix}/{part}" if suffix else part for part in os.listdir(path))
        elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            hasher = sha256()
            with path.open("rb") as stream:
                opened = os.fstat(stream.fileno())
                if not os.path.samestat(info, opened) or opened.st_nlink != 1:
                    raise Problem(11, f"{path} 已替换，请检查原件。")
                for block in iter(lambda: stream.read(1 << 20), b""):
                    hasher.update(block)
            digest = hasher.hexdigest()
        else:
            raise Problem(11, f"{path} 类型异常，请检查原件。")
        entries[suffix] = [info.st_dev, info.st_ino, stat.S_IMODE(info.st_mode), digest]
    return entries


def prepare(root: Path, source: str, target: str) -> dict:
    """在首次写入前记录来源，移动时绝不重新采纳后来出现的内容。"""
    archive = _archive(source, target)
    if safe_path(root, target).exists():
        raise Problem(11, f"{target} 已占用，请移走冲突原件再重试。")
    path = safe_path(root, source)
    if not path.exists() or path.is_dir() != archive:
        raise Problem(11, f"{source} 缺失或类型错误，请检查原件。")
    return {"source": source, "target": target, "entries": _manifest(root, source)}


def validate(plan: dict) -> None:
    """清单内的相对名字只作比较，读写路径全部来自两端和实际枚举。"""
    archive = _archive(plan["source"], plan["target"])
    entries = plan["entries"]
    if (not isinstance(entries, dict) or (entries[""][3] is None) != archive
            or (not archive and len(entries) != 1)):
        raise ValueError
    for device, inode, mode, digest in entries.values():
        if (type(device) is not int or type(inode) is not int or inode <= 0
                or type(mode) is not int or not 0 <= mode <= 0o7777
                or digest is not None and not re.fullmatch("[a-f0-9]{64}", digest)):
            raise ValueError


def at_source(root: Path, plan: dict) -> bool:
    """中断可能在改名前后，或撤销已改名但尚未复原其他文件时。"""
    try:
        info = safe_path(root, plan["source"]).lstat()
    except (OSError, Problem):
        return False
    return [info.st_dev, info.st_ino] == plan["entries"][""][:2]


def conflicts(root: Path, plan: dict, expected: dict, *, moved: bool) -> list[str]:
    """核对完整原件与预期的空位。遇其他目录占位时拒绝，不遍历其内容。"""
    name, vacant = plan["source"], plan["target"]
    if moved:
        name, vacant = vacant, name
    try:
        info = safe_path(root, name).lstat()
        if [info.st_dev, info.st_ino] != expected[""][:2]:
            return [name]
        actual = _manifest(root, name)
    except (OSError, Problem):
        return [name]
    changed = [f"{name}/{key}" if key else name for key in sorted(actual.keys() | expected.keys())
               if actual.get(key) != expected.get(key)]
    try:
        if safe_path(root, vacant).exists():
            changed.append(vacant)
    except Problem:
        changed.append(vacant)
    return changed
