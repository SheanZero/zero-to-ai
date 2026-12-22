"""R03 G06。通过隔离安装的 CLI 验证配置、素材转文、系列登记及讨论归档。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from output_fixture import PROFILE, TYPE
from test_r02_scope import ARTICLE, PROBE, S, STATE, T, WRITE, snapshot
from test_r03_reading import ACTIVE, ROW_T, metadata

CONFIG = ".zero/szw-config.json"
PENDING = "inbox/pending/idea.md"
DONE = "inbox/done/idea.md"
SERIES = "series/test/INDEX.md"
FOLDER = f"articles/{S}"
ARCHIVED = f"articles/archived/{S}"
NEW = ("new", "--slug", S, "--type", TYPE)
FROM = ("--from-inbox", "idea")
LINK = ("--series", "test")
ABORT = ("abort", "discuss", "--slug", S)
REASON = "证据不足，今后再议"
MATERIAL = "一手资料\r\n## 访谈\n<CREATED_AT>\r\n作者原话".encode()


class ActionCase(unittest.TestCase):
    """每次进程调用核实输出渠道和允许的文件差异，拒绝时也要检查临时写入。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "N"
        self.root.mkdir()
        install = self.base / "isolated install"
        shutil.copytree(WRITE, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = [sys.executable, "-B", install / "szw_core/cli.py"]
        subprocess.run([*self.cli, "init", self.root, "--profile"], check=True, capture_output=True,
                       input=json.dumps(PROFILE).encode(), cwd=self.base, timeout=10)
        subprocess.run([*self.cli, "check"], check=True, capture_output=True,
                       input=b"", cwd=self.root, timeout=10)
        self.config = self.root / CONFIG
        self.state = self.root / STATE
        self.pending = self.root / PENDING
        self.done = self.root / DONE
        self.series = self.root / SERIES
        self.article = self.root / ARTICLE
        self.archive = self.root / ARCHIVED
        self.external = self.base / "external-sentinel"
        self.external.write_bytes(b"Keep original")
        self.log = self.base / "access"
        (self.base / "sitecustomize.py").write_text(PROBE, encoding="utf-8")

    def invoke(self, *args: str, code: int = 0, changed: tuple[str, ...] = (),
               cwd: Path | None = None, request: dict | bytes = b"",
               watch: tuple[Path, ...] = ()) -> dict | str:
        watched = [self.external, self.root / ".zero/szw-config.local.json", *watch]
        env = dict(os.environ, ACCESS_LOG=str(self.log), WATCHED=json.dumps(list(map(str, watched))),
                   PYTHONPATH=str(self.base), SZW_TEST_READ_ONLY="0" if changed else "1")
        self.log.write_bytes(b"")
        before = snapshot(self.base)
        payload = request if isinstance(request, bytes) else json.dumps(request).encode()
        result = subprocess.run([*self.cli, *args], cwd=cwd or self.root, env=env, input=payload,
                                capture_output=True, timeout=10)
        after = snapshot(self.base)
        different = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
        self.assertEqual(result.returncode, code, (result, request))
        self.assertEqual(different - {self.log}, {self.root / p for p in changed}, result)
        self.assertEqual(self.log.read_bytes(), b"ready\n", result)
        self.assertEqual(result.stdout if code else result.stderr, b"", result)
        output = (result.stderr if code else result.stdout).decode()
        self.assertTrue(output.strip(), result)
        self.assertNotIn("Traceback", output, result)
        self.assertNotIn(self.external.name, output, result)
        if code:
            self.assertIn("请", output, result)
            return output
        parsed = json.loads(output)
        self.assertIsInstance(parsed, dict)
        return parsed


class ActionTests(ActionCase):
    def other(self) -> tuple[Path]:
        """旁行、旁稿可由另一工具维护。不能打开旁稿正文。"""
        directory = self.root / "articles" / T
        directory.mkdir()
        (directory / "ARTICLE.md").write_text(metadata(T, "draft_done"), encoding="utf-8")
        draft = directory / "04-draft.md"
        draft.write_bytes(b"Keep this draft")
        original = self.state.read_text(encoding="utf-8")
        self.state.write_bytes(original.replace(ACTIVE, f"{ACTIVE}\n{ROW_T}", 1).encode())
        return (draft,)

    def prepare(self, *, watch: tuple[Path, ...] = (), cwd: Path | None = None) -> dict:
        args = () if cwd else ("--slug", S)
        prepared = self.invoke("prepare", "discuss", "--action", "abort", *args, cwd=cwd, watch=watch)
        self.assertEqual(prepared["slug"], S)
        self.assertEqual(prepared["action"], "abort")
        return {"version": prepared["version"], "confirmed": True, "reason": REASON}

    def test_v14_v24_config_paths_types_defaults_and_hidden_fields(self) -> None:
        current = json.loads(self.config.read_bytes())
        hidden = {"vault": {"path": str(self.external)}, "wiki.info": str(self.external)}
        self.config.write_text(json.dumps({**current, **hidden}), encoding="utf-8")
        (self.root / ".zero/szw-config.local.json").symlink_to(self.external)
        self.assertEqual(self.invoke("config", "show"), current)
        self.assertEqual(self.invoke("config", "get", "hooks")["value"], current["hooks"])
        self.assertEqual(self.invoke("config", "validate"), {"valid": True, "missing": []})
        for args in (("get", "vault"), ("get", "wiki.info"), ("set", "vault.path", "text"),
                     ("reset", "vault"), ("set", "hooks", "{}"), ("get", "extra"),
                     ("reset", "extra"), ("set", "writing_lang.extra", "x"), ("set", "a..b", "x")):
            message = self.invoke("config", *args, code=2)
            for key in ("vault", "wiki"):
                self.assertNotIn(key, message)
        cases = [("writing_lang", "en", "en"), ("hooks.stop", "off", False),
                 ("limits.review_revision_max", "5", 5), ("default_platforms", "blog,x", ["blog", "x"]),
                 ("extension.values", '["保留", 1]', ["保留", 1])]
        for path, raw, expected in cases:
            result = self.invoke("config", "set", path, raw, changed=(CONFIG,))
            self.assertEqual(result, {"path": path, "value": expected, "changed": True,
                                      "custom": path.startswith("extension.")})
            self.assertEqual(self.invoke("config", "get", path)["value"], expected)
            self.assertFalse(self.invoke("config", "set", path, raw)["changed"])
            if not result["custom"]:
                self.invoke("config", "reset", path, changed=(CONFIG,))
        self.assertEqual(json.loads(self.config.read_bytes()),
                         {**current, **hidden, "extension": {"values": ["保留", 1]}})

    def test_v14_config_rejects_malformed_input_without_writes(self) -> None:
        for path, raw in (("writing_lang", "other"), ("hooks.stop", "later"),
                          ("default_platforms", ""), ("default_platforms", "blog,blog"),
                          ("limits.quick_word_limit", "true"), ("limits.review_revision_max", "6")):
            self.invoke("config", "set", path, raw, code=3)
        for raw in (b"{", b"[]", b'{"a":0,"a":1}', b'{"a":NaN}', b"\xff"):
            self.config.write_bytes(raw)
            self.invoke("config", "set", "hooks.stop", "true", code=4)
        self.config.write_text(json.dumps({**PROFILE, "writing_lang": "invalid"}), encoding="utf-8")
        self.invoke("config", "validate", code=3)
        self.invoke("config", "set", "hooks.stop", "true", code=3)
        self.invoke("config", "reset", "writing_lang", changed=(CONFIG,))
        self.assertIn("hooks.stop", self.invoke("config", "validate")["missing"])

    def test_v04_v15_new_rejects_unsafe_paths_and_preserves_error_codes(self) -> None:
        self.invoke(*NEW, cwd=self.base, code=1)
        self.invoke("new", cwd=self.base, code=1)
        self.invoke("config", "set", str(self.external), "x", code=2)
        self.invoke("new", code=9)
        self.invoke("new", "--slug", "../escape", "--type", TYPE, code=3)
        self.invoke("new", "--slug", "archived", "--type", TYPE, code=3)
        self.invoke("new", "--slug", S, "--type", "other", code=4)
        for arg in ("", ",", "x,x", "other"):
            self.invoke(*NEW, "--platforms", arg, code=5)
        self.invoke(*NEW, *FROM, code=6)
        self.invoke(*NEW, *LINK, code=7)
        self.invoke(*NEW, "--title", "a\nb", code=9)
        for option in ("--from-inbox", "--series"):
            for name in ("../escape", "C:\\absolute", str(self.external), "."):
                self.invoke(*NEW, option, name, code=9)
        self.pending.symlink_to(self.external)
        self.invoke(*NEW, *FROM, code=9)
        self.pending.unlink()
        os.link(self.external, self.pending)
        self.invoke(*NEW, *FROM, code=9)
        self.series.parent.mkdir()
        self.series.write_bytes(b"# Existing")
        (self.series.parent / ".zero").mkdir()
        self.invoke(*NEW, *LINK, code=9, watch=(self.series,))
        self.archive.mkdir()
        self.invoke(*NEW, code=2)

    def test_v09_v15_d1_broken_index_preserves_only_copy_and_retry(self) -> None:
        self.pending.write_bytes(b"only copy")
        self.series.parent.mkdir()
        self.series.write_bytes(b"# Existing")
        state = self.state.read_bytes()
        for bad in (b"Broken index", b"\xff", state.replace(b"Last touched", b"Date")):
            self.state.write_bytes(bad)
            self.assertIn("STATE.md", self.invoke(*NEW, *FROM, *LINK, code=8))
        self.state.unlink()
        self.invoke(*NEW, *FROM, *LINK, code=8)
        self.state.write_bytes(state)
        self.invoke(*NEW, *FROM, *LINK, changed=(FOLDER, ARTICLE, STATE, SERIES, PENDING, DONE))
        self.assertEqual(self.done.read_bytes(), b"only copy")
        self.assertEqual(self.invoke("progress", "validate")["active_count"], 1)
        self.invoke(*NEW, *FROM, *LINK, code=2)
        self.invoke("new", "--slug", T, "--type", TYPE, *FROM, *LINK, code=9)

    def test_v15_series_inbox_title_and_source_identity(self) -> None:
        watch = self.other()
        self.pending.write_bytes(MATERIAL)
        self.done.write_bytes(b"not mine")
        self.invoke(*NEW, *FROM, code=9, watch=watch)
        self.done.unlink()
        self.invoke(*NEW, *FROM, *LINK, code=7, watch=watch)
        self.series.parent.mkdir()
        original = "# 原有系列\r\n不改动这一行".encode()
        self.series.write_bytes(original)
        title = '题目: "引语" #1 <SOURCE_MATERIAL>'
        result = self.invoke(*NEW, *FROM, *LINK, "--title", title, "--platforms", "wechat,x",
                             watch=watch, changed=(FOLDER, ARTICLE, STATE, SERIES, PENDING, DONE))
        self.assertEqual(result["article"], ARTICLE)
        self.assertEqual(result["status"], "created")
        self.assertEqual(result["next_action"], f"/szw-discuss {S}")
        self.assertIn(ROW_T.encode(), self.state.read_bytes())
        self.assertIn(f"| /szw-discuss {S} |".encode(), self.state.read_bytes())
        self.assertEqual(self.done.read_bytes(), MATERIAL)
        self.assertIn(MATERIAL, self.article.read_bytes())
        self.assertTrue(self.series.read_bytes().startswith(original))
        self.assertEqual(self.series.read_bytes().count(S.encode()), 1)
        prepared = self.invoke("prepare", "discuss", "--slug", S, watch=watch)["article"]
        self.assertEqual(prepared["title"], title)
        self.assertEqual(prepared["linked_series"], "test")
        self.assertEqual(prepared["linked_inbox"], "idea")
        self.assertEqual(prepared["source_material"].encode(), MATERIAL)
        self.assertEqual(prepared["target_platforms"], ["wechat", "x"])
        self.done.rename(self.pending)
        retry = ("new", "--slug", "another", "--type", TYPE, *FROM, *LINK)
        self.assertIn(S, self.invoke(*retry, code=9, watch=watch))
        request = self.prepare(watch=watch)
        self.invoke(*ABORT, request=request, watch=watch,
                    changed=(STATE, FOLDER, ARTICLE, ARCHIVED, f"{ARCHIVED}/ARTICLE.md"))
        self.assertIn(S, self.invoke(*retry, code=9, watch=watch))
        self.invoke(*NEW, code=2, watch=watch)

    def test_v15_existing_association_not_duplicated_and_config_applies(self) -> None:
        self.invoke("config", "set", "default_platforms", "wechat,xhs", changed=(CONFIG,))
        self.series.parent.mkdir()
        line = f"- [ ] 2026-12-01 — `{S}` — 计划稿\r\n".encode()
        self.series.write_bytes(line * 2)
        self.invoke(*NEW, *LINK, code=9)
        self.series.write_bytes(line)
        result = self.invoke(*NEW, *LINK, changed=(FOLDER, ARTICLE, STATE))
        self.assertEqual(result["target_platforms"], ["wechat", "xhs"])
        self.assertEqual(result["title"], "Sample")

    def test_v13_v26_abort_requires_valid_request_and_matching_preparation(self) -> None:
        self.invoke(*NEW, changed=(FOLDER, ARTICLE, STATE))
        prepared = self.prepare()
        commit = self.invoke("prepare", "discuss", "--slug", S)
        for raw in (b"{", b"[]", b'{"x":NaN}', b'{"confirmed":false,"confirmed":true}'):
            self.invoke(*ABORT, request=raw, code=4)
        for reason in (None, " ", "first\nsecond", True):
            self.invoke(*ABORT, request={**prepared, "reason": reason}, code=4)
        for confirmed in (None, "true", 1, False):
            self.invoke(*ABORT, request={**prepared, "confirmed": confirmed}, code=9)
        for version in (None, commit["version"], "a" * 64):
            request = {**prepared, "version": version, "action": "commit"}
            self.assertIn("重新准备", self.invoke(*ABORT, code=10, request=request))
        other = self.base / "N2"
        shutil.copytree(self.root, other)
        self.invoke(*ABORT, request=prepared, code=10, cwd=other)
        for path in (self.article, self.article.parent / ".hidden", self.state):
            original = path.read_bytes() if path.exists() else None
            path.write_bytes((original or b"").replace(S.encode() + b" |", S.encode() + b"  |")
                             + b"Hand edits")
            self.invoke(*ABORT, request=prepared, code=10)
            if original is None:
                path.unlink()
            else:
                path.write_bytes(original)
        self.archive.mkdir()
        self.invoke(*ABORT, request=prepared, code=10)
        (self.archive / "original").write_bytes(b"Keep original")
        self.invoke(*ABORT, request=self.prepare(), code=6, watch=(self.archive / "original",))

    def test_v14_v26_abort_moves_only_target_and_preserves_new_side_row(self) -> None:
        watch = self.other()
        self.invoke(*NEW, changed=(FOLDER, ARTICLE, STATE), watch=watch)
        folder = self.article.parent
        (folder / ".attachment").write_bytes(b"\xff\r\nhidden")
        (folder / "empty").mkdir()
        original = self.article.read_bytes()
        request = self.prepare(cwd=folder, watch=watch)
        latest = f"| {T}  | draft_done | 2026-12-01 |  edited by author  |\r"
        self.state.write_bytes(self.state.read_bytes().replace(ROW_T.encode(), latest.encode()))
        moved = tuple(f"{prefix}{tail}" for prefix in (FOLDER, ARCHIVED)
                      for tail in ("", "/ARTICLE.md", "/.attachment", "/empty"))
        result = self.invoke(*ABORT, request=request, changed=(*moved, STATE), watch=watch)
        self.assertEqual(result["status"], "archived")
        self.assertEqual(result["article"], f"{ARCHIVED}/ARTICLE.md")
        self.assertEqual((self.archive / ".attachment").read_bytes(), b"\xff\r\nhidden")
        self.assertTrue((self.archive / "empty").is_dir())
        archived = (self.archive / "ARTICLE.md").read_bytes()
        self.assertTrue(archived.startswith(original.replace(b"status: created", b"status: archived")))
        self.assertEqual(archived.count(REASON.encode()), 1)
        self.assertIn(latest.encode() + b"\n", self.state.read_bytes())
        self.assertEqual(self.state.read_bytes().count(S.encode()), 1)
        self.assertIn(b"Articles archived: 1", self.state.read_bytes())
        self.assertIn(b"Articles in progress: 1", self.state.read_bytes())
        completed = self.invoke("progress", "completed", watch=watch)
        self.assertEqual(completed["completed_count"], 1)
        self.assertEqual(completed["articles"][0]["disposition"], "archived")
        self.assertEqual(completed["articles"][0]["slug"], S)
        self.invoke(*ABORT, request=request, code=10, watch=watch)

    def test_v14_v26_abort_root_to_child_and_explicit_selection(self) -> None:
        watch = self.other()
        self.invoke(*NEW, changed=(FOLDER, ARTICLE, STATE), watch=watch)
        request = self.prepare(watch=watch)
        self.invoke("abort", "discuss", request=request, code=9, watch=watch)
        self.invoke("abort", "discuss", request=request, cwd=self.article.parent, watch=watch,
                    changed=(STATE, FOLDER, ARTICLE, ARCHIVED, f"{ARCHIVED}/ARTICLE.md"))
