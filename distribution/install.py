#!/usr/bin/env python3
"""校验离线写作套件，再按所选宿主处理同级十包和核心。"""

from __future__ import annotations

import sys

# 先移出脚本目录，防止解压目录中夹带的同名脚本抢先替代标准库。
if __name__ == "__main__" and not getattr(sys.flags, "safe_path", False):
    del sys.path[:1]

import argparse
from contextlib import contextmanager
import ctypes
from dataclasses import dataclass
import errno
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from typing import Iterator

# 构建和校验共用固定路径。即使清单与文件同时缺项，也不能缩小范围。
RUNTIME = """
szw-config/SKILL.md
szw-config/references/config-schema.md
szw-discuss/SKILL.md
szw-discuss/references/article-type-emphasis.md
szw-discuss/references/brief-schema.md
szw-discuss/references/deep-refinement.md
szw-discuss/references/multi-round.md
szw-discuss/references/topic-grill.md
szw-help/SKILL.md
szw-help/references/commands-catalog.md
szw-init/SKILL.md
szw-init/references/article-types.md
szw-init/references/sample-style.md
szw-init/templates/.gitignore
szw-init/templates/ADR.md
szw-init/templates/AGENTS.md
szw-init/templates/CLAUDE.md
szw-init/templates/COLUMN.md
szw-init/templates/EDITORIAL_CONTEXT.md
szw-init/templates/README.md
szw-init/templates/ROADMAP.md
szw-init/templates/STATE.md
szw-init/templates/adrs/0001-no-data-dumping.md
szw-init/templates/adrs/0002-advice-needs-action.md
szw-init/templates/adrs/0003-no-fear-appeal.md
szw-init/templates/guides.md
szw-init/templates/szw-config.json
szw-new-article/SKILL.md
szw-new-article/references/article-md-schema.md
szw-new-article/references/draft-import.md
szw-new-article/templates/ARTICLE.md
szw-outline/SKILL.md
szw-outline/references/imported-draft.md
szw-outline/references/outline-schema.md
szw-outline/references/section-slice-pattern.md
szw-progress/SKILL.md
szw-progress/references/state-schema.md
szw-research/SKILL.md
szw-research/references/evidence-bank.md
szw-research/references/research-schema.md
szw-research/references/scouting.md
szw-review/SKILL.md
szw-review/references/review-schema.md
szw-review/references/style-profile-schema.md
szw-write/SKILL.md
szw-write/references/drafting.md
szw-write/references/polish.md
szw-write/references/section-naming.md
szw-write/references/write-schema.md
szw_core/__init__.py
szw_core/actions.py
szw_core/artifacts.py
szw_core/cli.py
szw_core/column.py
szw_core/commit.py
szw_core/common.py
szw_core/diagnosis.py
szw_core/drafting.py
szw_core/guides.py
szw_core/handoff.py
szw_core/initialize.py
szw_core/materials.py
szw_core/moves.py
szw_core/outline.py
szw_core/polish.py
szw_core/reading.py
szw_core/rules.py
szw_core/scouting.py
szw_core/sidecars.py
szw_core/storage.py
szw_core/transport.py
szw_core/versions.py
""".split()
ROOTS = sorted({name.split("/")[0] for name in RUNTIME})
PACKAGE = ("install.py", "LICENSE", "README.md")
MANIFEST = "manifest.json"
RELEASE = "@SZW_RELEASE@"
RECEIPT = ".szw-manifest.json"
WORK = ".szw-install"
MANAGED = (*ROOTS, RECEIPT)
HOSTS = {"claude": ".claude", "codex": ".agents", "gemini": ".agents"}

# 移动时对照整棵树的身份、类型、权限和摘要，目录的摘要为空。
Stamp = tuple[int, int, int, str]
Snapshot = dict[str, Stamp]


def read_file(path: Path) -> tuple[bytes, Stamp]:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"{path} 非独立普通文件")
    with path.open("rb") as stream:
        opened = os.fstat(stream.fileno())
        if not os.path.samestat(info, opened) or opened.st_nlink != 1:
            raise ValueError(f"{path} 已被替换")
        data = stream.read()
    return data, (info.st_dev, info.st_ino, info.st_mode, digest(data))


def folder_stamp(path: Path) -> Stamp:
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"{path} 非独立目录")
    return info.st_dev, info.st_ino, info.st_mode, ""


def read_tree(root: Path, paths: list[str], *, exact: bool = True,
              stamps: Snapshot | None = None) -> dict[str, bytes]:
    """只按已知路径读独立普通文件。构建忽略无关源文件，解包后逐层核对完整目录。"""
    directories: dict[Path, set[str]] = {}
    if len({name.casefold() for name in paths}) != len(paths):
        raise ValueError("运行清单有重复或大小写冲突")
    for name in paths:
        if "\\" in name or any(part in ("", ".", "..") for part in name.split("/")):
            raise ValueError(f"{name} 不是规范相对路径")
        parent = root
        for part in name.split("/"):
            directories.setdefault(parent, set()).add(part)
            parent /= part

    for directory, expected in directories.items():
        stamp = folder_stamp(directory)
        if stamps is not None:
            stamps[str(directory.relative_to(root))] = stamp
        actual = {path.name for path in directory.iterdir()}
        if expected - actual:
            raise ValueError(f"{directory / min(expected - actual)} 缺失或大小写不符")
        folded = {name.casefold() for name in expected}
        for extra in actual - expected:
            if exact or extra.casefold() in folded:
                raise ValueError(f"{directory / extra} 多余或重名")

    result = {}
    for name in paths:
        result[name], stamp = read_file(root / name)
        if stamps is not None:
            stamps[name] = stamp
    return result


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


@dataclass(frozen=True)
class Manifest:
    """发行和已安装副本使用同一清单。只有 files 内的路径可安装。"""

    version: str
    files: dict[str, str]
    package: dict[str, str]

    def encode(self) -> bytes:
        return (json.dumps(vars(self), sort_keys=True, indent=2) + "\n").encode()

    def release_id(self) -> str:
        """将版本和内容绑定到安装器。安装器自身的最终摘要单列在清单里。"""
        docs = {name: value for name, value in self.package.items() if name != "install.py"}
        return digest(Manifest(self.version, self.files, docs).encode())

    @classmethod
    def parse(cls, raw: bytes) -> Manifest:
        """只接受构建器写出的规范 JSON，拒绝重复键、越界路径和不完整文件集。"""
        try:
            data = json.loads(raw)
            manifest = cls(**data)
            if (manifest.encode() == raw
                    and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", manifest.version)
                    and isinstance(manifest.files, dict) and set(manifest.files) == set(RUNTIME)
                    and isinstance(manifest.package, dict) and set(manifest.package) == set(PACKAGE)
                    and all(re.fullmatch("[0-9a-f]{64}", value)
                            for value in (*manifest.files.values(), *manifest.package.values()))):
                return manifest
        except (TypeError, ValueError, RecursionError):
            pass
        raise ValueError(f"{MANIFEST} 格式、版本或文件集不符")


def read_release(root: Path) -> tuple[Manifest, dict[str, bytes]]:
    """校验整个解压目录后返回同一批运行字节。校验时不导入核心或访问安装目标。"""
    contents = read_tree(root, [MANIFEST, *PACKAGE, *RUNTIME])
    manifest = Manifest.parse(contents.pop(MANIFEST))
    if manifest.release_id() != RELEASE:
        raise ValueError(f"{MANIFEST} 与本次发行版本或内容不符")
    for name, value in {**manifest.files, **manifest.package}.items():
        if digest(contents[name]) != value:
            raise ValueError(f"{name} 内容与清单不符")
    return manifest, {name: contents[name] for name in RUNTIME}


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError("请指定 install、verify 或 upgrade，选择一个 --project 目录"
                         "或 --user，并至少给出一个 --host claude、codex 或 gemini")


def arguments() -> argparse.Namespace:
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("operation", choices=("install", "verify", "upgrade"))
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user", action="store_true", help="安装到个人目录")
    scope.add_argument("--project", action="append", help="指定已有的项目根目录")
    parser.add_argument("--host", choices=HOSTS, required=True, action="append", help="可重复选择宿主")
    args = parser.parse_args()
    if args.project is not None and (len(args.project) != 1 or not args.project[0]):
        parser.error("项目目录")
    return args


def present(path: Path) -> bool:
    """拒绝把坏链接或权限错误当成可写空位。"""
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def check_column(package: Path, target: Path) -> int:
    """只探测标志和中断现场。已有专栏交给本包核心判断，不读取稿件或设置。"""
    for parent in (target, *target.parents):
        if present(parent / ".zero") or present(parent / ".szw-journal"):
            run = subprocess.run([sys.executable, "-I", "-B", str(package / "szw_core/cli.py"), "check"],
                                 cwd=target, capture_output=True)
            if run.returncode:
                print(f"目标 {target} 检查失败，{run.stderr.decode(errors='replace').strip()}",
                      file=sys.stderr)
                return run.returncode if run.returncode in (1, 9, 11) else 9
            break
    return 0


def location(path: Path) -> Path | tuple[int, int, Path]:
    """按最近实际目录的设备和 inode 及尚未创建的路径段比较发现位置。"""
    try:
        actual = path.resolve()
        for parent in (actual, *actual.parents):
            if present(parent):
                info = parent.stat()
                return info.st_dev, info.st_ino, actual.relative_to(parent)
    except (RuntimeError, OSError):
        # 环形链接等异常留给对应目录单独报错，不能连带跳过其他宿主。
        pass
    return path


def targets(root: Path, hosts: list[str]) -> dict[Path, list[str]]:
    """按实际目录合并。非法路径单独拒绝，不借正常目录绕过检查。"""
    groups: dict[object, list[str]] = {}
    for host in dict.fromkeys(hosts):
        path = root / HOSTS[host] / "skills"
        try:
            discovery(path)
            key = location(path)
        except (ValueError, OSError):
            key = path
        groups.setdefault(key, []).append(host)
    return {root / (".claude" if names == ["claude"] else ".agents") / "skills": names
            for names in groups.values()}


def matching(directory: Path, names: tuple[str, ...]) -> set[str]:
    """只比较直接子项的名字。无关文件和技能的内容不参与检查。"""
    folded = {name.casefold() for name in names}
    matches = {name for name in os.listdir(directory) if name.casefold() in folded}
    for name in matches:
        if name not in names:
            raise ValueError(f"{directory / name} 存在大小写冲突")
    return matches


def discovery(directory: Path, created: dict[Path, Stamp] | None = None) -> bool:
    """逐层确认宿主目录和 skills，不跟随父目录或末级链接。"""
    for path in (directory.parent, directory):
        if not matching(path.parent, (path.name,)):
            if created is None:
                return False
            try:
                path.mkdir()
                created[path] = folder_stamp(path)
            except FileExistsError:
                pass
        if not stat.S_ISDIR(path.lstat().st_mode):
            raise ValueError(f"{path} 不是独立目录，不能通过链接安装")
    return True


def check_gemini(directory: Path) -> None:
    if directory.parent.name == ".agents":
        native = directory.parent.parent / ".gemini/skills"
        if discovery(native):
            for name in matching(native, tuple(ROOTS)):
                raise ValueError(f"{native / name} 已同名注册，请先核对 Gemini 原生目录")


@contextmanager
def locked(directory: Path, create: bool) -> Iterator[dict[Path, Stamp]]:
    """直接锁定发现目录，无须创建锁文件。初装失败只移除本次新建且仍为空的目录。"""
    created: dict[Path, Stamp] = {}
    fd = None
    try:
        check_gemini(directory)
        if not discovery(directory, created if create else None):
            raise ValueError("发现目录不存在，请先 install")
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not discovery(directory) or not os.path.samestat(os.fstat(fd), directory.lstat()):
            raise ValueError("发现目录已替换")
        parents = (directory.parent.parent, directory.parent, directory)
        yield {path: folder_stamp(path) for path in parents}
    except BlockingIOError:
        raise
    except (ValueError, OSError):
        for path in reversed(created):
            try:
                if folder_stamp(path) != created[path]:
                    break
                path.rmdir()
            except (OSError, ValueError):
                break
        raise
    finally:
        if fd is not None:
            os.close(fd)


def move_exclusive(source: Path, target: Path) -> None:
    """与核心文件移动使用相同的排他改名，任何方向都不覆盖已有目标。"""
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


def snapshot(path: Path, manifest: Manifest) -> Snapshot:
    """只读清单指定的一个顶层项，逐层检查目录、逐文件核对摘要。"""
    if path.name == RECEIPT:
        data, stamp = read_file(path)
        if data != manifest.encode():
            raise ValueError(f"{path} 与原清单不符")
        return {"": stamp}
    prefix = path.name + "/"
    names = [name[len(prefix):] for name in RUNTIME if name.startswith(prefix)]
    entries: Snapshot = {}
    read_tree(path, names, stamps=entries)
    for name in names:
        if entries[name][-1] != manifest.files[prefix + name]:
            raise ValueError(f"{path / name} 与安装清单不符")
    return entries


def installation(directory: Path) -> Manifest | None:
    """空位可初装。没有清单的同名项目不作自有安装处理。"""
    occupied = matching(directory, MANAGED)
    if not occupied:
        return None
    if RECEIPT not in occupied:
        raise ValueError(f"{directory / min(occupied)} 已占用且无安装清单，不接管同名安装")
    return Manifest.parse(read_file(directory / RECEIPT)[0])


def publish(directory: Path, manifest: Manifest, files: dict[str, bytes],
            original: Manifest | None, before: dict[str, Snapshot], pinned: dict[Path, Stamp]) -> None:
    """按包切换，清单最后发布。回滚使用同一组检查，遇冲突保留现场。"""
    work = directory / WORK
    new, old = work / "new", work / "old"
    moves: list[tuple[Path, Path, Manifest, Snapshot]] = []

    def guard() -> None:
        for path, info in pinned.items():
            if info != folder_stamp(path):
                raise ValueError(f"{path} 目录已替换")
        matching(directory, (*MANAGED, WORK))

    def check(path: Path, release: Manifest, state: Snapshot) -> None:
        guard()
        if not matching(path.parent, (path.name,)) or snapshot(path, release) != state:
            raise ValueError(f"{path} 已被替换")

    def transfer(source: Path, target: Path, release: Manifest, state: Snapshot,
                 *, reverting: bool = False) -> None:
        check(source, release, state)
        if matching(target.parent, (target.name,)):
            raise ValueError(f"{target} 出现同名内容")
        if not reverting:
            moves.append((source, target, release, state))
        move_exclusive(source, target)
        check(target, release, state)

    def records_at(root: Path, trees: dict[str, Snapshot]) -> dict[Path, Stamp]:
        return {root / name / part: stamp for name, state in trees.items()
                for part, stamp in state.items()}

    def cleanup(records: dict[Path, Stamp]) -> None:
        # 不递归删除临时目录。即使清理时有外部增改，也不会顺带删除。
        guard()
        for path in sorted(records, reverse=True):
            is_file = bool(records[path][-1])
            current = read_file(path)[1] if is_file else folder_stamp(path)
            if current != records[path]:
                raise ValueError(f"{path} 清理前已变动")
            if is_file:
                path.unlink()
            else:
                path.rmdir()
        for path in (new, old, work):
            if path in pinned:
                path.rmdir()

    pending: dict[Path, Stamp] = {}
    try:
        for path in (work, old, new):
            guard()
            path.mkdir(mode=0o700)
            pinned[path] = folder_stamp(path)
        for name, data in {**files, RECEIPT: manifest.encode()}.items():
            guard()
            path = new / name
            for parent in reversed(path.relative_to(new).parents):
                folder = new / parent
                if folder == new:
                    continue
                if folder not in pending:
                    folder.mkdir()
                    pending[folder] = folder_stamp(folder)
                elif pending[folder] != folder_stamp(folder):
                    raise ValueError(f"{folder} 暂存目录已替换")
            with path.open("xb", buffering=0) as stream:
                opened = os.fstat(stream.fileno())
                try:
                    if stream.write(data) != len(data):
                        raise OSError(errno.EIO, "暂存文件未完整写入", str(path))
                finally:
                    # 关闭前按本次描述符的偏移登记实际写入的前缀，不能认领路径上的外部改动。
                    pending[path] = (opened.st_dev, opened.st_ino, opened.st_mode,
                                     digest(data[:stream.tell()]))
        staged = {name: snapshot(new / name, manifest) for name in MANAGED}
        if records_at(new, staged) != pending:
            raise ValueError(f"{new} 暂存项已替换")
        check_gemini(directory)
        for name, state in staged.items():
            if original:
                transfer(directory / name, old / name, original, before[name])
            transfer(new / name, directory / name, manifest, state)
        for name, state in staged.items():
            check(directory / name, manifest, state)
        check_gemini(directory)
    except (ValueError, OSError) as failure:
        try:
            for source, target, release, state in reversed(moves):
                guard()
                if present(source):
                    # 连失败的改名也在记录中。原件仍在原处时只复核，不动新占位。
                    check(source, release, state)
                else:
                    transfer(target, source, release, state, reverting=True)
            if not isinstance(failure, ValueError):
                cleanup(pending)
        except (OSError, ValueError) as conflict:
            raise OSError(f"{failure}。撤销或清理时遇到冲突，{conflict}") from conflict
        raise

    # 已完整发布并核验。此后不再回滚，若清理失败则保留剩余备份。
    try:
        if original:
            for name, state in before.items():
                check(old / name, original, state)
        cleanup(records_at(old, before))
    except (OSError, ValueError) as exc:
        raise OSError(f"新版已发布，清理备份失败，{exc}") from exc


def handle(directory: Path, hosts: list[str], operation: str, home: Path | None,
           manifest: Manifest, files: dict[str, bytes]) -> dict:
    """先核原安装再决定是否需要发布，任一目录的失败不影响其余目录。"""
    result = {"directory": str(directory), "hosts": hosts, "version": None,
              "status": "failed", "code": 0}
    work = directory / WORK
    checked = False
    try:
        if home is not None and location(directory) in {
                location(home / base / "skills") for base in (".claude", ".agents", ".gemini")}:
            raise ValueError("项目发现目录与个人目录重合，请改用 --user")
        with locked(directory, operation == "install") as pinned:
            checked = True
            if matching(directory, (WORK,)):
                raise OSError(f"{work} 有中断或冲突现场")
            current = installation(directory)
            result["version"] = current.version if current else None
            before = {name: snapshot(directory / name, current) for name in MANAGED} if current else {}
            if current == manifest:
                status = "verified" if operation == "verify" else "unchanged"
            else:
                if not current and operation != "install":
                    raise ValueError("没有本套件的安装清单，请先 install")
                if current:
                    if operation == "verify":
                        raise ValueError("安装清单与本次发行版本或内容不符，请用原包核验")
                    if operation == "install":
                        raise ValueError("已安装其他版本或内容，请先用原包 verify 再 upgrade")
                    installed = tuple(map(int, current.version.split(".")))
                    if installed >= tuple(map(int, manifest.version.split("."))):
                        raise ValueError("版本不符，拒绝同号替换或降级，请用更高版本的包升级")
                publish(directory, manifest, files, current, before, pinned)
                status = "upgraded" if current else "installed"
            result.update(version=manifest.version, status=status, next="请在新会话中调用 szw-help")
    except (ValueError, OSError) as exc:
        code = 9 if isinstance(exc, (ValueError, FileNotFoundError, NotADirectoryError)) else 11
        result.update(code=code, reason=str(exc), next="请核对目录、同名项及原安装清单后重试此处")
        if isinstance(exc, BlockingIOError):
            result.update(reason="发现目录正由其他进程使用", next="请待其结束后重试此处")
        elif checked and os.path.lexists(work):
            result.update(next=f"请停止使用此处，另存现场 {work} 和当前安装。"
                          "对照原包清单逐项核对 old/ 原件、new/ 暂存及外部改动，"
                          "人工恢复完整一版，不覆盖新内容。移走现场后用对应包 verify 再重试")
        elif code == 11:
            result.update(next="请排除写入故障，核对原安装后重试此处")
    return result


def scope_root(path: Path) -> Path:
    """只接受明确的实际目录。保留 macOS 的 /tmp 和 /var 系统别名。"""
    if ".." in path.parts:
        raise ValueError(f"{path} 含上级目录段，请直接指定实际目录")
    absolute = path.absolute()
    for part in reversed((absolute, *absolute.parents)):
        if not part.is_symlink():
            continue
        if (sys.platform == "darwin" and str(part) in ("/tmp", "/var")
                and part.resolve(strict=True) == Path("/private") / part.name):
            continue
        raise ValueError(f"{part} 是链接，请指定独立项目目录，个人安装请用 --user")
    actual = absolute.resolve(strict=True)
    if actual == actual.parent or not actual.is_dir():
        raise ValueError(f"{path} 不是独立的非根目录")
    return actual


def main() -> int:
    root = Path(__file__).absolute().parent
    try:
        manifest, files = read_release(root)
    except (OSError, ValueError) as exc:
        print(f"发行包 {root} 校验失败，{exc}。请从可信来源重新解压到空目录。", file=sys.stderr)
        return 9
    try:
        args = arguments()
        home = Path(os.environ.get("HOME", ""))
        if not home.is_absolute():
            raise ValueError("请核对 HOME，须为已有个人目录的绝对路径")
        home = scope_root(home)
        target = home if args.user else scope_root(Path(args.project[0]))
        if not args.user and target.samefile(home):
            raise ValueError(f"{target} 与个人目录重合，请改用 --user")
        if target.is_relative_to(root.resolve()):
            raise ValueError(f"{target} 位于发行包中，请另选项目")
        code = check_column(root, target)
        if code:
            return code
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"安装目标或命令无效，{exc}。请核对范围及宿主。", file=sys.stderr)
        return 9

    groups = targets(target, args.host)
    results = [handle(path, hosts, args.operation, None if args.user else home, manifest, files)
               for path, hosts in groups.items()]
    code = max(item["code"] for item in results)
    print(json.dumps({"version": manifest.version, "results": results}, ensure_ascii=False),
          file=sys.stderr if code else sys.stdout)
    return code


if __name__ == "__main__":
    sys.exit(main())
