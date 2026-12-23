"""V17。十个技能包和核心搬移后从独立专栏调用。纯对话内容另作人工走查。"""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from flow import FILES, STAGES, PipelineCase, new, payload
from output_fixture import PROFILE, stamped
from test_r02_guides import DIRECTORIES, FILES as INITIAL, START, approve
from test_r02_scope import BASE, S, STATE, T, WRITE, baseline, snapshot

COMMANDS = {
    "szw-init": ("init", "guides", "recover"),
    "szw-help": ("help", "help --next"),
    "szw-config": ("config show",),
    "szw-new-article": ("new",),
    "szw-progress": ("progress active",),
    **{f"szw-{stage}": (f"prepare {stage}", f"commit {stage}") for stage in STAGES},
    "szw-research": ("prepare research", "commit research", "scout window", "scout save"),
}


class InstallTests(PipelineCase):
    """沿用真实进程与全树检查。先移动整套手动安装副本，再创建专栏和文章。"""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        home = self.base / "home"
        original = home / ".claude/skills"
        original.mkdir(parents=True)
        packages = sorted(WRITE.glob("szw-*"))
        self.assertEqual([p.name for p in packages], sorted(COMMANDS))
        self.assertEqual(len(packages), 10)
        for package in [*packages, WRITE / "szw_core"]:
            shutil.copytree(package, original / package.name,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        self.installed = original.rename(self.base / "移动后 installed")
        self.assertFalse(original.exists())
        self.cli = self.installed / "szw_core/cli.py"
        self.root = self.base / "N"
        self.root.mkdir()
        self.article = self.root / "articles" / S
        self.state = self.root / STATE
        self.env = dict(os.environ, HOME=str(home), PYTHONPATH="", PYTHONNOUSERSITE="1")

    def test_v17_only_current_entry_points_and_standalone_interview(self) -> None:
        """核实实际安装的入口与独立追问材料。仅凭对话提问没有 CLI，不模拟模型作答。"""
        old = baseline("ls-tree", "-r", "--name-only", f"{BASE}:skills/write")
        scripts = [p for p in old.decode().splitlines()
                   if "/scripts/" in p and not p.startswith("szw-wiki-")]
        self.assertEqual(len(scripts), 15)
        for path in scripts:
            self.assertFalse(os.path.lexists(WRITE / path), path)
        self.assertFalse((self.cli.parent / "SKILL.md").exists())
        self.assertEqual(set(self.installed.glob("*/SKILL.md")),
                         {self.installed / name / "SKILL.md" for name in COMMANDS})
        prefix = 'python3 -B "$installed/szw_core/cli.py" '
        before = snapshot(self.base)
        for name, commands in COMMANDS.items():
            package = self.installed / name
            text = (package / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn(f"\nname: {name}\n", text)
            for command in commands:
                self.assertIn(prefix + command, text, name)
            self.assertNotIn("/scripts/", text)
            self.assertNotRegex(text, r"szw-(?:claude-init|topic-grill)")
            self.assertFalse(list(package.rglob("*.py")) + list(package.rglob("*.sh")))
        discuss = self.installed / "szw-discuss"
        instructions = (discuss / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("不运行命令，不读写专栏", instructions)
        self.assertIn("(references/topic-grill.md)", instructions)
        questions = (discuss / "references/topic-grill.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^(\d+)\. ", questions, re.M), list("123456789"))
        self.assertIn("不写文件", questions)
        self.assertEqual(snapshot(self.base), before)

    def test_v17_moved_install_from_column_root_and_child(self) -> None:
        """在两个工作目录交叉准备和提交，按专栏内选择定位，同版模板取自移动后的副本。"""
        installed = snapshot(self.installed)
        result = self.command("init", str(self.root), "--name", "移动后建栏", "--profile",
                              data=PROFILE, readonly=False)
        self.assertEqual(result["root"], str(self.root))
        self.assertEqual(self.command("check")["root"], str(self.root))
        self.assertEqual(set(snapshot(self.root)), {self.root / p for p in INITIAL | DIRECTORIES})
        self.assertIn("移动后建栏", (self.root / "COLUMN.md").read_text(encoding="utf-8"))
        self.assertEqual(self.command(*new(), readonly=False)["slug"], S)
        self.assertEqual(self.command(*new(T), cwd=self.article, readonly=False)["slug"], T)
        other = self.root / "articles" / T
        (other / FILES["write"]).write_bytes(b"Keep this draft")
        row = next(line for line in self.state.read_bytes().splitlines()
                   if line.startswith(f"| {T} |".encode()))
        fixed = re.sub(rb"\d{4}-\d\d-\d\d", b"2026-12-01", row)
        self.state.write_bytes(self.state.read_bytes().replace(row, fixed))
        untouched = snapshot(other)
        for cwd in (self.root, self.article):
            self.assertEqual(self.command("check", cwd=cwd)["root"], str(self.root))
            self.assertEqual(self.command("config", "get", "writing_lang", cwd=cwd)["value"], "zh")
            catalog = self.command("help", cwd=cwd)
            self.assertEqual(set(catalog["commands"]), {"/" + name for name in COMMANDS})
            self.assertEqual(len(catalog["planned"]), 16)
            self.assertEqual(self.command("progress", "active", cwd=cwd)["active_count"], 2)
            self.assertEqual(self.command("help", "--next", "--slug", S, cwd=cwd)["slug"], S)

        # 仅刷新现有双指引。确认后恢复手改区，区外和其他文件逐字不动。
        guide = self.root / "AGENTS.md"
        guide.write_bytes(b"intro\r\n" + guide.read_bytes())
        expected = snapshot(self.root)
        guide.write_bytes(guide.read_bytes().replace(START, START + b"\nmanual"))
        preview = self.command("guides", cwd=self.article)
        self.assertEqual(preview["required"], ["AGENTS.md:project-role"])
        self.command("guides", "--apply", data=approve(preview), readonly=False)
        self.assertEqual(snapshot(self.root), expected)
        self.assertEqual(self.command("guides")["required"], [])

        # 明确要求参考当前稿的追问止于只读准备。后续逐阶段另作准备与确认。
        self.assertEqual(self.command("prepare", "discuss", cwd=self.article)["mode"], "first_round")
        for i, stage in enumerate(STAGES):
            prepared = self.command("prepare", stage, "--slug", S)
            self.assertEqual(prepared, self.command("prepare", stage, cwd=self.article))
            data = payload(stage, prepared["version"])
            cwd = self.root if i % 2 else self.article
            saved = self.command("commit", stage, "--slug", S, data=data, readonly=False, cwd=cwd)
            self.assertEqual(saved["slug"], S)
            self.assertEqual((self.article / FILES[stage]).read_bytes(), stamped(data["content"]).encode())
            self.assertEqual(snapshot(other), untouched)
            self.assertIn(fixed, self.state.read_bytes().splitlines())
        self.assertEqual(self.command("progress", "article", cwd=self.article)["status"], "review_passed")
        self.assertEqual(snapshot(self.installed), installed)

    def test_v17_missing_or_linked_core_cannot_load_foreign_copy(self) -> None:
        """即使环境中另有同名包和模块，缺核心和链接也不能转调替身。"""
        self.command("init", str(self.root), "--profile", data=PROFILE, readonly=False)
        self.assertEqual(self.command("check")["root"], str(self.root))
        self.command(*new(), readonly=False)
        foreign = self.base / "foreign"
        fake = foreign / "szw_core"
        fake.mkdir(parents=True)
        marker = self.base / "called"
        sentinel = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
        modules = sorted(self.cli.parent.glob("*.py"))
        for path in modules:
            (fake / path.name).write_text(sentinel, encoding="utf-8")
        self.env["PYTHONPATH"] = os.pathsep.join(map(str, (foreign, fake)))
        # 先验证替身确实可由当前子进程导入。
        subprocess.run([sys.executable, "-B", "-c", "import common"], cwd=self.root,
                       env=self.env, capture_output=True, check=True, timeout=10)
        self.assertTrue(marker.is_file())
        marker.unlink()
        self.assertEqual(self.command("check")["root"], str(self.root))
        self.assertFalse(marker.exists())

        def rejected(path: Path, code: int) -> None:
            before = snapshot(self.base)
            run = subprocess.run([sys.executable, "-B", self.cli, "config", "set", "writing_lang", "en"],
                                 cwd=self.article, env=self.env, capture_output=True, timeout=10)
            self.assertEqual((run.returncode, run.stdout), (code, b""), run)
            self.assertIn(f"szw_core/{path.name}", run.stderr.decode())
            if code == 9:
                self.assertIn("同版核心", run.stderr.decode())
            self.assertFalse(marker.exists())
            self.assertEqual(snapshot(self.base), before)

        core = self.cli.parent.rename(self.base / "detached")
        rejected(self.cli, 2)
        core.rename(self.cli.parent)
        for path in modules:
            if path.name in ("__init__.py", "cli.py"):
                continue
            with self.subTest(module=path.name):
                saved = path.rename(self.base / path.name)
                try:
                    rejected(path, 9)
                    path.symlink_to(fake / path.name)
                    rejected(path, 9)
                finally:
                    saved.replace(path)
        self.assertEqual(self.command("check", cwd=self.article)["root"], str(self.root))
        self.assertFalse(marker.exists())
