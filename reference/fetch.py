#!/usr/bin/env python3
"""按来源清单核验和补齐本地研究资料，不安装或运行任何参考 Skill。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time


def safe_path(text: str) -> bool:
    """Only permit ordinary, relative Git paths without traversal."""
    return ("\\" not in text and "\0" not in text
            and all(part.lower() not in ("", ".", "..", ".git") for part in text.split("/")))


def check_directories(folder: Path) -> None:
    """Reject links in the entire path, allowing macOS's system aliases for temp paths."""
    for directory in (*reversed(folder.parents), folder):
        if (sys.platform == "darwin" and str(directory) in ("/tmp", "/var")
                and directory.resolve() == Path("/private") / directory.name):
            continue
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"目录异常或为链接，拒绝访问 {directory}")


def manifest(root: Path) -> list[dict]:
    """Read the tracked manifest and reject unsafe local or remote paths."""
    path = root / "sources.json"
    check_directories(root / "skills")
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"缺少常规清单文件 {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError(f"来源清单为空或格式有误 {path}")
    seen = set()
    for item in data:
        try:
            name, files = item["name"], item["files"]
            if (not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or name in seen
                    or not re.fullmatch(r"[\w.-]+/[\w.-]+", item["repo"], re.ASCII)
                    or not safe_path(item["repo"])
                    or not isinstance(item["ref"], str) or not item["ref"]
                    or not re.fullmatch(r"[a-f0-9]{40}", item["commit"])
                    or (item["path"] != "." and not safe_path(item["path"]))
                    or not isinstance(files, dict) or len(files) != item["count"]
                    or not isinstance(item.get("root_license", False), bool)
                    or (item.get("root_license") and (item["path"] == "." or "LICENSE" not in files))
                    or files["SKILL.md"] != item["sha256"]
                    or not isinstance(item["executables"], list)
                    or not set(item["executables"]).issubset(files)
                    or any(not safe_path(p) or not re.fullmatch(r"[a-f0-9]{64}", h)
                           for p, h in files.items())):
                raise ValueError
            seen.add(name)
        except (KeyError, TypeError, AttributeError, ValueError):
            raise ValueError(f"来源清单第 {len(seen) + 1} 项有误 {path}") from None
    return data


def inspect(folder: Path, item: dict) -> tuple[list[str], list[str]]:
    """Return missing paths separately from changes which must never be overwritten."""
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        return [], [f"目录异常或为链接 {folder}"]
    if not folder.exists():
        return ["."], []
    expected = item["files"]
    directories = {str(d) for p in expected for d in Path(p).parents}
    seen, changes = set(), []

    def walk(directory: Path) -> None:
        for path in sorted(directory.iterdir()):
            rel = path.relative_to(folder).as_posix()
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode) and rel in directories:
                walk(path)
                continue
            seen.add(rel)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                changes.append(f"异常文件、链接或多余目录 {path}")
            elif rel not in expected:
                changes.append(f"多余文件 {path}")
            elif hashlib.sha256(path.read_bytes()).hexdigest() != expected[rel]:
                changes.append(f"内容已修改 {path}")
            elif bool(info.st_mode & 0o111) != (rel in item["executables"]):
                changes.append(f"执行权限已修改 {path}")

    walk(folder)
    return sorted(expected.keys() - seen), changes


def audit(root: Path, sources: list[dict], *, allow_missing: bool = False) -> dict:
    """Report every affected source before deciding whether it is safe to write."""
    missing, errors = {}, []
    skills = root / "skills"
    check_directories(skills)
    if skills.exists():
        names = {item["name"] for item in sources}
        for path in sorted(skills.iterdir()):
            if path.name not in names:
                errors.append(f"清单外的多余项 {path}")
    for item in sources:
        name = item["name"]
        folder = skills / name
        try:
            absent, changes = inspect(folder, item)
        except OSError as exc:
            errors.append(f"{name} 核验失败 {exc}")
            continue
        errors.extend(changes)
        if absent:
            if allow_missing:
                missing[name] = absent
            else:
                errors.extend(f"缺失 {folder / p}" for p in absent)
        elif not changes:
            print(f"通过 {name}（{item['count']} 个文件）")
    if errors:
        raise ValueError("\n".join(errors))
    if not missing:
        print(f"核验通过 {len(sources)} 份，共 {sum(i['count'] for i in sources)} 个文件")
    return missing


def git(directory: Path, *args: str, retry: bool = False) -> str:
    """Isolate Git configuration, limit network retries and never invoke hooks."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ATTR_NOSYSTEM="1",
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https", GIT_LITERAL_PATHSPECS="1",
               GIT_NO_LAZY_FETCH="1")
    for attempt in range(3):
        try:
            return subprocess.run(
                ["git", "-c", f"core.hooksPath={os.devnull}", *args],
                cwd=directory, env=env, check=True, timeout=180, capture_output=True, text=True,
            ).stdout
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            if not retry or attempt == 2:
                raise ValueError(f"Git 失败 {exc.stderr or exc}") from exc
            time.sleep(2 ** attempt)


def download(tmp: Path, item: dict) -> Path:
    """Restore only the selected paths at the pinned commit, including root licenses."""
    tree = tmp / "tree"
    tree.mkdir()
    repo = tmp / "repo.git"
    git(tmp, "init", "--bare", "--quiet", "--template=", str(repo))
    git(repo, "remote", "add", "origin", f"https://github.com/{item['repo']}.git")
    fetch = ("fetch", "--quiet", "--depth=1", "--no-tags", "--no-recurse-submodules")
    git(repo, *fetch, "--filter=blob:none", "origin", item["commit"], retry=True)
    # git archive would omit paths marked export-ignore by upstream .gitattributes.
    paths = [item["path"]]
    if item.get("root_license"):
        paths.append("LICENSE")
    # Ask for all necessary blobs together, avoiding a network request per file.
    listing = git(repo, "ls-tree", "-rz", item["commit"], "--", *paths)
    blobs = []
    for entry in listing.rstrip("\0").split("\0"):
        header, _, filename = entry.partition("\t")
        if not header.startswith(("100644 blob ", "100755 blob ")) or not safe_path(filename):
            raise ValueError(f"上游含异常文件或链接 {filename}")
        blobs.append(header.split()[-1])
    if len(blobs) != item["count"]:
        raise ValueError(f"上游文件数不符 {item['name']}")
    git(repo, *fetch, "origin", *sorted(set(blobs)), retry=True)
    git(tree, f"--git-dir={repo}", f"--work-tree={tree}", "restore", "--worktree",
        f"--source={item['commit']}", "--", *paths)
    selected = tree / item["path"]
    if item.get("root_license"):
        (tree / "LICENSE").rename(selected / "LICENSE")
    return selected


def install(root: Path, item: dict, missing: list[str], source: Path | None) -> None:
    """Verify staging data and publish a complete directory or just absent files."""
    dest = root / "skills" / item["name"]
    with tempfile.TemporaryDirectory(prefix=".fetch-", dir=root) as work:
        tmp = Path(work)
        if source is None:
            ready = download(tmp, item)
        else:
            ready = shutil.copytree(source / "skills" / item["name"], tmp / "tree", symlinks=True)
        absent, errors = inspect(ready, item)
        if absent or errors:
            raise ValueError(f"临时副本未通过核验 {item['name']} {absent + errors}")
        check_directories(dest)
        if inspect(dest, item) != (missing, []):
            raise ValueError(f"核验后目标已变化，请重新运行 {dest}")
        dest.parent.mkdir(exist_ok=True)
        if missing == ["."]:
            ready.rename(dest)
        else:
            for rel in missing:
                target = dest / rel
                check_directories(target.parent)
                target.parent.mkdir(parents=True, exist_ok=True)
                # An exclusive link publishes a verified local file without replacing
                # a concurrent edit. Its temporary name is removed before final audit.
                os.link(ready / rel, target)
                (ready / rel).unlink()
    print(f"已补齐 {item['name']}（{item['count']} 个文件）")


def main() -> int:
    """Run an offline check, a local copy or a pinned download."""
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="离线只读核验全部资料")
    modes.add_argument("--copy-to", type=Path, metavar="WORKTREE", help="独立复制到指定工作树绝对路径")
    args = parser.parse_args()
    current = Path(__file__).absolute().parent
    sources = manifest(current)
    if args.check:
        audit(current, sources)
        return 0
    destination = current
    if args.copy_to is not None:
        if not args.copy_to.is_absolute() or ".." in args.copy_to.parts:
            raise ValueError("--copy-to 需要工作树绝对路径，不允许 ..")
        destination = args.copy_to / "reference"
        if manifest(destination) != sources:
            raise ValueError(f"目标工作树来源清单不一致 {destination}")
        src, dst = current.resolve(), destination.resolve()
        if src == dst or src in dst.parents or dst in src.parents:
            raise ValueError("不能复制到同一工作树或嵌套参考目录")
        audit(current, sources)
    missing = audit(destination, sources, allow_missing=True)
    for item in sources:
        if item["name"] in missing:
            print(f"正在补齐 {item['name']} @ {item['commit'][:8]}", flush=True)
            install(destination, item, missing[item["name"]], current if args.copy_to else None)
    if missing:
        audit(destination, sources)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
