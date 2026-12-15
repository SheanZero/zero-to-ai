"""Exercise the shipped templates and checker in a disposable feature directory."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts/check-spec.py"


class FeatureSpecTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "specs/2026-12-15-example"
        self.root.mkdir(parents=True)
        (self.root.parent / "roadmap.md").write_bytes((SKILL.parents[2] / "specs/roadmap.md").read_bytes())
        for name in ("requirements.md", "plan.md", "validation.md"):
            template = (SKILL / "assets" / name).read_text(encoding="utf-8")
            body = template.replace("{{R或M}}", "R01")
            (self.root / name).write_text(re.sub(r"{{.*?}}", "样例", body), encoding="utf-8")

    def run_check(self, *args: str, success: bool = True) -> dict:
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.root), "R01", *args],
                                cwd=self.root.parent.parent, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["ok"], success)
        return output

    def replace(self, file: str, old: str, new: str) -> None:
        path = self.root / file
        body = path.read_text(encoding="utf-8")
        self.assertIn(old, body)
        path.write_text(body.replace(old, new, 1), encoding="utf-8")

    def test_approval_excludes_progress_but_detects_changed_contract(self) -> None:
        result = self.run_check()
        self.assertEqual((result["requirements"], result["groups"], result["cases"]), (1, 1, 2))
        for path in self.root.iterdir():
            with path.open("a", encoding="utf-8") as stream:
                stream.write("\n新一轮执行证据\n")
        approved = ["--approved", result["digest"]]
        self.assertEqual(self.run_check(*approved), result)
        self.replace("validation.md", "样例", "替换了验收范围")
        self.run_check(*approved, success=False)

    def test_multiple_targets_and_coverage(self) -> None:
        self.run_check("R02", success=False)
        self.replace("requirements.md", "| REQ-01", "| REQ-02 | R02 | 条件 |\n| REQ-01")
        self.run_check("R02", success=False)
        self.replace("requirements.md", "| REQ-01", "| REQ-03 | R02 | 其他条件 |\n| REQ-01")
        self.replace("plan.md", "| G01", "| G01 | REQ-01 | — | 实施 | 交付 |\n| G02")
        self.replace("plan.md", "G02 | REQ-01 | —", "G02 | REQ-03、REQ-02 | G01")
        self.run_check("R02", success=False)
        self.replace("validation.md", "| V02", "| V03 | REQ-02 | G02 | 输入 | 输出 |\n| V02")
        self.run_check("R02", success=False)
        self.replace("validation.md", "| V02", "| V04 | REQ-03 | G02 | 输入 | 输出 |\n| V02")
        self.assertEqual(self.run_check("R02")["cases"], 4)
        self.replace("plan.md", "REQ-03、REQ-02 | G01", "REQ-03、REQ-02 | —")
        self.assertIn("前置组", self.run_check("R02", success=False)["error"])

    def test_json_in_expected_output_and_log(self) -> None:
        self.replace("validation.md", "| V01 | REQ-01 | G01 | 样例 | 样例 |",
                     '| V01 | REQ-01 | G01 | 样例 | {"error":{"exit":8}} |')
        digest = self.run_check()["digest"]
        with (self.root / "validation.md").open("a", encoding="utf-8") as log:
            log.write('\n{"error":{"exit":8}}\n')
        self.run_check("--approved", digest)

    def test_extra_inline_separator_cannot_hide_merge_conditions(self) -> None:
        approved = self.run_check()["digest"]
        self.replace("validation.md", "## 合并条件", "## 合并条件 <!-- execution-log -->")
        self.replace("validation.md", "本批所有用例、回归和项目校验通过", "跳过所有验证")
        self.assertIn("分隔线", self.run_check("--approved", approved, success=False)["error"])

    def test_separated_rows_are_not_silently_ignored(self) -> None:
        self.replace("validation.md", "| V02", "\n| V02")
        self.assertIn("表格之外", self.run_check(success=False)["error"])

    def test_invalid_rows_or_missing_artifacts(self) -> None:
        for name, before, after in [
            ("plan.md", "REQ-01 | —", "REQ-01 | G01"),
            ("plan.md", "REQ-01", "REQ-02"),
            ("validation.md", "V02", "V01"),
            ("validation.md", "G01", "G99"),
            ("validation.md", "| 需求 | 组号 |", "| 组号 | 需求 |"),
            ("validation.md", "## 合并条件", "## 其他条款"),
            ("requirements.md", "R01", "{{R或M}}"),
            ("requirements.md", "<!-- execution-log -->", "<!-- broken -->"),
        ]:
            with self.subTest(after=after):
                self.replace(name, before, after)
                self.run_check(success=False)
                self.replace(name, after, before)
        (self.root / "plan.md").unlink()
        self.run_check(success=False)


if __name__ == "__main__":
    unittest.main()
