"""在隔离安装副本上验证建栏、预览授权和受管区原位更新。"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from output_fixture import HEADER, PROFILE, init_input
from test_r02_scope import PROBE, WRITE, snapshot

GUIDES = ("CLAUDE.md", "AGENTS.md")
RECORD = ".zero/guides.json"
DIRECTORIES = {
    "articles", "articles/quick", "articles/archived", "published", "editorial-adr", "glossary",
    "series", "summaries", "inbox", "inbox/pending", "inbox/done", ".zero", ".zero/evidence",
    ".zero/audits", ".zero/writing-history",
}
FILES = {
    ".zero/STATE.md", ".zero/szw-config.json", ".zero/FORMAT", RECORD, ".gitignore",
    "COLUMN.md", "EDITORIAL_CONTEXT.md", "ROADMAP.md", *GUIDES,
}
START = b"<!-- szw-init:auto-start [section: project-role, version: 2.0] -->"
END = b"<!-- szw-init:auto-end [section: project-role] -->"
OBSOLETE = (b"<!-- szw-init:auto-start [section: former, version: 1.0] -->\r\n"
            b"old text\r\n<!-- szw-init:auto-end [section: former] -->")


def approve(preview: dict) -> dict:
    return {"version": preview["version"], "confirm": preview["required"]}


class GuideTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.column = self.root / "N"
        self.column.mkdir()
        self.installed = self.root / "installed"
        shutil.copytree(WRITE, self.installed, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = self.installed / "szw_core/cli.py"
        self.template = next(self.installed.glob("*/templates/CLAUDE.md"))
        self.log = self.root / "access.log"
        self.watched = [self.column / key for key in ("wiki", "resources", "assets", "notes.md")]
        (self.root / "sitecustomize.py").write_text(PROBE, encoding="utf-8")

    def invoke(self, *args: str, code: int = 0, data: dict | None = None,
               cwd: Path | None = None, changed: set[str] | None = None) -> dict:
        """每次对比临时树内全部路径和字节，预览、拒绝及幂等刷新还须没有写入事件。"""
        args, data = init_input(args, data)
        self.log.write_bytes(b"")
        before = snapshot(self.root)
        env = dict(os.environ, PYTHONPATH=str(self.root), WATCHED=json.dumps(list(map(str, self.watched))),
                   ACCESS_LOG=str(self.log), SZW_TEST_READ_ONLY="0" if changed else "1")
        run = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=cwd or self.column, env=env,
                             capture_output=True, timeout=15,
                             input=json.dumps(data).encode() if data is not None else b"")
        after = snapshot(self.root)
        touched = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
        self.assertEqual(touched - {self.log}, {self.column / name for name in changed or []}, run)
        self.assertEqual(self.log.read_bytes(), b"ready\n", run)
        self.assertEqual(run.returncode, code, run)
        if code:
            self.assertEqual(run.stdout, b"")
            self.assertIn("请", run.stderr.decode())
            return {}
        self.assertEqual(run.stderr, b"")
        return json.loads(run.stdout)

    def initialize(self) -> None:
        result = self.invoke("init", str(self.column), cwd=self.root, changed=FILES | DIRECTORIES)
        self.assertEqual(result["root"], str(self.column))
        self.assertEqual(set(result["created"]), FILES)

    def test_v03_empty_and_repeat(self) -> None:
        self.initialize()
        self.assertEqual((self.column / ".zero/FORMAT").read_bytes(), b"2\n")
        self.assertEqual(self.invoke("check", cwd=self.column / "articles/quick"),
                         {"root": str(self.column), "format": 2})
        self.assertEqual(self.invoke("guides")["required"], [])
        self.assertIn("/.szw-*", (self.column / ".gitignore").read_text().splitlines())
        record = json.loads((self.column / RECORD).read_bytes())
        self.assertEqual(record.pop("format_version"), 2)
        self.assertEqual(len(record), 14)
        for filename in FILES:
            content = (self.column / filename).read_text()
            self.assertNotRegex(content, r"<(?!slug>)[^<>\n!]+>")
            self.assertNotRegex(content, "wiki|vault|assets")
        self.invoke("init", ".", code=2)
        self.invoke("init", "articles", code=2)

    def test_v03_author_notes_and_profile(self) -> None:
        notes = b"\xff unfiled\r\n"
        existing = b"writer rules  \r\n\nlast"
        for name in (".gitignore", *GUIDES):
            (self.column / name).write_bytes(existing)
        (self.column / "notes.md").write_bytes(notes)
        (self.column / "articles").mkdir()
        (self.column / "articles/untouched.md").write_bytes(notes)
        (self.column / "wiki").mkdir()
        (self.column / "wiki/source.md").write_bytes(notes)
        adoption = "editorial-adr/0002-advice-needs-action.md"
        result = self.invoke(
            "init", ".", "--name", "合成专栏", "--profile",
            data={**PROFILE, "decisions": ["0002"], "vision": "找出变化的原因", "primary": "读者甲",
                  "terms": ["采用全称。"], "writing_lang": "mixed", "vault": {"path": "/old/path"}},
            changed=FILES | DIRECTORIES - {"articles"} | {adoption})
        self.assertEqual(result["decisions"], ["0002"])
        for name in (".gitignore", *GUIDES):
            self.assertTrue((self.column / name).read_bytes().startswith(existing + b"\n"))
        for name, expected in (("CLAUDE.md", "# 合成专栏"), ("COLUMN.md", "找出变化的原因"),
                               ("EDITORIAL_CONTEXT.md", "采用全称。"), (".zero/STATE.md", "0002")):
            self.assertIn(expected, (self.column / name).read_text())
        config = (self.column / ".zero/szw-config.json").read_bytes()
        self.assertNotIn(b"/old/path", config)
        self.assertEqual(json.loads(config)["writing_lang"], "mixed")
        self.assertEqual(self.invoke("guides")["required"], [])

    def test_v03_conflicts_injection_and_links(self) -> None:
        self.invoke("init", "", code=1)
        self.invoke("init", ".", "--profile", code=9)
        for title in ("bad\nname", "bad\rname", "<column_name>", "<!-- szw-init:other -->"):
            self.invoke("init", ".", "--name", title, code=9)
        for data in ({"decisions": ["../other"]}, {"decisions": "0001"}, {"primary": "<date>"}):
            self.invoke("init", ".", "--profile", data={**PROFILE, **data}, code=9)
        link = self.root / "alias"
        link.symlink_to(self.column)
        self.invoke("init", str(link), code=9)
        self.invoke("init", "../N", code=9)
        for name in (".gitignore", *GUIDES, "articles", "COLUMN.md"):
            target = self.column / name
            target.symlink_to(self.root / "outside")
            self.invoke("init", ".", code=9)
            target.unlink()
        (self.column / "ROADMAP.md").write_bytes(b"author plan")
        self.invoke("init", ".", code=9)

    def test_v05_partial_confirmation_and_original_intervals(self) -> None:
        self.initialize()
        claude = self.column / "CLAUDE.md"
        agents = self.column / "AGENTS.md"
        original = claude.read_bytes().replace(b"\n", b"\r\n")
        middle = b"\r\n \ninside outside text \t\r\n"
        expected = b"\xff intro\r\n" + original.replace(END, END + middle) + b"\n  \r\npostscript"
        edited = expected.replace(START, START + b"\r\nmanual")
        claude.write_bytes(edited.replace(middle, middle + OBSOLETE))
        other = agents.read_bytes().replace(START, START + b"\nkeep my change")
        agents.write_bytes(other)
        all_blocks = self.invoke("guides", "--force")
        required = ["CLAUDE.md:project-role", "CLAUDE.md:former", "AGENTS.md:project-role"]
        self.assertEqual(all_blocks["required"], required)
        self.assertIn("-manual", all_blocks["changes"][0]["diff"])
        self.assertNotIn("outside text", str(all_blocks))
        self.invoke("guides", "--apply", "--force", code=9,
                    data={"version": all_blocks["version"], "confirm": required[:2]})
        self.invoke("guides", "--apply", code=10)
        only = ["--only", required[0], "--only", required[1]]
        one = self.invoke("guides", *only)
        self.assertEqual(one["required"], required[:2])
        self.invoke("guides", "--apply", *only, code=10, data=approve(all_blocks))
        self.invoke("guides", "--apply", *only, data=approve(one), changed={"CLAUDE.md", RECORD})
        self.assertEqual(claude.read_bytes(), expected)
        self.assertEqual(agents.read_bytes(), other)
        again = self.invoke("guides", *only)
        self.assertEqual(again["required"], [])
        self.assertEqual(self.invoke("guides", *only, "--apply", data=approve(again))["updated"], [])
        self.invoke("guides", "--apply", *only, data=approve(one), code=10)

    def test_v05_append_and_stale_target(self) -> None:
        self.initialize()
        guide = self.column / "AGENTS.md"
        guide.write_bytes(b"no markers\r\nadvice")
        before = self.invoke("guides")
        self.assertEqual(sum(c["action"] == "add" for c in before["changes"]), 7)
        guide.write_bytes(b"no markers\r\nadvice changed")
        self.invoke("guides", "--apply", data=approve(before), code=10)
        current = self.invoke("guides")
        self.invoke("guides", "--apply", data=approve(current), changed={"AGENTS.md", RECORD})
        self.assertTrue(guide.read_bytes().startswith(b"no markers\r\nadvice changed\r\n"
                                                    + HEADER.replace("\n", "\r\n").encode() + START))
        self.assertEqual(guide.read_bytes().count(START), 1)
        again = self.invoke("guides")
        self.assertEqual(self.invoke("guides", "--apply", data=approve(again))["updated"], [])

    def test_v06_invalid_marker_in_either_blocks_both(self) -> None:
        self.initialize()
        for name in GUIDES:
            file = self.column / name
            previous = file.read_bytes()
            for broken in (END, START, START + b"\n" + END.replace(b"role", b"wrong"),
                           START + b"\n" + OBSOLETE + b"\n" + END, OBSOLETE + b"\n" + OBSOLETE,
                           START.replace(b"start", b"bad"), START.replace(b"szw-init", b"szw-alt"),
                           END.replace(b"-->", b""), b"  " + START):
                with self.subTest(name=name, broken=broken):
                    file.write_bytes(broken)
                    self.invoke("guides", code=9)
                    self.invoke("guides", "--apply", "--force", code=9, data={"version": "bad"})
            file.write_bytes(previous)

    def test_v25_template_selection_and_missing_digest(self) -> None:
        self.initialize()
        key = "CLAUDE.md:project-role"
        guide = self.column / "CLAUDE.md"
        old = guide.read_bytes()
        record = self.column / RECORD
        block = old[old.index(START):old.index(END) + len(END)]
        self.assertEqual(json.loads(record.read_bytes())[key], sha256(block).hexdigest())
        original = self.template.read_bytes()
        self.template.write_bytes(original.replace(START, START + b"\ncandidate A"))
        first = self.invoke("guides")
        self.assertEqual(first["required"], [])
        self.template.write_bytes(original.replace(START, START + b"\ncandidate B"))
        self.invoke("guides", "--apply", code=10, data=approve(first))
        second = self.invoke("guides")
        self.assertIn("+candidate B", second["changes"][0]["diff"])
        clone = self.root / "clone"
        shutil.copytree(self.column, clone)
        self.invoke("guides", "--apply", cwd=clone, data=approve(second), code=10)
        self.invoke("guides", "--apply", data=approve(second), changed={"CLAUDE.md", RECORD})
        self.assertEqual(guide.read_bytes(), old.replace(START, START + b"\ncandidate B"))
        self.template.write_bytes(original)
        # 冲突的两个同名摘要即使最后一项碰巧吻合，也不能直接认领。
        valid = json.loads(record.read_bytes())[key]
        record.write_text('{"%s":null,"%s":"%s"}' % (key, key, valid))
        self.assertEqual(self.invoke("guides")["required"], [key])
        record.unlink()
        untrusted = self.invoke("guides", "--force")
        self.assertEqual(untrusted["required"], [key])
        self.assertIn("-candidate B", untrusted["changes"][0]["diff"])
        self.invoke("guides", "--apply", "--force", code=9, data={"version": untrusted["version"]})
        self.invoke("guides", "--apply", data=approve(untrusted), changed={"CLAUDE.md", RECORD})
        self.assertEqual(guide.read_bytes(), old)
