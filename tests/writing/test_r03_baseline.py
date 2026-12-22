"""V22。逐项对照 R01 清单，并在临时安装上用最终入口复验原 workflow 的 21 步。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from output_fixture import PROFILE, TYPE
from test_r02_scope import ARTICLE, ROOT, S, STATE, WRITE, snapshot

NEW = ("new", "--slug", S, "--type", TYPE, "--platforms", "blog", "--title", "Sample")


class WorkflowTests(unittest.TestCase):
    """旧版编号只用来定位步骤。所有预期均按新版契约独立断言。"""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        install = self.base / "installed"
        shutil.copytree(WRITE, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = install / "szw_core/cli.py"

    def run_cli(self, cwd: Path, *args: str, code: int = 0, request: dict | None = None) -> dict:
        """核对输出渠道与每次允许变化的路径，含安装目录、空目录和隐藏文件。"""
        before = snapshot(self.base)
        result = subprocess.run(
            [sys.executable, "-B", self.cli, *args], cwd=cwd, timeout=10,
            input=json.dumps(request).encode() if request is not None else b"", capture_output=True,
        )
        self.assertEqual(result.returncode, code, result)
        after = snapshot(self.base)
        if code or args[0] in ("check", "progress"):
            self.assertEqual(after, before, args)
        elif args[0] == "new":
            diff = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
            self.assertEqual(diff, {cwd / ARTICLE, (cwd / ARTICLE).parent, cwd / STATE})
        else:
            self.assertEqual(args[0], "init")
            self.assertEqual({p: v for p, v in after.items() if cwd not in p.parents}, before)
        if code:
            self.assertEqual(result.stdout, b"")
            self.assertIn("请", result.stderr.decode())
            self.assertNotIn(b"Traceback", result.stderr)
            return {}
        self.assertEqual(result.stderr, b"")
        return json.loads(result.stdout)

    def column(self, name: str = "default") -> Path:
        root = self.base / name
        root.mkdir()
        self.assertEqual(self.run_cli(root, "init", str(root), "--profile", request=PROFILE)["format"], 2)
        self.assertEqual(self.run_cli(root, "check")["root"], str(root))
        return root

    def create(self, root: Path) -> dict:
        """V04[0]，含 V06、V07、V08 各自在新专栏重复执行的 setup。"""
        result = self.run_cli(root, *NEW)
        self.assertEqual((result["slug"], result["status"], result["article"]), (S, "created", ARTICLE))
        self.assertEqual((result["title"], result["type"], result["target_platforms"]),
                         ("Sample", TYPE, ["blog"]))
        self.assertEqual(result["next_action"], f"/szw-discuss {S}")
        row = f"| {S} | created | {result['created_at']} | /szw-discuss {S} |"
        self.assertEqual((root / STATE).read_text(encoding="utf-8").splitlines().count(row), 1)
        self.assertIn("status: created", (root / ARTICLE).read_text(encoding="utf-8").splitlines())
        return result

    def test_v22_r01_v04(self) -> None:
        root = self.column()
        self.create(root)
        self.run_cli(root, *NEW, code=2)

    def test_v22_r01_v05(self) -> None:
        empty = self.base / "empty"
        empty.mkdir()
        self.run_cli(empty, *NEW, code=1)
        root = self.column("missing-index")
        (root / STATE).unlink()
        self.run_cli(root, *NEW, code=8)
        root = self.column("broken-index")
        (root / STATE).write_bytes(b"Broken index")
        self.run_cli(root, *NEW, code=8)
        self.run_cli(root, "progress", "validate", code=3)

    def test_v22_r01_v06(self) -> None:
        root = self.column()
        created = self.create(root)
        row = {"slug": S, "status": "created", "title": "Sample", "last_touched": created["created_at"],
               "next_action": f"/szw-discuss {S}", "changed": {}, "stale": []}

        def views(cwd: Path) -> list[dict]:
            return [self.run_cli(cwd, "progress", *args) for args in
                    (("active",), ("article", "--slug", S), ("completed",), ("validate",))]

        results = views(root)
        active, detail, completed, valid = results
        self.assertEqual(active, {"active_count": 1, "articles": [row], "global_recommendation": row})
        self.assertEqual({key: detail[key] for key in row}, row)
        self.assertEqual(detail["article"]["slug"], S)
        self.assertEqual(detail["artifacts"]["files"], {})
        self.assertEqual(completed, {"articles": [], "completed_count": 0})
        self.assertEqual(valid, {"valid": True, "active_count": 1, "completed_count": 0})
        self.assertEqual(views((root / ARTICLE).parent), results)

    def test_v22_r01_v07(self) -> None:
        root = self.column("missing-index")
        (root / STATE).unlink()
        self.run_cli(root, "progress", "active", code=3)
        root = self.column("missing-article")
        created = self.create(root)
        self.run_cli(root, "progress", "article", "--slug", "missing", code=9)
        state = root / STATE
        field = f"| created | {created['created_at']} |".encode()
        state.write_bytes(state.read_bytes().replace(field, b"| created | bad-date |"))
        self.run_cli(root, "progress", "validate", code=3)

    def test_v22_r01_v08(self) -> None:
        root = self.column()
        self.create(root)
        request = {"mode": "draft", "content": "## §1. Sample\nNew text\n", "diff_summary": "sample",
                   "sections_changed": ["S1"], "advance_status_to": "published"}
        self.run_cli(root, "commit", "write", "--slug", S, request=request, code=4)


class MappingTests(unittest.TestCase):
    """检查差异表没有漏项、重号或把准备步骤吞并成一次调用。"""

    def test_v22_frozen_names_and_steps(self) -> None:
        frozen = ROOT / "tests/baseline"
        inventory = (frozen / "inventory.md").read_text(encoding="utf-8")
        names = re.findall(r"^\| `(szw-[\w-]+)` \| \d+ \|", inventory, re.M)
        scripts = re.findall(r"^#### `skills/write/[^/]+/scripts/([^/`]+)`", inventory, re.M)
        self.assertEqual((len(names), len(scripts)), (26, 15))
        doc = Path(__file__).with_name("differences.md").read_text(encoding="utf-8")
        entries = re.findall(r"^\| `([^`]+)` \| (.+)$", doc, re.M)
        report = json.loads((frozen / "expected.json").read_bytes())
        steps = [(f"{case}[{i}]", step) for cases in report.values()
                 for case, rows in cases.items() for i, step in enumerate(rows)]
        self.assertEqual(len(steps), 32)
        self.assertEqual([key for key, row in entries], names + scripts + [key for key, step in steps])
        for key, step in steps:
            with self.subTest(step=key):
                old = dict(entries)[key].split(" | ")[0]
                self.assertEqual("setup" in old, step["phase"] == "setup")
                self.assertEqual(re.findall(r"same_as `([^`]+)`", old),
                                 [step["same_as"]] if "same_as" in step else [])
