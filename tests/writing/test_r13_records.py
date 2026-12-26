"""R13、R14 的 V27、V28。项目记录与实现一致，基线的测试标识全部保留。"""

from __future__ import annotations

import re
import unittest

from test_r02_scope import ROOT, baseline
from test_r06_docs import read, rows
from test_r09_docs import DocumentCase
import test_r11_records as earlier
from test_r11_records import BLOCK, RECORDS, current

BASE = "2d010709fd867ddb30913841043d1a7d88ae1b1d"
FILES = ("szw_core/drafting.py", "szw_core/polish.py", "szw-write/references/drafting.md", "szw-write/references/polish.md")
DECISIONS = ("drafting", "partial-body", "draft-history", "handoff-intent")
# 写稿发送范围须写明的七处。
SCOPES = ("distribution/README.md", "README.md", "specs/tech-stack.md", "study/fan.md", "CLAUDE.md", "AGENTS.md",
          "work/HANDOFF.md")
ENGLISH = ("README.md", "CLAUDE.md", "AGENTS.md")


class RecordTests(DocumentCase):
    def test_v27_decisions_and_runtime_files_are_recorded(self) -> None:
        index = read(ROOT / "specs/adr/README.md")
        for anchor in DECISIONS:
            self.check(index, f'<a id="{anchor}"></a>[ADR-20261226-{anchor}](ADR-20261226-{anchor}.md)')
        listed = read(ROOT / "distribution/install.py")
        for name in FILES:
            with self.subTest(name=name):
                self.assertIn(f"\n{name}\n", listed)
                self.assertTrue((ROOT / "skills/write" / name).is_file())

    def test_v27_states_are_counted_with_drafting(self) -> None:
        # 路线图只看现行的边界说明，已通过单元的验收描述是历史。
        edges = read(ROOT / "specs/roadmap.md").partition("### 容易遗漏的边界")[2].partition("\n## ")[0]
        for name, text in (*((name, current(name)) for name in RECORDS), ("specs/roadmap.md", edges)):
            for phrase in ("11 种", "11 态", "11 个状态", "9 个活动态", "七态", "七种", "先写全文", "仅改已有节"):
                with self.subTest(file=name, phrase=phrase):
                    self.assertNotIn(phrase, text)
        self.check(read(ROOT / "study/fan.md"), "12 种文章状态", "10 个活动态", "| `drafting` |")
        self.check(read(ROOT / "specs/tech-stack.md"), "12 种状态", "outline_done → drafting → draft_done")
        self.check(current("work/HANDOFF.md"), "10 个活动态", "`drafting`")
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.check(read(ROOT / name), "`outline_done` → `drafting` → `draft_done`")

    def test_v27_fields_and_views_are_described(self) -> None:
        for name in ("study/fan.md", "specs/tech-stack.md", "work/HANDOFF.md"):
            with self.subTest(file=name):
                self.check(current(name), "`partial: true`", "`bridges`", "progress history", "`check`", "快照")
        for name in ENGLISH:
            with self.subTest(file=name):
                self.check(read(ROOT / name), "`partial: true`", "`bridges`", "progress history", "`check`")

    def test_v27_writing_scope_is_stated_in_seven_places(self) -> None:
        for name in SCOPES:
            text = current(name)
            with self.subTest(file=name):
                if name in ENGLISH:
                    lines = [line for line in text.splitlines() if "reader payoff" in line and "promise" in line]
                    self.assertTrue(any("mode" in line for line in lines), name)
                    self.assertRegex(text, r"before the first (call|handoff)")
                else:
                    lines = [line for line in text.splitlines() if "承诺" in line and "读者收获" in line and "方式" in line]
                    self.assertTrue(lines, name)
                    self.assertTrue(re.search(r"升级后[^\n]*第一次交接前", text), name)

    def test_v27_limits_are_stated(self) -> None:
        note = current("work/HANDOFF.md").partition("## 0. R13、R14 ")[2].partition("\n## ")[0]
        self.check(note, "状态以验收记录和路线图为准", "须另装", "快照不自动清理", "中文数字不比", "Codex 和 Antigravity 未做对话层实测",
                   "换机器", "以 9 停下", "升级后第一次交接前", "R15", "R16", "R17", "R19", "须另行决定")
        self.assertNotRegex(note, r"R1[34][^。\n]*(已通过|验收通过)")
        self.check(read(ROOT / "distribution/README.md"), "另装")
        for name in ("README.md", "tests/writing/differences.md"):
            self.check(read(ROOT / name), "R17", "R19")

    def test_v27_remaining_parts_move_to_later_units(self) -> None:
        for name in (*RECORDS, "specs/roadmap.md"):
            with self.subTest(file=name):
                self.assertNotRegex(current(name), r"R13、R14、R17）|R13, R14, R17\)|逐字保留（R13、R14）|verbatim \(R13, R14\)")
        for name in ("study/fan.md", "specs/tech-stack.md", "specs/mission.md", "work/HANDOFF.md",
                     "tests/writing/differences.md", "tests/writing/README.md"):
            with self.subTest(file=name):
                self.check(current(name), "（R17）", "（R19）", "须另行决定")
        for name in ENGLISH:
            with self.subTest(file=name):
                self.check(read(ROOT / name), "(R17)", "(R19)", "its own decision" if name != "README.md" else "separate decision")

    def test_v27_guides_match_outside_the_shared_block(self) -> None:
        guides = {name: read(ROOT / name) for name in ("CLAUDE.md", "AGENTS.md")}
        for marker in ("`partial: true`", "progress history", "reader payoff"):
            with self.subTest(marker=marker):
                first, second = (next(line for line in BLOCK.sub("", text).splitlines() if marker in line)
                                 for text in guides.values())
                self.assertEqual(first, second)
        for name, text in guides.items():
            self.assertEqual(BLOCK.search(text)[0], BLOCK.search(baseline("show", f"{BASE}:{name}").decode())[0])

    def test_v27_the_roadmap_edges_are_current(self) -> None:
        line = next(line for line in read(ROOT / "specs/roadmap.md").splitlines() if line.startswith("- **R13、R14、R17，导入稿。**"))
        self.check(line, "R13、R14 的代码", "adr/README.md#partial-body", "R17", "R19", "须另行决定")


class BaselineTests(DocumentCase):
    names = earlier.SuiteTests.names

    def test_v28_every_earlier_test_is_still_there(self) -> None:
        names = baseline("ls-tree", "--name-only", f"{BASE}:tests/writing").decode().split()
        before = self.names({name: baseline("show", f"{BASE}:tests/writing/{name}").decode()
                             for name in names if re.fullmatch(r"test_\w+\.py", name)})
        now = self.names({path.name: read(path) for path in (ROOT / "tests/writing").glob("test_*.py")})
        self.assertEqual(before - now, set())
        self.assertEqual(len(before), 624)


if __name__ == "__main__":
    unittest.main()
