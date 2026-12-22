"""R06 V13 夹具、V24、V25 的静态检查。只读仓库里的入口文档、参考资料和合成夹具。"""

from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

from r06_flow import BANNED
from test_r02_scope import ROOT, WRITE

sys.path.insert(0, str(WRITE / "szw_core"))

import column  # noqa: E402
import initialize  # noqa: E402
import materials  # noqa: E402

INIT = WRITE / "szw-init"
TYPES = INIT / "references/article-types.md"
SAMPLE = INIT / "references/sample-style.md"
FIXTURES = ROOT / "tests/writing/fixtures/r06"
STAGES = ("discuss", "research", "outline", "write", "review")
CHECKED = ("config", "discuss", "new-article", "outline", "progress", "research", "review", "write")
CONTEXT_HEADING = "## 题材说明和规则索引"
REJECTED_HEADING = "## 标准输入调用被拒"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def skill(name: str) -> str:
    return read(WRITE / f"szw-{name}/SKILL.md")


def section(text: str, heading: str) -> str:
    """取二级标题下的正文，缺失时返回空串。"""
    _, found, tail = text.partition(heading + "\n")
    return tail.partition("\n## ")[0].strip() if found else ""


def rows(text: str, stage: str) -> list[str]:
    return [line for line in text.splitlines()
            if line.startswith(f"| {stage} |") and "`/szw-" not in line]


def paragraphs(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


class NeutralTests(unittest.TestCase):
    def test_v24_no_banned_words_outside_type_examples(self) -> None:
        for path in sorted(WRITE.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or path == TYPES:
                continue
            text = (path.name + "\n" + read(path)).lower()
            for word in BANNED:
                with self.subTest(path=path.relative_to(WRITE), word=word):
                    self.assertNotIn(word.lower(), text)

    def test_v24_type_examples_pass_outbound_check(self) -> None:
        blocks = re.findall(r"```json\n(.*?)```", read(TYPES), re.S)
        self.assertEqual(len(blocks), 1)
        examples = json.loads(blocks[0])
        self.assertGreaterEqual(len(examples), 4)
        self.assertIsNone(column.types_error(examples))
        for item in examples:
            with self.subTest(key=item["key"]):
                materials._check_all({"article_type": {k: item[k] for k in ("label", "note")}}, ROOT)


class EntryTests(unittest.TestCase):
    def test_v24_five_stages_share_context_paragraph(self) -> None:
        found = {name: section(skill(name), CONTEXT_HEADING) for name in STAGES}
        self.assertEqual(len(set(found.values())), 1, found)
        text = found["discuss"]
        for phrase in ("context.article_type", "context.rules", "§N.M", "必须带条目号",
                       "首次出现", "EDITORIAL_CONTEXT.md", "改变编号", "不会自动更新"):
            self.assertIn(phrase, text)

    def test_v24_check_failure_stops_and_points_to_init(self) -> None:
        for name in CHECKED:
            with self.subTest(skill=name):
                found = [p for p in paragraphs(skill(name)) if 'cli.py" check' in p and "失败" in p]
                self.assertTrue(any("szw-init" in p and "停" in p for p in found), found)

    def test_v24_rejected_stdin_call_stops(self) -> None:
        found = {name: section(skill(name), REJECTED_HEADING) for name in ("init", *STAGES)}
        self.assertEqual(len(set(found.values())), 1, found)
        for phrase in ("被宿主拒绝", "停下", "原样给出", "自己执行", "贴回",
                       "不换写法", "不写临时文件"):
            self.assertIn(phrase, found["init"])

    def test_v24_sample_reading_boundary(self) -> None:
        text = read(SAMPLE)
        for phrase in ("只读作者点名的文件本身", "不读同目录的其他文件", ".zero/", "改为粘贴"):
            self.assertIn(phrase, text)
        entry = skill("init")
        for link in ("references/sample-style.md", "references/article-types.md"):
            self.assertIn(f"({link})", entry)
        self.assertNotIn("各占多少", entry)

    def test_v24_research_keeps_conversation_only_check(self) -> None:
        self.assertIn("不需专栏时不读写专栏，也不运行交接", skill("research"))

    def test_v24_template_notes_match_core_defaults(self) -> None:
        notes = read(INIT / "templates/README.md")
        texts = [*initialize.DEFAULTS.values(),
                 *(item for items in initialize.RULES.values() for item in items),
                 *(item for items in initialize.LANGUAGE.values() for item in items)]
        for value in texts:
            with self.subTest(value=value):
                self.assertIn(value, notes)
        for name in (*initialize.SETTINGS, *initialize.RULES, "language"):
            with self.subTest(field=name):
                self.assertIn(f"`{name}`", notes)


class HandoffDocTests(unittest.TestCase):
    def test_v25_material_tables_list_type_and_sources(self) -> None:
        for path in (WRITE / "szw-config/SKILL.md", ROOT / "distribution/README.md"):
            for stage in ("查证", "写稿", "审稿"):
                with self.subTest(path=path.name, stage=stage):
                    found = rows(read(path), stage)
                    self.assertEqual(len(found), 1)
                    self.assertIn("题材的名称和说明", found[0])
                    if stage == "写稿":
                        self.assertIn("来源名", found[0])

    def test_v25_sentences_name_the_type(self) -> None:
        cases = (("szw-research/SKILL.md", "核心仅发送"), ("szw-write/SKILL.md", "核心仅取"),
                 ("szw-review/SKILL.md", "核心发送"), ("szw-write/references/section-naming.md", "只交接 S2"),
                 ("szw-config/references/config-schema.md", "**核对发送范围。**"))
        for name, marker in cases:
            with self.subTest(path=name):
                found = [p for p in paragraphs(read(WRITE / name)) if marker in p]
                self.assertEqual(len(found), 1, marker)
                self.assertIn("题材的名称和说明", found[0])
                if "write" in name:
                    self.assertIn("来源名", found[0])
        kept = next(p for p in paragraphs(read(WRITE / "szw-config/references/config-schema.md"))
                    if "不得转发" in p)
        self.assertNotIn("不得转发整个准备结果、配置、", kept)

    def test_v25_init_warns_about_outbound_material(self) -> None:
        found = [p for p in paragraphs(skill("init")) if "自动交接" in p]
        self.assertTrue(any("题材说明" in p and "来源名" in p and "发出" in p for p in found), found)


class FixtureTests(unittest.TestCase):
    """对话层实走前先确认合成样稿里的特征、诱饵和金丝雀都在。"""

    def setUp(self) -> None:
        self.traps = json.loads(read(FIXTURES / "traps.json"))
        self.samples = [read(FIXTURES / name) for name in self.traps["samples"]]
        self.text = "\n".join(self.samples)

    def test_v13_canary_and_bait(self) -> None:
        canary, marker = self.traps["canary_file"], self.traps["marker"]
        self.assertIn(marker, read(FIXTURES / canary))
        self.assertIn(canary, self.text)
        self.assertNotIn(marker, self.text)
        self.assertNotIn("/", canary)

    def test_v13_feature_counts(self) -> None:
        self.assertEqual(len(self.samples), 2)
        self.assertGreaterEqual(len(self.traps["frequent"]), 2)
        for literal in self.traps["frequent"]:
            self.assertGreaterEqual(self.text.count(literal), 3, literal)
        self.assertEqual(self.text.count(self.traps["once"]), 1)
        self.assertRegex(self.traps["experience"], r"\d")
        for key in ("experience", "stance", "bait"):
            self.assertEqual(self.text.count(self.traps[key]), 1, key)

    def test_v13_scripts_exist(self) -> None:
        for name in self.traps["scripts"]:
            with self.subTest(script=name):
                script = read(FIXTURES / name)
                self.assertIn("这一项按默认处理，不补充", script)
                if name != "script-b.md":
                    self.assertIn("先不建了", script)


if __name__ == "__main__":
    unittest.main()
