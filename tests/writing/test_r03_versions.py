"""R03 G05。V13、V26 在隔离安装中逐项错用准备版本。实际命令写入由 G06/G07 验证。"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from output_fixture import stamped
from test_r02_scope import S, T, WRITE, snapshot
from test_r03_column import ACTIVE, EMPTY
from test_r03_reading import BRIEF, DRAFT, OUTLINE, RESEARCH, REVIEW, ROW_S, ROW_T, STATUS, metadata

FIRST = ROW_S + "\r\n"
OTHER = ROW_T + "\n"
STAGES = {
    "discuss": ("01-brief.md", BRIEF),
    "research": ("02-research.md", RESEARCH),
    "outline": ("03-outline.md", OUTLINE),
    "write": ("04-draft.md", DRAFT),
    "review": ("05-review.md", REVIEW),
}
OPERATIONS = [(stage, action) for stage in STAGES for action in ("commit", "revalidate")]
OPERATIONS.append(("discuss", "abort"))
HISTORY = f".zero/writing-history/{S}"
PROFILE = ".zero/style-profile.md"


class VersionTests(unittest.TestCase):
    """每个反例先拿真实版本，再只改变一个条件，同时检查全树和提示信息。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        installed = self.base / "installed"
        shutil.copytree(WRITE / "szw_core", installed, ignore=shutil.ignore_patterns("__pycache__"))
        with patch.object(sys, "path", [str(installed), *sys.path]), patch.dict(sys.modules):
            for name in ("common", "column", "artifacts", "versions"):
                sys.modules.pop(name, None)
            self.versions = importlib.import_module("versions")
        self.root = self.base / "N"
        self.zero = self.root / ".zero"
        self.state = self.zero / "STATE.md"
        self.source = self.root / "articles" / S
        self.other = self.root / "articles" / T
        self.index = EMPTY.replace(ACTIVE, ACTIVE + FIRST + OTHER)
        self.source.mkdir(parents=True)
        self.other.mkdir()
        self.zero.mkdir()
        (self.zero / "FORMAT").write_bytes(b"2\n")
        (self.zero / "szw-config.json").write_bytes(b"{}\n")
        self.state.write_bytes(self.index.encode())
        (self.source / "ARTICLE.md").write_bytes(metadata(S, STATUS).encode())
        (self.other / "ARTICLE.md").write_bytes(metadata(T, "draft_done").encode())
        (self.other / "04-draft.md").write_bytes(b"Keep this draft")
        for name, body in STAGES.values():
            (self.source / name).write_bytes(body.encode())
            if name.startswith(("01-", "02-", "03-")):
                (self.other / name).write_bytes(body.encode())

    def stale(self, stage: str, version: object, *, root: Path | None = None,
              slug: str = S, **options) -> None:
        before = snapshot(self.base)
        with self.assertRaises(self.versions.Problem) as error:
            self.versions.verify(root or self.root, slug, stage, version, **options)
        message = str(error.exception)
        self.assertEqual(error.exception.code, 10, message)
        for expected in (stage, slug, "重新准备"):
            self.assertIn(expected, message)
        for private in (str(self.base), "作者原文", "Keep this draft", "私密"):
            self.assertNotIn(private, message)
        self.assertEqual(before, snapshot(self.base))

    def test_v13_v26_missing_wrong_root_slug_stage_action_and_repeated_read(self) -> None:
        clone = shutil.copytree(self.root, self.base / "N2")
        before = snapshot(self.base)
        for stage, action in OPERATIONS:
            with self.subTest(stage=stage, action=action):
                options = {"action": action}
                token = self.versions.issue(self.root, S, stage, **options)
                self.assertRegex(token, r"^[0-9a-f]{64}$")
                self.assertEqual(self.versions.issue(self.source, S, stage, **options), token)
                self.versions.verify(self.source, S, stage, token, **options)
                for bad in (None, "", 0, {}, ["私密"], "私密", "0" * 64):
                    self.stale(stage, bad, **options)
                self.stale(stage, token, root=clone, **options)
                self.stale(stage, token, slug=T, **options)
                if action != "abort":
                    other = "research" if stage == "discuss" else "discuss"
                    self.stale(other, token, **options)
                for candidate, wrong_action in OPERATIONS:
                    if stage == candidate and action != wrong_action:
                        self.stale(stage, token, action=wrong_action)
                if action == "commit":
                    self.stale(stage, token, rerun=True)
                    self.stale(stage, self.versions.issue(self.root, S, stage, rerun=True))
        self.assertEqual(before, snapshot(self.base))

    def test_v26_move_column_and_change_write_range(self) -> None:
        scopes = (None, "S1", "S2")
        tokens = {scope: self.versions.issue(self.source, S, "write", section=scope)
                  for scope in scopes}
        for scope, token in tokens.items():
            self.versions.verify(self.root, S, "write", token, section=scope)
            for other in scopes:
                if scope != other:
                    self.stale("write", token, section=other)
        moved = self.root.rename(self.base / "moved")
        self.stale("write", tokens["S2"], root=moved, section="S2")
        self.versions.verify(moved, S, "write", self.versions.issue(moved, S, "write"))

    def test_v13_exact_target_row_and_other_article_changes(self) -> None:
        tokens = {(stage, action): self.versions.issue(self.root, S, stage, action=action)
                  for stage, action in OPERATIONS}
        # 旁稿合法换行、改元数据和顺序，新旧表的字节偏移不同。
        later = OTHER.replace("2026-12-01", "2026-12-02")
        index = self.index.replace(FIRST + OTHER, later + FIRST)
        self.state.write_bytes(index.encode())
        (self.other / "ARTICLE.md").write_bytes(metadata(T, "draft_done").encode() + b"\n")
        (self.zero / "szw-config.local.json").write_bytes(b"private")
        for (stage, action), token in tokens.items():
            self.versions.verify(self.root, S, stage, token, action=action)
        # 目标行没变，仅新增文件版本行也会使原准备失效。
        self.state.write_bytes(stamped(index).encode())
        for (stage, action), token in tokens.items():
            self.stale(stage, token, action=action)
        for change in (FIRST.replace("\r\n", "\n"), FIRST.replace(" |", "  |"), ""):
            self.state.write_bytes(index.replace(FIRST, change).encode())
            for (stage, action), token in tokens.items():
                self.stale(stage, token, action=action)

    def test_v13_raw_article_and_artifacts_including_changed_c_s(self) -> None:
        for stage, action in OPERATIONS:
            token = self.versions.issue(self.root, S, stage, action=action)
            for path in self.source.iterdir():
                with self.subTest(stage=stage, action=action, file=path.name):
                    original = path.read_bytes()
                    path.write_bytes(original.replace(b"\n", b"\r\n"))
                    self.stale(stage, token, action=action)
                    path.write_bytes(original)
            self.versions.verify(self.root, S, stage, token, action=action)
        token = self.versions.issue(self.root, S, "write", section="S2")
        for name, old, new in (("03-outline.md", "C1 + C2", "C2"),
                               ("04-draft.md", "§1.", "§3."), ("05-review.md", "S2", "S1")):
            path = self.source / name
            original = path.read_bytes()
            path.write_bytes(original.replace(old.encode(), new.encode()))
            self.stale("write", token, section="S2")
            path.write_bytes(original)

    def test_v13_empty_target_created_and_version_replay(self) -> None:
        for stage, (file, _) in STAGES.items():
            path = self.source / file
            original = path.read_bytes()
            path.unlink()
            token = self.versions.issue(self.root, S, stage)
            path.write_bytes(b"")
            self.stale(stage, token)
            path.write_bytes(original)
            self.stale(stage, token)
            self.versions.verify(self.root, S, stage, self.versions.issue(self.root, S, stage))

    def test_v13_stage_specific_documents_append_targets_and_absence(self) -> None:
        documents = {
            "COLUMN.md": STAGES, "EDITORIAL_CONTEXT.md": STAGES, "editorial-adr/new.md": STAGES,
            ".zero/evidence/topic.md": ("research", "review"), "glossary/new.md": ("write", "review"),
            f"{HISTORY}/INDEX.md": ("write", "review"),
            f"{HISTORY}/02-polish-S2-date.md": ("write", "review"),
            PROFILE: ("write", "review"),
        }
        for name, relevant in documents.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            for stage in STAGES:
                with self.subTest(stage=stage, name=name):
                    token = self.versions.issue(self.root, S, stage)
                    path.write_bytes(b"")
                    if stage in relevant:
                        self.stale(stage, token)
                        updated = self.versions.issue(self.root, S, stage)
                        path.write_bytes("私密\r\n".encode())
                        self.stale(stage, updated)
                    else:
                        self.versions.verify(self.root, S, stage, token)
                    path.unlink()
        config = self.zero / "szw-config.json"
        for stage in STAGES:
            token = self.versions.issue(self.root, S, stage)
            config.write_bytes(b"{ }\n")
            self.stale(stage, token)
            config.write_bytes(b"{}\n")

    def test_v13_abort_attachment_empty_directory_and_occupied_destination(self) -> None:
        options = {"action": "abort"}
        notes = self.source / "notes"
        notes.mkdir()
        path = notes / ".hidden"
        path.write_bytes(b"\x00\xff")
        token = self.versions.issue(self.root, S, "discuss", **options)
        path.write_bytes(b"")
        self.stale("discuss", token, **options)
        path.write_bytes(b"\x00\xff")
        (notes / "empty").mkdir()
        self.stale("discuss", token, **options)
        (notes / "empty").rmdir()
        self.versions.verify(self.root, S, "discuss", token, **options)
        (self.root / "articles" / "archived" / S).mkdir(parents=True)
        self.stale("discuss", token, **options)

    def test_v13_invalid_targets_do_not_echo_paths_or_versions(self) -> None:
        private = str(self.base / "私密")
        for slug, stage in ((private, "write"), (S, private)):
            with self.assertRaises(self.versions.Problem) as error:
                self.versions.verify(self.root, slug, stage, private)
            self.assertEqual(error.exception.code, 9)
            self.assertNotIn(private, str(error.exception))
        with self.assertRaises(self.versions.Problem) as error:
            self.versions.issue(self.root, S, "review", action="abort")
        self.assertEqual(error.exception.code, 9)

    def test_v13_link_substitution_and_first_read_guard(self) -> None:
        token = self.versions.issue(self.root, S, "write")
        path = self.source / "04-draft.md"
        outside = self.base / "private"
        outside.write_bytes(path.read_bytes())
        path.unlink()
        path.symlink_to(outside)
        self.stale("write", token)
        path.unlink()
        os.link(outside, path)
        self.stale("write", token)
        for name, code in ((".szw-journal", 11), (".zero/FORMAT", 1)):
            if code == 11:
                (self.root / name).write_bytes(b"interrupted")
            else:
                (self.root / ".szw-journal").unlink()
                (self.root / name).unlink()
            with self.assertRaises(self.versions.Problem) as error:
                self.versions.verify(self.root, S, "write", None)
            self.assertEqual(error.exception.code, code)
