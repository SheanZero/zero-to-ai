"""V23 合成专栏。每步保留真实调用和整树字节，固定预期只能读取。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Optional

from flow import (FAILED, FILES, REDRAFT, S, STATE, T, WRITE, arguments, new, payload,
                  snapshot)
from output_fixture import PROFILE

FIXTURE = Path(__file__).with_name("fixtures") / "r03.json"
PENDING = "inbox/pending/idea.md"
DONE = "inbox/done/idea.md"
SERIES = "series/build/INDEX.md"
OTHER = f"articles/{T}/{FILES['write']}"
DRAFT = f"articles/{S}/{FILES['write']}"
IDEA = "# 两次构建\r\n\r\n未命中 9 秒，命中 5 秒。  \r\n".encode()
Tree = dict[str, Optional[bytes]]  # None 是目录，空文件是 b""。

# 只由临时子进程加载。建栏和旁稿在 12 月 1 日，主稿在 16 日，每步前进一分钟。
CLOCK = """
import datetime
import os

step = int(os.environ["V23_STEP"])
day = 1 if step < 5 else 16

class Date(datetime.date):
    @classmethod
    def today(cls):
        return cls(2026, 12, day)

class Time(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, day, 9, step, tzinfo=tz)

datetime.date = Date
datetime.datetime = Time
"""


@dataclass
class Step:
    """完整原始进程记录留在本次测试中。第 04 步是作者布置，不运行 CLI。"""

    name: str
    before: Tree
    after: Tree
    stdin: bytes = b""
    result: subprocess.CompletedProcess | None = None
    start: datetime | None = None
    end: datetime | None = None

    def output(self) -> dict:
        if self.result is None or self.result.returncode != 0 or self.result.stderr:
            raise AssertionError(f"{self.name} {self.stdin!r} {self.result}")
        return json.loads(self.result.stdout)


def tree(root: Path) -> Tree:
    """按实际类型和相对路径读取，拒绝用链接代替普通文件。"""
    entries = {}
    for path, (kind, content) in snapshot(root).items():
        if kind == "link" or (kind == "file" and path.stat().st_nlink != 1):
            raise AssertionError(f"意外链接 {path}")
        entries[path.relative_to(root).as_posix()] = None if kind == "dir" else content
    return entries


def compare(name: str, expected: Tree, actual: Tree) -> None:
    """指出首个缺项、多项、类型变化或原始字节差异（从第 0 字节起）。"""
    for path in sorted(expected.keys() | actual.keys()):
        if path not in expected:
            raise AssertionError(f"{name} 多出 {path}")
        if path not in actual:
            raise AssertionError(f"{name} 缺少 {path}")
        old, new = expected[path], actual[path]
        if old == new:
            continue
        if old is None or new is None:
            raise AssertionError(f"{name} 类型不同 {path}")
        offset = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
        raise AssertionError(f"{name} {path} 字节 {offset} 预期 {old[offset:offset+24]!r}，"
                             f"实际 {new[offset:offset+24]!r}")


def expected() -> dict[str, Tree]:
    """从空树依次删除和写入。每步返回独立的完整清单，文件内容只做 UTF-8 编码。"""
    trees = {}
    current: Tree = {}
    for index, record in enumerate(json.loads(FIXTURE.read_bytes()), 1):
        name = record["step"]
        if not name.startswith(f"{index:02d}-"):
            raise AssertionError(f"预期清单缺少第 {index:02d} 步，实际为 {name}")
        for path in record.get("remove", []):
            del current[path]
        for path, text in record.get("put", {}).items():
            current[path] = None if text is None else text.encode("utf-8")
        trees[name] = current.copy()
    return trees


def verify(trace: list[Step]) -> None:
    """先核对步骤清单，再逐步检查调用前后的所有路径。"""
    trees = expected()
    names = [step.name for step in trace]
    if names != list(trees):
        missing = [name for name in trees if name not in names]
        raise AssertionError(f"缺少步骤 {missing}，预期 {list(trees)}，实际 {names}")
    previous: Tree = {}
    for step in trace:
        compare(step.name + " 调用前", previous, step.before)
        previous = trees[step.name]
        compare(step.name, previous, step.after)


def replay(*, fixed: bool) -> list[Step]:
    """每次重装到新的临时 HOME，只在同级临时 N 下执行实际 CLI。"""
    with tempfile.TemporaryDirectory(dir="/tmp") as temp:
        base = Path(temp).resolve()
        home = base / "home"
        installed = home / "skills"
        shutil.copytree(WRITE, installed, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        cli = installed / "szw_core/cli.py"
        root = base / "N"
        root.mkdir()
        env = dict(os.environ, HOME=str(home), PYTHONPATH="", PYTHONNOUSERSITE="1")
        if fixed:
            (base / "sitecustomize.py").write_text(CLOCK, encoding="utf-8")
            env["PYTHONPATH"] = str(base)
        trace: list[Step] = []

        def call(label: str, *args: str, data: dict | None = None) -> dict:
            index = len(trace) + 1
            name = f"{index:02d}-{label}"
            if fixed:
                env["V23_STEP"] = str(index)
            before = tree(root)
            stdin = b"" if data is None else json.dumps(data, ensure_ascii=False).encode()
            start = datetime.now()
            process = subprocess.run([sys.executable, "-B", cli, *args], input=stdin,
                                     cwd=root, env=env, capture_output=True, timeout=10)
            end = datetime.now()
            step = Step(name, before, tree(root), stdin, process, start, end)
            trace.append(step)
            result = step.output()
            if args[0] in ("check", "prepare", "progress"):
                compare(name, before, step.after)
            return result

        call("init", "init", str(root), "--name", "构建笔记", "--profile", data=PROFILE)
        checked = call("check", "check")
        if checked != {"root": str(root), "format": 2}:
            raise AssertionError(checked)
        call("new-T", *new(T))
        before = tree(root)
        (root / OTHER).write_bytes(b"Keep this draft")
        if not fixed:
            # 真实时钟保留建文日期，仅将旁稿活动行固定为约定的 12 月 1 日。
            row = next(line for line in before[STATE].splitlines() if line.startswith(f"| {T} |".encode()))
            dated = re.sub(rb"\d{4}-\d\d-\d\d", b"2026-12-01", row)
            (root / STATE).write_bytes(before[STATE].replace(row, dated))
        (root / PENDING).write_bytes(IDEA)
        (root / SERIES).parent.mkdir()
        (root / SERIES).write_bytes("# 构建系列\r\n".encode())
        trace.append(Step("04-author", before, tree(root)))
        call("new-S", *new(), "--from-inbox", "idea", "--series", "build")

        def stage(label: str, phase: str, section: str | None = None, **fields) -> None:
            prepared = call("prepare-" + label, *arguments(phase, prepare=True, section=section))
            request = payload(phase, prepared["version"], section=section, **fields)
            call("commit-" + label, *arguments(phase, section=section), data=request)

        for phase in ("discuss", "research", "outline", "write"):
            stage(phase, phase)
        stage("draft-S2", "write", "S2", content=REDRAFT, mode="draft")
        stage("reject", "review", content=FAILED, verdict="review_failed", style_candidates=[])
        stage("repair-S2", "write", "S2")
        stage("approve", "review")
        call("progress", "progress", "article", "--slug", S)
        return trace
