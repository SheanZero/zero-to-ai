"""R03 G04，V08/V09。隔离安装后，直接校验定位、索引和纯渲染接口。"""

from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from output_fixture import PROFILE, stamped
from test_r02_scope import S, T, WRITE, snapshot

DAY = "2026-12-01"
ACTIVE = "| Slug | Status | Last touched | Next action |\r\n|---|---|---|---|\r\n"
DONE = "| Slug | Completed at | Disposition | Platforms |\n|---|---|---|---|\n"
FIRST = f"| {S} | created | {DAY} | /szw-discuss {S} |\r\n"
OTHER = f"| {T}  |  created  | {DAY} | 原样保留 |\n"
EMPTY = f"## Active Articles\r\n{ACTIVE}\r\n## Recently Completed\n{DONE}"
BODY = "\r\n# 作者原文\n\n## Source Material\r\nstatus: draft_done\n---\n结尾".encode()


def article(slug: str, status: str = "created") -> bytes:
    fields = (f"---\r\nformat_version: 2\nslug: {slug}\ntitle: '标题：{slug}'\n# 保留注释\r\ntype: build-notes\n"
              f"target_platforms: [blog, wechat]\nstatus: {status}\r\ncreated_at: {DAY}\n"
              "linked_series: null\nlinked_inbox: null\n---\r\n")
    return fields.encode() + BODY


class ColumnTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "N"
        self.install = self.base / "installed"
        shutil.copytree(WRITE, self.install, ignore=shutil.ignore_patterns("__pycache__"))
        with patch.object(sys, "path", [str(self.install / "szw_core"), *sys.path]), patch.dict(sys.modules):
            for name in ("common", "column", "artifacts"):
                sys.modules.pop(name, None)
            self.column = importlib.import_module("column")
        self.zero = self.root / ".zero"
        self.zero.mkdir(parents=True)
        (self.zero / "FORMAT").write_bytes(b"2\n")
        self.config = self.zero / "szw-config.json"
        config = json.loads((self.install / "szw-init/templates/szw-config.json").read_bytes())
        self.config.write_text(json.dumps({**config, **PROFILE}), encoding="utf-8")
        self.pause = self.zero / ".continue-here"
        self.state = self.zero / "STATE.md"
        self.state.write_bytes(EMPTY.encode())
        self.articles = self.root / "articles"
        self.articles.mkdir()

    def add(self, slug: str, status: str = "created") -> Path:
        folder = self.articles / slug
        folder.mkdir()
        (folder / "ARTICLE.md").write_bytes(article(slug, status))
        row = (FIRST if slug == S else OTHER).replace("created", status)
        self.state.write_bytes(self.state.read_bytes().replace(ACTIVE.encode(), (ACTIVE + row).encode()))
        return folder

    def rejected(self, code: int, function, *args, **kwargs) -> str:
        """每次拒绝前后核对全树原始字节与文件类型。"""
        before = snapshot(self.base)
        with self.assertRaises(self.column.Problem) as caught:
            function(*args, **kwargs)
        self.assertEqual(caught.exception.code, code, caught.exception)
        self.assertEqual(snapshot(self.base), before)
        return str(caught.exception)

    def test_v08_explicit_directory_unique_and_ambiguous(self) -> None:
        choose = self.column.resolve_slug
        self.assertEqual(self.column.read_index(self.root), {})
        self.rejected(9, choose, self.root, self.root)
        child = self.add(S) / "notes"
        child.mkdir()
        self.assertEqual(choose(self.root, self.root), S)
        for candidate in ("", "stale", "../other", "/root", "two/parts", "C:\\outside"):
            with self.subTest(candidate=candidate):
                self.rejected(9, choose, self.root, child, candidate)
        self.rejected(9, choose, self.root, self.base, S)
        self.rejected(9, choose, self.root, self.articles / "missing")
        other = self.add(T)
        (other / "04-draft.md").write_bytes(b"Keep this draft")
        before = snapshot(self.base)
        for cwd, explicit in ((self.root, S), (child, None), (other, S)):
            self.assertEqual(choose(self.root, cwd, explicit), S)
        self.assertEqual(choose(self.root, other), T)
        error = self.rejected(9, choose, self.root, self.root)
        for slug in (S, T):
            self.assertIn(f"标题：{slug}", error)
            self.assertIn(f"/szw-discuss {slug}", error)
        self.assertIn("created", error)
        self.assertEqual(snapshot(self.base), before)

    def test_v08_pause_priority_and_original_status(self) -> None:
        paused = self.add(S, "paused") / "ARTICLE.md"
        other = self.add(T)
        paused.write_bytes(paused.read_bytes().replace(b"slug:", b"paused_from: draft_done\nslug:"))
        record = {"slug": S, "paused_from": "draft_done"}
        choose = self.column.resolve_slug
        for text in (json.dumps(record), f"slug: {S}\npaused_from: draft_done\n"):
            self.pause.write_bytes(text.encode())
            self.assertEqual(choose(self.root, self.root), S)
            self.assertEqual(choose(self.root, other), T)
            self.assertEqual(choose(self.root, self.root, T), T)
            self.assertEqual(self.column.read_column(self.root)[3], record)
        for bad in ("", "{}", f"slug: {S}", json.dumps([record]), json.dumps(dict(record, slug=T)),
                    json.dumps(dict(record, paused_from="created")), json.dumps(dict(record, slug="../x")),
                    json.dumps(dict(record, paused_from="published")),
                    f"slug: {S}\nslug: {T}\npaused_from: created\n",
                    f'{{"slug":"{S}","slug":"{S}","paused_from":"draft_done"}}'):
            with self.subTest(bad=bad):
                self.pause.write_bytes(bad.encode())
                self.rejected(9, choose, self.root, self.root)

    def test_v08_next_action_has_target_and_no_unavailable_commands(self) -> None:
        action = self.column.next_action
        for status, verb in (("created", "discuss"), ("brief_done", "research"),
                             ("research_done", "outline"), ("outline_done", "write"),
                             ("drafting", "write"), ("draft_done", "review")):
            self.assertEqual(action(status, S), f"/szw-{verb} {S}")
        self.assertEqual(action("drafting", S, "S3"), f"/szw-write {S} S3")
        self.assertNotIn("S3", action("outline_done", S, "S3"))
        self.assertEqual(action("review_failed", T, "S2"), f"/szw-write {T} S2 --mode polish")
        self.assertNotIn("S2", action("review_failed", T))
        for status in ("published", "paused", "review_passed", "completed", "archived"):
            hint = action(status, T)
            self.assertIn(T, hint)
            self.assertNotIn("/szw-", hint)
            if status in self.column.ACTIVE:
                self.assertIn("计划", hint)
        self.rejected(9, action, "unknown", S)
        self.rejected(9, action, "review_failed", S, "S0")

    def test_v09_damaged_tables_never_become_empty(self) -> None:
        self.add(S)
        good = self.state.read_bytes().decode()
        malformed = [
            "", good.replace("## Active Articles", ""), good.replace("## Recently Completed", ""),
            good.replace("Last touched", "Date"), good.replace("Completed at", "Date"),
            good.replace("|---|---|---|---|", "", 1), good.replace("|---|", "|--|"),
            good.replace(ACTIVE, ACTIVE + ACTIVE), good + "\n## Active Articles\n" + ACTIVE,
            good.replace(FIRST, FIRST * 2), good.replace(FIRST, FIRST + "\n" + OTHER),
            good.replace(FIRST, FIRST.lstrip("|")), good.replace(FIRST, FIRST.rstrip("|\r\n") + "\n"),
            good.replace(FIRST, "invalid\n"), good.replace(FIRST, "| invalid |\n"), good.replace("created", "completed"),
            good.replace("created", "new"), good.replace(S, "bad/slug"), good.replace(S, "<slug>"),
            good.replace(DAY, "2026-02-29"), good.replace(DAY, "20261201"),
            good + f"| {S} | {DAY} | archived | - |\n",
            good + f"| {T} | {DAY} | completed | x |\n",
        ]
        for damaged in [item.encode() for item in malformed] + [b"\xff"]:
            with self.subTest(data=damaged):
                self.state.write_bytes(damaged)
                self.rejected(3, self.column.read_index, self.root)
                self.rejected(3, self.column.resolve_slug, self.root, self.root, S)
                self.rejected(8, self.column.read_index, self.root, invalid_code=8)
                self.rejected(8, self.column.update_index, damaged, T, "created", DAY, create=True)
        self.state.unlink()
        self.rejected(8, self.column.read_index, self.root, invalid_code=8)

    def test_v09_cross_file_conflicts(self) -> None:
        target = self.add(S) / "ARTICLE.md"
        target.write_bytes(article(S, "draft_done"))
        message = self.rejected(9, self.column.read_index, self.root, invalid_code=8)
        for item in (S, "draft_done", "created"):
            self.assertIn(item, message)
        target.write_bytes(article(T))
        self.rejected(9, self.column.read_index, self.root)
        target.unlink()
        self.rejected(9, self.column.read_index, self.root)
        target.write_bytes(article(S))
        self.state.write_bytes(EMPTY.encode())
        self.rejected(9, self.column.read_index, self.root)
        target.write_bytes(article(S, "completed"))
        self.assertEqual(self.column.read_index(self.root), {})

    def test_v09_config_isolation_and_validation(self) -> None:
        config = json.loads(self.config.read_bytes())
        legacy = {"wiki": {"secret": "hidden"}, "vault.paths": ["/elsewhere"]}
        raw = json.dumps({**config, **legacy}).encode()
        self.config.write_bytes(raw)
        (self.zero / "szw-config.local.json").symlink_to(self.base / "absent")
        self.assertEqual(self.column.read_config(self.root), config)
        self.assertEqual(self.column.parse_config(raw), {**config, **legacy})
        self.assertEqual(self.config.read_bytes(), raw)
        for bad in (b"[]", b"{", b"\xff", b'{"a":0,"a":1}', b'{"a":NaN}'):
            self.config.write_bytes(bad)
            self.rejected(4, self.column.read_config, self.root)
        for bad in ({"writing_lang": "hidden"}, {"hooks": None}, {"limits": {"quick_word_limit": True}},
                    {"style_capture": {"diff_threshold_pct": -1}}, {"default_platforms": ["hidden"]}):
            self.config.write_bytes(json.dumps({**PROFILE, **bad, **legacy}).encode())
            message = self.rejected(3, self.column.read_config, self.root)
            self.assertNotIn("hidden", message)

    def test_v09_metadata_round_trip_only_changes_named_fields(self) -> None:
        data = article(S)
        parsed = self.column.parse_article(data)
        self.assertEqual(parsed["format_version"], 2)
        self.assertIsNone(parsed["linked_inbox"])
        self.assertEqual(parsed["target_platforms"], ["blog", "wechat"])
        self.assertEqual(self.column.update_article(data, parsed), data)
        changed = self.column.update_article(data, {"status": "brief_done"})
        self.assertEqual(changed, data.replace(b"status: created", b"status: brief_done"))
        updates = {"digests": {"01": {"hash": "f" * 64}}, "title": 'A: "标题" #1'}
        extended = self.column.update_article(changed, updates)
        self.assertEqual(self.column.article_body(extended), BODY)
        expected = {**parsed, "status": "brief_done", **updates}
        self.assertEqual(self.column.parse_article(extended), expected)
        rendered = self.column.render_article(expected, BODY)
        self.assertEqual(self.column.parse_article(rendered), expected)
        self.assertEqual(self.column.article_body(rendered), BODY)
        for bad in (data[1:], data.replace(b"---\r\n", b"", 2), data.replace(b"slug:", b"slug: a\nslug:"),
                    data.replace(b"created_at:", b"unrelated:"), data.replace(b"build-notes", b"Build Notes"),
                    data.replace(b"created\r", b"unknown\r"), data.replace(b"blog, wechat", b"blog, bad"),
                    data.replace(b"series: null", b"series: ../escape"), data.replace(b"slug:", b"slug: /")):
            self.rejected(9, self.column.parse_article, bad)
        self.rejected(9, self.column.update_article, data, {"slug": T})

    def test_v09_raw_row_and_preserved_unrelated_bytes(self) -> None:
        before = stamped(EMPTY.replace(ACTIVE, ACTIVE + OTHER) + "\n## 作者备注\n无末尾换行").encode()
        self.assertIsNone(self.column.index_row(before, S))
        inserted = self.column.update_index(before, S, "created", DAY, create=True)
        self.assertEqual(inserted, before.replace(ACTIVE.encode(), (ACTIVE + FIRST).encode()))
        self.assertEqual(self.column.index_row(inserted, S), FIRST.encode())
        self.rejected(2, self.column.update_index, inserted, S, "created", DAY, create=True)
        latest = inserted.replace(OTHER.encode(), OTHER.replace("原样保留", "后来修改").encode())
        self.assertEqual(self.column.index_row(latest, S), self.column.index_row(inserted, S))
        result = self.column.update_index(latest, S, "review_failed", DAY, section="S2")
        row = f"| {S} | review_failed | {DAY} | /szw-write {S} S2 --mode polish |\r\n"
        self.assertEqual(result, latest.replace(FIRST.encode(), row.encode()))

    def test_v09_table_and_counter_examples_are_not_writable(self) -> None:
        sample = "~~~md\n" + EMPTY + "## Column Status\n- Articles in progress: 0\n~~~\n"
        quoted = "> ## Active Articles\n> | Slug | Status | Last touched | Next action |\n"
        prefix = stamped(sample + quoted)
        genuine = EMPTY + "## Column Status\n- Articles in progress: 0\n"
        data = (prefix + genuine).encode()
        expected = genuine.replace(ACTIVE, ACTIVE + FIRST).replace("progress: 0", "progress: 1")
        result = self.column.update_index(data, S, "created", DAY, create=True)
        self.assertEqual(result, (prefix + expected).encode())
        self.rejected(8, self.column.update_index, prefix.encode(), S, "created", DAY, create=True)

    def test_v09_terminal_mapping_counts_and_retention(self) -> None:
        template = (self.install / "szw-init/templates/STATE.md").read_bytes()
        original = template + b"\n## Memo\n- Articles archived: 122\n"
        data = original
        for i in range(12):
            slug = f"test-{i}"
            status = "archived" if i % 2 else "completed"
            data = self.column.update_index(data, slug, "created", DAY, create=True)
            self.assertIn(b"- Articles in progress: 1\n", data)
            data = self.column.update_index(data, slug, status, DAY, platforms=["blog"])
            folder = self.articles / "archived" / slug if i % 2 else self.articles / slug
            folder.mkdir(parents=True)
            (folder / "ARTICLE.md").write_bytes(article(slug, status))
        self.state.write_bytes(data)
        self.assertIn(b"- Articles in progress: 0\n", data)
        self.assertIn(b"- Articles published: 6\n", data)
        self.assertIn(b"- Articles archived: 6\n", data)
        self.assertTrue(data.endswith(b"## Memo\n- Articles archived: 122\n"))
        self.assertEqual(self.column.read_index(self.root), {})
        done = self.column.read_completed(self.root)
        self.assertEqual([r["slug"] for r in done], [f"test-{n}" for n in range(11, 1, -1)])
        self.assertEqual([r["disposition"] for r in done], ["archived", "published"] * 5)
        self.rejected(9, self.column.resolve_slug, self.root, self.root, "test-11")
        self.rejected(9, self.column.update_index, data, "test-10", "created", DAY)

    def test_v08_v09_old_nested_and_linked_targets(self) -> None:
        child = self.add(S)
        marker = self.zero / "FORMAT"
        marker.unlink()
        self.rejected(1, self.column.read_config, self.root)
        self.rejected(1, self.column.read_index, self.root)
        self.rejected(1, self.column.read_article, self.root, S)
        marker.write_bytes(b"2\n")
        (child / ".zero").mkdir()
        self.rejected(9, self.column.read_index, self.root)
        (child / ".zero").rmdir()
        outside = self.base / "outside"
        outside.write_bytes(article(S))
        target = child / "ARTICLE.md"
        target.unlink()
        target.symlink_to(outside)
        self.rejected(9, self.column.read_article, self.root, S)
        self.rejected(9, self.column.resolve_slug, self.root, self.root)
        target.unlink()
        os.link(outside, target)
        self.rejected(9, self.column.read_index, self.root)
        target.unlink()
        target.write_bytes(article(S))
        self.pause.symlink_to(outside)
        self.rejected(9, self.column.read_index, self.root)
        self.pause.unlink()
        self.state.unlink()
        self.state.symlink_to(outside)
        self.rejected(9, self.column.read_index, self.root, invalid_code=8)
