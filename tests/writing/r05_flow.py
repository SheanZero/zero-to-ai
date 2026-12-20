"""R05 受控交接。真实临时安装版的标准输出、专栏全树与两个假程序记录分开核对。"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from flow import DRAFT, REPAIR, RESEARCH, REVIEW, PipelineCase, arguments, payload, snapshot

ANSWERS = {"research": RESEARCH, "write": DRAFT, "review": REVIEW}
TARGETS = {"research": ("codex", "demo-1"), "write": ("claude", "demo-2"),
           "review": ("codex", "demo-3")}


class HandoffCase(PipelineCase):
    """PATH 只含假程序，不使用机器的登录、设置、工具或其他技能。"""

    def command(self, *args: str, **options) -> dict:
        if args[0] == "init":
            self.bin = self.base / "bin"
            self.bin.mkdir()
            self.home = self.base / "home"
            self.home.mkdir()
            self.config = self.root / ".zero/szw-config.json"
            self.log = self.bin / "calls.jsonl"
            self.env = dict(HOME=str(self.home), PATH=str(self.bin), PYTHONNOUSERSITE="1",
                            USER="fakeuser", LOGNAME="fakeuser", UNRELATED="FORBIDDEN_ENV")
            script = Path(__file__).with_name("r05_probe.py").read_bytes()
            for name in ("codex", "claude", "gemini", "other"):
                program = self.bin / name
                program.write_bytes(f"#!{sys.executable} -I\n".encode() + script)
                program.chmod(0o700)
            (self.bin / "plan.json").write_bytes(b'{"mode":"empty"}')
        output = super().command(*args, **options)
        if args[0] == "init":
            self.assertEqual(super().command("check")["root"], str(self.root))
        self.assertFalse(self.log.exists(), args)
        return output

    def configure(self, stage: str, tool: str = "codex", model: str = "default",
                  enabled: bool = True) -> None:
        """用正式接口选定目标。关停也显式执行，避免沿用先前同值的授权。"""
        path = f"stages.{stage}."
        self.command("config", "set", path + "tool", tool, readonly=False)
        self.command("config", "set", path + "model", model, readonly=False)
        self.command("config", "set", path + "auto", str(enabled).lower(),
                     "--expect-tool", tool, "--expect-model", model, readonly=False)

    def local(self, prepared: dict, *, code: int = 0, **changes) -> dict:
        """模拟原宿主持有的版本、范围与作者决定。不重新准备或使用外部给出的版本。"""
        stage = prepared["stage"]
        scope = {key: prepared[key] for key in ("section", "slug", "rerun", "action")}
        data = payload(stage, prepared["version"], section=scope["section"], action=scope["action"])
        data.update(changes)
        return self.command(*arguments(stage, **scope), data=data, code=code, readonly=False)

    def _constraints(self, tool: str, args: list[str], model: str) -> None:
        """独立检查两个 CLI 的隔离参数和实际模型，禁止把材料拼进 argv。"""
        self.assertEqual(args.count("--model"), int(model != "default"))
        if model != "default":
            self.assertEqual(args[args.index("--model") + 1], model)
        if tool == "claude":
            for flag in ("--print", "--safe-mode", "--restricted", "--strict-mcp-config",
                         "--disable-slash-commands", "--no-session-persistence"):
                self.assertIn(flag, args)
            for option, value in (("--max-turns", "1"), ("--output-format", "text"),
                                  ("--tools", ""), ("--permission-mode", "dontAsk"),
                                  ("--settings", '{"disableAllHooks":true}')):
                self.assertEqual(args[args.index(option) + 1], value)
        else:
            self.assertEqual((args[0], args[-1]), ("exec", "-"))
            for option in ("--ephemeral", "--ignore-user-config", "--ignore-rules",
                           "--skip-git-repo-check", "--strict-config", "--json"):
                self.assertIn(option, args)
            config = {args[i + 1] for i, arg in enumerate(args) if arg == "-c"}
            self.assertTrue({'approval_policy="never"', 'default_permissions="szw"',
                             'permissions.szw.filesystem={ ":workspace_roots" = "read" }',
                             'web_search="disabled"', "mcp_servers={}", "project_doc_max_bytes=0",
                             "skills.include_instructions=false", "skills.bundled.enabled=false",
                             "include_environment_context=false"} <= config, config)
            disabled = {args[i + 1] for i, arg in enumerate(args) if arg == "--disable"}
            self.assertTrue({"shell_tool", "view_image", "hooks", "multi_agent", "plugins",
                             "browser_use", "code_mode", "computer_use", "apps"} <= disabled, disabled)

    def handoff(self, prepared: dict, *, code: int = 0, sent: bool | None = None,
                probe_only: bool = False, request: dict | None = None, reply: str | None = None,
                mode: str = "normal", edit: tuple[Path, str] | None = None,
                cwd: Path | None = None) -> dict:
        """核实拒绝前是否允许探测或正式发送。故障发生时全树只允许显式注入的一处改动。"""
        stage = prepared["stage"]
        args = ["handoff", stage, "--slug", prepared["slug"]]
        if prepared.get("section"):
            args.extend(("--section", prepared["section"]))
        if prepared.get("rerun"):
            args.append("--rerun")
        if request is None:
            request = {"version": prepared["version"]}
        if reply is None:
            reply = json.dumps({"content": REPAIR if prepared.get("section") else ANSWERS[stage]})
        plan = dict(mode=mode, reply=reply)
        roots = {self.root, self.base / (cwd or self.root).relative_to(self.base).parts[0]}
        expected = {root: snapshot(root) for root in roots}
        if edit:
            path, text = edit
            self.assertIn(path, expected[self.root])
            expected[self.root][path] = ("file", text.encode())
            plan["edit"] = dict(path=str(path), text=text, probe=probe_only)
        (self.bin / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
        env = self.env.copy()
        if mode == "timeout":
            (self.base / "sitecustomize.py").write_text("import transport\ntransport.TIMEOUT = 0.5\n")
            env["PYTHONPATH"] = f"{self.base}:{self.cli.parent}"
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=cwd or self.root, env=env,
                                capture_output=True, input=json.dumps(request).encode(), timeout=10)
        for root in roots:
            self.assertEqual(snapshot(root), expected[root])
        output = self.check(result, code)
        self.message = result.stderr.decode()
        self.assertNotIn("PRIVATE_", self.message)
        self.assertNotIn("TEST_SECRET", self.message)
        self.assertNotIn(str(self.root), self.message)
        if not code:
            self.assertEqual(output, json.loads(reply))
            self.assertEqual(set(output), {"content"})
        calls = []
        if self.log.exists():
            calls = [json.loads(line) for line in self.log.read_bytes().splitlines()]
            self.log.unlink()
        if sent is None:
            sent = code == 0
        self.assertEqual(len(calls), 2 if sent else int(probe_only), calls)
        if calls:
            settings = prepared["context"]["settings"]
            for event in calls:
                self.assertEqual(event["tool"], settings["tool"])
                self.assertEqual(event["home"], str(self.home))
                names = {"HOME", "PATH"}
                if event["tool"] == "claude":
                    names.update(("USER", "LOGNAME"))
                # Python 和 macOS 启动时可自动加入编码元数据。
                self.assertEqual(set(event["env"]) - {"LC_CTYPE", "__CF_USER_TEXT_ENCODING"}, names)
                self.assertEqual(event["files"], [])
                directory = Path(event["cwd"])
                self.assertEqual(directory.parent, Path("/tmp").resolve())
                self.assertFalse(directory.exists())
                for marker in (str(self.root), prepared["version"], "PRIVATE_", "TEST_SECRET",
                               "FORBIDDEN_ENV", prepared["slug"]):
                    self.assertNotIn(marker, event["data"])
                    self.assertNotIn(marker, " ".join(event["args"]))
            self.assertIn("--version", calls[0]["args"])
            self.assertEqual(calls[0]["data"], "")
        self.received = {}
        if sent:
            probe, delivery = calls
            self.assertNotEqual(probe["cwd"], delivery["cwd"])
            args = delivery["args"]
            self.assertEqual(probe["args"], (args[:-1] if delivery["tool"] == "codex" else args)
                             + ["--version"])
            self._constraints(delivery["tool"], args, settings["model"])
            self.received = json.loads(delivery["data"])
            for text in (self.received["task"], *self.received["claims"].values()):
                self.assertNotIn(text, " ".join(args))
                self.assertNotIn(json.dumps(text)[1:-1], " ".join(args))
            self.assertEqual(self.received["stage"], stage)
            self.assertEqual(self.received["writing_lang"], "zh")
            self.assertTrue(self.received["task"].strip())
            self.assertNotIn("PRIVATE_", str(self.received))
        return output
