"""R06 的合成专栏。只从临时安装副本运行 CLI，逐次核对输出渠道和全树字节。"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from flow import FILES, STAGES, payload
from test_r02_scope import WRITE, snapshot

CONFIG = ".zero/szw-config.json"
RULES = "EDITORIAL_CONTEXT.md"
ANALYSIS = {"key": "analysis", "label": "分析", "note": "比较两种做法，写清适用条件。"}
ESSAY = {"key": "essay", "label": "随笔", "note": "从亲身经历写起，不下普遍结论。"}
PAIR = [ANALYSIS, ESSAY]
KEYS = ("industry-analysis", "programmer-advice", "product-analysis", "tech-blog")
TERMS = (*KEYS, "行业分析", "程序员建议", "产品分析", "产品评测", "技术文章", "技术博文",
         "程序员", "技术实践者", "技术选择")
BANNED = (*TERMS, "跑分", "AI coding", "benchmark", "tool-review")


class ColumnCase(unittest.TestCase):
    """每次调用都比较临时目录全树。拒绝和只读命令不得留下任何差异。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.install = self.base / "installed"
        shutil.copytree(WRITE, self.install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = self.install / "szw_core/cli.py"
        self.root = self.empty("N")

    def empty(self, name: str) -> Path:
        path = self.base / name
        path.mkdir()
        return path

    def run_cli(self, *args: str, data: object = None, code: int = 0, cwd: Path | None = None,
                readonly: bool = False) -> dict:
        """失败时 stdout 为空，诊断留在 self.message 供进一步核对。"""
        before = snapshot(self.base)
        source = b"" if data is None else json.dumps(data, ensure_ascii=False).encode()
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=cwd or self.root,
                                input=source, capture_output=True, timeout=15)
        self.message = result.stderr.decode()
        self.assertEqual(result.returncode, code, (args, data, result))
        if code or readonly:
            self.assertEqual(snapshot(self.base), before, (args, data))
        if code:
            self.assertEqual(result.stdout, b"")
            self.assertIn("请", self.message)
            self.assertNotIn("Traceback", self.message)
            return {}
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def init(self, *, root: Path | None = None, code: int = 0, types: object = PAIR,
             **fields) -> dict:
        root = root or self.root
        return self.run_cli("init", str(root), "--name", "合成专栏", "--profile", cwd=root,
                            data={"article_types": types, **fields}, code=code)

    def config(self, root: Path | None = None) -> dict:
        return json.loads(((root or self.root) / CONFIG).read_bytes())

    def text(self, name: str, root: Path | None = None) -> str:
        return ((root or self.root) / name).read_text(encoding="utf-8")

    def prepare(self, stage: str, slug: str, *options: str, code: int = 0) -> dict:
        return self.run_cli("prepare", stage, "--slug", slug, *options, code=code, readonly=True)

    def submit(self, stage: str, slug: str, **changes) -> dict:
        version = self.prepare(stage, slug)["version"]
        return self.run_cli("commit", stage, "--slug", slug, data=payload(stage, version, **changes))

    def through(self, stage: str, slug: str) -> None:
        for current in STAGES[:STAGES.index(stage) + 1]:
            self.submit(current, slug)

    def article(self, slug: str) -> Path:
        return self.root / "articles" / slug / "ARTICLE.md"

    def assert_neutral(self, text: str, banned: tuple[str, ...], where: object) -> None:
        for word in banned:
            self.assertNotIn(word.lower(), text.lower(), (where, word))


__all__ = ["ANALYSIS", "BANNED", "CONFIG", "ColumnCase", "ESSAY", "FILES", "KEYS", "PAIR", "RULES",
           "STAGES", "TERMS", "WRITE", "snapshot"]
