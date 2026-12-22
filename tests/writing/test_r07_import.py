"""R07 V03–V06、V09。原件逐字保存，来源只读，失败零写入，进行中的同稿不重复导入。"""

from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

from faults import pause
from flow import STAGES
from r07_flow import DRAFT, ESSAY, MARK, ORIGINAL, S, STATE, ImportCase, digest
from test_r02_scope import snapshot

FIXTURES = Path(__file__).with_name("fixtures") / "r07"
T = "2026-12-second"
APPROACHES = ("from_scratch", "keep_stance", "partial_edit")


class SaveTests(ImportCase):
    def tree(self) -> dict:
        return {str(p.relative_to(self.root)): v for p, v in snapshot(self.root).items()}

    def test_v03_original_bytes_and_registration(self) -> None:
        samples = {"lf.md": DRAFT, "crlf.md": (FIXTURES / "bom.md").read_bytes(),
                   "last.md": (FIXTURES / "untitled.md").read_bytes()}
        options = {"partial_edit": ("--scope=沿堤走",)}
        series = "series/walks/INDEX.md"
        (self.root / series).parent.mkdir()
        (self.root / series).write_text("# 散步\n", encoding="utf-8")
        for number, ((name, data), approach) in enumerate(zip(samples.items(), reversed(APPROACHES))):
            path = self.write(name, data)
            linked = number == 1
            extra = (*options.get(approach, ()), *(("--series", "walks") if linked else ()))
            for relative in (False, True):
                slug = f"{S}-{number}-{int(relative)}"
                if relative:
                    path = self.write(name, data + b"\n# x\n")
                source = os.path.relpath(path, self.root) if relative else path
                with self.subTest(name=name, relative=relative):
                    before = self.tree()
                    result = self.bring(source, approach, *extra, slug=slug)
                    after = self.tree()
                    folder = f"articles/{slug}"
                    changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
                    self.assertEqual(changed, {folder, f"{folder}/ARTICLE.md", f"{folder}/{ORIGINAL}", STATE}
                                     | ({series} if linked else set()))
                    saved = path.read_bytes()
                    self.assertEqual(after[f"{folder}/{ORIGINAL}"], ("file", saved))
                    self.assertEqual(result["original"], {"path": f"{folder}/{ORIGINAL}", "source": name,
                                                          "sha256": digest(saved)})
                    self.assertEqual((result["approach"], result["status"], result["next_action"]),
                                     (approach, "created", f"/szw-discuss {slug}"))
                    self.assertNotIn("original_sha256", result)
                    self.assertIn("format_version: 2", self.header(slug))
                    keys = [line.partition(":")[0] for line in self.header(slug)]
                    expected = ["linked_inbox", "approach", *(["edit_scope"] if options.get(approach) else []),
                                "original_source", "original_sha256"]
                    self.assertEqual(keys[-len(expected):], expected)
                    self.assertIn(f"original_sha256: {digest(saved)}", self.header(slug))
                    self.assertIn(f'original_source: "{name}"', self.header(slug))
                    material = self.article(slug).split("## Source Material\n")[1].split("## Status Log")[0].strip()
                    self.assertEqual(len(material.splitlines()), 1)
                    self.assertIn(ORIGINAL, material)
                    for sentence in saved.decode().split():
                        if len(sentence) > 6:
                            self.assertNotIn(sentence, self.article(slug))
                    rows = [line for line in after[STATE][1].decode().splitlines() if f"| {slug} |" in line]
                    self.assertEqual(len(rows), 1)
                    self.assertIn(f"| created | {result['created_at']} | /szw-discuss {slug} |", rows[0])

    def test_v03_relative_path_starts_from_the_caller(self) -> None:
        self.new(slug=T)
        path = self.write()
        here = self.folder(T)
        self.bring(os.path.relpath(path, here), cwd=here)
        self.assertEqual((self.folder() / ORIGINAL).read_bytes(), DRAFT)
        self.bring(os.path.relpath(path, self.root), slug=f"{S}-wrong", cwd=here, code=6)

    def test_v04_links_large_files_and_other_places(self) -> None:
        path = self.write()
        link = self.outside / "linked.md"
        link.symlink_to(path)
        result = self.bring(link, slug=f"{S}-link")
        self.assertEqual(result["original"]["source"], "linked.md")
        self.assertEqual((self.folder(f"{S}-link") / ORIGINAL).read_bytes(), DRAFT)

        large = ("这一行用来凑足长度。\n" * 80_000).encode()
        self.assertGreater(len(large), 2 << 20)
        result = self.bring(self.write("large.md", large), slug=f"{S}-large")
        self.assertEqual(result["original"]["sha256"], digest(large))
        self.assertEqual((self.folder(f"{S}-large") / ORIGINAL).read_bytes(), large)

        pending = self.root / "inbox/pending/note.md"
        pending.write_bytes("放在素材目录里的初稿。\n".encode())
        self.bring("inbox/pending/note.md", slug=f"{S}-pending")
        self.assertEqual(pending.read_bytes(), "放在素材目录里的初稿。\n".encode())
        self.assertEqual([p.name for p in (self.root / "inbox/done").iterdir() if p.suffix == ".md"], [])

        self.bring(self.write("plain.txt", b"plain text draft\n"), slug=f"{S}-text")

    def test_v05_unusable_sources(self) -> None:
        folder = self.outside / "folder.md"
        folder.mkdir()
        dangling = self.outside / "dangling.md"
        dangling.symlink_to(self.outside / "nowhere.md")
        for path in (self.outside / "missing.md", folder, dangling):
            with self.subTest(path=path.name):
                self.bring(path, code=6)
                self.assertIn(path.name, self.message)
        with self.subTest(path="locked.md"):
            self.unreadable(self.write("locked.md"))
        for name, data in (("latin.md", b"caf\xe9\n"), ("nul.md", b"a\x00b"), ("empty.md", b""),
                           ("space.md", " \n\t\u3000\r\n".encode())):
            with self.subTest(path=name):
                self.bring(self.write(name, data), code=9)
                self.assertIn(name, self.message)
        for mark in ("\x07", "\u202e", "\u2028"):
            with self.subTest(path=ascii(mark)):
                self.bring(self.write(f"mark{mark}.md"), code=9)
                self.assertNotIn(mark, self.message)

    def unreadable(self, path: Path) -> None:
        """全树比较须能读到文件，因此只在子进程运行期间收回权限。"""
        before = snapshot(self.base)
        path.chmod(0)
        try:
            result = subprocess.run([sys.executable, "-B", self.cli, "new", "--slug", S, "--type", ESSAY["key"],
                                     "--from-file", path, "--approach", "keep_stance"], cwd=self.root,
                                    capture_output=True, timeout=10)
        finally:
            path.chmod(0o600)
        self.assertEqual((result.returncode, result.stdout), (6, b""), result)
        self.assertIn(path.name, result.stderr.decode())
        self.assertNotIn(MARK, result.stderr.decode())
        self.assertEqual(snapshot(self.base), before)

    def test_v05_pipe_is_not_opened(self) -> None:
        before = snapshot(self.base)
        with tempfile.TemporaryDirectory(dir="/tmp", prefix=MARK) as folder:
            pipe = Path(folder) / "pipe.md"
            os.mkfifo(pipe)
            result = subprocess.run([sys.executable, "-B", self.cli, "new", "--slug", S, "--type", ESSAY["key"],
                                     "--from-file", pipe, "--approach", "keep_stance"], cwd=self.root,
                                    capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout), (6, b""), result)
        self.assertIn("pipe.md", result.stderr.decode())
        self.assertNotIn(MARK, result.stderr.decode())
        self.assertEqual(snapshot(self.base), before)

    def test_v05_managed_places_are_refused(self) -> None:
        self.new(slug=T)
        other = self.outside / "other/.zero"
        other.mkdir(parents=True)
        (other / "note.md").write_bytes(DRAFT)
        places = [other / "note.md"]
        for name in (".zero/note.md", f"articles/{T}/04-draft.md", "inbox/done/note.md", "published/note.md"):
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(DRAFT)
            places.append(path)
        for number, path in enumerate(places):
            link = self.outside / f"via-{number}.md"
            link.symlink_to(path)
            for source in (path, link):
                with self.subTest(source=source):
                    self.bring(source, code=9)
                    self.assertIn(source.name, self.message)
        cased = self.root / "ARTICLES" / T / "04-draft.md"
        self.bring(cased, code=9 if cased.exists() else 6)


class RecoveryTests(ImportCase):
    def arguments(self, path: Path) -> tuple[str, ...]:
        return ("new", "--slug", S, "--type", ESSAY["key"], "--title", "雨后的河堤",
                "--from-file", str(path), "--approach", "keep_stance")

    def test_v06_failure_rolls_back(self) -> None:
        path = self.write()
        before = snapshot(self.base)
        for at in (f"after:link:articles/{S}/{ORIGINAL}", f"before:replace:{STATE}"):
            with self.subTest(at=at), pause(self.cli, self.root, *self.arguments(path), at=at) as process:
                self.assertTrue(self.folder().is_dir())
                result = process.resume(fail=True)
            self.assertEqual((result.returncode, result.stdout), (11, b""), result)
            self.assertNotIn(MARK, result.stderr.decode())
            self.assertEqual(snapshot(self.base), before)

    def test_v06_interruption_is_listed_and_undone(self) -> None:
        path = self.write()
        before = snapshot(self.base)
        with pause(self.cli, self.root, *self.arguments(path), at=f"after:link:articles/{S}/{ORIGINAL}") as process:
            result = process.kill()
        self.assertEqual(result.returncode, -signal.SIGKILL)
        self.assertEqual((self.folder() / ORIGINAL).read_bytes(), DRAFT)
        self.run_cli("progress", "active", code=11)
        found = self.run_cli("recover", readonly=True)
        self.assertTrue(found["pending"])
        self.assertIn(f"articles/{S}/{ORIGINAL}", found["paths"])
        self.assertEqual(found["conflicts"], [])
        self.run_cli("recover", "--apply")
        self.assertEqual(snapshot(self.base), before)
        self.bring(path)
        self.assertEqual(self.run_cli("progress", "active", readonly=True)["active_count"], 1)


class DuplicateTests(ImportCase):
    def test_v09_same_draft_in_progress(self) -> None:
        path = self.write()
        self.bring(path)
        states = ("created", "brief_done", "research_done", "outline_done", "draft_done", "review_passed")
        for state, stage in zip(states, (*STAGES, None)):
            with self.subTest(state=state):
                self.assertIn(f"status: {state}", self.header())
                self.bring(path, slug=T, code=9)
                self.assertIn(S, self.message)
                self.bring(self.write("renamed.md"), slug=T, code=9)
                self.assertIn(S, self.message)
                pending = self.root / "inbox/pending/x.md"
                pending.write_bytes(DRAFT)
                self.new("--from-inbox", "x", slug=T, code=9)
                self.assertIn(S, self.message)
                self.assertTrue(pending.exists())
                self.assertFalse((self.root / "inbox/done/x.md").exists())
            if stage:
                self.submit(stage, S)
        self.bring(self.write("draft.md", DRAFT + b"!"), slug=f"{T}-edited")

        prepared = self.prepare("discuss", S, "--action", "abort")
        self.run_cli("abort", "discuss", "--slug", S,
                     data={"version": prepared["version"], "confirmed": True, "reason": "换一种方式"})
        self.bring(self.write(), "from_scratch", slug=T)
        archived = self.root / "articles/archived" / S
        self.assertEqual((archived / ORIGINAL).read_bytes(), DRAFT)
        self.assertIn(f"original_sha256: {digest(DRAFT)}", (archived / "ARTICLE.md").read_text(encoding="utf-8"))
        self.assertIn(f"original_sha256: {digest(DRAFT)}", self.header(T))
        self.new("--from-inbox", "x", slug=f"{T}-idea", code=9)
        self.assertIn(T, self.message)

    def test_v09_pending_file_cannot_become_two_articles(self) -> None:
        pending = self.root / "inbox/pending/y.md"
        pending.write_bytes(DRAFT)
        self.bring(pending)
        self.new("--from-inbox", "y", slug=T, code=9)
        self.assertIn(S, self.message)

    def test_v09_converted_note_cannot_be_imported(self) -> None:
        (self.root / "inbox/pending/y.md").write_bytes(DRAFT)
        self.new("--from-inbox", "y")
        self.bring("inbox/done/y.md", slug=T, code=9)


if __name__ == "__main__":
    unittest.main()
