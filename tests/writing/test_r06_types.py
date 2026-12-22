"""R06 V04–V06。建文题材、配置读写与活动文章的保护。"""

from __future__ import annotations

import json

from r06_flow import ANALYSIS, CONFIG, ESSAY, KEYS, PAIR, ColumnCase

THIRD = {"key": "review", "label": "书评", "note": "先概括全书，再谈取舍。"}


class TypeTests(ColumnCase):
    def new(self, slug: str, *options: str, code: int = 0) -> dict:
        return self.run_cli("new", "--slug", slug, *options, code=code)

    def set(self, value: object, code: int = 0) -> dict:
        raw = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        return self.run_cli("config", "set", "article_types", raw, code=code)

    def test_v04_registered_and_single_default(self) -> None:
        self.init()
        created = [(self.new("a1", "--type", "essay"), "essay")]
        self.assertEqual(self.text(".zero/STATE.md").count("| created |"), 1)
        self.root = self.empty("single")
        self.init(types=[ANALYSIS])
        created.append((self.new("b1"), "analysis"))
        self.assertEqual(self.text(".zero/STATE.md").count("| created |"), 1)
        created.append((self.new("b2", "--platforms", "blog"), "analysis"))
        self.assertEqual(self.text(".zero/STATE.md").count("| created |"), 2)
        for result, key in created:
            self.assertEqual((result["type"], result["status"]), (key, "created"))
            self.assertEqual(result["next_action"], f"/szw-discuss {result['slug']}")
        for slug in ("b1", "b2"):
            self.assertIn("\ntype: analysis\n", self.article(slug).read_text(encoding="utf-8"))

    def test_v05_missing_or_unknown_type(self) -> None:
        self.init()
        for options in ((), ("--type", "other"), ("--type", ""), *(("--type", key) for key in KEYS)):
            for platforms in ((), ("--platforms", "blog")):
                with self.subTest(options=options, platforms=platforms):
                    self.new("a1", *options, *platforms, code=4)
                    self.assertIn("analysis, essay", self.message)
        self.root = self.empty("single")
        self.init(types=[ANALYSIS])
        self.new("a1", "--type", "essay", code=4)
        self.assertIn("analysis", self.message)

    def test_v06_replace_and_reject(self) -> None:
        self.init()
        before = self.config()
        types = [THIRD, *PAIR]
        result = self.set(types)
        self.assertEqual(result, {"path": "article_types", "value": types, "changed": True,
                                  "custom": False})
        self.assertEqual(self.config(), {**before, "article_types": types})
        self.assertEqual(self.run_cli("config", "get", "article_types", readonly=True)["value"], types)
        self.assertFalse(self.set(types)["changed"])
        self.new("a1", "--type", "review")
        marker = "auto-start [section"
        for word, value in (
                ("JSON", "{"), ("JSON", '[{"key":"a","key":"b"}]'), ("article_types", []),
                ("article_types", [{**THIRD, "key": f"k{n}"} for n in range(13)]),
                ("第 2 项的 key", [THIRD, THIRD]), ("第 1 项的 key", [{**THIRD, "key": "Review"}]),
                ("第 1 项的 label", [{"key": "review", "note": "x"}]),
                ("第 2 项的 note", [THIRD, {**ESSAY, "note": "a\nb"}]),
                ("第 1 项的 note", [{**THIRD, "note": marker}]),
                ("第 1 项的 label", [{**THIRD, "label": "<x>"}]),
                ("第 1 项的 note", [{**THIRD, "note": "a\u0007b"}]),
                ("第 1 项", [{**THIRD, "more": 1}])):
            with self.subTest(value=value):
                self.set(value, code=3)
                self.assertIn("article_types", self.message)
                self.assertIn(word, self.message)
        self.run_cli("config", "set", "article_types.0", "x", code=2)
        self.run_cli("config", "reset", "article_types", code=2)

    def test_v06_active_article_protects_its_type(self) -> None:
        self.init()
        self.new("a1", "--type", "essay")
        self.new("a2", "--type", "analysis")
        self.set([ANALYSIS], code=9)
        self.assertIn("须包含", self.message)
        self.assertIn("a1", self.message)
        self.assertNotIn("a2", self.message)
        version = self.prepare("discuss", "a1", "--action", "abort")["version"]
        self.run_cli("abort", "discuss", "--slug", "a1",
                     data={"version": version, "confirmed": True, "reason": "不再写"})
        self.assertEqual(self.set([ANALYSIS])["value"], [ANALYSIS])
        self.assertEqual(self.run_cli("config", "get", "article_types")["value"], [ANALYSIS])
        self.new("a3", "--type", "essay", code=4)
        self.assertEqual(self.run_cli("progress", readonly=True)["active_count"], 1)
        (self.root / "inbox/pending/idea.md").write_bytes(b"idea")
        self.assertEqual(self.new("a3", "--from-inbox", "idea")["type"], "analysis")

    def test_v06_config_without_types_has_no_fallback(self) -> None:
        self.init()
        config = self.config()
        del config["article_types"]
        (self.root / CONFIG).write_text(json.dumps(config), encoding="utf-8")
        for args in (("config", "validate"), ("config", "show"), ("config", "set", "writing_lang", "en"),
                     ("new", "--slug", "a1", "--type", "essay"),
                     ("new", "--slug", "a1", "--type", "tech-blog", "--platforms", "blog")):
            with self.subTest(args=args):
                self.run_cli(*args, code=3)
                self.assertIn("article_types", self.message)
        self.set(PAIR)
        self.assertEqual(self.run_cli("config", "validate"), {"valid": True, "missing": []})
