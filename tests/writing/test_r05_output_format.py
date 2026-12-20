"""受管输入的格式检查与工具无关。用临时安装验证版本不影响正文或授权。"""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from flow import BRIEF, DRAFT, EVIDENCE, FILES, HISTORY, OUTLINE, RESEARCH, S, STYLE, PipelineCase
from output_fixture import HEADER
from test_r02_scope import snapshot

TAG = HEADER.encode()
OLD = TAG.replace(b": 2", b": 1")
FUTURE = TAG.replace(b": 2", b": 3")


class OutputFormatTests(PipelineCase):
    """通过独立进程交接，不依赖会话记忆或另一个工具。"""

    def rejected(self, name: str, *args: str, request: dict | None = None,
                 expected: str = "升级") -> None:
        """格式问题只报告所涉文件及处理办法，不能泄漏正文，也不能写入。"""
        before = snapshot(self.root)
        run = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=self.article,
                             input=json.dumps(request or {}).encode(), env=self.env,
                             capture_output=True, timeout=10)
        self.check(run, 9)
        diagnostic = run.stderr.decode()
        self.assertIn(name, diagnostic)
        self.assertIn(expected, diagnostic)
        self.assertNotIn("PRIVATE_SENTINEL", diagnostic)
        self.assertEqual(snapshot(self.root), before)

    def test_versioned_outputs_and_mixed_older_inputs(self) -> None:
        self.through("write")
        self.assertIn(b"\nformat_version: 2\n", (self.article / "ARTICLE.md").read_bytes())
        self.assertEqual(self.command("config", "get", "format_version")["value"], 2)
        self.command("config", "set", "format_version", "3", code=2)
        for name in ["COLUMN.md", "EDITORIAL_CONTEXT.md", "ROADMAP.md", EVIDENCE,
                     ".zero/STATE.md", f"{HISTORY}/INDEX.md"]:
            self.assertTrue((self.root / name).read_bytes().startswith(TAG), name)
        files = dict(discuss=BRIEF, research=RESEARCH, outline=OUTLINE, write=DRAFT)
        originals = {}
        for stage, content in files.items():
            path = self.article / FILES[stage]
            self.assertEqual(path.read_bytes(), TAG + content.encode())
            marker = OLD if stage in ("discuss", "write") else b""
            originals[path] = marker + content.encode()
            path.write_bytes(originals[path])
        self.assertEqual(self.command("check", cwd=self.article)["format"], 2)
        detail = self.prepare("review", cwd=self.article)
        self.assertEqual(detail["artifacts"]["files"], files)
        self.assertEqual((detail["changed"], detail["stale"]), ({}, []))
        self.assertEqual(self.submit("review")["status"], "review_passed")
        self.assertEqual({p: p.read_bytes() for p in originals}, originals)
        for path in (self.article / FILES["review"], self.root / STYLE):
            self.assertTrue(path.read_bytes().startswith(TAG))

    def test_only_changed_outputs_get_new_markers(self) -> None:
        self.through("write")
        draft = self.article / FILES["write"]
        old = OLD.replace(b"\n", b"\r\n") + DRAFT.encode()
        draft.write_bytes(old)
        self.submit("write", section="S2")
        self.assertTrue(draft.read_bytes().startswith(OLD.replace(b"\n", b"\r\n")))
        manual = draft.read_bytes().split(b"\n", 1)[1] + b"\nmanual edit\n"
        draft.write_bytes(manual)
        self.submit("write", action="revalidate")
        self.assertEqual(draft.read_bytes(), manual)
        self.command("progress", "article", "--slug", S)

    def test_future_versions_stop_before_consumption_or_write(self) -> None:
        self.submit("discuss")
        args, request = self.request("research")
        path = self.article / FILES["discuss"]
        path.write_bytes(FUTURE + b"PRIVATE_SENTINEL\xff")
        for command in [("prepare", "research"), ("progress", "article"),
                        ("prepare", "discuss", "--action", "abort"),
                        ("prepare", "discuss", "--action", "revalidate")]:
            self.rejected(path.name, *command)
        self.rejected(path.name, *args, request=request)
        self.rejected(path.name, "handoff", "research", "--slug", S,
                      request={"version": request["version"]})
        self.command("help")
        self.command("config", "show")

    def test_conflicting_tags_and_versions_in_auxiliary_files(self) -> None:
        self.through("review")
        for name, command in [
            (".zero/STATE.md", ("progress", "active")),
            ("COLUMN.md", ("prepare", "discuss")),
            (EVIDENCE, ("prepare", "research")),
            (STYLE, ("prepare", "write")),
            (f"{HISTORY}/INDEX.md", ("prepare", "review")),
            ("AGENTS.md", ("guides",)),
        ]:
            with self.subTest(name=name):
                path = self.root / name
                previous = path.read_bytes()
                path.write_bytes(previous.replace(TAG, FUTURE, 1))
                self.rejected(Path(name).name, *command)
                path.write_bytes(previous)
        brief = self.article / FILES["discuss"]
        brief.write_bytes(OLD + TAG + BRIEF.encode())
        self.rejected(brief.name, "prepare", "research", expected="确认")

    def test_metadata_versions_checked_without_migration(self) -> None:
        for name, command in [(".zero/szw-config.json", ("config", "show")),
                              (".zero/guides.json", ("guides",))]:
            path = self.root / name
            raw = path.read_bytes()
            record = json.loads(raw)
            self.assertEqual(record.pop("format_version"), 2)
            for old in (record, dict(record, format_version=1)):
                path.write_text(json.dumps(old), encoding="utf-8")
                self.command(*command)
            path.write_text(json.dumps(dict(record, format_version=3)), encoding="utf-8")
            self.rejected(path.name, *command)
            path.write_bytes(raw)
        article = self.article / "ARTICLE.md"
        raw = article.read_bytes()
        for replacement in (b"", b"format_version: 1\n"):
            article.write_bytes(raw.replace(b"format_version: 2\n", replacement))
            self.prepare("discuss")
        article.write_bytes(raw.replace(b"format_version: 2", b"format_version: 3"))
        self.rejected(article.name, "prepare", "discuss")
