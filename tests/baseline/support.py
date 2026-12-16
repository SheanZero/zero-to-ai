"""R01 共用的一次性专栏。每次调用先核对原始结果和整棵目录，再生成可比较的摘要。"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

WRITE_SKILLS = Path(__file__).resolve().parents[2] / "skills/write"
STATE = ".zero/STATE.md"
CONFIG = ".zero/szw-config.json"
STATE_TEMPLATE = WRITE_SKILLS / "szw-init/templates/STATE.md"
PLACEHOLDER = "| <slug> | <status> | <YYYY-MM-DD> | <suggested command> |"
S = "2026-12-sample"
ARTICLE_DIR = f"articles/{S}"
ARTICLE = f"{ARTICLE_DIR}/ARTICLE.md"
DRAFT = f"{ARTICLE_DIR}/04-draft.md"

NEW = ("new-article.py", "--slug", S, "--type", "tech-blog", "--platforms", "blog",
       "--title", "Sample")
PROGRESS = ("parse-state.py",)
WRITE = ("finalize-write.py", "commit", "--slug", S)
RESEARCH = ("prepare-research.py", "--slug", S)
SCRIPTS = {NEW[0]: "new-article", PROGRESS[0]: "progress", WRITE[0]: "write",
           RESEARCH[0]: "research"}
PAYLOAD = {
    "mode": "draft", "target": "full", "content": "## §1. Sample\nNew text\n",
    "diff_summary": "sample", "sections_changed": ["S1"],
}


def article_text(day: str, slug: str = S, title: str = "Sample") -> str:
    """独立渲染建文模板，用于核对整份文章及构造旁稿。"""
    template = WRITE_SKILLS / "szw-new-article/templates/ARTICLE.md"
    text = template.read_text(encoding="utf-8")
    values = {
        "SLUG": slug, "TITLE": title, "TYPE": "tech-blog", "PLATFORMS": "blog",
        "CREATED_AT": day, "LINKED_SERIES": "null", "LINKED_INBOX": "null",
        "SOURCE_MATERIAL": "> 起稿前的散乱材料 / 链接 / 引用粘贴在这里。",
    }
    for name, value in values.items():
        text = text.replace(f"<{name}>", value)
    return text


def created_row(day: str) -> str:
    return f"| {S} | created | {day} | /szw-discuss |"


# None 表示目录，空文件仍为 b""。不跟随链接，也不读取设备或管道。
Tree = Dict[str, Optional[bytes]]


def snapshot(root: Path) -> Tree:
    """记录专栏全部相对路径、类型和原始字节，不依赖 mtime 或文本换行转换。"""
    tree = {}
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        if path.is_symlink():
            raise AssertionError(f"unexpected symlink: {name}")
        if path.is_dir():
            tree[name] = None
        elif path.is_file():
            tree[name] = path.read_bytes()
        else:
            raise AssertionError(f"unexpected file type: {name}")
    return tree


@dataclass
class Step:
    """expected 从调用前的快照开始。测试只登记预期改动，其他路径必须逐字不变。"""

    started: datetime
    finished: datetime
    stdout: str
    stderr: str
    expected: Tree
    actual: Tree
    data: dict[str, Any] = field(default_factory=dict)
    tokens: dict[str, str] = field(default_factory=dict)

    def put(self, path: str, text: str) -> None:
        self.expected[path] = text.encode("utf-8")

    def normalize(self, text: str) -> str:
        """只替换本步已核对的具体值，如快照文件名与索引中的时间戳。"""
        for value, token in self.tokens.items():
            text = text.replace(value, token)
        return text

    def digest(self, path: str, content: bytes | None) -> str:
        if content is None:
            return "dir"
        text = content.decode("utf-8")
        # 仅 S 的索引日期、建文日期和日志日期动态生成。保留旁稿的固定日期。
        if path == STATE:
            text = re.sub(rf"^(\| {S} \| \w+ \| )\d{{4}}-\d{{2}}-\d{{2}}(?= \| )",
                          r"\1<date>", text, flags=re.M)
        elif path == ARTICLE:
            text = re.sub(r"^(created_at: |- )\d{4}-\d{2}-\d{2}(?=$|: )",
                          r"\1<date>", text, flags=re.M)
        return hashlib.sha256(self.normalize(text).encode("utf-8")).hexdigest()

    def changes(self, before: Tree) -> dict[str, Any]:
        """以原始字节判定净变化。仅在生成跨次对照摘要时做规范化。"""
        result = {}
        for path in sorted(before.keys() | self.actual.keys()):
            name = self.normalize(path)
            if path not in before:
                result[name] = {"added": self.digest(path, self.actual[path])}
            elif path not in self.actual:
                result[name] = {"deleted": self.digest(path, before[path])}
            elif before[path] != self.actual[path]:
                result[name] = {"before": self.digest(path, before[path]),
                                "after": self.digest(path, self.actual[path])}
        return result


class BaselineCase(unittest.TestCase):
    """可单独跑，也可由重放入口给每个实例传入同一个全新 workspace。"""

    workspace: Path | None = None
    maxDiff = None

    @property
    def case_id(self) -> str:
        return self._testMethodName.split("_")[1]

    def setUp(self) -> None:
        self.steps: list[dict[str, Any]] = []
        if self.workspace is None:
            tmp = tempfile.TemporaryDirectory(prefix="szw-baseline-", dir="/tmp")
            self.addCleanup(tmp.cleanup)
            self.workspace = Path(tmp.name).resolve()
        self.assertIn(Path("/tmp").resolve(), self.workspace.resolve().parents)

    def column(self, name: str = "default", *, empty: bool = False) -> None:
        """每个场景独立建目录。脚本会向上找配置或索引，祖先有标志时拒绝运行。"""
        self.root = (self.workspace.resolve() / self.case_id / name).resolve()
        self.root.relative_to(self.workspace.resolve())
        for parent in self.root.parents:
            for marker in (CONFIG, STATE):
                if (parent / marker).exists() or (parent / marker).is_symlink():
                    self.fail(f"column marker above fixture: {parent / marker}")
        self.root.mkdir(parents=True)
        if not empty:
            (self.root / ".zero").mkdir()
            (self.root / CONFIG).write_bytes(b"{}")
            (self.root / STATE).write_bytes(STATE_TEMPLATE.read_bytes())
            (self.root / "articles").mkdir()
            (self.root / "keep.md").write_bytes(b"Keep this file\n")

    @contextmanager
    def step(self, *command: str, code: int = 0, cwd: str = ".",
             payload: dict[str, Any] | None = None, setup: bool = False) -> Iterator[Step]:
        """运行真实入口并校验渠道。默认零写入，退出上下文时比对并采集。"""
        script = WRITE_SKILLS / f"szw-{SCRIPTS[command[0]]}" / "scripts" / command[0]
        workdir = (self.root / cwd).resolve(strict=True)
        workdir.relative_to(self.root)
        before = snapshot(self.root)
        started = datetime.now()
        proc = subprocess.run(
            [sys.executable, "-B", str(script), *command[1:]], cwd=workdir,
            input=json.dumps(payload) if payload is not None else "",
            capture_output=True, encoding="utf-8", timeout=30,
        )
        run = Step(started, datetime.now(), proc.stdout, proc.stderr,
                   before.copy(), snapshot(self.root))
        self.assertEqual(proc.returncode, code, f"{command}\n{proc.stdout}\n{proc.stderr}")
        if code == 0 or (command[0] == PROGRESS[0] and code in (2, 3)):
            self.assertEqual(proc.stderr, "")
            self.assertTrue(proc.stdout.strip(), command)
            if command[0] in (PROGRESS[0], RESEARCH[0]):
                run.data = json.loads(proc.stdout)
                self.assertIsInstance(run.data, dict)
        else:
            self.assertEqual(proc.stdout, "")
            self.assertTrue(proc.stderr.strip(), command)

        yield run

        self.assertSetEqual(set(run.actual), set(run.expected), str(command))
        for path, content in run.expected.items():
            self.assertEqual(run.actual[path], content, f"{command}: {path}")
        run.tokens[str(self.root)] = "<column>"
        self.steps.append({
            "scenario": self.root.name, "phase": "setup" if setup else "test",
            "cwd": cwd, "command": list(command), "exit": proc.returncode,
            **({"stdin": payload} if payload is not None else {}),
            "stdout": self._output(run), "stderr": run.normalize(proc.stderr),
            "changes": run.changes(before),
        })

    def _output(self, run: Step) -> str | dict[str, Any]:
        """验证真实根路径、日期与派生排序值，保留原始数据并返回可比较的副本。"""
        if not run.data:
            return run.normalize(run.stdout)
        data = deepcopy(run.data)
        if "column_root" in data:
            self.assertEqual(data["column_root"], str(self.root))
            data["column_root"] = "<column>"
        for row in data.get("articles", [data]):
            if "last_touched" not in row:
                continue
            self.assertEqual(row["slug"], S)
            touched = row["last_touched"]
            day = date.fromisoformat(touched)
            self.assertEqual(touched, day.isoformat())
            line = f"| {S} | {row['status']} | {touched} | {row['state_md_hint']} |"
            self.assertIn(line.encode(), run.actual[STATE].splitlines())
            days = row["days_since_touched"]
            self.assertIs(type(days), int)
            self.assertIn(days, [(t.date() - day).days for t in (run.started, run.finished)])
            self.assertEqual(row["priority_rank"], [2, -days])
            for rank in row["priority_rank"]:
                self.assertIs(type(rank), int)
            row.update(last_touched="<date>", days_since_touched="<days>",
                       priority_rank=[2, "<-days>"])
        return data

    def new_article(self, *, setup: bool = True) -> None:
        """N 必须先成功并仅改变约定的三条路径，才能用于后续测试。"""
        with self.step(*NEW, setup=setup) as run:
            self.assertIn(f"Created {ARTICLE}", run.stdout)
            self.assertIn(f"Next: /szw-discuss {S}", run.stdout)
            article = run.actual[ARTICLE].decode("utf-8")
            created = re.search(r"^created_at: (.+)$", article, re.M)
            self.assertIsNotNone(created, ARTICLE)
            self.created = created[1]
            self.assertIn(self.created, [t.date().isoformat() for t in (run.started, run.finished)])
            self.assertIn(f"slug: {S}\ntitle: Sample\ntype: tech-blog\n"
                          "target_platforms: [blog]\nstatus: created\n", article)
            run.expected[ARTICLE_DIR] = None
            run.put(ARTICLE, article_text(self.created))
            state = run.expected[STATE].decode("utf-8")
            self.assertEqual(state.count(PLACEHOLDER), 1)
            run.put(STATE, state.replace(PLACEHOLDER, created_row(self.created)))
