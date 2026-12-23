"""R07 V01、V02、V08。想法建文不变，参数组合先于来源校验，导入字段成组且默认不可改。"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys
import unittest

from r07_flow import ESSAY, FIELDS, ImportCase, S, digest

CORE = Path(__file__).resolve().parents[2] / "skills/write/szw_core"
sys.path.insert(0, str(CORE))
import column  # noqa: E402
from common import Problem  # noqa: E402

KEYS = {"slug", "title", "type", "target_platforms", "status", "created_at", "linked_series",
        "linked_inbox", "article", "next_action"}
SHA = digest(b"original")
WHOLE = "--scope-whole"
SCOPE = "--scope=沿堤走"


class IdeaTests(ImportCase):
    def test_v01_plain_article_is_unchanged(self) -> None:
        result = self.new()
        self.assertEqual(set(result), KEYS)
        today = date.today().isoformat()
        self.assertEqual(self.article(), f"""---
format_version: 2
slug: {S}
title: "雨后的河堤"
type: {ESSAY['key']}
target_platforms: ["blog", "wechat"]
status: created
created_at: {today}
linked_series: null
linked_inbox: null
---

# 雨后的河堤

> 暂定标题，交付前由作者确认。

## Thesis

> 用 `/szw-discuss {S}` 确认写作意图后，按简报回填核心论点。

## Source Material

> 起稿前的散乱材料 / 链接 / 引用粘贴在这里。

## Status Log

- {today}: created via /szw-new-article
""")
        self.assertEqual([p.name for p in self.folder().iterdir()], ["ARTICLE.md"])

    def test_v01_inbox_and_series_are_unchanged(self) -> None:
        material = "一条想法\r\n还有第二行".encode()
        (self.root / "inbox/pending/idea.md").write_bytes(material)
        series = self.root / "series/walks/INDEX.md"
        series.parent.mkdir()
        series.write_text("# 散步\n", encoding="utf-8")
        result = self.new("--from-inbox", "idea", "--series", "walks")
        self.assertEqual(set(result), KEYS)
        self.assertEqual((result["linked_inbox"], result["linked_series"]), ("idea", "walks"))
        self.assertEqual((self.root / "inbox/done/idea.md").read_bytes(), material)
        self.assertFalse((self.root / "inbox/pending/idea.md").exists())
        self.assertIn(material, (self.folder() / "ARTICLE.md").read_bytes())
        self.assertIn(S, series.read_text(encoding="utf-8"))
        self.assertEqual(self.imported(), [])


class ArgumentTests(ImportCase):
    def reject(self, *options: str, names: tuple[str, ...]) -> None:
        with self.subTest(options=options):
            self.new(*options, code=9)
            for name in names:
                self.assertIn(name, self.message)

    def test_v02_conflicting_sources_and_missing_approach(self) -> None:
        source = ("--from-file", str(self.write()))
        (self.root / "inbox/pending/idea.md").write_bytes(b"idea")
        self.reject(*source, "--approach", "keep_stance", "--from-inbox", "idea",
                    names=("--from-file", "--from-inbox"))
        self.reject(*source, names=("--from-file", "--approach"))

    def test_v02_import_options_need_a_source(self) -> None:
        for option in (("--approach", "keep_stance"), (SCOPE,), (WHOLE,)):
            self.reject(*option, names=(option[0].partition("=")[0], "--from-file"))

    def test_v02_unknown_approach_lists_the_choices(self) -> None:
        source = ("--from-file", str(self.write()))
        for value in ("rewrite", ""):
            self.reject(*source, f"--approach={value}",
                        names=("--approach", "from_scratch", "keep_stance", "partial_edit"))

    def test_v02_scope_belongs_to_partial_edit(self) -> None:
        source = ("--from-file", str(self.write()))
        for approach in ("from_scratch", "keep_stance"):
            for option in (SCOPE, WHOLE):
                self.reject(*source, "--approach", approach, option,
                            names=(option.partition("=")[0], "partial_edit"))
        partial = (*source, "--approach", "partial_edit")
        self.reject(*partial, names=("partial_edit", "--scope", WHOLE))
        self.reject(*partial, SCOPE, WHOLE, names=("--scope", WHOLE))

    def test_v02_scope_values_are_checked(self) -> None:
        partial = ("--from-file", str(self.write()), "--approach", "partial_edit")
        for values in (("",), ("  ",), ("沿堤走", "沿堤走"), ("沿堤\n走",), ("沿堤\u2028走",),
                       ("沿堤\u0085走",), ("沿堤\t走",), ("沿堤\u200b走",), ("沿堤\u202e走",),
                       ("\u3000",), ("<!-- szw-format: 2 -->",)):
            self.reject(*partial, *(f"--scope={value}" for value in values), names=("--scope",))

    def test_v02_combination_is_checked_before_the_source(self) -> None:
        missing = ("--from-file", str(self.outside / "missing.md"))
        self.reject(*missing, names=("--approach",))
        self.reject(*missing, "--approach", "keep_stance", WHOLE, names=(WHOLE,))


class MetadataTests(unittest.TestCase):
    """直接调用解析函数，覆盖作者或其他工具改坏元数据的情形。"""

    base = {"slug": S, "title": "雨后", "type": "essay", "target_platforms": ["blog"],
            "status": "created", "created_at": "2026-12-22", "linked_series": None, "linked_inbox": None}
    fields = {"approach": "partial_edit", "edit_scope": ["沿堤走"],
              "original_source": "draft.md", "original_sha256": SHA}

    def data(self, **changes) -> bytes:
        meta = {**self.base, **self.fields, **changes}
        lines = [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in meta.items()
                 if value is not Ellipsis]
        return ("---\nformat_version: 2\n" + "\n".join(lines) + "\n---\n正文\n").encode()

    def test_v08_fields_come_as_a_group(self) -> None:
        self.assertEqual({k: column.parse_article(self.data())[k] for k in FIELDS}, self.fields)
        plain = {key: ... for key in FIELDS}
        self.assertEqual(column.parse_article(self.data(**plain)), {**self.base, "format_version": 2})
        for changes in ({"original_sha256": ...}, {"original_source": ...}, {"approach": ...},
                        {"approach": "rewrite"}, {"approach": None}, {"original_sha256": SHA.upper()},
                        {"original_sha256": SHA[:-1]}, {"original_sha256": None},
                        {"original_source": "notes/draft.md"}, {"original_source": "a\\b.md"},
                        {"original_source": ""}, {"original_source": "a\u2028b"},
                        {"approach": "keep_stance"}, {"approach": "from_scratch"}, {"edit_scope": ...},
                        {"edit_scope": ["a\u202eb"]}, {"edit_scope": []}, {"edit_scope": [1]}, {"edit_scope": [""]},
                        {"edit_scope": "part"}, {"edit_scope": None}, {"edit_scope": {"a": 1}}):
            with self.subTest(changes=changes), self.assertRaises(Problem) as caught:
                column.parse_article(self.data(**changes))
            self.assertEqual(caught.exception.code, 9)
            self.assertIn("元数据", str(caught.exception))

    def test_v08_valid_combinations_and_field_order(self) -> None:
        for changes in ({"edit_scope": "whole"}, {"approach": "keep_stance", "edit_scope": ...},
                        {"approach": "from_scratch", "edit_scope": ...}):
            with self.subTest(changes=changes):
                column.parse_article(self.data(**changes))
        rendered = column.render_article({**self.base, **self.fields, "edit_scope": "whole"}, b"\n")
        keys = [line.partition(":")[0] for line in rendered.decode().splitlines()[1:-2]]
        self.assertEqual(keys[-5:], ["linked_inbox", *FIELDS])
        self.assertIn(b"\nedit_scope: whole\n", rendered)
        self.assertEqual(column.parse_article(rendered)["edit_scope"], "whole")

    def test_v08_fields_cannot_change(self) -> None:
        data = self.data()
        for key, value in (("approach", "from_scratch"), ("edit_scope", ["回程"]),
                           ("original_source", "other.md"), ("original_sha256", digest(b"other"))):
            with self.subTest(key=key), self.assertRaises(Problem) as caught:
                column.update_article(data, {key: value})
            self.assertEqual(caught.exception.code, 9)
            self.assertIn(key, str(caught.exception))
        for key, value in (("approach", "keep_stance"), ("original_sha256", SHA)):
            with self.subTest(added=key), self.assertRaises(Problem):
                column.update_article(self.data(**{k: ... for k in FIELDS}), {key: value})
        # 讨论提交能改方式和范围，来源和校验值仍然不能。
        column.update_article(data, {"approach": "keep_stance", "edit_scope": None}, reframing=True)
        for key, value in (("original_source", "other.md"), ("original_sha256", digest(b"other"))):
            with self.subTest(key=key, reframing=True), self.assertRaises(Problem) as caught:
                column.update_article(data, {key: value}, reframing=True)
            self.assertEqual(caught.exception.code, 9)
            self.assertIn(key, str(caught.exception))
        updated = column.update_article(data, {"status": "brief_done"})
        self.assertEqual(updated, data.replace(b'"created"', b"brief_done", 1))


if __name__ == "__main__":
    unittest.main()
