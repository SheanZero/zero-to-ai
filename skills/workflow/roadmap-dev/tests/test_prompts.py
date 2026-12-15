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
        again = self.render("consistency", "--recheck")
        self.assertIn("## 修复复核", again)
        self.assertNotEqual(self.versions(a)[0], self.versions(again)[0])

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
