"""R12 V21、V22。项目记录与实现一致，基线的测试标识全部保留。"""

from __future__ import annotations

import re
import unittest

from test_r02_scope import ROOT, baseline
from test_r06_docs import read, rows
from test_r09_docs import DocumentCase
import test_r11_records as earlier
from test_r11_records import RECORDS, current

BASE = "ae0bbdd87eaa03bf6e999eac6cc0bba4aa0016fe"
FILES = ("szw_core/outline.py", "szw-outline/references/imported-draft.md")


class RecordTests(DocumentCase):
    def test_v21_remaining_parts_start_after_this_batch(self) -> None:
        for name in (*RECORDS, "specs/roadmap.md"):
            with self.subTest(file=name):
                self.assertNotRegex(current(name), r"R12–R14|R12, R13\b|S 编号（R12|R12、R13 把范围")
        for name in ("study/fan.md", "specs/tech-stack.md", "specs/mission.md", "work/HANDOFF.md",
                     "tests/writing/differences.md", "tests/writing/README.md"):
            self.check(current(name), "（R13、R14、R17）", "逐字保留（R13、R14）", "须另行决定")

    def test_v21_handoff_note_opens_with_this_batch(self) -> None:
        note = read(ROOT / "work/HANDOFF.md").partition("## 0. R12 ")[2].partition("\n## ")[0]
        self.check(note, "状态以验收记录和路线图为准", "`local_sections`", "`Original`", "`artifacts.research_sources`",
                   "`outline.py`", "`references/imported-draft.md`", "须另装", "R15", "Codex 和 Antigravity 未做对话层实测",
                   "升级后第一次交接前", "停用的节号")

    def test_v21_runtime_files_and_decisions_are_recorded(self) -> None:
        listed = read(ROOT / "distribution/install.py")
        for name in FILES:
            self.assertIn(f"\n{name}\n", listed)
            self.assertTrue((ROOT / "skills/write" / name).is_file())
        index = read(ROOT / "specs/adr/README.md")
        for anchor in ("outline-fields", "outline-visual", "outline-original", "handoff-sections"):
            self.check(index, f'<a id="{anchor}"></a>[ADR-20261223-{anchor}](ADR-20261223-{anchor}.md)')

    def test_v21_guides_state_the_outline_contract(self) -> None:
        lines = [next(line for line in read(ROOT / name).splitlines() if "`Reader question`" in line)
                 for name in ("CLAUDE.md", "AGENTS.md")]
        self.assertEqual(lines[0], lines[1])
        self.check(lines[0], "`Counterargument`", "`Reader payoff`", "`C1 | source | location`", "`Visual`", "already have 04")
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.check(read(ROOT / name), "`local_sections`", "covers its subheadings", "R13, R14, R17")

    def test_v21_outgoing_material_is_described_everywhere(self) -> None:
        for stage in ("写稿", "审稿"):
            row, = rows(read(ROOT / "distribution/README.md"), stage)
            self.check(row, "读者问题、出处和图位", "不发保留的节")
        for line in (line for line in read(ROOT / "specs/tech-stack.md").splitlines() if re.match(r"\| `(write|review)` ", line)):
            self.check(line, "读者问题、出处和图位", "不发保留的节")
        self.check(read(ROOT / "study/fan.md"), "`local_sections`")
        notice, = [line for line in read(ROOT / "distribution/README.md").splitlines() if "升级后" in line and "第一次交接前" in line]
        self.check(notice, "02 的诊断", "03 的读者问题、出处和图位")
        self.check(read(ROOT / "README.md"), "`local_sections`", "reader questions, sources and figure notes")

    def test_v21_figures_are_still_planned(self) -> None:
        """大纲只标图位，不能让记录看起来像已能制图。"""
        self.check(read(ROOT / "README.md"), "illustrations")
        self.check(read(ROOT / "skills/write/szw-outline/SKILL.md"), "制图仍在规划中")


class BaselineTests(DocumentCase):
    names = earlier.SuiteTests.names

    def test_v22_every_earlier_test_is_still_there(self) -> None:
        names = baseline("ls-tree", "--name-only", f"{BASE}:tests/writing").decode().split()
        before = self.names({name: baseline("show", f"{BASE}:tests/writing/{name}").decode()
                             for name in names if re.fullmatch(r"test_\w+\.py", name)})
        now = self.names({path.name: read(path) for path in (ROOT / "tests/writing").glob("test_*.py")})
        self.assertEqual(before - now, set())
        self.assertEqual(len(before), 557)


if __name__ == "__main__":
    unittest.main()
