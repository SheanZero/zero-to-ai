"""R03 G04 · V10。纯解析、提交前分节替换及一次性专栏的受保护读取。"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

CORE = Path(__file__).resolve().parents[2] / "skills" / "write" / "szw_core"
sys.path.insert(0, str(CORE))
try:
    from artifacts import FILES, headings, parse_artifacts, read_artifacts, replace_section
    from common import Problem
finally:
    sys.path.pop(0)

SLUG = "2026-12-sample"
BRIEF = """# 讨论
## Supporting Claims
> - 不是主张
```md
## Supporting Claims
- 示例
```
- 甲
  多行论点
  - 补充
- 乙
## Evidence Needed
- 不分配 C 编号
"""
RESEARCH = """## §1 Evidence Cards
### C2 — 乙
### C1 — 甲
## §2 Claim Diagnosis
### C1 + C2 — 合并核对
> ### C9 — 引用
- **High-Risk Claims**: C2
"""
OUTLINE = """## §1 Thesis Map
#### S4 · C1
#### S9 · C2
## §2 Section Slices
### §2. 先讲乙
- **Core claim**：
  C2 +
  C1
- **Evidence needed**：报告
  C语言也有例外。
  > - **Core claim**：C8
### 普通标题
   ~~~~md
### §2. 假节
- **Core claim**：C9
~~~
### §9. 仍在围栏内
~~~~~
### §1. 再讲甲
- **Core claim**: C1
## §3 Decision Log
"""
PREFIX = "# 标题\r\n\r\n## 引言\n原件 \t\n> ## §2. 引用\r\n\r\n"
MIDDLE = "## §2. 乙\r\n内容\r\n````md\n## §2. 示例\n```\n## §8. 示例\n````\r\n\r\n"
SUFFIX = "## 附记\n请保留。\n    ## §9. 缩进代码\r\n## §1. 甲\n正文\t  "
DRAFT = PREFIX + MIDDLE + SUFFIX
REVIEW = """#### L2 · LOW · `style` · `S1`
#### I1 · 🔴 HIGH · `fact` · `S2 §3 paragraph 2`
> #### I1 · HIGH · `fact` · `S9`
~~~
#### I1 · HIGH · `fact` · `S9`
~~~
#### M1 · MEDIUM · `claim` · `overall`
"""
SAMPLE = {"discuss": BRIEF, "research": RESEARCH, "outline": OUTLINE,
          "write": DRAFT, "review": REVIEW}


class ArtifactTests(unittest.TestCase):
    """同一原文固定 C/S 关系。编号、内容和顺序各自比较。"""

    def test_v10_read_all(self) -> None:
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp).resolve()
            (root / ".zero").mkdir()
            (root / ".zero/FORMAT").write_bytes(b"2\n")
            (root / ".zero/szw-config.json").write_bytes(b"{}")
            directory = root / "articles" / SLUG
            directory.mkdir(parents=True)
            for stage, text in SAMPLE.items():
                (directory / FILES[stage]).write_bytes(text.encode())

            def snapshot() -> dict:
                return {p: p.read_bytes() if p.is_file() else None for p in root.rglob("*")}

            before = snapshot()
            report = read_artifacts(root, SLUG)
            self.assertEqual(snapshot(), before)
            self.assertEqual(report, parse_artifacts(SAMPLE))
            self.assertEqual(json.loads(json.dumps(report))["files"], SAMPLE)

        self.assertEqual(report["claims"], {"C1": "甲\n多行论点\n- 补充", "C2": "乙"})
        self.assertEqual(report["research_claims"], ["C2", "C1"])
        self.assertEqual(list(report["outline"]), ["S2", "S1"])
        self.assertEqual(report["outline"]["S2"], {
            "title": "先讲乙", "claims": ["C2", "C1"], "question": None, "sources": [], "counter": None,
            "payoff": None, "visuals": [], "original": [], "part": None})
        self.assertEqual(report["outline"]["S1"]["claims"], ["C1"])
        self.assertEqual(list(report["draft"]), ["S2", "S1"])
        self.assertEqual(report["draft"]["S2"]["content"], MIDDLE)
        self.assertEqual([i["section"] for i in report["issues"]], ["S1", "S2", None])
        self.assertEqual(report["repair_section"], "S2")
        self.assertEqual(report["errors"], {})

    def test_v10_subsets_and_reordering(self) -> None:
        sample = dict(SAMPLE, research="### C2 — 乙", review="无问题")
        sample["write"] = "## §1. 甲\n内容\n" + MIDDLE
        report = parse_artifacts(sample)
        self.assertEqual(report["research_claims"], ["C2"])
        self.assertEqual(list(report["draft"]), ["S1", "S2"])
        self.assertIsNone(report["repair_section"])
        self.assertEqual(parse_artifacts({"write": "Keep this draft"})["draft"], {})

    def test_v10_review_issue_structure_and_examples(self) -> None:
        examples = """### HIGH issues
本次没有 HIGH 问题。示例中的 I1 · HIGH · `fact` · `S2` 已解决。
- HIGH、MEDIUM 和 LOW 是问题级别。
分级：HIGH、MEDIUM、LOW。
### 🔴️ __High__ issues
- 无 HIGH 遗留，S2 已复核。
| 问题级别 | 说明 |
| HIGH | 事实错误 |
> ### I1 · HIGH · `fact` · `S2`
> | I1 | HIGH | fact | S2 |
~~~
* **I1 · HIGH · `fact` · `S2`**
~~~
    - I1 · HIGH · `fact` · `S2`
- **Verdict**：review_passed
"""
        self.assertEqual(parse_artifacts({"review": examples})["issues"], [])
        for entry in ("# I1 · HIGH · `fact` · `S2`", "###### I1 · HIGH · `fact` · `S2`",
                      "+ **I1** · 🔴 **HIGH** · `fact` · `overall`",
                      "I1：HIGH：fact：S2", "1) I1 | HIGH | fact | S2",
                      "- [x] **I1** · ~~high~~ · `fact` · `S2第三段`",
                      "* [ ] I1 · [High](#high) · fact · S2",
                      "| I1 | 🔴\ufe0f __HiGh__ | fact | S2 |",
                      "- I1 · __🔴\ufe0f HiGh__ · fact · S2",
                      "Ｉ１｜ＨＩＧＨ｜ｆａｃｔ｜Ｓ２",
                      "- I-1 ⋅ High ⋅ fact ⋅ 第 2 节",
                      "- [x] I1 / HIGH / fact / S2",
                      "#### I1 · <strong>H&#73;GH</strong> · fact · §2",
                      "- I1 · H\u200bIGH · fact · S2、S3",
                      "- L2 · _low_ · style · `Overall`",
                      "1. M1 · 🟡\ufe0f Medium · claim · s2"):
            with self.subTest(entry=entry), self.assertRaisesRegex(Problem, "四级"):
                parse_artifacts({"review": entry})

    def test_v10_unknown_ambiguous_and_duplicate(self) -> None:
        for stage, before, after, reason in (
            ("discuss", "## Evidence Needed", "## Supporting Claims", "唯一"),
            ("research", "C1 + C2", "C1 + C9", "C9"),
            ("research", "Claims**: C2", "Claims**: C9", "C9"),
            ("research", "C1 — 甲", "C2 — 甲", "重复"),
            ("outline", "S4 · C1", "S4 · C9", "C9"),
            ("outline", "C2 +\n  C1", "C2 +\n  C9", "C9"),
            ("outline", "C2 +\n  C1", "C2 + C2", "重复"),
            ("outline", "C2 +\n  C1", "C2 +", "编号"),
            ("outline", "Core claim**: C1", "Core claim**: C1\n- **Core claim**: C2", "唯一"),
            ("outline", "### 普通标题", "### 普通标题\n- **Core claim**：C9", "不在编号章节"),
            ("outline", "§1. 再讲甲", "§2. 再讲甲", "S2"),
            ("write", "§1. 甲", "§2. 甲", "S2"),
            ("write", "§1. 甲", "§9. 甲", "S9"),
            ("write", "§1. 甲", "§01. 甲", "正整数"),
            ("review", "S2 §3", "S9 §3", "S9"),
            ("review", "S2 §3", "S2 S1", "不明确"),
            ("review", "S2 §3", "s2", "不明确"),
            ("review", "M1 ·", "I1 ·", "重复"),
        ):
            with self.subTest(stage=stage, after=after):
                changed = SAMPLE[stage].replace(before, after, 1)
                with self.assertRaisesRegex(Problem, reason) as caught:
                    parse_artifacts({**SAMPLE, stage: changed})
                self.assertEqual(caught.exception.code, 9)
                self.assertIn(FILES[stage], str(caught.exception))

    def test_v10_stale_files_do_not_block_upstream_repair(self) -> None:
        current = {"discuss": BRIEF.replace("- 乙\n", "")}
        report = parse_artifacts({**SAMPLE, **current}, tolerant=True)
        self.assertEqual(report["files"]["write"], DRAFT)
        self.assertEqual(set(report["errors"]), {"research", "outline", "write", "review"})
        self.assertIn("C2", report["errors"]["research"])
        self.assertIsNone(report["repair_section"])
        self.assertEqual(parse_artifacts(current)["errors"], {})

    def test_v10_replace_only_real_s2(self) -> None:
        content = "## §2. 改后\n正文\n> ## 附记\n~~~\n## §1. 示例\n~~~"
        result = replace_section(DRAFT, "S2", content)
        self.assertEqual(result.encode(), (PREFIX + content + "\r\n\r\n" + SUFFIX).encode())
        self.assertEqual(replace_section(DRAFT, "S2", MIDDLE), DRAFT)
        last = replace_section(DRAFT, "S1", "## §1. 改后\n正文")
        self.assertEqual(last, DRAFT[:DRAFT.rindex("## §1. 甲")] + "## §1. 改后\n正文")

    def test_v10_reject_invalid_replacement(self) -> None:
        for content in ("## §1. 错节\n正文", "## §2. 空节", "前言\n" + MIDDLE,
                        MIDDLE + "## §1. 多节", MIDDLE + "## 附记", MIDDLE + "~~~"):
            with self.subTest(content=content):
                with self.assertRaises(Problem) as caught:
                    replace_section(DRAFT, "S2", content)
                self.assertEqual(caught.exception.code, 5)

    def test_v10_headings(self) -> None:
        text = "> ## 假\n~~~\n## 假\n~~~\n## 已确认\n偏好\n### 细节\n# 另页\n## 候选"
        h, other = headings(text)
        self.assertEqual((h.title, other.title), ("已确认", "候选"))
        self.assertEqual(text[h.body:h.end], "偏好\n### 细节\n")
        with self.assertRaisesRegex(Problem, "围栏"):
            headings(text + "\n```")

    def test_v10_never_relax_file_checks(self) -> None:
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            root = Path(temp).resolve()
            directory = root / "articles" / SLUG
            directory.mkdir(parents=True)
            (root / ".zero").mkdir()
            (root / ".zero/szw-config.json").write_bytes(b"{}")
            (directory / "04-draft.md").symlink_to(root / ".zero/szw-config.json")
            with self.assertRaisesRegex(Problem, "FORMAT"):
                read_artifacts(root, SLUG, tolerant=True)
            (root / ".zero/FORMAT").write_bytes(b"2\n")
            with self.assertRaisesRegex(Problem, "链接"):
                read_artifacts(root, SLUG, tolerant=True)
            with self.assertRaisesRegex(Problem, "标识"):
                read_artifacts(root, "../escape", tolerant=True)
