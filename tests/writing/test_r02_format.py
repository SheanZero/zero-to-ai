"""R02 G02，V04/V24。脚本执行真实安装副本，对话规则另作逐条走查。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from flow import FILES, STAGES as PHASES, payload
from output_fixture import PROFILE, TYPE, init_input
from test_r02_scope import ARTICLE, PROBE, S, STATE, T, WRITE, snapshot
from test_r03_reading import BRIEF, DRAFT, OUTLINE, RESEARCH, metadata

CLI = "szw_core/cli.py"
STAGES = tuple((verb, phase, "--slug", S) for phase in PHASES for verb in ("prepare", "commit"))
ABORT = ("abort", "discuss", "--slug", S)
PREPARE_ABORT = ("prepare", "discuss", "--action", "abort", "--slug", S)
CREATE = ("new", "--type", TYPE, "--slug", T)
CHECK = ("check",)
NEXT = ("progress", "active")
HELP = ("help", "--next")
SHOW = ("config", "show")
EDIT = ("config", "set", "writing_lang", "en")
GUIDES = ("guides",)
APPLY = ("guides", "--apply")
SCOUT = (("scout", "window"), ("scout", "save"), ("scout", "list"), ("scout", "show", "--name", "a1"))
FORMAT = ".zero/FORMAT"
SETTINGS = ".zero/szw-config.json"
LOCAL = ".zero/szw-config.local.json"
OLD_KEYS = ("wiki", "vault", "assets", "inbox", "model_profile", "subagents")
HIDDEN = "external-settings-sentinel"


class FormatTests(unittest.TestCase):
    """从根和嵌套工作目录验证真实进程、文件访问、返回值与全树字节。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.install = self.base / "installed"
        shutil.copytree(WRITE, self.install, ignore=shutil.ignore_patterns("__pycache__"))
        self.log = self.base / "access.log"
        (self.base / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
        self.external = self.base / HIDDEN
        self.external.mkdir()
        (self.external / "FORMAT").write_bytes(b"2\n")
        (self.external / "notes").write_bytes(b"Keep this draft")
        self.new = self.base / "N"
        self.old = self.base / "O"
        self.nested = self.new / "O"
        self.requests = {}
        config = json.loads((self.install / "szw-init/templates/szw-config.json").read_bytes())
        config.update(PROFILE)
        config["extra"] = {"untouched": ["维持原样", 42]}
        self.visible = config
        self.hidden = {key: {"path": str(self.external), "enabled": True} for key in OLD_KEYS}
        for root in (self.old, self.new, self.nested):
            for name, content in {
                SETTINGS: json.dumps({**config, **self.hidden}),
                LOCAL: json.dumps(self.hidden),
                STATE: ("## Active Articles\n\n| Slug | Status | Last touched | Next action |\n"
                        f"|---|---|---|---|\n| {S} | created | 2026-12-01 | /szw-discuss {S} |\n"
                        "## Recently Completed\n\n| Slug | Completed at | Disposition | Platforms |\n"
                        "|---|---|---|---|\n"),
                ARTICLE: metadata(S, "created"),
                "COLUMN.md": "# 专栏\n", "EDITORIAL_CONTEXT.md": "# 规则\n",
                "CLAUDE.md": "第一份原文\r\n", "AGENTS.md": "第二份原文\n",
                f"articles/{T}-notes/04-draft.md": "Keep this draft",
            }.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content.encode())
            if root != self.new:
                (root / ".zero/.continue-here").write_text(f"slug: {S}\n", encoding="utf-8")
        (self.new / FORMAT).write_bytes(b"2\n")
        (self.new / "inbox/done").mkdir(parents=True)
        self.child = self.new / "articles" / S

    def prepare_requests(self) -> None:
        """原件完好时为五次提交与归档分别准备。换成链接后须在版本核对时停止。"""
        (self.new / ARTICLE).write_text(metadata(S, "draft_done"), encoding="utf-8")
        index = self.new / STATE
        text = index.read_text(encoding="utf-8").replace("| created |", "| draft_done |")
        index.write_text(text.replace("/szw-discuss", "/szw-review"), encoding="utf-8")
        for stage, content in zip(PHASES, (BRIEF, RESEARCH, OUTLINE, DRAFT)):
            (self.child / FILES[stage]).write_bytes(content.encode())
        for prepare, submit in zip((*STAGES[::2], PREPARE_ABORT), (*STAGES[1::2], ABORT)):
            prepared = json.loads(self.invoke(self.child, prepare, 0))
            self.assertEqual(prepared["changed"], {})
            self.assertEqual(prepared["stale"], [])
            self.requests[submit[:2]] = payload(submit[1], prepared["version"], action=prepared["action"])

    def invoke(self, cwd: Path, command: tuple[str, ...], code: int, *,
               watch: tuple[Path, ...] = (), changed: tuple[str, ...] = (),
               expected_events: tuple[str, ...] = ()) -> str:
        """仅允许列出的成功写入。失败时检查标准输出为空，并捕捉临时写入和路径探测。"""
        watched = [self.external, self.new / LOCAL, *watch]
        env = dict(os.environ, PYTHONPATH=str(self.base), ACCESS_LOG=str(self.log),
                   WATCHED=json.dumps(list(map(str, watched))),
                   SZW_TEST_READ_ONLY="0" if changed else "1")
        self.log.write_bytes(b"")
        before = snapshot(self.base)
        command, data = init_input(command, self.requests.get(command[:2], {}))
        result = subprocess.run([sys.executable, "-B", self.install / CLI, *command],
                                input=json.dumps(data).encode(), capture_output=True,
                                cwd=cwd, env=env, timeout=10)
        after = snapshot(self.base)
        diff = {p for p in after.keys() | before.keys() if before.get(p) != after.get(p)}
        self.assertEqual(diff - {self.log}, {self.new / name for name in changed}, result)
        # pathlib 的 lstat 在不同 Python 版本可能调用 os.stat(..., follow_symlinks=False)。
        events = [line.replace("lstat ", "stat ", 1) for line in
                  self.log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(events, ["ready", *expected_events], result)
        self.assertEqual(result.returncode, code, result)
        output = result.stderr if code else result.stdout
        self.assertNotIn(HIDDEN.encode(), output, result)
        self.assertNotIn(b"Traceback", output, result)
        self.assertTrue(output.strip(), result)
        self.assertEqual(result.stdout if code else result.stderr, b"", result)
        if code:
            self.assertIn("请", output.decode(), result)
        else:
            self.assertIsInstance(json.loads(output), dict, result)
        return output.decode()

    def test_v04_v24_all_stage_entry_points_stop_before_old_material(self) -> None:
        entries = (CHECK, ("init", "."), GUIDES, APPLY, ("recover",), ("recover", "--apply"),
                   NEXT, ("progress", "validate"), ("progress", "completed"),
                   ("progress", "article", "--slug", S), HELP, (*HELP, "--slug", S),
                   SHOW, ("config", "validate"), ("config", "get", "writing_lang"),
                   EDIT, ("config", "reset", "writing_lang"), CREATE, *STAGES, PREPARE_ABORT, ABORT, *SCOUT)
        self.assertEqual({entry[0] for entry in entries}, {
            "check", "init", "guides", "recover", "progress", "help", "config",
            "new", "prepare", "commit", "abort", "scout",
        })
        self.assertEqual(len(STAGES), 10)
        offline = self.invoke(self.base, ("help",), 0)
        self.assertEqual(len(json.loads(offline)["commands"]), 10)
        for old in (self.old, self.nested):
            forbidden = [old / name for name in
                         (SETTINGS, LOCAL, STATE, ".zero/.continue-here", ARTICLE,
                          "COLUMN.md", "EDITORIAL_CONTEXT.md", "CLAUDE.md", "AGENTS.md")]
            forbidden += [self.new / FORMAT, self.new / SETTINGS, self.new / STATE]
            for cwd in (old, old / "articles" / S):
                self.assertEqual(self.invoke(cwd, ("help",), 0, watch=(*forbidden, old / ".zero")),
                                 offline)
                for entry in entries:
                    with self.subTest(cwd=cwd, entry=entry):
                        message = self.invoke(cwd, entry, 1, watch=tuple(forbidden))
                        self.assertIn("旧版", message)
                        self.assertIn("另建", message)

    def test_v04_invalid_inner_marker_or_config_never_falls_back(self) -> None:
        marker = self.nested / FORMAT
        child = self.nested / "articles" / S
        forbidden = (self.new / FORMAT, self.nested / STATE, self.nested / ARTICLE)
        for raw in (b"2", b"2\r\n", b"2\n\n", b"3\n", b"\xff\n", b""):
            marker.write_bytes(raw)
            with self.subTest(raw=raw):
                self.assertIn("FORMAT", self.invoke(child, NEXT, 9,
                              watch=(*forbidden, self.nested / SETTINGS)))
        marker.unlink()
        marker.mkdir()
        self.invoke(child, CHECK, 9, watch=forbidden)
        marker.rmdir()
        marker.symlink_to(self.external / "FORMAT")
        self.invoke(child, GUIDES, 9, watch=forbidden)
        marker.unlink()
        marker.write_bytes(b"2\n")
        config = self.nested / SETTINGS
        config.unlink()
        self.assertIn("szw-config.json", self.invoke(child, NEXT, 9, watch=forbidden))
        config.symlink_to(self.external / "notes")
        self.invoke(child, SHOW, 9, watch=forbidden)
        (self.nested / ".zero").rename(self.nested / "saved")
        (self.nested / ".zero").symlink_to(self.external)
        self.invoke(child, CHECK, 9, watch=forbidden)

    def test_v04_no_root_and_incomplete_write(self) -> None:
        for entry in (CHECK, CREATE, NEXT, HELP, SHOW, STAGES[0], GUIDES, *SCOUT):
            with self.subTest(entry=entry):
                self.assertIn("未建栏", self.invoke(self.base, entry, 1))
        (self.new / ".szw-journal").write_bytes(b"interrupted")
        for entry in (CHECK, CREATE, NEXT, HELP, EDIT, STAGES[0], STAGES[1], ABORT, GUIDES, *SCOUT):
            with self.subTest(entry=entry):
                self.assertIn("recover", self.invoke(self.child, entry, 11,
                              watch=(self.new / SETTINGS, self.new / ARTICLE, self.new / STATE)))

    def test_v04_escape_identifiers_and_linked_material(self) -> None:
        self.prepare_requests()
        for entry in (*STAGES, PREPARE_ABORT, ABORT, ("progress", "article", "--slug", S),
                      (*HELP, "--slug", S)):
            with self.subTest(entry=entry):
                self.invoke(self.child, (*entry[:-1], "../../elsewhere"), 9)
        self.invoke(self.child, (*CREATE[:-1], "../outside"), 3)
        self.invoke(self.child, (*CREATE, "--from-inbox", "../outside"), 9)
        self.invoke(self.child, (*CREATE, "--series", "/outside"), 9)
        self.invoke(self.child, (*STAGES[0][:-1], str(self.base)), 9)
        self.invoke(self.child, (*STAGES[0][:-1], "nested/slug"), 9)
        (self.new / ARTICLE).unlink()
        (self.new / ARTICLE).symlink_to(self.external / "notes")
        for entry in (*STAGES[::2], PREPARE_ABORT, NEXT, HELP):
            with self.subTest(entry=entry):
                self.assertIn("链接", self.invoke(self.child, entry, 9))
        for entry in (*STAGES[1::2], ABORT):
            with self.subTest(entry=entry):
                self.assert_stale_link(entry, self.new / ARTICLE)
        (self.new / STATE).unlink()
        (self.new / STATE).symlink_to(self.external / "notes")
        self.invoke(self.child, CREATE, 9)
        self.invoke(self.child, NEXT, 9)
        (self.new / "articles").rename(self.new / "saved")
        (self.new / "articles").symlink_to(self.external)
        self.invoke(self.new, CREATE, 9)

    def assert_stale_link(self, entry: tuple[str, ...], target: Path, *watch: Path) -> None:
        """提交期间原件被替换属于版本失效。必须仍然执行路径检查，不能只拒绝缺失版本。"""
        self.assertIn(entry[:2], self.requests)
        message = self.invoke(self.child, entry, 10, watch=(target, *watch),
                              expected_events=(f"stat {target}",))
        self.assertIn("重新准备", message)
        self.assertIn(S, message)

    def assert_hardlink_refused(self, name: str, *entries: tuple[str, ...],
                                root: Path | None = None) -> None:
        """共享旧栏原件时，最多允许检查文件类型，不得打开内容或换掉任一路径。"""
        source = self.external / "FORMAT" if name == FORMAT else self.old / name
        if not source.exists():
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_bytes(b"original\r\n")
        target = (root or self.new) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        saved = self.base / "saved"
        if target.exists():
            target.rename(saved)
        os.link(source, target)
        try:
            for entry in entries:
                with self.subTest(name=name, entry=entry):
                    if entry[:2] in self.requests:
                        self.assert_stale_link(entry, target, source)
                    else:
                        message = self.invoke(root or self.child, entry, 9, watch=(source, target),
                                              expected_events=(f"stat {target}",))
                        self.assertIn(name, message)
                        self.assertIn("硬链接", message)
                    self.assertTrue(source.samefile(target))
                    self.assertEqual(source.stat().st_nlink, 2)
        finally:
            target.unlink(missing_ok=True)
            if saved.exists():
                saved.rename(target)

    def test_v04_v24_hardlinked_config_and_marker_stop_before_open(self) -> None:
        self.assert_hardlink_refused(SETTINGS, EDIT, CHECK, SHOW, GUIDES, APPLY, CREATE, NEXT,
                                     HELP, *STAGES, PREPARE_ABORT, ABORT)
        self.assert_hardlink_refused(FORMAT, CHECK, EDIT, NEXT, HELP)

    def test_v04_hardlinked_guides_and_originals(self) -> None:
        empty = self.base / "empty"
        empty.mkdir()
        for name in ("CLAUDE.md", "AGENTS.md", ".gitignore"):
            self.assert_hardlink_refused(name, ("init", "."), root=empty)
        for name in ("CLAUDE.md", "AGENTS.md", ".zero/guides.json"):
            self.assert_hardlink_refused(name, GUIDES, APPLY)

    def test_v04_hardlinked_stage_inputs_and_outputs(self) -> None:
        self.prepare_requests()
        self.assert_hardlink_refused(STATE, CREATE, NEXT, HELP, PREPARE_ABORT, ABORT)
        self.assert_hardlink_refused(ARTICLE, NEXT, HELP, *STAGES, PREPARE_ABORT, ABORT)
        names = ("01-brief.md", "02-research.md", "03-outline.md", "04-draft.md", "05-review.md")
        for name, prepare, commit in zip(names, STAGES[::2], STAGES[1::2]):
            self.assert_hardlink_refused(f"articles/{S}/{name}", prepare, commit)
        self.assert_hardlink_refused("inbox/pending/idea.md", (*CREATE, "--from-inbox", "idea"))
        self.assert_hardlink_refused("series/demo/INDEX.md", (*CREATE, "--series", "demo"))
        for name in ("COLUMN.md", "EDITORIAL_CONTEXT.md", "editorial-adr/0001-test.md"):
            self.assert_hardlink_refused(name, STAGES[0])
        for name, phase in ((f".zero/writing-history/{S}/INDEX.md", "write"),
                            (".zero/style-profile.md", "review"),
                            (".zero/evidence/facts.md", "research")):
            self.assert_hardlink_refused(name, *(entry for entry in STAGES if entry[1] == phase))

    def test_v24_positive_probe_and_first_read(self) -> None:
        def read_events(path: Path) -> tuple[str, ...]:
            # Python 3.9 的 Path.open 通过 _opener 转调 os.open，两层各有一次审计事件。
            events = (f"stat {path}", f"open {path}")
            return (*events, f"os.open {path}") if hasattr(Path, "_opener") else events

        marker = self.new / FORMAT
        output = self.invoke(self.child, CHECK, 0, watch=(marker,),
                             expected_events=read_events(marker))
        settings = self.new / SETTINGS
        check_format = (*read_events(marker), f"stat {settings}")
        self.invoke(self.child, ("config", "get", "default_platforms"), 0,
                    watch=(marker, settings),
                    expected_events=(*check_format, *check_format, *read_events(settings)))
        self.assertEqual(json.loads(output)["root"], str(self.new))
        self.assertEqual(json.loads(self.invoke(self.new, CHECK, 0)), json.loads(output))
        self.invoke(self.child, GUIDES, 0)
        active = json.loads(self.invoke(self.child, NEXT, 0))
        self.assertEqual(active["active_count"], 1)
        self.assertEqual(active["global_recommendation"]["slug"], S)
        advice = json.loads(self.invoke(self.child, HELP, 0))
        self.assertEqual({k: v for k, v in advice.items() if k != "selected_by"}, active["global_recommendation"])
        output = self.invoke(self.child, CREATE, 0, changed=(f"articles/{T}",
                             f"articles/{T}/ARTICLE.md", STATE))
        self.assertIn(T, output)
        self.assertIn(f"| {T} | created |", (self.new / STATE).read_text(encoding="utf-8"))
        self.assertIn(T, (self.new / f"articles/{T}/ARTICLE.md").read_text(encoding="utf-8"))

    def test_v24_hidden_settings_are_inert_and_preserved(self) -> None:
        def config(*args: str, code: int = 0, write: bool = False) -> str:
            message = self.invoke(self.child, ("config", *args), code, changed=(SETTINGS,) if write else ())
            for key in OLD_KEYS:
                self.assertNotIn(key, message)
            return message

        visible = config("show")
        self.assertEqual(json.loads(visible), self.visible)
        for path in ("writing_lang", "extra"):
            self.assertEqual(json.loads(config("get", path)), {"path": path, "value": self.visible[path]})
        self.assertEqual(json.loads(config("validate")), {"valid": True, "missing": []})
        for key in OLD_KEYS:
            with self.subTest(key=key):
                config("get", key, code=2)
                config("get", key + ".path", code=2)
                config("set", key + ".enabled", "true", code=2)
                config("set", key, str(self.external), code=2)
                config("reset", key, code=2)
        config("set", "writing_lang", "en", write=True)
        self.assertEqual(json.loads((self.new / SETTINGS).read_bytes()),
                         {**self.visible, **self.hidden, "writing_lang": "en"})
        config("reset", "writing_lang", write=True)
        self.assertEqual(json.loads((self.new / SETTINGS).read_bytes()), {**self.visible, **self.hidden})

    def test_v24_dialogue_instructions(self) -> None:
        """静态检查只能验证约定存在。实际对话顺序仍需按 V24 人工走查。"""
        prefix = 'python3 -B "$installed/szw_core/cli.py" '
        for name in (*PHASES, "help", "config", "new-article", "progress", "init"):
            with self.subTest(name=name):
                instructions = (self.install / f"szw-{name}/SKILL.md").read_text(encoding="utf-8")
                self.assertIn(prefix + "check", instructions)
                self.assertIn(".zero/FORMAT", instructions)
                if name == "help":
                    self.assertIn("只展示静态目录", instructions)
                    self.assertLess(instructions.index(prefix + "check"), instructions.index(prefix + "help --next"))
                if name == "new-article":
                    self.assertLess(instructions.index(prefix + "check"), instructions.index("config get default_platforms"))
                    self.assertNotIn("读 `.zero/szw-config.json`", instructions)
