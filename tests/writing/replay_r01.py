"""离线核对 R01 冻结文件，在 /tmp 导出的固定版本上重放并输出实测 JSON。"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]
COMMIT = "e0de1d1365944ce7d8cd15737bff7f7b99d02bd8"
SHA256 = "bdaec44fb8bc3d757a3a7447d1f9246128e753a916226d535dde1b77d3c5467a"
PACKAGE = Path("tests/baseline")
SPEC = Path("specs/2026-12-16-regression-baseline")
DEPENDENCIES = (
    "szw-new-article/scripts/new-article.py",
    "szw-progress/scripts/parse-state.py",
    "szw-research/scripts/prepare-research.py",
    "szw-write/scripts/finalize-write.py",
    "szw-init/templates/STATE.md",
    "szw-new-article/templates/ARTICLE.md",
)


def git(*args: str) -> bytes:
    """只读本地对象，禁止替换提交和缺失对象的按需下载。"""
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    result = subprocess.run(["git", *args], cwd=ROOT, env=env, capture_output=True, timeout=15)
    if result.returncode:
        raise ValueError(f"无法读取本地提交 {COMMIT}，请核对历史是否完整。"
                         f"{result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def frozen_files() -> dict[Path, bytes]:
    """从同一提交获取旧测试包和三份规格，保留每个文件的原字节。"""
    listing = git("ls-tree", "-r", "--name-only", COMMIT, "--", str(PACKAGE), str(SPEC))
    return {Path(name): git("cat-file", "blob", f"{COMMIT}:{name}")
            for name in listing.decode().splitlines()}


def verify_frozen(root: Path, files: dict[Path, bytes]) -> None:
    """禁止在当前树修改、增删或替换冻结文件。"""
    for directory in (PACKAGE, SPEC):
        folder = root / directory
        if folder.parent.is_symlink() or folder.is_symlink() or not folder.is_dir():
            raise ValueError(f"冻结目录缺失或类型异常 {directory}")
        expected = {path for path in files if path.parent == directory}
        present = {path.relative_to(root) for path in folder.iterdir()}
        if expected != present:
            raise ValueError(f"冻结清单不符 {sorted(map(str, expected ^ present))}")
        for path in sorted(expected):
            local = root / path
            if local.is_symlink() or not local.is_file() or local.read_bytes() != files[path]:
                raise ValueError(f"冻结文件类型或字节不符 {path}")


def replay() -> bytes:
    """仅执行已固定的历史入口，当前写作实现和当前测试包均不参与子进程。"""
    files = frozen_files()
    verify_frozen(ROOT, files)
    with tempfile.TemporaryDirectory(prefix="szw-r01-", dir="/tmp") as directory:
        export = Path(directory).resolve()
        for path, data in files.items():
            if path.parent == PACKAGE:
                (export / path).parent.mkdir(parents=True, exist_ok=True)
                (export / path).write_bytes(data)
        for dependency in DEPENDENCIES:
            path = Path("skills/write") / dependency
            (export / path).parent.mkdir(parents=True, exist_ok=True)
            (export / path).write_bytes(git("cat-file", "blob", f"{COMMIT}:{path}"))

        env = dict(os.environ, PYTHONNOUSERSITE="1", PYTHONIOENCODING="utf-8")
        env.pop("PYTHONPATH", None)
        result = subprocess.run(
            [sys.executable, "-B", "tests/baseline/replay.py"], cwd=export, env=env,
            stdin=subprocess.DEVNULL, capture_output=True, timeout=120,
        )
        if result.returncode or result.stderr:
            raise ValueError(f"历史入口退出 {result.returncode}，"
                             f"stderr={result.stderr.decode(errors='replace').strip()}")
        report = result.stdout
        digest = sha256(report).hexdigest()
        if report != files[PACKAGE / "expected.json"] or digest != SHA256:
            raise ValueError(f"实测输出与固定样本不符，SHA-256 为 {digest}")
        steps = sum(len(steps) for group in json.loads(report).values() for steps in group.values())
        if steps != 32:
            raise ValueError(f"预期重放 32 步，实际 {steps} 步")
    return report


if __name__ == "__main__":
    try:
        sys.stdout.buffer.write(replay())
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(f"R01 隔离复验失败。{error}")
