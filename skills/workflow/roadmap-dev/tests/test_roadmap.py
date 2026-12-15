"""Exercise both CLI modes against disposable copies of the actual Markdown."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "roadmap.py"
ROADMAP = Path("specs/roadmap.md")
TODO = Path("TODO.md")
SOURCES = Path("reference/sources.json")


class RoadmapTest(unittest.TestCase):
    def setUp(self) -> None:
        fixture = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        (self.root / "specs").mkdir()
        (self.root / "work").mkdir()
        (self.root / "reference").mkdir()
        (self.root / SOURCES).write_bytes((ROOT / SOURCES).read_bytes())
        self.progress(0)

    def progress(self, units: int, milestones: int = 0) -> None:
        """Reset current timestamps, then simulate acceptance through Rn and Mm."""
        ranges = [(1, 5), (6, 12), (13, 20), (21, 27)]
        times = {f"R{i:02}": f"2026-12-15 10:{i:02}" for i in range(1, units + 1)}
        for i, (_, end) in enumerate(ranges[:milestones], 1):
            times[f"M{i}"] = f"2026-12-15 10:{end + 1:02}"

        text = (ROOT / ROADMAP).read_text(encoding="utf-8").split("\n## 复审记录")[0]
        rows = []
        for line in text.splitlines():
            if match := re.match(r"^\| ([RM]\d+) \|", line):
                key = match[1]
                stamp = "—"
                if key in times:
                    path = f"../work/{key}.md"
                    (self.root / "specs" / path).write_text(f"{key} 验收通过", encoding="utf-8")
                    stamp = (f"[{times[key]}]({path})" if key.endswith("1")
                             else f"{times[key]} `{path}`")
                line = f"| {key} | {stamp} |" + line.split("|", 3)[3]
            rows.append(line)
        (self.root / ROADMAP).write_text("\n".join(rows) + "\n## 复审记录\n", encoding="utf-8")

        rows = []
        for line in (ROOT / TODO).read_text(encoding="utf-8").splitlines():
            if match := re.match(r"^\| \[(M\d)\]", line):
                key = match[1]
                start, end = ranges[int(key[1]) - 1]
                done = max(0, min(units, end) - start + 1)
                cells = line.split("|")
                cells[2], cells[5] = f" {times.get(key, '—')} ", f" {done}/{end - start + 1} "
                line = "|".join(cells)
            elif match := re.match(r"^- \[.\] \*\*(W\d+)\*\* · ", line):
                key = match[1]
                links = line.split(f'<a id="{key.lower()}">')[0].rsplit(" · ", 1)[1].strip()
                ids = re.findall(r"\[([RM]\d+)\]", links)
                done = [k for k in ids if k in times]
                pending = [k for k in ids if k not in times]
                stamp = "—" if pending else max(times[k] for k in ids)
                line = f"- [{' ' if pending else 'x'}] **{key}** · {stamp} · {links}　<a id=\"{key.lower()}\"></a>示例。"
                if done and pending:
                    line += f"已通过 {'、'.join(done)}，待 {'、'.join(pending)}。"
            elif re.match(r"^- \[.\] \*\*", line):
                needed = re.findall(r"R\d+", line.partition("。")[0]) + ["M3"]
                line = ("- [x]" if all(k in times for k in needed) else "- [ ]") + line[5:]
            rows.append(line)
        (self.root / TODO).write_text("\n".join(rows), encoding="utf-8")

    def replace(self, path: Path, old: str, new: str) -> None:
        file = self.root / path
        text = file.read_text(encoding="utf-8")
        self.assertIn(old, text)
        file.write_text(text.replace(old, new, 1), encoding="utf-8")

    def cli(self, code: int, *args: str) -> dict:
        def snapshot() -> dict:
            return {p: p.read_bytes() for p in self.root.rglob("*") if not p.is_symlink() and p.is_file()}

        before = snapshot()
        proc = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.root,
                              capture_output=True, text=True)
        self.assertEqual(snapshot(), before)
        self.assertEqual(proc.stderr, "")
        self.assertEqual(proc.returncode, code, proc.stdout)
        data = json.loads(proc.stdout)
        self.assertEqual(data["ok"], code == 0)
        self.assertEqual(bool(data["errors"]), code != 0)
        return data

    def test_selection_and_dependencies(self) -> None:
        result = self.cli(0, "inspect", "R02", "R01", "R02")
        self.assertEqual(result["selected"], ["R02", "R01"])
        self.assertEqual(result["groups"], [["R01"], ["R02"]])
        self.assertEqual(result["targets"]["R02"]["todos"], ["W02", "W03"])
        self.assertIn("baoyu-article-illustrator", result["targets"]["R01"]["reference_skills"])
        result = self.cli(1, "inspect", "M1", "R05", "R04")
        self.assertEqual(result["groups"], [["R04", "R05"], ["M1"]])
        self.assertEqual(result["blocked_by"], {"R04": ["R03"], "R05": ["R03"]})
        self.assertEqual(result["missing"], ["R01", "R02", "R03"])
        milestone = self.cli(1, "inspect", "M3")["targets"]["M3"]
        self.assertEqual(milestone["title"], "长文完整交付")
        self.assertIn("复核 W15–W20", milestone["acceptance"])

    def test_invalid_cli_and_files(self) -> None:
        for args in [(), ("inspect",), ("inspect", "R01", "W01"), ("inspect", "R1"),
                     ("inspect", "R28"), ("inspect", "M5"), ("audit", "R02")]:
            with self.subTest(args=args):
                self.cli(2, *args)
        (self.root / TODO).unlink()
        self.cli(3, "audit")

    def test_actual_eligibility_and_history(self) -> None:
        self.progress(5)
        self.replace(ROADMAP, "## 复审记录", "## 复审记录\n| M1 | 2026-12-14 18:00 | 原时间 |")
        resumed = self.cli(0, "inspect", "R05")
        self.assertEqual(resumed["groups"], [])
        self.assertEqual(resumed["eligible_milestones"], ["M1"])
        self.assertEqual(resumed["projected_milestones"], ["M1"])
        for args in [("audit",), ("inspect", "R01", "M1")]:
            result = self.cli(0, *args)
            self.assertEqual(result["eligible_milestones"], ["M1"])
        self.assertEqual(result["already_passed"], ["R01"])
        self.assertEqual(result["targets"]["R01"]["evidence"], "../work/R01.md")
        self.assertEqual(result["groups"], [["M1"]])
        self.progress(5, 1)
        self.assertEqual(self.cli(0, "audit")["eligible_milestones"], [])
        self.assertEqual(self.cli(0, "inspect", "R05")["projected_milestones"], [])

    def test_batch_projects_milestones_without_selecting_them(self) -> None:
        self.progress(3)
        self.assertEqual(self.cli(0, "inspect", "R04")["projected_milestones"], [])
        result = self.cli(0, "inspect", "R04", "R05")
        self.assertEqual(result["eligible_milestones"], [])
        self.assertEqual(result["projected_milestones"], ["M1"])
        self.assertEqual(result["selected"], ["R04", "R05"])
        self.assertEqual(result["groups"], [["R04", "R05"]])
        self.assertNotIn("M1", result["targets"])

    def test_partial_and_complete_ledgers(self) -> None:
        for units, milestones in [(0, 0), (9, 1), (11, 1), (14, 2), (15, 2),
                                  (20, 3), (22, 3), (27, 4)]:
            with self.subTest(units=units):
                self.progress(units, milestones)
                result = self.cli(0, "audit")
                self.assertEqual((result["todos"], result["reference_checks"]), (29, 6))
                self.assertEqual(result["review_required"], [])
                self.assertEqual(len(result["passed"]), units + milestones)
        self.replace(TODO, "- [x] **W29**", "- [ ] **W29**")
        self.cli(3, "audit")

    def test_milestone_and_evidence_consistency(self) -> None:
        self.progress(5, 1)
        self.replace(ROADMAP, "10:02 `../work/R02.md`", "10:02（[验收](../work/R02.md)）")
        self.assertEqual(self.cli(0, "inspect", "R02")["targets"]["R02"]["evidence"], "../work/R02.md")
        self.replace(TODO, "2026-12-15 10:06", "2026-12-15 10:07")
        self.cli(3, "audit")
        self.progress(0)
        self.replace(ROADMAP, "[R04](#r04)、[R05](#r05)", "[R04](#r04)")
        self.assertIn("R05", self.cli(3, "inspect", "M1")["errors"][0])

    def test_local_evidence_must_be_nonempty_and_confined(self) -> None:
        self.progress(5, 1)
        (self.root / "work/M1.md").write_bytes(b"")
        self.assertIn("M1", self.cli(3, "audit")["errors"][0])
        self.progress(5, 1)
        (self.root / "work/R02.md").unlink()
        self.assertIn("R02", self.cli(3, "audit")["errors"][0])
        (self.root / "work/escape.md").symlink_to(ROOT / ROADMAP)
        (self.root / "work/loop.md").symlink_to("loop.md")
        for path in ["../work/escape.md", "../work/loop.md", "../../outside.md", str(ROOT / ROADMAP),
                     "../work/.", "file:///etc/hosts", "../work/missing.md#log"]:
            with self.subTest(path=path):
                self.progress(1)
                self.replace(ROADMAP, "../work/R01.md", path)
                self.assertIn("R01", self.cli(3, "audit")["errors"][0])

    def test_links_and_anchors_are_reviewed_offline(self) -> None:
        (self.root / "specs/log.md").symlink_to("../work/R01.md")
        for path in ["http://example.invalid/log", "https://example.invalid", "#log",
                     "../work/R01.md#log", "log.md"]:
            with self.subTest(path=path):
                self.progress(1)
                self.replace(ROADMAP, "../work/R01.md", path)
                self.cli(0, "audit")

    def test_later_prerequisite_flags_retained_results_for_review(self) -> None:
        self.progress(5, 1)
        for path in [ROADMAP, TODO]:
            self.replace(path, "2026-12-15 10:01", "2026-12-15 11:01")
            self.replace(path, "2026-12-15 10:05", "2026-12-15 11:05")
        warnings = self.cli(0, "audit")["review_required"]
        self.assertEqual(len(warnings), 2)
        self.assertRegex(warnings[0], "M1.*R05")
        self.assertRegex(warnings[1], "R02.*R01")

    def test_source_names_must_match_r01(self) -> None:
        manifest = self.root / SOURCES
        sources = json.loads(manifest.read_text(encoding="utf-8"))
        for data in [sources[1:], sources + sources[:1], [{"name": "other"}] + sources[1:],
                     [{"name": []}] + sources[1:], {}]:
            manifest.write_text(json.dumps(data), encoding="utf-8")
            self.assertIn("sources.json", self.cli(3, "audit")["errors"][0])

    def test_drift_and_cycles(self) -> None:
        for path, old, new in [
            (ROADMAP, '<a id="r01"></a>', '<a id="r02"></a>'),
            (ROADMAP, '<a id="m1"></a>', ''),
            (ROADMAP, "[W01–W07](../TODO.md#m1)", "[W01–W07](../TODO.md#m4)"),
            (TODO, '<a id="m1"></a>', ''),
            (TODO, '<a id="w13"></a>示例。', '<a id="w13"></a>示例。已通过 R09，待 R11。'),
            (ROADMAP, "[R01](#r01) | —", "[R02](#r02) | —"),
            (ROADMAP, "[R01](#r01) | —", "[R99](#r99) | —"),
            (ROADMAP, "| R01 | —", "| R01 | 2026-02-30 09:34 `log.md`"),
            (ROADMAP, "| R01 | —", "| R01 | 2026-12-15 09:34"),
            (ROADMAP, "| R01 | —", "| R01 | 完成，未验证"),
            (TODO, "0/5", "1/5"),
            (TODO, "**W03** · — · [R02]", "**W03** · — · [R01]"),
            (TODO, "- [ ] **last30days**", "- [x] **last30days**"),
            (TODO, "R09、R10、R11、R17", "R09、R10、R11"),
            (TODO, "- [ ] **W21**", "- [x] **W21**"),
        ]:
            with self.subTest(new=new):
                self.progress(0)
                self.replace(path, old, new)
                self.cli(3, "audit")

    def test_partial_notes_and_latest_w_timestamp(self) -> None:
        self.progress(9, 1)
        self.replace(TODO, "已通过 R09，待 R11。", "")
        self.cli(3, "audit")
        self.progress(11, 1)
        self.replace(TODO, '<a id="w13"></a>示例。', '<a id="w13"></a>示例。已通过 R09，待 R11。')
        self.assertIn("W13", self.cli(3, "audit")["errors"][0])
        self.progress(15, 2)
        self.replace(TODO, "**W15** · 2026-12-15 10:15", "**W15** · 2026-12-15 10:14")
        self.cli(3, "audit")


if __name__ == "__main__":
    unittest.main()
