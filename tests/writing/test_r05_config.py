"""R05 V09、V10、V22、V23。仅在 /tmp 的独立安装和合成专栏上核对授权。"""

from __future__ import annotations

from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from faults import pause
from flow import PipelineCase, S, arguments, snapshot
from output_fixture import PROFILE
from test_r02_scope import PROBE
from test_r03_actions import ActionCase, CONFIG

STAGES = ("research", "write", "review")
DEFAULT = {"tool": "current", "model": "default", "auto": False}


def expect(tool: str, model: str) -> tuple[str, ...]:
    return "--expect-tool", tool, "--expect-model", model


class StageConfigTests(ActionCase):
    """复用配置 CLI 的全树比对与审计。未声明写入时连临时写入也会令测试失败。"""

    def setUp(self) -> None:
        super().setUp()
        isolated = patch.dict(os.environ, HOME=str(self.base), PATH=str(self.base), PYTHONNOUSERSITE="1")
        isolated.start()
        self.addCleanup(isolated.stop)
        self.script = Path(self.cli[-1])
        self.defaults = json.loads(self.config.read_bytes())

    def change(self, stage: str, field: str, raw: str | None, *options: str,
               changed: bool = True, **effects: object) -> None:
        """独立列出期望同步变化的叶字段，核对其他阶段、隐藏字段和自定义字段原样保留。"""
        path = f"stages.{stage}.{field}"
        args = ("reset", path) if raw is None else ("set", path, raw, *options)
        settings = json.loads(self.config.read_bytes())
        value = DEFAULT[field] if raw is None else raw
        if field == "auto" and raw is not None:
            value = raw.lower() in ("true", "1", "on", "yes")
        settings["stages"][stage].update({field: value}, **effects)
        result = self.invoke("config", *args, changed=(CONFIG,) if changed else ())
        self.assertEqual(result, {"path": path, "value": value, "changed": changed, "custom": False})
        self.assertEqual(json.loads(self.config.read_bytes()), settings)
        self.assertEqual(self.invoke("config", "get", path), {"path": path, "value": value})

    def test_v09_default_template_and_nine_fields(self) -> None:
        expected = {stage: DEFAULT for stage in STAGES}
        self.assertEqual(self.defaults["stages"], expected)
        self.assertEqual(self.invoke("config", "show"), self.defaults)
        self.assertEqual(self.invoke("config", "validate"), {"valid": True, "missing": []})
        for stage in STAGES:
            for field, value in DEFAULT.items():
                path = f"stages.{stage}.{field}"
                self.assertEqual(self.invoke("config", "get", path), {"path": path, "value": value})
        for source in (self.defaults, self.invoke("help")):
            for key in ("model_profile", "subagents"):
                self.assertNotIn(key, json.dumps(source))

    def test_v09_change_and_reset_only_revoke_the_affected_stage(self) -> None:
        """另两阶段也各有真实授权，能够观察到误关全局开关。"""
        settings = dict(self.defaults, extension={"custom": 7}, writing_lang="mixed",
                        model_profile="balanced", subagents={"evidence_researcher": "codex"})
        self.config.write_text(json.dumps(settings), encoding="utf-8")
        tools = {"research": "codex", "write": "claude", "review": "codex"}
        for stage, tool in tools.items():
            self.change(stage, "tool", tool)
            self.change(stage, "model", "demo-1")
            self.change(stage, "auto", "true", *expect(tool, "demo-1"))
        for stage, tool in tools.items():
            with self.subTest(stage=stage):
                self.change(stage, "tool", tool, changed=False)
                self.change(stage, "model", "demo-1", changed=False)
                self.change(stage, "auto", "on", *expect(tool, "demo-1"), changed=False)
                self.change(stage, "model", "Model_V2.0", auto=False)
                self.change(stage, "auto", "yes", *expect(tool, "Model_V2.0"))
                self.change(stage, "model", None, auto=False)
                self.change(stage, "auto", "1", *expect(tool, "default"))
                self.change(stage, "model", None, changed=False)
                self.change(stage, "auto", None)
                self.change(stage, "model", "demo-1")
                self.change(stage, "auto", "true", *expect(tool, "demo-1"))
                self.change(stage, "tool", "gemini", auto=False)
                self.invoke("config", "set", f"stages.{stage}.auto", "true",
                            *expect("gemini", "demo-1"), code=3)
                self.change(stage, "tool", "current", model="default")
                self.change(stage, "tool", tool)
                self.change(stage, "model", "demo-1")
                self.change(stage, "auto", "true", *expect(tool, "demo-1"))
                self.change(stage, "tool", None, model="default", auto=False)
                self.change(stage, "auto", None, changed=False)
        filtered = self.invoke("config", "show")
        self.assertEqual(filtered, dict(self.defaults, extension={"custom": 7}, writing_lang="mixed"))

    def test_v10_missing_leaf_is_manual_without_repair(self) -> None:
        """缺工具或模型时即便磁盘尚有 true，也不能获得有效授权。"""
        with patch.object(sys, "path", [str(self.script.parent), *sys.path]), patch.dict(sys.modules):
            for module in ("column", "common"):
                sys.modules.pop(module, None)
            column = importlib.import_module("column")
        for stage in STAGES:
            for leaf in DEFAULT:
                with self.subTest(stage=stage, leaf=leaf):
                    settings = deepcopy(self.defaults)
                    target = settings["stages"][stage]
                    target.update(tool="codex", model="demo-1", auto=True)
                    del target[leaf]
                    self.config.write_text(json.dumps(settings), encoding="utf-8")
                    path = f"stages.{stage}.{leaf}"
                    self.assertEqual(self.invoke("config", "validate"), {"valid": True, "missing": [path]})
                    self.invoke("config", "get", path, code=2)
                    visible = self.invoke("config", "show")
                    self.assertEqual(visible, settings)
                    self.assertIs(column.stage_settings(visible, stage)["auto"], False)
        self.config.write_text(json.dumps(PROFILE), encoding="utf-8")
        self.assertEqual(self.invoke("config", "show"), PROFILE)
        for stage in STAGES:
            self.assertEqual(column.stage_settings({}, stage), DEFAULT)

    def test_v10_unsupported_paths_values_and_combinations(self) -> None:
        for path in ("stages", "stages.review", "stages.researcher.tool", "stages.write.aut",
                     "stages.research.model.extra", "stages.outline.tool", "stages..auto"):
            self.invoke("config", "set", path, "{}", code=2)
            self.invoke("config", "reset", path, code=2)
        for stage in STAGES:
            auto = f"stages.{stage}.auto"
            self.invoke("config", "set", auto, "true", *expect("current", "default"), code=3)
            self.invoke("config", "set", auto, "sometimes", code=3)
            self.invoke("config", "set", f"stages.{stage}.model", "demo-1", code=3)
            self.invoke("config", "set", f"stages.{stage}.tool", "unknown", code=3)
        self.change("research", "tool", "codex")
        model = "stages.research.model"
        for raw in ("", "--help", "-h", "--flag", "/tmp/model", r"C:\model", "../bin",
                    "a b", "m;cmd", "a\nb", "$(cmd)", ".hidden", "a" * 65):
            with self.subTest(raw=raw):
                self.invoke("config", "set", model, raw, code=3)
        self.invoke("config", "set", model, "--", "--flag", code=3)
        self.change("research", "model", "a" * 64)

    def rejected(self, result: subprocess.CompletedProcess, code: int) -> str:
        """真实进程的锁和故障屏障没有经过 invoke，另验退出码与输出渠道。"""
        self.assertEqual((result.returncode, result.stdout), (code, b""), result)
        message = result.stderr.decode()
        self.assertIn("请", message)
        self.assertNotIn("Traceback", message)
        return message

    def test_v10_target_and_revocation_rollback_or_preserve_external_edit(self) -> None:
        for stage in STAGES:
            self.change(stage, "tool", "claude")
            self.change(stage, "auto", "true", *expect("claude", "default"))
            args = ("config", "set", f"stages.{stage}.model", "demo-1")
            before = snapshot(self.root)
            with pause(self.script, self.root, *args, at="after:replace:" + CONFIG) as worker:
                current = json.loads(self.config.read_bytes())["stages"][stage]
                self.assertEqual(current, {"tool": "claude", "model": "demo-1", "auto": False})
                self.rejected(worker.resume(fail=True), 11)
            self.assertEqual(snapshot(self.root), before)
            with pause(self.script, self.root, *args, at="after:snapshot") as worker:
                external = self.config.read_bytes() + b" \r\n"
                self.config.write_bytes(external)
                self.assertIn(CONFIG, self.rejected(worker.resume(), 10))
            self.assertEqual(snapshot(self.root), {**before, self.config: ("file", external)})
            self.change(stage, "model", "demo-1", auto=False)

    def test_v22_stale_and_incomplete_authorizations(self) -> None:
        """核对后让第二进程先改工具或只改模型，所有真值均须在锁内重新比对。"""
        path = "stages.research"
        original = {"tool": "codex", "model": "demo-1", "auto": False}
        for field, replacement in (("tool", "claude"), ("model", "demo-2")):
            for value in ("true", "on", "yes", "1", "TrUe", "oN", "YeS"):
                with self.subTest(field=field, value=value):
                    settings = deepcopy(self.defaults)
                    settings["stages"]["research"] = original
                    self.config.write_text(json.dumps(settings), encoding="utf-8")
                    seen = self.invoke("config", "get", path)["value"]
                    self.assertEqual(seen, original)
                    enable = ("config", "set", path + ".auto", value)
                    stale = expect(seen["tool"], seen["model"])
                    with pause(self.script, self.root, *enable, *stale, at="before:lock") as first:
                        self.change("research", field, replacement)
                        updated = snapshot(self.root)
                        self.assertIn("核对", self.rejected(first.resume(), 10))
                    self.assertEqual(snapshot(self.root), updated)
                    target = self.invoke("config", "get", path)["value"]
                    self.assertEqual(target, {**original, field: replacement})
                    current = expect(target["tool"], target["model"])
                    for flags, code in ((stale, 10), (current[:2], 2), (current[2:], 2), ((), 2)):
                        self.assertIn("核对", self.invoke(*enable, *flags, code=code))
                    self.change("research", "auto", value, *current)
                    self.invoke(*enable, code=2)
                    self.change("research", "auto", "off")


class ManualConfigTests(PipelineCase):
    def test_v23_injected_invalid_targets_block_reads_and_prepare(self) -> None:
        """每阶段已有有效前置。非法配置不得读取、外发、改稿或自动改写，恢复手动后才能准备。"""
        self.command("check")
        config = self.root / CONFIG
        audit = self.base / "audit"
        (self.base / "sitecustomize.py").write_text(PROBE, encoding="utf-8")
        self.env.update(HOME=str(self.base), PATH=str(self.base), PYTHONPATH=str(self.base),
                        PYTHONNOUSERSITE="1", ACCESS_LOG=str(audit), WATCHED="[]")
        for stage in STAGES:
            if stage == "research":
                self.submit("discuss")
            if stage == "write":
                self.submit("outline")
            saved = json.loads(config.read_bytes())
            saved["stages"][stage].update(tool="codex", model="demo-1", auto=False)
            commands = (("config", "validate"), ("config", "show"),
                        ("config", "get", f"stages.{stage}.auto"),
                        arguments(stage, slug=S, prepare=True))
            invalid = (
                {"tool": "gemini", "auto": True},
                {"tool": "current", "model": "default", "auto": True},
                {"tool": "other", "auto": True},
                {"model": "--override", "auto": True},
                {"tool": "current", "model": "demo-1"},
                {"auto": 1}, {"auto": "true"}, {"auto": None}, {"aut": True},
            )
            self.env["SZW_TEST_READ_ONLY"] = "1"
            audit.write_bytes(b"")
            for fields in invalid:
                with self.subTest(stage=stage, fields=fields):
                    edited = deepcopy(saved)
                    edited["stages"][stage].update(fields)
                    config.write_text(json.dumps(edited), encoding="utf-8")
                    for args in commands:
                        self.command(*args, code=3)
            config.write_text(json.dumps(saved), encoding="utf-8")
            self.assertIs(self.command(*commands[2])["value"], False)
            self.assertEqual(self.prepare(stage)["stage"], stage)
            self.assertEqual(audit.read_bytes(), b"ready\n" * (len(commands) * len(invalid) + 2))
            self.env["SZW_TEST_READ_ONLY"] = "0"
            self.submit(stage)
