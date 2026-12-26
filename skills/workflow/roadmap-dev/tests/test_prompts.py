"""Check that review prompts are reproducible, independent and tied to valid specs."""

from __future__ import annotations

import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]


class ReviewPromptTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.feature = Path("specs/2026-12-15-review")
        (self.root / self.feature).mkdir(parents=True)
        shutil.copy2(SKILL.parents[2] / "specs/roadmap.md", self.root / "specs")
        for folder in ("prompts", "scripts"):
            shutil.copytree(SKILL / folder, self.root / folder)
        for name in ("requirements.md", "plan.md", "validation.md"):
            text = (SKILL / "assets" / name).read_text(encoding="utf-8")
            filled = re.sub(r"{{.*?}}", "样例", text.replace("{{R或M}}", "R01"))
            (self.root / self.feature / name).write_text(filled, encoding="utf-8")

    def render(self, role: str, *options: str, success: bool = True) -> str:
        proc = subprocess.run([sys.executable, "-B", "scripts/review-prompt.py", role,
                               str(self.feature), "R01", *options], cwd=self.root,
                              capture_output=True, text=True)
        if success:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("{{", proc.stdout)
            self.assertIn(str(self.root / self.feature), proc.stdout)
        else:
            self.assertNotEqual(proc.returncode, 0)
            self.assertFalse(proc.stdout)
        return proc.stdout

    @staticmethod
    def versions(prompt: str) -> tuple[str, str]:
        return (re.search(r"`([a-f0-9]{12})`", prompt)[1],
                re.search(r"--approved ([a-f0-9]{64})", prompt)[1])

    def test_roles_and_recheck_are_separate(self) -> None:
        a = self.render("consistency")
        b = self.render("feasibility")
        self.assertIn("A01", a)
        self.assertNotIn("B01", a)
        self.assertIn("B01", b)
        self.assertNotIn("A01", b)
        self.assertEqual(self.versions(a)[1], self.versions(b)[1])
        self.assertNotIn("## 修复复核", a)
        again = self.render("consistency", "--recheck", "--goal", "确认上轮阻断项已关闭", "--round", "2/3")
        self.assertIn("## 修复复核", again)
        self.assertIn("第 2/3 轮", again)
        self.assertIn("确认上轮阻断项已关闭", again)
        self.assertIn("范围外提示", again)
        self.assertNotEqual(self.versions(a)[0], self.versions(again)[0])

    def test_first_review_is_a_single_exhaustive_pass(self) -> None:
        for role in ("consistency", "feasibility"):
            prompt = self.render(role)
            self.assertIn("默认只有这一轮审阅", prompt)
            self.assertIn("不只报第一处", prompt)
        self.assertIn("审阅方式为", (SKILL / "assets/requirements.md").read_text(encoding="utf-8"))

    def test_execution_and_acceptance_are_the_users_choice(self) -> None:
        template = (SKILL / "assets/requirements.md").read_text(encoding="utf-8")
        self.assertIn("执行方式为", template)
        self.assertIn("验收节点为", template)
        interview = (SKILL / "references/interview.md").read_text(encoding="utf-8")
        for phrase in ("当前代理完成", "分批委派", "模型建议", "完成后统一验收一次", "建议的验收次数和节点"):
            self.assertIn(phrase, interview)
        delivery = (SKILL / "references/delivery.md").read_text(encoding="utf-8")
        self.assertIn("默认统一验收一次", delivery)
        self.assertNotIn("每个可验收单元", delivery)
        self.assertNotIn("循环至全部通过", delivery)

    def test_questions_carry_a_stage_an_open_type_and_a_level(self) -> None:
        interview = (SKILL / "references/interview.md").read_text(encoding="utf-8")
        labels = interview.split("## 问题标注\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("`[阶段·类型][级别] Qn 问题`", labels)
        for name in ("定位", "需求", "实施", "验收", "裁决", "交付", "关键", "重要", "一般"):
            self.assertIn(f"| {name} |", labels)
        self.assertIn("默认类型", labels)
        self.assertIn("自拟", labels)
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`[阶段·类型][级别]`", skill)
        self.assertIn("references/interview.md#问题标注", skill)

    def test_recheck_needs_a_goal_and_a_round_within_the_limit(self) -> None:
        self.render("consistency", "--recheck", success=False)
        self.render("consistency", "--recheck", "--goal", "确认已关闭", success=False)
        self.render("consistency", "--recheck", "--round", "2/3", success=False)
        for bad in ("1/3", "4/3", "2", "2/x", "0/0"):
            self.render("feasibility", "--recheck", "--goal", "确认已关闭", "--round", bad, success=False)
        for bad in ("", "  ", "两行\n目标", "含 {{占位}}"):
            self.render("feasibility", "--recheck", "--goal", bad, "--round", "2/2", success=False)
        self.render("feasibility", "--goal", "确认已关闭", "--round", "2/2", success=False)
        self.render("feasibility", "--recheck", "--goal", "确认已关闭", "--round", "3/3")

    def test_version_changes_only_with_the_corresponding_inputs(self) -> None:
        a = self.versions(self.render("consistency"))
        b = self.render("feasibility")
        with (self.root / "prompts/consistency.md").open("a", encoding="utf-8") as f:
            f.write("\n再核对一个边界。\n")
        new = self.versions(self.render("consistency"))
        self.assertEqual(b, self.render("feasibility"))
        self.assertNotEqual(a[0], new[0])
        self.assertEqual(a[1], new[1])
        path = self.root / self.feature / "requirements.md"
        path.write_text(path.read_text(encoding="utf-8").replace("样例", "新范围"), encoding="utf-8")
        edited = self.versions(self.render("consistency"))
        self.assertEqual(new[0], edited[0])
        self.assertNotEqual(new[1], edited[1])

    def test_invalid_input_never_yields_dispatchable_text(self) -> None:
        with (self.root / "prompts/consistency.md").open("a", encoding="utf-8") as f:
            f.write("\n{{未知变量}}\n")
        self.render("consistency", success=False)
        (self.root / self.feature / "plan.md").unlink()
        self.render("feasibility", success=False)


if __name__ == "__main__":
    unittest.main()
