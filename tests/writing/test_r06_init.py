"""R06 V01–V03。建栏输入、题材与平台校验，以及默认文案不预设领域。"""

from __future__ import annotations

from r06_flow import ANALYSIS, CONFIG, ESSAY, PAIR, TERMS, WRITE, ColumnCase, snapshot


class InitTests(ColumnCase):
    def test_v01_types_platforms_and_private_notes(self) -> None:
        fields = {"positioning": "比较常见做法。", "primary": "初次尝试的读者", "platforms": ["blog", "x"]}
        noted = self.empty("noted")
        note = noted / "私人笔记.md"
        note.write_bytes(b"private\r\n\xff")
        for root in (self.root, noted):
            with self.subTest(root=root.name):
                result = self.init(root=root, **fields)
                self.assertEqual((result["root"], result["format"]), (str(root), 2))
                self.assertIn("COLUMN.md", result["created"])
                config = self.config(root)
                self.assertEqual(config["article_types"], PAIR)
                self.assertEqual(config["default_platforms"], ["blog", "x"])
                column = self.text("COLUMN.md", root)
                for kind in PAIR:
                    for value in kind.values():
                        self.assertIn(value, column)
                self.assertIn("- `blog`\n- `x`\n", column)
                self.assertNotIn("wechat", column)
                self.assertIn(f"以 `{CONFIG}` 为准", column)
                self.assertIn("比较常见做法。", column)
                self.assertEqual(self.run_cli("check", cwd=root, readonly=True)["root"], str(root))
        self.assertEqual(note.read_bytes(), b"private\r\n\xff")

    def test_v01_platforms_default_to_template(self) -> None:
        self.init(types=[ESSAY])
        self.assertEqual(self.config()["default_platforms"], ["blog", "wechat"])
        self.assertIn("- `blog`\n- `wechat`\n", self.text("COLUMN.md"))

    def test_v02_invalid_input_writes_nothing(self) -> None:
        (self.root / "note.md").write_bytes(b"kept")
        many = [{**ANALYSIS, "key": f"k{n}"} for n in range(13)]
        marker = "说明 szw-init: 标记"
        cases = [
            ("article_types", None), ("article_types", []), ("article_types", many),
            ("article_types", {"key": "a"}), ("article_types", [ANALYSIS, ANALYSIS]),
            ("第 1 项", ["analysis"]),
            *(("key", [{**ANALYSIS, "key": key}]) for key in ("Upper", "a b", "-a", "", 1, "随笔")),
            *(("label", [{**ANALYSIS, "label": label}]) for label in
              ("", " ", "两\n行", marker, "<名称>", 3)),
            *(("note", [{**ANALYSIS, "note": note}]) for note in
              ("", "两\n行", marker, "a > b", "零\u200b宽")),
            ("extra", [{**ANALYSIS, "extra": "x"}]),
            ("note", [{"key": "a", "label": "甲"}]),
        ]
        for word, types in cases:
            with self.subTest(types=types):
                self.init(types=types, code=9)
                self.assertIn("article_types", self.message)
                self.assertIn(word, self.message)
        self.init(types=[ANALYSIS, {**ESSAY, "note": ""}], code=9)
        self.assertIn("第 2 项", self.message)
        for platforms in ([], ["blog", "other"], ["blog", "blog"], "blog", None, [["blog"]]):
            with self.subTest(platforms=platforms):
                self.init(platforms=platforms, code=9)
                self.assertIn("platforms", self.message)
        self.init(unknown="x", code=9)
        self.assertIn("unknown", self.message)
        self.run_cli("init", str(self.root), code=9)
        self.assertIn("article_types", self.message)
        self.assertIn("--profile", self.message)
        self.assertEqual([p.name for p in self.root.iterdir()], ["note.md"])

    def test_v02_retired_top_level_keys_are_still_filtered(self) -> None:
        self.init(vault={"path": "/old"}, inbox={}, subagents={})
        self.assertFalse(self.config().keys() & {"vault", "inbox", "subagents"})

    def test_v03_defaults_have_no_domain(self) -> None:
        self.init(types=[ESSAY])
        for path, (kind, content) in snapshot(self.root).items():
            name = path.relative_to(self.root).as_posix()
            self.assert_neutral(name, TERMS, name)
            if kind == "file" and name not in ("CLAUDE.md", "AGENTS.md"):
                self.assert_neutral(content.decode(), TERMS, name)
        sources = [*(f"szw_core/{name}.py" for name in ("initialize", "column", "actions", "cli")),
                   "szw-init/templates/szw-config.json", "szw-init/templates/COLUMN.md"]
        for name in sources:
            self.assert_neutral((WRITE / name).read_text(encoding="utf-8"), TERMS, name)
        self.assertNotIn("article_types", (WRITE / sources[-2]).read_text(encoding="utf-8"))
