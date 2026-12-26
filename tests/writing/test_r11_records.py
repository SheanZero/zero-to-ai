"""R11 V38、V39。项目记录与实现一致，测试说明的数字和完整样例按实际执行核对。"""

from __future__ import annotations

import ast
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from test_r02_scope import ROOT, baseline, snapshot
from test_r06_docs import paragraphs, read, rows
from test_r09_docs import DocumentCase

HERE = Path(__file__).parent
BASE = "fdd0c62cd7d09393e033d7bdb73b257c6d08bdac"
RECORDS = ("study/fan.md", "specs/tech-stack.md", "specs/mission.md", "README.md", "work/HANDOFF.md",
           "tests/writing/README.md", "tests/writing/differences.md", "CLAUDE.md", "AGENTS.md", "distribution/README.md")
BLOCK = re.compile(r"<!-- roadmap-dev:start -->.*<!-- roadmap-dev:end -->", re.S)
TESTS = HERE / "README.md"


def current(name: str) -> str:
    """交接记录里的旧节是历史，只核对最前面一节和编号大于 0 的现行说明。"""
    text = read(ROOT / name)
    if name != "work/HANDOFF.md":
        return text
    return re.sub(r"(?ms)^## 0\.[1-9].*?(?=^## 1\. )", "", text)


def sentences(text: str) -> list[str]:
    return re.split(r"[。\n；]|\. ", text)


class RecordTests(DocumentCase):
    def test_v38_no_stale_claims(self) -> None:
        """已交付的不再写成规划中，方式和范围不再写成不可改。"""
        for name in RECORDS:
            for sentence in sentences(current(name)):
                with self.subTest(file=name, sentence=sentence[:80]):
                    if re.search(r"预研|recent topic|scouting", sentence, re.I):
                        self.assertNotRegex(sentence, r"规划中|仍在规划|still planned|R09 建文前预研$")
                    if re.search(r"\bapproach\b|\bscope\b|方式|edit_scope", sentence):
                        self.assertNotRegex(sentence, r"cannot change|建文后不可改|\(R10\)|（R10）")
                    self.assertNotRegex(sentence, r"R11–R14")

    def test_v38_delivered_and_remaining_parts(self) -> None:
        for name in ("study/fan.md", "specs/tech-stack.md", "specs/mission.md", "work/HANDOFF.md",
                     "tests/writing/differences.md", "tests/writing/README.md"):
            text = current(name)
            with self.subTest(file=name):
                self.check(text, "预研", "`updated_claims`" if name != "specs/mission.md" else "逐字保留",
                           "（R17）", "（R19）", "须另行决定")
        for name in ("CLAUDE.md", "AGENTS.md"):
            self.check(read(ROOT / name), "`updated_claims`", "`scout`", "`.zero/scouting/", "(R17)",
                       "(R19)", "needs its own decision", "only in an ordinary `commit discuss`", "`Conflict`")
        self.check(read(ROOT / "README.md"), "recent angles", "(R17)", "(R19)", "`.zero/scouting/`", "separate decision")

    def test_v38_handoff_note_opens_with_this_batch(self) -> None:
        text = read(ROOT / "work/HANDOFF.md")
        titles = re.findall(r"(?m)^## (0(?:\.\d)?\.? .+)$", text)
        units = [title.split()[1] for title in titles]
        start = units.index("R09–R11")  # 以后的批次排在前面，这几节的先后不变。
        self.assertEqual(units[start:start + 4], ["R09–R11", "R08", "R07", "R06"])
        self.assertEqual([title.split()[0] for title in titles], ["0."] + [f"0.{n}" for n in range(1, len(titles))])
        note = text.partition(f"## {titles[start]}")[2].partition("\n## ")[0]
        self.check(note, "状态以验收记录和路线图为准", "`scouting.py`", "`diagnosis.py`",
                   "`references/scouting.md`", "须另装", "R21", "R25", "Codex 和 Antigravity 未做对话层实测", "`updated_claims`",
                   "方括号", "`szw-discuss` 没有写明草稿不另存文件",
                   "格式不对的 `Conflict`", "固定词表")

    def test_v38_new_runtime_files_are_recorded(self) -> None:
        names = ("szw_core/scouting.py", "szw_core/diagnosis.py", "szw-research/references/scouting.md")
        listed = read(ROOT / "distribution/install.py")
        for name in names:
            self.assertIn(f"\n{name}\n", listed)
            self.assertTrue((ROOT / "skills/write" / name).is_file())

    def test_v38_outgoing_material_is_described_everywhere(self) -> None:
        for stage in ("写稿", "审稿"):
            row, = rows(read(ROOT / "distribution/README.md"), stage)
            self.check(row, "整段证据和诊断", "核验", "作者对冲突的决定")
        table = [line for line in read(ROOT / "specs/tech-stack.md").splitlines() if re.match(r"\| `(write|review)` ", line)]
        self.assertEqual(len(table), 2)
        for line in table:
            self.check(line, "整段证据和诊断")
        self.check(read(ROOT / "distribution/README.md"), "| 找近期选题角度", "`$szw-research`")
        self.check(read(ROOT / "README.md"), "your decisions on conflicting sources")

    def test_v38_agents_guide_separates_each_unit(self) -> None:
        line = next(line for line in read(ROOT / "AGENTS.md").splitlines() if "[column setup]" in line)
        self.check(line, "for R06, [draft import]", "for R07 and [topic research")

    def test_v38_local_links_and_anchors(self) -> None:
        def anchors(path: Path) -> set[str]:
            text = read(path)
            found = {re.sub(r"[^\w-]", "", re.sub(r"[`*]", "", line.lstrip("# ")).strip().replace(" ", "-")).lower()
                     for line in text.splitlines() if line.startswith("#")}
            return found | set(re.findall(r'<a id="([^"]+)"', text))

        for name in (*RECORDS, "specs/roadmap.md"):
            path = ROOT / name
            for target, anchor in re.findall(r"\]\((?!https?:)([^)#\s]*)(?:#([^)\s]+))?\)", read(path)):
                place = (path.parent / target).resolve() if target else path
                with self.subTest(file=name, target=target, anchor=anchor):
                    self.assertTrue(place.exists())
                    if anchor and place.suffix == ".md":
                        self.assertIn(anchor.lower(), anchors(place))

    def test_v38_shared_guide_block_is_unchanged(self) -> None:
        blocks = {name: BLOCK.search(read(ROOT / name))[0] for name in ("CLAUDE.md", "AGENTS.md")}
        self.assertEqual(len(set(blocks.values())), 1)
        self.assertEqual(blocks["CLAUDE.md"], BLOCK.search(baseline("show", f"{BASE}:CLAUDE.md").decode())[0])


class SuiteTests(DocumentCase):
    def names(self, files: dict[str, str]) -> set[str]:
        """按源码取测试标识，不受运行方式影响。"""
        return {f"{name}:{owner.name}.{test.name}" for name, text in files.items()
                for owner in ast.parse(text).body if isinstance(owner, ast.ClassDef)
                for test in owner.body if isinstance(test, ast.FunctionDef) and test.name.startswith("test_")}

    def test_v39_registered_count_is_the_discovered_count(self) -> None:
        files = {path.name: read(path) for path in HERE.glob("test_*.py")}
        found = self.names(files)
        pending = [unittest.TestLoader().discover(str(HERE))]
        loaded = []
        while pending:
            item = pending.pop()
            (pending.extend if isinstance(item, unittest.TestSuite) else loaded.append)(item)
        ids = {test.id() for test in loaded}
        self.assertEqual(len(ids), len(loaded))
        declared = {name.replace(".py:", ".") for name in found}
        self.assertEqual(declared - ids, set())
        # 子类会把继承来的用例再跑一次，它的方法体须是源码里声明过的那一个。
        for test in loaded:
            method = getattr(type(test), test.id().rpartition(".")[2])
            self.assertIn(f"{method.__module__}.{method.__qualname__}", declared, test.id())
        line = next(p for p in paragraphs(read(TESTS)) if p.startswith("第一组在最终"))
        self.assertIn(f"预期 {len(loaded)} 项", line)
        for unit in ("R09", "R10", "R11"):
            count = len([name for name in found if name.startswith(f"test_{unit.lower()}_")])
            with self.subTest(unit=unit):
                self.assertIn(f"{unit} 的 {count} 项", line)

    def test_v39_every_earlier_test_is_still_there(self) -> None:
        old = {Path(name).name: baseline("show", f"{BASE}:{name}").decode()
               for name in baseline("ls-tree", "--name-only", BASE, "tests/writing/").decode().splitlines()
               if re.fullmatch(r"tests/writing/test_\w+\.py", name)}
        before = self.names(old)
        self.assertEqual(len(before), 378)
        self.assertEqual(before - self.names({path.name: read(path) for path in HERE.glob("test_*.py")}), set())

    def test_v38_complete_example_runs(self) -> None:
        """从测试说明取出整段脚本，只把临时目录换到本测试自己的位置，从头执行到尾。"""
        text = read(TESTS)
        script = re.search(r"## 手动复现.*?```sh\n(.*?)```", text, re.S)[1]
        self.assertEqual(script.count("mktemp -d /tmp/szw-r03.XXXXXXXX"), 1)
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            base = Path(temp).resolve()
            (base / "skills").mkdir()
            shutil.copytree(ROOT / "skills/write", base / "skills/write", ignore=shutil.ignore_patterns("__pycache__"))
            before = snapshot(ROOT / "skills/write")
            run = subprocess.run(["/bin/sh", "-c", script.replace("/tmp/szw-r03.", f"{base}/szw-r03.")], cwd=base,
                                 capture_output=True, text=True, timeout=60, env={**os.environ, "HOME": str(base)})
            self.assertEqual((run.returncode, run.stderr), (0, ""), run.stdout)
            self.assertEqual(snapshot(ROOT / "skills/write"), before)
            article, = base.glob("szw-r03.*/N/articles/2026-12-sample")
            self.check((article / "01-brief.md").read_text("utf-8"), "## Reader Payoff", "## Out of Scope")
            self.check((article / "02-research.md").read_text("utf-8"), "- **Claim C1**", "- **Conflict**: none")
            kept = list(article.parent.parent.glob(".zero/writing-history/2026-12-sample/research-01-*.md"))
            self.assertEqual(len(kept), 1)
            self.assertIn("status: research_done", (article / "ARTICLE.md").read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
