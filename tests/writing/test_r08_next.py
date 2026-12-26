"""R08 V03–V07。文章目录优先于排序，三种查询定位一致，润色和审稿建议可直接执行。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

from r06_flow import ColumnCase
from r07_flow import STATE
from r08_flow import (CACHE, CURRENT, RESTORE, SITUATIONS, VISIT, WRITABLE, NavigationCase, advise, dialogue)

A = "2026-12-river"
B = "2026-12-bridge"
NEXT = ("help", "--next")
ACTIONS = ("slug", "status", "next_action")
INTENTS = ("continue", "polish", "review")
COMPLETED = "| Slug | Completed at | Disposition | Platforms |\n|---|---|---|---|\n"


class SelectionTests(NavigationCase):
    def ask(self, *args: str, cwd: Path | None = None, **options) -> dict:
        return self.run_cli(*NEXT, *args, cwd=cwd, readonly=True, **options)

    def pair(self) -> None:
        """A 待审稿，B 待返修并排在首位。"""
        self.reach("draft_done", A)
        self.reach("review_failed", B)

    def assert_refused(self, cwd: Path) -> None:
        """目录对应的稿件不可用时与 progress article 同样拒绝，不改推其他稿件。"""
        self.ask(cwd=cwd, code=9)
        message = self.message
        self.run_cli("progress", "article", cwd=cwd, code=9)
        self.assertEqual(message, self.message)
        self.assertNotIn(B, message)

    def test_v03_directory_comes_before_ranking(self) -> None:
        self.pair()
        nested = self.folder(A) / "notes/images"
        nested.mkdir(parents=True)
        named = {slug: self.ask("--slug", slug) for slug in (A, B)}
        for slug, result in named.items():
            self.assertEqual((result["slug"], result["selected_by"]), (slug, "slug"))
        for cwd in (self.root, self.root / "articles", self.root / "inbox"):
            with self.subTest(cwd=cwd):
                self.assertEqual(self.ask(cwd=cwd), {**named[B], "selected_by": "ranking"})
        for cwd in (self.folder(A), nested):
            with self.subTest(cwd=cwd):
                self.assertEqual(self.ask(cwd=cwd), {**named[A], "selected_by": "directory"})
                self.assertEqual(self.ask("--slug", B, cwd=cwd), named[B])
        active = self.run_cli("progress", "active", cwd=self.folder(A), readonly=True)
        self.assertNotIn("selected_by", json.dumps(active))
        self.assertEqual({**active["global_recommendation"], "selected_by": "slug"}, named[B])

    def test_v03_damaged_neighbour_does_not_block_the_directory(self) -> None:
        self.pair()
        path = self.file(B, "write")
        path.write_bytes(path.read_bytes() + b"\n```\n")
        self.ask(code=9)
        self.assertIn(B, self.message)
        result = self.ask(cwd=self.folder(A))
        self.assertEqual((result["slug"], result["selected_by"]), (A, "directory"))

    def test_v03_import_reports_its_original(self) -> None:
        self.reach("created", A, imported=True)
        self.reach("review_failed", B)
        for intact in (True, False):
            with self.subTest(intact=intact):
                result = self.ask(cwd=self.folder(A))
                self.assertEqual({**self.ask("--slug", A), "selected_by": "directory"}, result)
                self.assertEqual(result["article"]["original"]["intact"], intact)
                self.assertNotIn("content", result["article"]["original"])
                self.assertNotIn("我走了四十分钟", json.dumps(result, ensure_ascii=False))
            self.damage(A)

    def test_v04_unusable_directory_is_refused(self) -> None:
        self.reach("review_failed", B)
        self.reach("review_passed", A)
        self.swap(f"articles/{A}/ARTICLE.md", "\nstatus: review_passed\n", "\nstatus: completed\n")
        row = next(line for line in self.text(STATE).splitlines() if line.startswith(f"| {A} |"))
        self.swap(STATE, row + "\n", "")
        self.swap(STATE, COMPLETED, f"{COMPLETED}| {A} | 2026-12-20 | published | blog |\n")
        self.assertEqual(self.run_cli("progress", "completed")["completed_count"], 1)
        gone = "2026-12-gone"
        self.new(slug=gone, title="弃稿")
        version = self.prepare("discuss", gone, "--action", "abort")["version"]
        self.run_cli("abort", "discuss", "--slug", gone,
                     data={"version": version, "confirmed": True, "reason": "暂不写"})
        for name in ("2026-12-unknown", "Bad_Name", "quick"):
            (self.root / "articles" / name).mkdir(exist_ok=True)
        for name in ("2026-12-unknown", A, "archived", f"archived/{gone}", "Bad_Name", "quick"):
            with self.subTest(directory=name):
                self.assert_refused(self.root / "articles" / name)
        self.assertEqual((self.ask()["slug"], self.ask()["selected_by"]), (B, "ranking"))

    def test_v04_empty_column(self) -> None:
        self.assertEqual(self.ask(), {"slug": None, "next_action": "/szw-new-article",
                                      "selected_by": "ranking"})
        self.assertIsNone(self.run_cli("progress", "active", readonly=True)["global_recommendation"])

    def test_v04_pause_record_does_not_steer(self) -> None:
        self.reach("paused", A)
        self.reach("review_failed", B)
        record = json.dumps({"slug": A, "paused_from": "draft_done"})
        (self.root / ".zero/.continue-here").write_text(record, encoding="utf-8")
        self.assertEqual(self.run_cli("progress", "article", readonly=True)["slug"], A)
        result = self.ask()
        self.assertEqual((result["slug"], result["selected_by"]), (B, "ranking"))
        result = self.ask(cwd=self.folder(A))
        self.assertEqual((result["slug"], result["status"], result["selected_by"]), (A, "paused", "directory"))
        self.assertIn("计划中", result["next_action"])
        self.assertNotIn("/szw-", result["next_action"])


class AdviceTests(NavigationCase):
    def test_v05_queries_agree_in_every_writable_status(self) -> None:
        slugs = {status: f"2026-12-{status.replace('_', '-')}" for status in WRITABLE}
        for status, slug in slugs.items():
            self.reach(status, slug)
        for status, slug in slugs.items():
            commands = (NEXT, ("progress", "article"), ("prepare", CURRENT[status]))
            results = [self.run_cli(*command, *where, cwd=cwd, readonly=True) for command in commands
                       for where, cwd in (((), self.folder(slug)), (("--slug", slug), self.root))]
            with self.subTest(status=status):
                self.assertEqual((results[0]["slug"], results[0]["status"]), (slug, status))
                for result in results[1:]:
                    self.assertEqual([result[key] for key in ACTIONS], [results[0][key] for key in ACTIONS])

    def follow(self, advice: str, slug: str) -> bool:
        """建议含命令时运行对应的准备。没有命令时返回 False。"""
        stage = re.fullmatch(rf"/szw-(\w+) {slug}(?: (S\d+))?(?: --mode polish)?", advice)
        if stage:
            section = ("--section", stage[2]) if stage[2] else ()
            self.prepare(stage[1], slug, *section)
        elif advice.startswith("prepare "):
            self.run_cli(*advice.split(), readonly=True)
        else:
            self.assertNotIn("/szw-", advice)
            return False
        return True

    def test_v06_advice_can_be_followed(self) -> None:
        silent = {"paused": INTENTS, "published": INTENTS, "original-damaged": INTENTS,
                  "review-passed": ("continue", "review")}
        for item, detail in self.situations():
            brief = self.run_cli(*NEXT, "--slug", item.slug, readonly=True)
            for intent in INTENTS:
                with self.subTest(situation=item.slug, intent=intent):
                    advice = advise(intent, detail, item.section)
                    self.assertEqual(advice, item.expected(intent))
                    self.assertEqual(advise(intent, detail), advise(intent, brief))
                    self.assertEqual(self.follow(advice, item.slug), intent not in silent.get(item.slug, ()))
            if item.slug == "repaired":
                self.assertEqual((detail["status"], detail["stale"]), ("draft_done", ["review"]))
        for stage in ("write", "review"):
            self.prepare(stage, "original-damaged", code=9)
            self.assertIn("还原", self.message)
        self.restore("original-damaged")
        detail = self.detail("original-damaged")
        for intent, stage in (("polish", "write"), ("review", "review")):
            self.assertTrue(self.follow(advise(intent, detail), "original-damaged"))
            self.prepare(stage, "original-damaged")

    def test_v06_covers_every_active_status(self) -> None:
        self.assertEqual({item.start for item in SITUATIONS}, {*WRITABLE, "paused", "published"})
        self.assertEqual(len({item.slug for item in SITUATIONS}), len(SITUATIONS))
        self.assertIn(RESTORE, {item.expected("review") for item in SITUATIONS})

    def test_v07_two_active_articles_need_a_choice(self) -> None:
        self.reach("draft_done", A)
        self.reach("created", B)
        self.run_cli("progress", "article", code=9)
        for token in (A, B, f"稿件 {A}", f"稿件 {B}", "draft_done", "created"):
            self.assertIn(token, self.message)


class DialogueColumnTests(ColumnCase):
    """对话验收的合成专栏。正文须与标题相符，返修意见须指向真实句子。"""

    def expected(self) -> list[dict]:
        return [{"slug": CACHE.slug, "title": "缓存复测", "status": "review_failed",
                 "next_action": f"/szw-write {CACHE.slug} S2 --mode polish"},
                {"slug": VISIT.slug, "title": "第一次预约要带什么", "status": "draft_done",
                 "next_action": f"/szw-review {VISIT.slug}"}]

    def test_dialogue_column_matches_its_titles(self) -> None:
        self.assertEqual(dialogue(self.run_cli), self.expected())
        texts = [text for article in (VISIT, CACHE) for text in article.texts.values()]
        self.assertEqual(len(set(texts)), 9)
        for text in texts:
            self.assertNotRegex(text, r"\r|[ \t]\n|[^\n]  |\n\n\n")
        for article, word in ((VISIT, "预约"), (CACHE, "缓存")):
            self.assertTrue(article.texts["write"].startswith(f"# {article.title}\n"))
            detail = self.run_cli("progress", "article", "--slug", article.slug, readonly=True)
            self.assertEqual((detail["changed"], detail["stale"]), ({}, []))
            for stage in ("discuss", "write"):
                self.assertIn(word, article.texts[stage])
            for path in (self.root / "articles" / article.slug).iterdir():
                self.assertNotIn(b"\r", path.read_bytes(), path)
            self.assertEqual(list(detail["artifacts"]["claims"]), detail["artifacts"]["research_claims"])
            self.assertEqual({sid: item["title"] for sid, item in detail["artifacts"]["outline"].items()},
                             {sid: item["title"] for sid, item in detail["artifacts"]["draft"].items()})
        quote = re.search("原句「(.+?)」", CACHE.texts["review"])[1]
        self.assertIn(quote, detail["artifacts"]["draft"]["S2"]["content"])
        self.assertEqual(detail["artifacts"]["repair_section"], "S2")

    def test_command_line_accepts_an_installed_project(self) -> None:
        project = self.empty("project")
        installed = project / ".claude/skills"
        installed.parent.mkdir()
        self.install.rename(installed)
        script = Path(__file__).with_name("r08_flow.py")
        result = subprocess.run([sys.executable, "-B", script, "--installed", installed, "--target", project],
                                capture_output=True, timeout=60)
        self.assertEqual((result.returncode, result.stderr), (0, b""), result)
        self.assertEqual(json.loads(result.stdout), {"root": str(project), "articles": self.expected()})


if __name__ == "__main__":
    unittest.main()
