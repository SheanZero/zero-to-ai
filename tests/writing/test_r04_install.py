"""R04 G02，V03–V07、V20、V21。仅在 /tmp 运行已解压的发行包与安装版核心。"""

from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
from typing import ContextManager, Iterator
import unittest

from faults import StoppedCLI
from flow import S, T, new
from output_fixture import init_input
from r04_faults import pause
from test_r02_scope import snapshot
import test_r04_package as package

HOSTS = ("claude", "codex", "gemini")
SHARED = HOSTS[1:]
SELECTIONS = (("claude",), ("codex",), ("gemini",), SHARED)
ACTIONS = ("install", "verify", "upgrade")
MANIFEST = ".szw-manifest.json"
JOURNAL = ".szw-install"
OTHER = "other-skill/notes.md"
Tree = dict[Path, tuple[str, bytes]]


def identities(root: Path) -> dict[Path, tuple[int, int]]:
    """重装相同字节也会改变文件身份或修改时间。"""
    result = {}
    for path in root.rglob("*"):
        info = path.lstat()
        result[path] = (info.st_ino, info.st_mtime_ns)
    return result


class InstallationTests(unittest.TestCase):
    """共用三个只读离线包，每个场景重建 HOME、项目和调用者目录。"""

    @classmethod
    def setUpClass(cls) -> None:
        fixture = package.PackageTests()
        cls.addClassCleanup(fixture.doCleanups)
        fixture.setUp()
        cls.a = fixture.extract(fixture.build("A"))
        with (fixture.write / package.HELP).open("ab") as output:
            output.write(b"\nRelease B\n")
        cls.b = fixture.extract(fixture.build("B", "1.0.1"))
        cls.other = fixture.extract(fixture.build("A-prime"))
        cls.payloads = {}
        for release in (cls.a, cls.b, cls.other):
            tree = snapshot(release)
            for name in ("install.py", "README.md", "LICENSE"):
                del tree[release / name]
            tree[release / MANIFEST] = tree.pop(release / "manifest.json")
            cls.payloads[release] = {path.relative_to(release): item for path, item in tree.items()}

    @contextmanager
    def scope(self, user: bool, *, seeded: bool = True) -> Iterator[None]:
        with self.subTest(user=user), tempfile.TemporaryDirectory(dir="/tmp", prefix="安装 R04 ") as tmp:
            self.base = Path(tmp).resolve() / "夹具"
            self.base.mkdir()
            self.home = self.base / "临时 HOME"
            self.project = self.base / "项目 P"
            self.cwd = self.base / "调用者"
            for root in (self.home, self.project, self.cwd):
                root.mkdir()
            self.env = {"HOME": str(self.home), "PYTHONNOUSERSITE": "1"}
            self.select(user)
            if seeded:
                for root in (self.home, self.project):
                    (root / "AGENTS.md").write_bytes(b"\nUser guide\r\n")
                    (root / "CLAUDE.md").write_bytes(b"Private guide")
                    for folder in (".claude", ".agents", ".gemini"):
                        host = root / folder
                        note = host / "skills" / OTHER
                        note.parent.mkdir(parents=True)
                        note.write_bytes(b"Other skill\r\n")
                        (host / "settings.json").write_bytes(b"{}")
            self.trace = self.base.parent / "log"
            yield

    def select(self, user: bool) -> None:
        self.root = self.home if user else self.project
        self.options = ["--user"] if user else ["--project", str(self.project)]
        self.claude = self.root / ".claude/skills"
        self.shared = self.root / ".agents/skills"

    def args(self, release: Path, action: str, hosts: tuple = HOSTS) -> list[str]:
        flags = [opt for host in hosts for opt in ("--host", host)]
        return [str(release / "install.py"), action, *self.options, *flags]

    def execute(self, args: list[str], *, cwd: Path | None = None,
                data: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-B", *args], cwd=cwd or self.cwd, env=self.env,
                              capture_output=True, timeout=15, input=json.dumps(data or {}).encode())

    def output(self, result: subprocess.CompletedProcess, code: int) -> bytes:
        self.assertEqual(result.returncode, code, result)
        data, empty = (result.stderr, result.stdout) if code else (result.stdout, result.stderr)
        self.assertEqual(empty, b"", result)
        self.assertTrue(data, result)
        self.assertNotIn(b"Traceback", data)
        return data

    def report(self, result: subprocess.CompletedProcess, release: Path, hosts: tuple,
               outcomes: tuple) -> list[dict]:
        """按请求顺序归并宿主。混合错误时 11 优先，失败不能丢掉其他目录的结果。"""
        groups = {}
        for host in hosts:
            directory = self.claude if host == "claude" else self.shared
            groups.setdefault(directory, []).append(host)
        code = max((v for v in outcomes if isinstance(v, int)), default=0)
        report = json.loads(self.output(result, code))
        version = "1.0.1" if release == self.b else "1.0.0"
        self.assertEqual(report["version"], version)
        rows = report["results"]
        self.assertEqual(len(rows), len(groups))
        self.assertEqual(len(outcomes), len(groups))
        for (directory, selected), row, outcome in zip(groups.items(), rows, outcomes):
            self.assertEqual(Path(row["directory"]), directory)
            self.assertCountEqual(row["hosts"], selected)
            self.assertTrue(row["next"].strip())
            self.assertIn("version", row)
            if isinstance(outcome, int):
                self.assertEqual((row["code"], row["status"]), (outcome, "failed"))
                self.assertTrue(row["reason"].strip())
            else:
                self.assertEqual((row["code"], row["status"], row["version"]), (0, outcome, version))
        return rows

    def installed(self, tree: Tree, directory: Path, release: Path) -> None:
        """按 ZIP 独立构造唯一准许的变化，连同父目录、隐藏文件、空目录一起比对。"""
        for folder in (directory.parent, directory):
            tree[folder] = ("dir", b"")
        for name, item in self.payloads[release].items():
            tree[directory / name] = item
            if item[0] == "file":
                self.assertEqual((directory / name).lstat().st_nlink, 1)

    def request(self, release: Path, action: str, outcomes: tuple, hosts: tuple = HOSTS) -> list[dict]:
        before = snapshot(self.base)
        metadata = identities(self.base)
        package_tree = snapshot(release)
        rows = self.report(self.execute(self.args(release, action, hosts)), release, hosts, outcomes)
        for row in rows:
            if row["status"] in ("installed", "upgraded"):
                directory = Path(row["directory"])
                self.installed(before, directory, release)
                for path in (*directory.parents, directory):
                    metadata.pop(path, None)
                for name in self.payloads[release]:
                    metadata.pop(directory / name, None)
        self.assertEqual(snapshot(self.base), before)
        self.assertEqual(snapshot(release), package_tree)
        current = identities(self.base)
        self.assertEqual({path: current[path] for path in metadata}, metadata)
        return rows

    def rejected(self, args: list[str], code: int = 9) -> str:
        """参数、范围、包或专栏不合法时，可在产生逐目录报告前停止。"""
        before = snapshot(self.base)
        message = self.output(self.execute(args), code).decode()
        self.assertEqual(snapshot(self.base), before)
        self.assertNotIn("Traceback", message)
        self.assertIn("请", message)
        return message

    def core(self, directory: Path, *args: str, cwd: Path | None = None) -> dict:
        """命令指向安装版绝对路径，专栏操作保持根或文章目录。"""
        here = cwd or self.column
        cli = str(directory / "szw_core/cli.py")
        if args[0] not in ("init", "check"):
            checked = self.core(directory, "check", cwd=here)
            self.assertEqual(checked["root"], str(self.column))
        args, data = init_input(args)
        result = self.execute([cli, *args], cwd=here, data=data)
        return json.loads(self.output(result, 0))

    def exercise(self, directory: Path) -> None:
        """确认升级或回滚后的副本仍能建栏、建文和查询。"""
        self.column = self.base / "专栏 N"
        self.column.mkdir()
        self.core(directory, "init", str(self.column))
        self.assertEqual(self.core(directory, *new())["slug"], S)
        self.assertEqual(self.core(directory, "progress", "--slug", S)["status"], "created")

    def test_v03_install_verify_repeat_in_independent_scopes(self) -> None:
        with self.scope(False):
            for user in (False, True):
                self.select(user)
                self.request(self.a, "install", ("installed", "installed"))
                self.request(self.a, "verify", ("verified", "verified"))
                self.request(self.a, "install", ("unchanged", "unchanged"))
                for directory in (self.claude, self.shared):
                    self.assertEqual(len(list(directory.glob("szw-*/SKILL.md"))), 10)
                    self.assertTrue((directory / "szw_core/cli.py").is_file())

    def test_v03_only_requested_directories_are_touched_or_reported(self) -> None:
        for user in (False, True):
            for hosts in SELECTIONS:
                with self.subTest(hosts=hosts), self.scope(user, seeded=False):
                    self.request(self.a, "install", ("installed",), hosts)
                    self.request(self.a, "verify", ("verified",), hosts)
                    rest = SHARED if hosts == ("claude",) else ("claude",)
                    self.request(self.a, "install", ("installed",), rest)
                    self.request(self.b, "upgrade", ("upgraded",), hosts)
                    self.request(self.b, "verify", ("verified",), hosts)
                    self.request(self.a, "verify", ("verified",), rest)
                    self.request(self.b, "upgrade", ("unchanged",), hosts)

    def test_v04_explicit_target_and_at_least_one_host(self) -> None:
        with self.scope(False, seeded=False):
            for action in ACTIONS:
                for options in ([], ["--user"], self.options, ["--host", "claude"],
                                [*self.options, "--user", "--host", "codex"]):
                    with self.subTest(action=action, options=options):
                        self.rejected([str(self.a / "install.py"), action, *options])

    def test_v04_personal_directory_always_requires_user(self) -> None:
        with self.scope(True, seeded=False):
            alias = self.base / "个人目录别名"
            alias.symlink_to(self.home)
            for installed in (False, True):
                for project in (self.home, alias):
                    for action in ACTIONS:
                        release = self.b if action == "upgrade" else self.a
                        message = self.rejected([str(release / "install.py"), action, "--project",
                                                 str(project), "--host", "claude", "--host", "codex"])
                        self.assertIn("--user", message)
                if not installed:
                    self.request(self.a, "install", ("installed", "installed"))
            self.request(self.a, "verify", ("verified", "verified"))
            self.request(self.b, "upgrade", ("upgraded", "upgraded"))

    def test_v04_linked_discovery_paths_cannot_redirect_to_personal_install(self) -> None:
        with self.scope(True):
            self.request(self.a, "install", ("installed",), SHARED)
            personal = self.shared
            self.select(False)
            self.shared.rename(self.base / "原项目目录")
            self.shared.symlink_to(personal)
            for action in ACTIONS:
                release = self.b if action == "upgrade" else self.a
                message = self.rejected(self.args(release, action, SHARED))
                self.assertIn("--user", message)
            self.select(True)
            self.request(self.a, "verify", ("verified",), SHARED)

    def test_v04_project_rejects_linked_parents_and_dot_dot(self) -> None:
        with self.scope(False, seeded=False):
            alias = self.base / "父目录别名"
            alias.symlink_to(self.base)
            for project in (alias / self.project.name, self.cwd / ".." / self.project.name):
                self.options = ["--project", str(project)]
                for action in ACTIONS:
                    self.rejected(self.args(self.a, action))
            # macOS 的 /tmp 本身为系统别名，普通临时目录仍可直接使用。
            original = Path("/tmp") / self.project.relative_to(Path("/tmp").resolve())
            self.options = ["--project", str(original)]
            self.request(self.a, "install", ("installed", "installed"))

    def test_v04_unusable_home_never_defaults_to_caller_or_project(self) -> None:
        for user in (False, True):
            with self.scope(user, seeded=False):
                relative = Path("relative-home")
                (self.cwd / relative).mkdir()
                alias = self.base / "父目录别名"
                alias.symlink_to(self.base)
                for home in (relative, self.base / "missing", alias / self.home.name,
                             self.cwd / ".." / self.home.name):
                    self.env["HOME"] = str(home)
                    for action in ACTIONS:
                        self.rejected(self.args(self.a, action))

    def test_v04_link_loop_is_a_local_conflict_and_other_hosts_continue(self) -> None:
        for user in (False, True):
            with self.scope(user, seeded=False):
                self.shared.parent.symlink_to(self.shared.parent)
                hosts = ("codex", "claude")
                self.request(self.a, "install", (9, "installed"), hosts)
                self.request(self.a, "verify", (9, "verified"), hosts)
                self.request(self.b, "upgrade", (9, "upgraded"), hosts)

    def test_v04_collisions_and_symlinks_protect_originals(self) -> None:
        for user in (False, True):
            for case in ("parent", "skills", "entry", "case", "occupied", "native"):
                with self.subTest(case=case), self.scope(user, seeded=False):
                    external = self.base / "外部原件"
                    external.mkdir()
                    (external / "notes.md").write_bytes(b"private")
                    if case == "parent":
                        self.shared.parent.symlink_to(external)
                    elif case == "skills":
                        self.shared.parent.mkdir()
                        self.shared.symlink_to(external)
                    else:
                        self.shared.mkdir(parents=True)
                        if case == "entry":
                            (self.shared / "szw-init").symlink_to(external)
                        elif case == "case":
                            (self.shared / "SZW-Init").mkdir()
                        elif case == "occupied":
                            (self.shared / "szw-init").write_bytes(b"manual")
                        else:
                            entry = self.root / ".gemini/skills/szw-init/SKILL.md"
                            entry.parent.mkdir(parents=True)
                            entry.write_bytes(b"native")
                    for action in ACTIONS:
                        self.rejected(self.args(self.a, action, ("gemini",)))

    def test_v04_existing_column_checked_without_refresh_or_migration(self) -> None:
        with self.scope(False, seeded=False):
            self.request(self.a, "install", ("installed",), ("claude",))
            self.column = self.project
            self.core(self.claude, "init", str(self.column))
            self.core(self.claude, "check")
            self.request(self.a, "install", ("installed",), SHARED)
            self.request(self.a, "verify", ("verified", "verified"))
            self.request(self.b, "upgrade", ("upgraded", "upgraded"))
            (self.project / ".szw-journal").mkdir()
            for action in ACTIONS:
                self.rejected(self.args(self.b, action), code=11)
        with self.scope(False, seeded=False):
            (self.project / ".zero").mkdir()
            for action in ACTIONS:
                self.rejected(self.args(self.a, action), code=1)

    def test_v05_relocated_installation_uses_its_core_and_templates(self) -> None:
        for user in (False, True):
            with self.scope(user, seeded=False):
                self.request(self.b, "install", ("installed",), SHARED)
                directory = self.shared.rename(self.base / "整体移位 installed")
                self.assertFalse(self.shared.exists())
                original = snapshot(directory)
                self.exercise(directory)
                article = self.column / "articles" / S
                created = self.core(directory, *new(T), cwd=article)
                body = (self.b / "szw-new-article/templates/ARTICLE.md").read_bytes().split(b"\n---\n")[1]
                expected = (body.decode().replace("<TITLE>", "旁稿").replace("<SLUG>", T)
                            .replace("<CREATED_AT>", created["created_at"])
                            .replace("<SOURCE_MATERIAL>", "> 起稿前的散乱材料 / 链接 / 引用粘贴在这里。"))
                generated = (self.column / created["article"]).read_bytes().split(b"\n---\n")[1]
                self.assertEqual(generated, expected.encode())
                before = snapshot(self.base)
                for args in (("progress", "article"), ("prepare", "discuss")):
                    explicit = self.core(directory, *args, "--slug", S)
                    self.assertEqual(explicit, self.core(directory, *args, cwd=article))
                    self.assertEqual(explicit["slug"], S)
                    if args[0] == "prepare":
                        self.assertTrue(explicit["version"])
                    else:
                        self.assertEqual(explicit["status"], "created")
                self.assertEqual(snapshot(self.base), before)
                self.assertEqual(snapshot(directory), original)

                # 给移位后的模板单独加标记，证明建文没有借用源码或其他安装。
                template = directory / "szw-new-article/templates/ARTICLE.md"
                with template.open("ab") as stream:
                    stream.write(b"\nMOVED_TEMPLATE\n")
                probe = self.core(directory, *new("template-probe"), cwd=article)
                self.assertTrue((self.column / probe["article"]).read_bytes().endswith(b"\nMOVED_TEMPLATE\n"))
                template.write_bytes(original[template][1])
                self.assertEqual(snapshot(directory), original)

                # 环境有完整的另一版，缺模块时依然只能停止。
                self.env["PYTHONPATH"] = os.pathsep.join(map(str, (self.a, self.a / "szw_core")))
                self.assertEqual(self.core(directory, "check")["root"], str(self.column))
                (directory / package.MODULE).unlink()
                before = snapshot(self.base)
                result = self.execute([str(directory / "szw_core/cli.py"), "check"], cwd=article)
                self.assertIn(package.MODULE, self.output(result, 9).decode())
                self.assertEqual(snapshot(self.base), before)

    def test_v06_verify_checks_this_release_not_just_its_version(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed", "installed"))
                self.request(self.a, "verify", ("verified", "verified"))
                for release in (self.b, self.other):
                    self.request(release, "verify", (9, 9))
                    self.request(release, "install", (9, 9))
                self.request(self.other, "upgrade", (9, 9))
                self.request(self.b, "upgrade", ("upgraded", "upgraded"))
                self.request(self.b, "verify", ("verified", "verified"))
                self.exercise(self.shared)

    def test_v06_modified_incomplete_or_unowned_installations(self) -> None:
        for user in (False, True):
            for case in ("changed", "missing", "manifest", "extra", "manual", "scope",
                         "linked", "hardlink", "directory"):
                with self.subTest(case=case), self.scope(user):
                    self.request(self.a, "install", ("installed",), SHARED)
                    module = self.shared / package.MODULE
                    manifest = self.shared / MANIFEST
                    if case in ("changed", "manual"):
                        module.write_bytes(b"# personal changes")
                    if case in ("manifest", "manual"):
                        manifest.unlink()
                    elif case == "missing":
                        (self.shared / package.TEMPLATE).unlink()
                    elif case == "extra":
                        (self.shared / "szw-init/notes.md").write_bytes(b"personal")
                    elif case == "scope":
                        data = json.loads(manifest.read_bytes())
                        data["files"][OTHER] = sha256((self.shared / OTHER).read_bytes()).hexdigest()
                        manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                    elif case == "linked":
                        outside = module.rename(self.base / "outside")
                        module.symlink_to(outside)
                    elif case == "hardlink":
                        os.link(module, self.base / "outside")
                    elif case == "directory":
                        (self.shared / "szw_core/.hidden").mkdir()
                    self.request(self.a, "verify", (9,), SHARED)
                    self.request(self.b, "upgrade", (9,), SHARED)

    def test_v06_damaged_upgrade_package_leaves_working_a(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed", "installed"))
                self.exercise(self.claude)
                broken = shutil.copytree(self.b, self.base / "缺件 B")
                (broken / package.TEMPLATE).unlink()
                self.rejected(self.args(broken, "upgrade"))
                self.request(self.a, "verify", ("verified", "verified"))
                self.assertEqual(self.core(self.claude, "progress", "--slug", S)["status"], "created")
                self.assertEqual(self.core(self.claude, *new(T))["slug"], T)

    def paused(self, at: str, hosts: tuple = HOSTS, action: str = "upgrade") -> ContextManager[StoppedCLI]:
        return pause(self.args(self.b, action, hosts), self.cwd, self.env, self.shared, self.trace, at)

    def sent(self) -> list[str]:
        return self.trace.read_text(encoding="utf-8").splitlines()

    def test_v07_partial_failure_rolls_back_one_directory_and_retries_only_it(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed", "installed"))
                expected = snapshot(self.base)
                with self.paused("second publish") as process:
                    result = process.resume(fail=True)
                rows = self.report(result, self.b, HOSTS, ("upgraded", 11))
                self.assertEqual(rows[1]["version"], "1.0.0")
                self.assertEqual(len(self.sent()), 1)
                self.installed(expected, self.claude, self.b)
                self.assertEqual(snapshot(self.base), expected)
                self.exercise(self.shared)
                self.request(self.b, "upgrade", ("unchanged", "upgraded"))
                self.request(self.b, "verify", ("verified", "verified"))

    def test_v07_fresh_install_io_failure_removes_partial_set(self) -> None:
        for user in (False, True):
            with self.scope(user, seeded=False):
                before = snapshot(self.base)
                with self.paused("second publish", SHARED, "install") as process:
                    result = process.resume(fail=True)
                self.report(result, self.b, SHARED, (11,))
                self.assertEqual(len(self.sent()), 1)
                self.assertEqual(snapshot(self.base), before)
                self.request(self.b, "install", ("installed",), SHARED)
                self.request(self.b, "verify", ("verified",), SHARED)

    def test_v07_staging_failure_removes_only_own_files_and_allows_retry(self) -> None:
        for user in (False, True):
            for action, status in (("install", "installed"), ("upgrade", "upgraded")):
                for fault in ("write error", "short write", "stage close"):
                    with self.subTest(action=action, fault=fault), self.scope(user, seeded=False):
                        if action == "upgrade":
                            self.request(self.a, "install", ("installed",), SHARED)
                        before = snapshot(self.base)
                        with self.paused(fault, SHARED, action) as process:
                            result = process.resume(fail=fault == "stage close")
                        rows = self.report(result, self.b, SHARED, (11,))
                        self.assertIn("重试", rows[0]["next"])
                        self.assertEqual(snapshot(self.base), before)
                        self.request(self.b, action, (status,), SHARED)
                        self.request(self.b, "verify", ("verified",), SHARED)

    def test_v07_staging_rejects_external_edits_and_same_name_replacements(self) -> None:
        for user in (False, True):
            for action in ("install", "upgrade"):
                for change, fault in (("edit", "next write"), ("replace", "next write"),
                                      ("identical", "next write"), ("identical", "stage close")):
                    with self.subTest(action=action, change=change, fault=fault), self.scope(user):
                        if action == "upgrade":
                            self.request(self.a, "install", ("installed",), SHARED)
                        before = snapshot(self.base)
                        journal = self.shared / JOURNAL
                        with self.paused(fault, SHARED, action) as process:
                            entry, = (path for path in (journal / "new").rglob("*") if path.is_file())
                            if change == "edit":
                                entry.write_bytes(entry.read_bytes()[:100])
                            else:
                                other = self.base / "外部替换"
                                other.write_bytes(entry.read_bytes() if change == "identical" else b"external")
                                other.replace(entry)
                            expected = entry.read_bytes(), entry.stat().st_ino
                            result = process.resume()
                        code = 9 if fault == "stage close" else 11
                        rows = self.report(result, self.b, SHARED, (code,))
                        self.assertIn(JOURNAL, rows[0]["next"])
                        self.assertEqual((entry.read_bytes(), entry.stat().st_ino), expected)
                        outside = {p: v for p, v in snapshot(self.base).items() if not p.is_relative_to(journal)}
                        self.assertEqual(outside, before)
                        self.request(self.b, action, (11,), SHARED)

    def test_v07_two_real_processes_lock_by_directory_then_retry(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed",), SHARED)
                expected = snapshot(self.base)
                codex, gemini = ("codex",), ("gemini",)
                with self.paused("first move", codex) as owner:
                    waiting = snapshot(self.base)
                    with self.paused("lock", gemini) as contender:
                        self.report(contender.resume(), self.b, gemini, (11,))
                    self.assertEqual(snapshot(self.base), waiting)
                    self.assertFalse(self.trace.exists())
                    self.report(owner.resume(), self.b, codex, ("upgraded",))
                self.assertCountEqual(self.sent(), {path.parts[0] for path in self.payloads[self.b]})
                self.installed(expected, self.shared, self.b)
                self.assertEqual(snapshot(self.base), expected)
                self.request(self.b, "upgrade", ("unchanged",), gemini)
                self.request(self.b, "verify", ("verified",), SHARED)

    def test_v07_external_replacement_before_recheck(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed", "installed"))
                expected = snapshot(self.base)
                with self.paused("first published") as process:
                    first, = self.sent()
                    other = "szw-write" if first != "szw-write" else "szw-review"
                    entry = self.shared / other / "SKILL.md"
                    changed = self.base / "外部替换"
                    changed.write_bytes(b"concurrent")
                    changed.replace(entry)
                    result = process.resume()
                self.report(result, self.b, HOSTS, ("upgraded", 9))
                expected[entry] = ("file", b"concurrent")
                self.installed(expected, self.claude, self.b)
                journal = self.shared / JOURNAL
                actual = {p: v for p, v in snapshot(self.base).items() if not p.is_relative_to(journal)}
                self.assertEqual(actual, expected)
                self.assertTrue(journal.is_dir())
                self.retry_stopped()

    def retry_stopped(self) -> None:
        """不手工清理现场。重试必须在该目录停写并提示保留或恢复原件。"""
        rows = self.request(self.b, "upgrade", ("unchanged", 11))
        failure = rows[1]
        self.assertIn(JOURNAL, failure["reason"] + failure["next"])
        self.assertRegex(failure["next"], "恢复|现场|原件|备份")

    def test_v07_interruption_retains_backups_and_stops_retry(self) -> None:
        for user in (False, True):
            with self.scope(user):
                self.request(self.a, "install", ("installed", "installed"))
                with self.paused("first published") as process:
                    interrupted = snapshot(self.base)
                    result = process.kill()
                self.assertEqual((result.returncode, result.stdout, result.stderr), (-signal.SIGKILL, b"", b""))
                self.assertEqual(snapshot(self.base), interrupted)
                first, = self.sent()
                old = self.shared / JOURNAL / "old" / first
                self.assertTrue(old.is_dir())
                self.assertEqual((old / "SKILL.md").read_bytes(), (self.a / first / "SKILL.md").read_bytes())
                self.assertEqual((self.shared / OTHER).read_bytes(), b"Other skill\r\n")
                self.request(self.b, "verify", ("verified",), ("claude",))
                self.retry_stopped()

    def test_v20_rollback_preserves_new_notes_and_edits_in_published_package(self) -> None:
        for user in (False, True):
            for filename in ("notes.md", "SKILL.md"):
                with self.subTest(filename=filename), self.scope(user):
                    self.request(self.a, "install", ("installed", "installed"))
                    expected = snapshot(self.base)
                    with self.paused("second publish") as process:
                        first, = self.sent()
                        current = self.shared / first
                        external = current / filename
                        external.write_bytes(b"external edit\r\n")
                        result = process.resume(fail=True)
                    rows = self.report(result, self.b, HOSTS, ("upgraded", 11))
                    self.assertIn(JOURNAL, rows[1]["next"] + rows[1]["reason"])
                    self.assertEqual(external.read_bytes(), b"external edit\r\n")
                    self.installed(expected, self.claude, self.b)
                    actual = snapshot(self.base)
                    old = self.shared / JOURNAL / "old"
                    self.assertTrue((old / first).is_dir())
                    for path, item in expected.items():
                        if path.is_relative_to(self.shared):
                            saved = old / path.relative_to(self.shared)
                            if saved in actual:
                                path = saved
                        self.assertEqual(actual.get(path), item, path)
                    self.retry_stopped()

    def test_v21_continue_after_conflict_and_prioritize_write_failure(self) -> None:
        for user in (False, True):
            for fail in (False, True):
                with self.subTest(fail=fail), self.scope(user):
                    self.request(self.a, "install", ("installed", "installed"))
                    module = self.claude / package.MODULE
                    original = module.read_bytes()
                    module.write_bytes(b"manual")
                    if fail:
                        before = snapshot(self.base)
                        with self.paused("second publish") as process:
                            result = process.resume(fail=True)
                        self.report(result, self.b, HOSTS, (9, 11))
                        self.assertEqual(snapshot(self.base), before)
                    else:
                        self.request(self.b, "upgrade", (9, "upgraded"))
                    module.write_bytes(original)
                    self.request(self.b, "upgrade", ("upgraded", "upgraded" if fail else "unchanged"))
                    self.request(self.b, "verify", ("verified", "verified"))
