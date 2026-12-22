"""R07 V07。修改范围按原稿标题精确核对，读回与作者给出的值逐字相同。"""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from r07_flow import ORIGINAL, S, ImportCase

FIXTURES = Path(__file__).with_name("fixtures") / "r07"
SPECIAL = ['他说"慢一点"', "路径 C:\\notes", "上午|下午", "-fno-rtti"]


class ScopeTests(ImportCase):
    count = 0

    def source(self, name: str) -> Path:
        return self.write(name, (FIXTURES / name).read_bytes())

    def accept(self, path: Path, *titles: str, approach: str = "partial_edit",
               whole: bool = False) -> str:
        """每次用新标识，建成后归档，避免同一原件被重复检查拦下。"""
        type(self).count += 1
        slug = f"{S}-{self.count}"
        options = ["--scope-whole"] if whole else [f"--scope={title}" for title in titles]
        result = self.bring(path, approach, *options, slug=slug)
        self.assertEqual((self.folder(slug) / ORIGINAL).read_bytes(), path.read_bytes())
        lines = [line for line in self.header(slug) if line.startswith("edit_scope:")]
        if approach != "partial_edit":
            self.assertEqual(lines, [])
            self.assertNotIn("edit_scope", result)
        elif whole:
            self.assertEqual(lines, ["edit_scope: whole"])
            self.assertEqual(result["edit_scope"], "whole")
        else:
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0].partition(": ")[2]), list(titles))
            self.assertEqual(result["edit_scope"], list(titles))
        prepared = self.prepare("discuss", slug, "--action", "abort")
        self.run_cli("abort", "discuss", "--slug", slug,
                     data={"version": prepared["version"], "confirmed": True, "reason": "只验导入"})
        return slug

    def reject(self, path: Path, *options: str, names: tuple[str, ...]) -> None:
        with self.subTest(options=options):
            self.bring(path, "partial_edit", *options, slug="2026-12-rejected", code=9)
            for name in names:
                self.assertIn(name, self.message)

    def test_v07_named_titles(self) -> None:
        path = self.source("sections.md")
        self.accept(path, "沿堤走")
        self.accept(path, "学 C#")
        self.accept(path, "回程", *reversed(SPECIAL), "三个空格的小标题", "尾注", "照片说明", "水位标尺",
                    "第一段路", "沿堤走", "河堤散步记")

    def test_v07_wide_spaces_and_joined_emoji(self) -> None:
        titles = ["第一章\u3000雨", "不\u00a0换行", "👩\u200d💻 日志"]
        path = self.write("初\u3000稿.md", "".join(f"## {title}\n正文\n" for title in titles).encode())
        slug = self.accept(path, *titles)
        header = (self.root / "articles/archived" / slug / "ARTICLE.md").read_text(encoding="utf-8")
        self.assertIn('original_source: "初\u3000稿.md"', header)

    def test_v07_titles_that_do_not_match_once(self) -> None:
        path = self.source("sections.md")
        for title in ("不存在", "沿堤", "学 c#", "学 C", "重复", "引用里的标题", "缩进里的标题", "七个井号",
                      "# 七个井号", "紧跟文字", "反引号围栏里的标题", "波浪线围栏里的标题", " 沿堤走"):
            self.reject(path, f"--scope={title}", names=("第 1 个",))
            self.reject(path, "--scope=回程", f"--scope={title}", names=("第 2 个",))
        self.reject(path, "--scope-whole", names=("--scope", "keep_stance"))

    def test_v07_encoding_mark_before_the_first_title(self) -> None:
        path = self.source("bom.md")
        self.reject(path, "--scope-whole", names=("--scope", "keep_stance"))
        self.accept(path, "唯一的标题")

    def test_v07_whole_only_without_titles(self) -> None:
        for name in ("untitled.md", "blank-titles.md"):
            path = self.source(name)
            self.reject(path, "--scope=任意", names=("第 1 个", "--scope-whole"))
            self.accept(path, whole=True)

    def test_v07_open_fence_does_not_block_import(self) -> None:
        path = self.source("open-fence.md")
        for approach in ("from_scratch", "keep_stance"):
            self.accept(path, approach=approach)
        self.accept(path, "围栏之前")
        self.reject(path, "--scope=围栏之内", names=("第 1 个",))

    def test_v07_line_endings_and_markers(self) -> None:
        text = "## 甲 ##\t\r```a`b\r## 乙\t#\r正文\r##\t丙\r~~~\r## 丁\r"
        path = self.write("cr.md", text.encode())
        self.accept(path, "丙", "乙", "甲")
        self.reject(path, "--scope=丁", names=("第 1 个",))

    def test_v07_other_approaches_have_no_scope(self) -> None:
        path = self.source("sections.md")
        for approach in ("keep_stance", "from_scratch"):
            self.accept(path, approach=approach)


if __name__ == "__main__":
    unittest.main()
