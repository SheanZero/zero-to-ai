"""R02 G01。对本地 Git 基线核对移除范围，在 /tmp 安装副本上验证实际讨论。"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from output_fixture import HEADER, PROFILE, stamped

ROOT = Path(__file__).resolve().parents[2]
WRITE = ROOT / "skills/write"
BASE = "e0de1d1365944ce7d8cd15737bff7f7b99d02bd8"
PACKAGES = {f"szw-wiki-{name}" for name in ("init", "import", "ingest", "suggest", "assets")}
EXAMPLE = "skills/write/szw-init/templates/szw-config.local.json.example"
EXTRAS = {EXAMPLE, "study/fan-llm-wiki-extension.md", "work/PLAN-szw-wiki-ingest.md"}
LEGACY = re.compile(
    r"wiki|vault|知识库|obsidian|suggest\.py|auto_suggest_in_|ingest|delete_after_migration|"
    r"lint_orphan|icloud_skip_placeholders|import_conflict_strategy|resources_subdir|"
    r"snapshot_summary_chars|incremental_default|evidence_confidence_default|"
    r"\b(?:resources|assets)/|source-flow|0-Inbox|4-resources|旧库哨兵|concepts/old-reference",
    re.IGNORECASE,
)


def baseline(*args: str) -> bytes:
    """只从本地固定提交取清单与旧模板，不能使用本轮暂存区。"""
    return subprocess.check_output(["git", *args], cwd=ROOT)


def source_for_scan(path: Path) -> str:
    """过滤旧字段的常量允许列出废弃键。引用旧接口的代码仍须报告。"""
    source = path.read_text(encoding="utf-8")
    if path == WRITE / "szw_core/common.py":
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and any(
                isinstance(name, ast.Name) and name.id == "LEGACY_KEYS" for name in node.targets
            ):
                value = node.value
                if isinstance(value, ast.Call) and isinstance(value.func, ast.Name):
                    if value.func.id == "frozenset" and len(value.args) == 1:
                        value = value.args[0]
                if isinstance(value, (ast.Set, ast.Tuple, ast.List)) and all(
                    isinstance(key, ast.Constant) and isinstance(key.value, str) for key in value.elts
                ):
                    source = source.replace(ast.get_source_segment(source, value), "", 1)
    return source


class ScopeTests(unittest.TestCase):
    def check_removed(self, root: Path) -> None:
        packages = {f"skills/write/{name}" for name in PACKAGES}
        entries = baseline("ls-tree", "-r", "--name-only", BASE, "--", *sorted(packages | EXTRAS))
        paths = set(entries.decode().splitlines())
        self.assertEqual(len(paths), 33)
        self.assertEqual(paths & EXTRAS, EXTRAS)
        self.assertEqual({str(Path(name).parent) for name in paths if name.endswith("/SKILL.md")},
                         packages)
        self.assertEqual([], [p for p in sorted(paths | packages) if os.path.lexists(root / p)])

    def test_v01_removed_paths_and_restored_example(self) -> None:
        self.check_removed(ROOT)
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            copy = Path(temp)
            shutil.copytree(WRITE, copy / "skills/write")
            self.check_removed(copy)
            (copy / EXAMPLE).write_bytes(baseline("show", f"{BASE}:{EXAMPLE}"))
            with self.assertRaisesRegex(AssertionError, re.escape(EXAMPLE)):
                self.check_removed(copy)

    def test_v01_retained_packages_and_templates(self) -> None:
        previous = baseline("ls-tree", "-d", "--name-only", f"{BASE}:skills/write")
        expected = set(previous.decode().splitlines()) - PACKAGES - {"szw-claude-init", "szw-topic-grill"}
        self.assertEqual(len(expected), 10)
        self.assertEqual({file.parent.name for file in WRITE.glob("*/SKILL.md")}, expected)
        for path in sorted(WRITE.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path.name == ".DS_Store":
                continue
            with self.subTest(path=path.relative_to(WRITE)):
                self.assertNotRegex(str(path.relative_to(WRITE)), LEGACY)
                for number, line in enumerate(source_for_scan(path).splitlines(), 1):
                    self.assertNotRegex(line, LEGACY, f"{path}:{number}")
        templates = WRITE / "szw-init/templates"
        config = json.loads((templates / "szw-config.json").read_bytes())
        self.assertFalse(config.keys() & {"wiki", "vault", "inbox", "assets", "model_profile", "subagents"})
        self.assertTrue({"stages", "writing_lang", "default_platforms", "hooks",
                         "limits", "style_capture", "gates"} <= config.keys())
        self.assertIn(".zero/szw-config.local.json",
                      (templates / ".gitignore").read_text(encoding="utf-8").splitlines())
        for name in ("STATE.md", "CLAUDE.md", "AGENTS.md"):
            self.assertEqual(len(list(WRITE.glob(f"*/templates/{name}"))), 1, name)

    def test_v01_discovery_includes_scope_and_discussion(self) -> None:
        def case_names(suite: unittest.TestSuite) -> set[str]:
            names = set()
            for case in suite:
                if isinstance(case, unittest.TestSuite):
                    names.update(case_names(case))
                else:
                    names.add(case.id())
            return names

        suite = unittest.TestLoader().discover(str(Path(__file__).parent), pattern="test_r02*.py")
        discovered = case_names(suite)
        for name in ("ScopeTests.test_v01_removed_paths_and_restored_example",
                     "DiscussionTests.test_v02_first_round_and_rerun"):
            self.assertIn("test_r02_scope." + name, discovered)


# 子进程直接运行安装副本。审计钩子能记录 open、列目录和派生进程，
# 但 stat 等探测没有审计事件，因此也包装这些调用。探针写在专栏和安装目录外。
PROBE = r'''
import json
import os
import sys

watched = json.loads(os.environ["WATCHED"])
log = os.open(os.environ["ACCESS_LOG"], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)

def record(event, path=""):
    os.write(log, (f"{event} {path}".rstrip() + "\n").encode())

def check(event, path):
    if isinstance(path, (int, type(None))):
        return
    path = os.path.abspath(os.fsdecode(path))
    if any(path == root or path.startswith(root + os.sep) for root in watched):
        record(event, path)

def audit(event, args):
    if event == "open":
        check("os.open" if args[1] is None else "open", args[0])
    elif event in ("os.listdir", "os.scandir", "os.chdir"):
        check(event, args[0])
    if event in ("subprocess.Popen", "os.system", "os.exec", "os.fork", "os.posix_spawn"):
        record(event)
    if os.environ.get("SZW_TEST_READ_ONLY") == "1":
        if event == "open" and args[2] & (os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_RDWR):
            record("write", str(args[0]))
        if event in ("os.mkdir", "os.rmdir", "os.remove", "os.rename", "os.link", "os.symlink"):
            record(event, str(args[0]))

class ObservedCall:
    """Python 3.9 的 pathlib 将 os.stat 等存为类属性。用可调用实例避免绑定额外的 self。"""
    def __init__(self, func):
        self.func = func

    def __call__(self, path, *args, **kwargs):
        check(self.func.__name__, path)
        return self.func(path, *args, **kwargs)

for name in ("stat", "lstat", "access", "readlink"):
    setattr(os, name, ObservedCall(getattr(os, name)))
sys.addaudithook(audit)
record("ready")
'''

S = "2026-12-sample"
T = "2026-12-other"
AUTHOR = "我写的是 Wiki 的历史，保留这句原话。"
STATE = ".zero/STATE.md"
ARTICLE = f"articles/{S}/ARTICLE.md"
BRIEF = f"articles/{S}/01-brief.md"


def snapshot(root: Path) -> dict[Path, tuple[str, bytes]]:
    """包括隐藏文件、空目录、链接及外部替身，不跟随链接读正文。"""
    result = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            result[path] = ("link", os.fsencode(os.readlink(path)))
        elif path.is_dir():
            result[path] = ("dir", b"")
        elif path.is_file():
            result[path] = ("file", path.read_bytes())
        else:
            raise AssertionError(f"未知文件类型 {path}")
    return result


class DiscussionTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.column = self.root / "N"
        self.install = self.root / "installed"
        shutil.copytree(WRITE, self.install, ignore=shutil.ignore_patterns("__pycache__"))
        self.external = self.root / "旧库哨兵"
        self.missing = self.root / "旧库哨兵-失效路径"
        self.local = self.column / ".zero/szw-config.local.json"
        self.neighbor = self.install / "szw-wiki-suggest"
        self.fake = self.neighbor / "scripts/suggest.py"
        self.log = self.root / "access.log"
        self.marker = self.root / "called"
        watched = [self.external, self.missing, self.local, self.neighbor,
                   self.column / f"articles/{T}/04-draft.md",
                   *(self.column / name for name in ("wiki", "resources", "assets", ".zero/wiki-cache"))]
        (self.root / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
        self.env = dict(os.environ, PYTHONPATH=str(self.root), PYTHONDONTWRITEBYTECODE="1",
                        WATCHED=json.dumps(list(map(str, watched))), ACCESS_LOG=str(self.log))
        self.external.mkdir()
        (self.external / "INDEX.md").write_bytes(b"external\r\n")
        self.fake.parent.mkdir(parents=True)
        self.fake.write_text(f"open({str(self.marker)!r}, 'w').write('called')\nprint('{{}}')\n",
                             encoding="utf-8")
        config = json.loads((self.install / "szw-init/templates/szw-config.json").read_bytes())
        config.update(PROFILE)
        config.update(wiki={"enabled": True, "auto_suggest_in_discuss": True},
                      vault={"path": str(self.missing)}, inbox={"auto_migrate_on_ingest": True},
                      assets={"subdir": "assets"})
        self.other = f"| {T} | draft_done | 2026-12-01 | /szw-review {T} |"
        files = {
            ".zero/FORMAT": "2\n",
            ".zero/szw-config.json": json.dumps(config, ensure_ascii=False),
            ".zero/szw-config.local.json": json.dumps({"vault": {"path": str(self.external)}}),
            STATE: (HEADER + "## Active Articles\n\n| Slug | Status | Last touched | Next action |\n"
                    f"|---|---|---|---|\n| {S} | created | 2026-12-16 | /szw-discuss {S} |\n"
                    f"{self.other}\n\n## Recently Completed\n\n"
                    "| Slug | Completed at | Disposition | Platforms |\n|---|---|---|---|\n"),
            "COLUMN.md": "# Column\n", "EDITORIAL_CONTEXT.md": "# 写作原则\n",
            "glossary/term.md": "术语\r\n", ".zero/evidence/topic.md": "证据\r\n",
            ".zero/style-profile.md": "风格\r\n", "editorial-adr/0001-style.md": "# 编辑决定\r\n",
            f"articles/{T}/04-draft.md": "Keep this draft",
        }
        for slug, status, text in ((S, "created", AUTHOR), (T, "draft_done", "旁稿素材")):
            files[f"articles/{slug}/ARTICLE.md"] = (
                f"---\nslug: {slug}\ntitle: {slug}\ntype: build-notes\ntarget_platforms: [blog]\n"
                f"status: {status}\ncreated_at: 2026-12-01\nlinked_series: null\nlinked_inbox: null\n"
                f"---\n\n## Thesis\n\n## Source Material\n\n{text}\n\n## Status Log\n")
        for name, text in files.items():
            path = self.column / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode())

    def test_v02_probe_positive_control(self) -> None:
        """仪器自检。能捕获失败的路径探测、读取、本机配置、列目录及假推荐调用。"""
        command = ("import subprocess, sys, pathlib\n"
                   "local, missing, external, fake = map(pathlib.Path, sys.argv[1:])\n"
                   "local.read_bytes(); missing.exists(); list(external.iterdir())\n"
                   "subprocess.run([sys.executable, '-B', str(fake)], check=True)\n")
        subprocess.run([sys.executable, "-B", "-c", command, self.local, self.missing,
                        self.external, self.fake], cwd=self.column, env=self.env,
                       capture_output=True, check=True, timeout=10)
        events = self.log.read_text(encoding="utf-8")
        for entry in (f"open {self.local}", f"stat {self.missing}", "subprocess.Popen"):
            self.assertIn(entry, events)
        self.assertRegex(events, r"os\.(scandir|listdir) " + re.escape(str(self.external)))
        self.assertEqual(self.marker.read_bytes(), b"called")

    def invoke(self, *args: str, data: dict | None = None) -> str:
        """每次执行捕捉进程输出和全树差异。准备只读，提交仅允许改三份目标文件。"""
        cli = self.install / "szw_core/cli.py"
        self.log.write_bytes(b"")
        before = snapshot(self.root)
        env = dict(self.env, SZW_TEST_READ_ONLY="1" if data is None else "0")
        result = subprocess.run([sys.executable, "-B", cli, *args],
                                cwd=self.column, env=env, capture_output=True, timeout=10,
                                input=json.dumps(data).encode() if data else b"")
        after = snapshot(self.root)
        changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
        allowed = {self.column / name for name in (ARTICLE, STATE, BRIEF)} if data else set()
        self.assertEqual(changed - {self.log} - allowed, set(), args)
        self.assertEqual(self.log.read_bytes(), b"ready\n", args)
        self.assertEqual((result.returncode, result.stderr), (0, b""), result)
        if data:
            state = self.column / STATE
            row = re.compile(rb"^\| " + S.encode() + rb" \| [^\n]*$", re.MULTILINE)
            self.assertEqual(row.sub(b"", before[state][1]), row.sub(b"", after[state][1]))
        output = result.stdout.decode()
        self.assertNotRegex(output.replace(AUTHOR, ""), LEGACY)
        return output

    def test_v02_first_round_and_rerun(self) -> None:
        for rerun in (False, True):
            with self.subTest(rerun=rerun):
                if rerun:
                    (self.column / f"articles/{S}/04-draft.md").write_bytes(b"Keep my notes\r\n")
                args = ["discuss", "--slug", S]
                options = [*args, "--rerun"] if rerun else args
                raw = self.invoke("prepare", *options)
                context = json.loads(raw)
                self.assertEqual(context["mode"], "multi_round" if rerun else "first_round")
                self.assertEqual(context["article"]["source_material"], AUTHOR)
                self.assertNotIn("wiki_suggestions", context)
                self.assertRegex(context["version"], r"^[a-f0-9]{64}$")
                if rerun:
                    self.assertEqual(context["artifacts"]["files"]["discuss"], first)
                    self.assertEqual(context["artifacts"]["files"]["write"], "Keep my notes\r\n")
                    self.assertIn("write", context["changed"])
                thesis = "重写初稿" if rerun else "讨论初稿"
                content = (f"## Thesis\n{thesis}\n\n## Reader Payoff\n看懂记录\n\n"
                           "## Promise\n读完能核对记录\n\n"
                           "## Supporting Claims\n- 可核对\n\n## Counterargument\n反例\n\n"
                           "## Evidence Needed\n- 记录\n\n## Out of Scope\n- 成本\n\n"
                           "## 附录 A 选题问答\n### Standard\nQ1 如何核对？\n> 查记录\n\n"
                           f"### Deep Refinement\nD1 为何保留？\n> {AUTHOR}\n")
                payload = {
                    "version": context["version"], "confirmed": True, "content": content,
                    "alignment_check": {"adrs_consulted": ["0001"], "conflicts": []},
                    # 即使外部调用者混入旧字段，保存结果也只能是确认过的正文。
                    "wiki_refs": ["concepts/old-reference"],
                    "grill_qa": [{"phase": "standard", "q": "如何核对？", "user_answer": "查记录"},
                                 {"phase": "deep", "q": "为何保留？", "user_answer": AUTHOR,
                                  "wiki_refs": ["concepts/old-reference"]}],
                }
                saved = json.loads(self.invoke("commit", *options, data=payload))
                self.assertEqual(saved["status"], "brief_done")
                self.assertEqual(saved["next_action"], f"/szw-research {S}")
                self.assertEqual((self.column / BRIEF).read_bytes(), stamped(content).encode())
                if rerun:
                    self.assertIn("write", saved["stale"])
                else:
                    first = content
                for path in (ARTICLE, BRIEF, STATE):
                    text = (self.column / path).read_text(encoding="utf-8")
                    self.assertNotRegex(text.replace(AUTHOR, ""), LEGACY)
                    if path == STATE:
                        self.assertIn(self.other, text)
                        self.assertIn(f"| {S} | brief_done |", text)
                        self.assertIn(f"/szw-research {S} |", text)
                    else:
                        self.assertIn(AUTHOR, text)
                        self.assertIn(thesis, text)
                self.assertIn("status: brief_done", (self.column / ARTICLE).read_text(encoding="utf-8"))
