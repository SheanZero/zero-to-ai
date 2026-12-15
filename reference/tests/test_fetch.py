"""Offline regression tests for the reference CLI. No checkout data or network needed."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from reference import fetch


class FetchTests(unittest.TestCase):
    """Use small disposable source and target checkouts with matching manifests."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.src = self.base / "src" / "reference"
        self.dst = self.base / "dst" / "reference"
        self.sources = []
        for name in ("alpha", "beta"):
            package = self.src / "skills" / name
            (package / "data").mkdir(parents=True)
            (package / "SKILL.md").write_text(name)
            (package / "data" / "tool").write_bytes(b"\0\xff")
            (package / "data" / "tool").chmod(0o755)
            files = {p: hashlib.sha256((package / p).read_bytes()).hexdigest()
                     for p in ("SKILL.md", "data/tool")}
            self.sources.append({
                "name": name, "repo": f"sample/{name}", "ref": "main", "path": ".",
                "commit": "a" * 40, "count": len(files), "sha256": files["SKILL.md"],
                "executables": ["data/tool"], "files": files,
            })
        self.dst.mkdir(parents=True)
        for root in (self.src, self.dst):
            (root / "sources.json").write_text(json.dumps(self.sources))
            shutil.copyfile(fetch.__file__, root / "fetch.py")
        self.copy = ("--copy-to", str(self.dst.parent))

    def cli(self, *args: str, root: Path | None = None, code: int = 0) -> str:
        """Hide Git entirely so any unexpected network attempt fails the test."""
        result = subprocess.run(
            [sys.executable, "-B", str((root or self.src) / "fetch.py"), *args],
            cwd=self.base, capture_output=True, text=True, env={**os.environ, "PATH": ""},
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_check_is_offline_read_only_and_reports_all_problems(self) -> None:
        self.assertIn("共 4 个文件", self.cli("--check"))
        self.cli()
        output = self.cli("--check", root=self.dst, code=1)
        self.assertIn("alpha", output)
        self.assertIn("beta", output)
        self.assertFalse((self.dst / "skills").exists())
        first = self.src / "skills/alpha"
        (first / "SKILL.md").unlink()
        (first / "data/tool").chmod(0o644)
        (first / "extra").write_bytes(b"keep")
        (self.src / "skills/beta/data/tool").write_bytes(b"edited")
        output = self.cli("--check", code=1)
        for issue in ("alpha/SKILL.md", "执行权限已修改", "alpha/extra", "beta/data/tool"):
            self.assertIn(issue, output)
        self.assertIn("内容已修改", self.cli(code=1))
        self.assertFalse((first / "SKILL.md").exists())
        self.assertEqual((first / "extra").read_bytes(), b"keep")

    def test_copy_is_independent_and_repairs_only_missing_paths(self) -> None:
        self.cli(*self.copy)
        self.cli("--check", root=self.dst)
        for path in (self.src / "skills").rglob("*"):
            self.assertFalse(path.samefile(self.dst / path.relative_to(self.src)))
        keep = self.dst / "skills/alpha/SKILL.md"
        inode = keep.stat().st_ino
        (self.dst / "skills/alpha/data/tool").unlink()
        shutil.rmtree(self.dst / "skills/beta")
        self.cli(*self.copy)
        self.cli(*self.copy)
        self.assertEqual(keep.stat().st_ino, inode)
        self.cli("--check", root=self.dst)
        keep.write_text("edited")
        shutil.rmtree(self.dst / "skills/beta")
        self.assertIn("内容已修改", self.cli(*self.copy, code=1))
        self.assertEqual(keep.read_text(), "edited")
        self.assertFalse((self.dst / "skills/beta").exists())
        self.assertEqual((self.src / "skills/alpha/SKILL.md").read_text(), "alpha")

    def test_unknown_top_level_entries_block_check_and_repair(self) -> None:
        self.cli(*self.copy)
        skills = self.dst / "skills"
        (skills / "extra").mkdir()
        (skills / "extra/notes").write_text("keep")
        (skills / ".local").write_text("keep")
        (skills / "alias").symlink_to(self.base / "absent")
        output = self.cli("--check", root=self.dst, code=1)
        for name in ("extra", ".local", "alias"):
            self.assertIn(str(skills / name), output)

        missing = skills / "alpha/SKILL.md"
        missing.unlink()
        for output in (self.cli(*self.copy, code=1), self.cli(root=self.dst, code=1)):
            self.assertIn(str(skills / "extra"), output)
            self.assertNotIn("正在补齐", output)
        self.assertFalse(missing.exists())
        self.assertEqual((skills / "extra/notes").read_text(), "keep")
        self.assertEqual((skills / ".local").read_text(), "keep")
        self.assertTrue((skills / "alias").is_symlink())

    def test_interrupted_repair_requires_removing_verified_staging_link(self) -> None:
        self.cli(*self.copy)
        target = self.dst / "skills/alpha/SKILL.md"
        staged = self.dst / ".fetch-example/tree/SKILL.md"
        staged.parent.mkdir(parents=True)
        os.link(target, staged)
        self.assertIn("链接", self.cli(*self.copy, code=1))
        self.assertTrue(staged.samefile(target))
        staged.unlink()
        self.cli("--check", root=self.dst)

    def test_copy_checks_source_and_matching_manifest_first(self) -> None:
        self.cli("--copy-to", "dst", code=1)
        self.cli("--copy-to", str(self.src.parent), code=1)
        self.cli("--check", *self.copy, code=2)
        self.sources[0]["commit"] = "b" * 40
        (self.dst / "sources.json").write_text(json.dumps(self.sources))
        self.assertIn("清单不一致", self.cli(*self.copy, code=1))
        shutil.copyfile(self.src / "sources.json", self.dst / "sources.json")
        (self.src / "skills/alpha/SKILL.md").unlink()
        self.assertIn("缺失", self.cli(*self.copy, code=1))
        self.assertFalse((self.dst / "skills").exists())

    def test_symlinks_and_hardlinks_are_rejected(self) -> None:
        outside = self.base / "outside"
        outside.mkdir()
        alias = self.base / "alias"
        alias.symlink_to(self.base, target_is_directory=True)
        self.cli("--copy-to", str(alias / "dst"), code=1)
        skills = self.dst / "skills"
        skills.symlink_to(outside, target_is_directory=True)
        self.cli(*self.copy, code=1)
        skills.unlink()
        (skills / "alpha").mkdir(parents=True)
        (skills / "alpha/data").symlink_to(outside, target_is_directory=True)
        self.assertIn("链接", self.cli(*self.copy, code=1))
        self.assertFalse(list(outside.iterdir()))
        (skills / "alpha/data").unlink()
        os.link(self.src / "skills/alpha/SKILL.md", skills / "alpha/SKILL.md")
        self.assertIn("链接", self.cli(*self.copy, code=1))
        self.assertFalse((skills / "beta").exists())

    def test_manifest_rejects_traversal_and_non_pinned_commits(self) -> None:
        for field, value in (("name", "../leak"), ("path", "../leak"), ("commit", "main"),
                             ("repo", "https://example.com"), ("count", 0)):
            with self.subTest(field=field):
                modified = [{**self.sources[0], field: value}]
                (self.src / "sources.json").write_text(json.dumps(modified))
                self.assertIn("清单", self.cli(code=1))

    def test_failed_verification_never_publishes_download(self) -> None:
        with patch.object(fetch, "download", return_value=self.src / "skills/beta"):
            with self.assertRaisesRegex(ValueError, "临时副本"):
                fetch.install(self.dst, self.sources[0], ["."], None)
        self.assertFalse((self.dst / "skills").exists())
        self.assertFalse(list(self.dst.glob(".fetch-*")))

    def test_git_download_uses_pinned_subtree_and_root_license(self) -> None:
        """Redirect only the remote to a disposable local repository, never to GitHub."""
        remote = self.base / "upstream"
        package = remote / "skills/alpha"
        shutil.copytree(self.src / "skills/alpha", package)
        (remote / "LICENSE").write_bytes(b"terms")
        (remote / ".gitattributes").write_text("skills/alpha/data export-ignore\n")
        fetch.git(remote, "init", "--quiet", "--template=")
        fetch.git(remote, "config", "uploadpack.allowFilter", "true")
        fetch.git(remote, "add", ".")
        commit = ("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                  "commit", "--quiet", "-am")
        fetch.git(remote, *commit, "pinned")
        item = self.sources[0]
        item.update(commit=fetch.git(remote, "rev-parse", "HEAD").strip(),
                    path="skills/alpha", root_license=True, count=3)
        item["files"]["LICENSE"] = hashlib.sha256(b"terms").hexdigest()
        (package / "SKILL.md").write_text("later version")
        fetch.git(remote, *commit, "later")
        real_run = subprocess.run

        def local_only(command: list[str], **kwargs) -> subprocess.CompletedProcess:
            if "remote" in command:
                self.assertEqual(command[-1], "https://github.com/sample/alpha.git")
                command[-1] = remote.as_uri()
            kwargs["env"]["GIT_ALLOW_PROTOCOL"] = "file"
            return real_run(command, **kwargs)

        with patch.object(fetch.subprocess, "run", side_effect=local_only):
            fetch.install(self.dst, item, ["."], None)
        self.assertEqual(fetch.inspect(self.dst / "skills/alpha", item), ([], []))
        self.assertFalse(list(self.dst.glob(".fetch-*")))

    def test_git_retries_are_bounded(self) -> None:
        with patch.object(fetch.time, "sleep") as sleep, patch.object(fetch.subprocess, "run") as run:
            run.side_effect = subprocess.CalledProcessError(1, "git", stderr="offline")
            with self.assertRaisesRegex(ValueError, "offline"):
                fetch.git(self.base, "fetch", retry=True)
            self.assertEqual(run.call_count, 3)
            self.assertEqual(sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()
