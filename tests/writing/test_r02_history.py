"""V07。区分旧版原样复验、现行说明的本地链接和临时安装的真实输出。"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

import replay_r01
from output_fixture import HEADER, PROFILE
from test_r02_guides import DIRECTORIES, FILES, GUIDES
from test_r02_scope import ROOT, WRITE, snapshot


class HistoryTests(unittest.TestCase):
    def test_v07_isolated_replay(self) -> None:
        """实测历史入口的 stdout，防止用本树脚本替代旧版或混入汇总文字。"""
        run = subprocess.run([sys.executable, "-B", "tests/writing/replay_r01.py"],
                             cwd=ROOT, capture_output=True, timeout=150)
        self.assertEqual((run.returncode, run.stderr), (0, b""), run.stderr.decode())
        self.assertEqual(run.stdout, (ROOT / "tests/baseline/expected.json").read_bytes())
        self.assertEqual(sha256(run.stdout).hexdigest(), replay_r01.SHA256)
        report = json.loads(run.stdout)
        counts = {key: sum(map(len, cases.values())) for key, cases in report.items()}
        self.assertEqual(counts, {"workflow": 21, "known_issues": 11})

    def test_v07_detect_edited_missing_and_extra_history(self) -> None:
        frozen = replay_r01.frozen_files()
        self.assertEqual(len(frozen), 13)
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            copy = Path(temp)
            for path, data in frozen.items():
                (copy / path).parent.mkdir(parents=True, exist_ok=True)
                (copy / path).write_bytes(data)
            replay_r01.verify_frozen(copy, frozen)
            spec = replay_r01.SPEC / "plan.md"
            (copy / spec).write_bytes(frozen[spec] + b"\n")
            with self.assertRaisesRegex(ValueError, "plan.md"):
                replay_r01.verify_frozen(copy, frozen)
            (copy / spec).write_bytes(frozen[spec])
            expected = replay_r01.PACKAGE / "expected.json"
            (copy / expected).unlink()
            with self.assertRaisesRegex(ValueError, "expected.json"):
                replay_r01.verify_frozen(copy, frozen)
            (copy / expected).write_bytes(frozen[expected])
            (copy / replay_r01.PACKAGE / "extra").touch()
            with self.assertRaisesRegex(ValueError, "extra"):
                replay_r01.verify_frozen(copy, frozen)

    def test_v07_current_local_links(self) -> None:
        """只核对现行说明中的本地文件。冻结材料里的旧链接按旧提交解释。"""
        pages = [ROOT / name for name in ("README.md", "AGENTS.md", "CLAUDE.md", "study/fan.md",
                                         "work/HANDOFF.md", "tests/writing/README.md")]
        pages.extend(WRITE.glob("*/templates/README.md"))
        for page in pages:
            text = page.read_text(encoding="utf-8")
            self.assertTrue(text.strip(), page)
            for href in re.findall(r"\]\(([^()\s]+)\)", text):
                url = urlsplit(href)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(page=page.relative_to(ROOT), href=href):
                    target = (page.parent / unquote(url.path)).resolve()
                    self.assertIn(ROOT, target.parents)
                    self.assertTrue(target.exists(), target)

    def test_v07_installed_templates(self) -> None:
        """从安装副本采纳三个示例决定，核对模板、生成文件和实际目录。"""
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            base = Path(temp).resolve()
            installed = base / "installed"
            shutil.copytree(WRITE, installed, ignore=shutil.ignore_patterns("__pycache__"))
            column = base / "N"
            column.mkdir()
            decisions = ["0001", "0002", "0003"]
            before = snapshot(base)
            run = subprocess.run(
                [sys.executable, "-B", installed / "szw_core/cli.py", "init", str(column),
                 "--name", "工程记录", "--profile"], cwd=base, capture_output=True, timeout=15,
                input=json.dumps({**PROFILE, "decisions": decisions}).encode(),
            )
            self.assertEqual((run.returncode, run.stderr), (0, b""), run.stderr.decode())
            report = json.loads(run.stdout)
            self.assertEqual(report["decisions"], decisions)
            examples = sorted((installed / "szw-init/templates/adrs").glob("*.md"))
            self.assertEqual([path.name[:4] for path in examples], decisions)
            files = FILES | {f"editorial-adr/{path.name}" for path in examples}
            self.assertEqual(set(report["created"]), files)
            after = snapshot(base)
            self.assertEqual({p: v for p, v in after.items() if column not in p.parents}, before)
            self.assertEqual({p for p in after if column in p.parents},
                             {column / name for name in DIRECTORIES | files})
            for name in DIRECTORIES:
                self.assertEqual(after[column / name][0], "dir", name)
            for name in files:
                self.assertEqual(after[column / name][0], "file", name)
            for name in GUIDES:
                template, = installed.glob(f"*/templates/{name}")
                expected = template.read_bytes().replace(b"<column_name>", "工程记录".encode())
                self.assertEqual((column / name).read_bytes(), HEADER.encode() + expected)
            for example in examples:
                actual = (column / "editorial-adr" / example.name).read_bytes()
                dated = re.escape(example.read_bytes()).replace(
                    re.escape(b"<YYYY-MM-DD>"), rb"\d{4}-\d\d-\d\d")
                self.assertIsNotNone(re.fullmatch(re.escape(HEADER.encode()) + dated, actual), example.name)
