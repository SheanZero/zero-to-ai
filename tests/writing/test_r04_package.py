"""R04 G01，V01/V02。隔离源码、HOME 和发行包，按已审基线独立核对 ZIP。"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

from test_r02_scope import ROOT, baseline, snapshot

BASE = "be5f7b790a06dee81cef4f5a7990c0058c8c65d3"
TEMPLATE = "szw-init/templates/.gitignore"
MODULE = "szw_core/storage.py"
HELP = "szw-help/references/commands-catalog.md"
ADRS = "szw-init/templates/adrs/"
RENAMED = {"0001-no-benchmark-dumping.md": "0001-no-data-dumping.md",
           "0002-tool-review-needs-action.md": "0002-advice-needs-action.md",
           "0003-no-anxiety-farming.md": "0003-no-fear-appeal.md"}


class PackageTests(unittest.TestCase):
    """构建和执行均在 /tmp 下，源码副本不含其他工具或第三方资料。"""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp", prefix="发行包 R04 ")
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.home = self.tmp / "临时 home"
        self.target = self.tmp / "空项目 P"
        self.home.mkdir()
        self.target.mkdir()
        self.source = self.tmp / "源码 copy"
        self.write = self.source / "skills/write"
        self.builder = self.source / "distribution/build.py"
        self.runtime = set(baseline("ls-tree", "-r", "--name-only", f"{BASE}:skills/write")
                           .decode().splitlines())
        self.runtime.update({"szw_core/handoff.py", "szw_core/materials.py", "szw_core/transport.py"})
        self.runtime.update({"szw-init/references/article-types.md", "szw-init/references/sample-style.md"})
        self.runtime.add("szw-new-article/references/draft-import.md")
        self.runtime.update({"szw_core/scouting.py", "szw-research/references/scouting.md"})
        self.runtime.add("szw_core/diagnosis.py")
        self.runtime.update({"szw_core/outline.py", "szw-outline/references/imported-draft.md"})
        self.runtime.update({"szw_core/drafting.py", "szw-write/references/drafting.md", "szw_core/polish.py"})
        self.runtime.add("szw-write/references/polish.md")
        for old, new in RENAMED.items():
            self.runtime.remove(ADRS + old)
            self.runtime.add(ADRS + new)
        paths = {"distribution/build.py", "distribution/install.py", "distribution/README.md", "LICENSE"}
        for name in paths | {"skills/write/" + path for path in self.runtime}:
            target = self.source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def command(self, *args: str | Path, code: int = 0) -> dict:
        before = snapshot(self.tmp) if code else None
        run = subprocess.run([sys.executable, "-B", *args], cwd=self.tmp, capture_output=True,
                             env={"HOME": str(self.home), "PYTHONNOUSERSITE": "1"}, timeout=15)
        self.assertEqual(run.returncode, code, run)
        if code:
            self.assertEqual(run.stdout, b"")
            self.assertIn("请", run.stderr.decode())
            if isinstance(args[0], Path) and args[0].name == "install.py":
                self.assertIn(os.fsencode(args[0].parent), run.stderr)
            self.assertNotIn(b"Traceback", run.stderr)
            self.assertEqual(snapshot(self.tmp), before)
            return {}
        self.assertEqual(run.stderr, b"")
        return json.loads(run.stdout)

    def build(self, name: str, version: str = "1.0.0", code: int = 0) -> Path:
        path = self.tmp / (name + ".zip")
        result = self.command(self.builder, "--version", version, "--output", path, code=code)
        if not code:
            self.assertEqual(result, {"version": version, "output": str(path),
                                      "runtime_files": len(self.runtime),
                                      "sha256": sha256(path.read_bytes()).hexdigest()})
        return path

    def extract(self, archive: Path) -> Path:
        root = archive.with_suffix("")
        with zipfile.ZipFile(archive) as package:
            package.extractall(root)
        return root

    def test_v01_only_reviewed_files_reproducible_and_offline(self) -> None:
        pristine = self.build("clean")
        for name in (".env", "szw_core/__pycache__/cli.pyc", "szw-review/notes.md",
                     "szw-init/templates/.zero/recovery/backup", "szw-help/scripts/cli.py",
                     "szw_core/scripts/storage.py", "szw-config/key.pem"):
            path = self.write / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"FAKE_PRIVATE_DATA")
        before = snapshot(self.source)
        archive = self.build("带空格 A")
        self.assertEqual(snapshot(self.source), before)
        self.assertEqual(archive.read_bytes(), pristine.read_bytes())
        with zipfile.ZipFile(archive) as package:
            self.assertCountEqual(package.namelist(),
                                  [*self.runtime, "README.md", "LICENSE", "manifest.json", "install.py"])
            self.assertEqual(sum(path.endswith("/SKILL.md") for path in self.runtime), 10)
            self.assertTrue(all(stat.S_ISREG(i.external_attr >> 16) for i in package.infolist()))
            self.assertEqual(package.read("LICENSE"), (ROOT / "LICENSE").read_bytes())
            self.assertEqual(package.read("README.md"), (ROOT / "distribution/README.md").read_bytes())
            for name in self.runtime:
                self.assertEqual(package.read(name), (self.write / name).read_bytes(), name)
            manifest = json.loads(package.read("manifest.json"))
            self.assertEqual(manifest["version"], "1.0.0")
            for key, paths in (("files", self.runtime), ("package", {"install.py", "LICENSE", "README.md"})):
                self.assertEqual(manifest[key], {n: sha256(package.read(n)).hexdigest() for n in paths})

        root = self.extract(archive)
        self.source.rename(self.tmp / "已移开")
        before = snapshot(self.tmp)
        probe = """import json, runpy, sys
from pathlib import Path
def offline(event, args):
    if event.startswith("socket."):
        raise AssertionError(event)
sys.addaudithook(offline)
root = Path(sys.argv[1])
manifest, files = runpy.run_path(str(root / "install.py"))["read_release"](root)
print(json.dumps({"version": manifest.version, "files": sorted(files)}))
"""
        self.assertEqual(self.command("-c", probe, root),
                         {"version": "1.0.0", "files": sorted(self.runtime)})
        self.assertEqual(snapshot(self.tmp), before)

    def test_v02_missing_or_linked_sources_never_produce_zip(self) -> None:
        for name in (TEMPLATE, MODULE, "szw-init/templates/adrs", "szw-help/SKILL.md"):
            with self.subTest(path=name):
                path = self.write / name
                saved = path.rename(self.tmp / "原件")
                self.assertFalse(self.build("missing", code=9).exists())
                path.symlink_to(saved)
                self.assertFalse(self.build("linked", code=9).exists())
                path.unlink()
                saved.rename(path)
        self.assertFalse(self.build("bad version", "../1", code=9).exists())
        occupied = self.tmp / "existing.zip"
        occupied.write_bytes(b"owner")
        self.build("existing", code=11)

    def test_v02_invalid_package_stops_before_target_or_core(self) -> None:
        with (self.write / HELP).open("ab") as output:
            output.write(b"\nRelease B\n")
        original = self.extract(self.build("发行 B", version="1.0.1"))
        marker = self.tmp / "executed"
        sentinel = f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
        for case in ("missing", "changed", "extra", "empty directory", "link", "linked parent",
                     "hardlink", "case", "module", "shadow", "missing from both", "changed both",
                     "duplicate", "other root", "version", "manifest link", "installer", "license"):
            with self.subTest(case=case), tempfile.TemporaryDirectory(dir=self.tmp) as tmp:
                root = Path(tmp) / "损坏 B"
                shutil.copytree(original, root)
                entry = root / "szw-help/SKILL.md"
                manifest = root / "manifest.json"
                data = json.loads(manifest.read_bytes())
                if case == "missing":
                    (root / MODULE).unlink()
                elif case == "changed":
                    (root / TEMPLATE).write_bytes(b"changed")
                elif case == "extra":
                    (root / "szw_core/extra.py").touch()
                elif case == "empty directory":
                    (root / ".hidden").mkdir()
                elif case == "link":
                    entry.unlink()
                    entry.symlink_to(original / entry.relative_to(root))
                elif case == "linked parent":
                    directory = root / "szw-init/templates"
                    saved = directory.rename(Path(tmp) / "templates")
                    directory.symlink_to(saved)
                elif case == "hardlink":
                    os.link(entry, Path(tmp) / "indirect")
                elif case == "case":
                    entry.rename(entry.with_name("skill.md"))
                elif case in ("module", "shadow"):
                    path = "szw_core/cli.py" if case == "module" else "json.py"
                    (root / path).write_text(sentinel, encoding="utf-8")
                elif case == "duplicate":
                    manifest.write_bytes(manifest.read_bytes().replace(b"{", b'{"files":{},', 1))
                elif case == "manifest link":
                    manifest.unlink()
                    manifest.symlink_to(original / "manifest.json")
                elif case in ("installer", "license"):
                    with (root / ("install.py" if case == "installer" else "LICENSE")).open("ab") as stream:
                        stream.write(b"\n# changed\n")
                else:
                    if case == "missing from both":
                        (root / MODULE).unlink()
                        del data["files"][MODULE]
                    elif case == "changed both":
                        (root / MODULE).write_text(sentinel, encoding="utf-8")
                        data["files"][MODULE] = sha256(sentinel.encode()).hexdigest()
                    elif case == "other root":
                        data["files"]["../notes"] = "0" * 64
                    elif case == "version":
                        data["version"] = "1.0.2"
                    manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                self.command(root / "install.py", "install", "--project", self.target,
                             "--host", "codex", code=9)
                self.assertFalse(marker.exists())
