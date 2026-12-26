"""R07 的导入用例。来源都放在带标记串的专栏外目录，每次调用都核对标记串没有外泄。"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import re

from flow import SECTIONS, titled_outline
from r06_flow import ANALYSIS, ESSAY, ColumnCase

MARK = "outside-7f3a91c2"
S = "2026-12-river"
STATE = ".zero/STATE.md"
ORIGINAL = "00-original.md"
FIELDS = ("approach", "edit_scope", "original_source", "original_sha256")
DRAFT = "# 雨后的河堤\n\n那天的水位比平时高。\n\n## 沿堤走\n\n我走了四十分钟。\n\n## 回程\n\n天黑前到家。\n".encode()


def mapped(scope: list[str]) -> str:
    """与 DRAFT 的三个二级以内标题逐个对应的大纲，范围内的标为要改。"""
    titles = ("雨后的河堤", "沿堤走", "回程")
    return titled_outline(*((f"{title} | {'edit' if title in scope else 'keep'}",) for title in titles))


def adapted(data: bytes, scope: list[str]) -> str:
    """与 mapped 的大纲对应的 04。原稿最高级为一级，标题各下移两级，范围外照抄，范围内换成 flow 的同号一节。"""
    head, *parts = re.split(r"(?m)^(?=#)", data.decode().removeprefix("\ufeff").replace("\r\n", "\n"))
    sections = []
    for number, (name, part) in enumerate(zip(("计时", "对照", "复测"), parts), 1):
        title = part.partition("\n")[0].lstrip("#").strip()
        sections.append(SECTIONS[f"S{number}"] if title in scope else f"## §{number}. {name}\n##{part.rstrip()}\n\n")
    return head.strip("\n") + "".join(sections)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


class ImportCase(ColumnCase):
    """专栏在 N，作者的文件在旁边的标记目录。"""

    def setUp(self) -> None:
        super().setUp()
        self.outside = self.empty(MARK)
        self.init()

    def run_cli(self, *args: str, **options) -> dict:
        output = super().run_cli(*args, **options)
        self.assertNotIn(MARK, self.message, args)
        self.assertNotIn(MARK, json.dumps(output, ensure_ascii=False), args)
        needle = MARK.encode()
        for path in self.base.rglob("*"):
            if self.outside in (path, *path.parents) or self.install in path.parents:
                continue
            if path.is_file() and not path.is_symlink():
                self.assertNotIn(needle, path.read_bytes(), path)
        return output

    def write(self, name: str = "draft.md", data: bytes = DRAFT) -> Path:
        path = self.outside / name
        path.write_bytes(data)
        return path

    def new(self, *options: str, slug: str = S, code: int = 0, cwd: Path | None = None,
            title: str = "雨后的河堤") -> dict:
        return self.run_cli("new", "--slug", slug, "--type", ESSAY["key"], "--title", title,
                            *options, code=code, cwd=cwd)

    def bring(self, source: Path | str, approach: str = "keep_stance", *options: str, **rest) -> dict:
        """导入一份初稿。来源文件的字节和修改时间不得变化。"""
        path = Path(source) if Path(source).is_absolute() else (rest.get("cwd") or self.root) / source
        before = (path.read_bytes(), path.stat().st_mtime_ns) if path.is_file() else None
        result = self.new("--from-file", str(source), "--approach", approach, *options, **rest)
        if before:
            self.assertEqual((path.read_bytes(), path.stat().st_mtime_ns), before)
        return result

    def folder(self, slug: str = S) -> Path:
        return self.root / "articles" / slug

    def article(self, slug: str = S) -> str:
        return (self.folder(slug) / "ARTICLE.md").read_bytes().decode()

    def header(self, slug: str = S) -> list[str]:
        """直接读磁盘上的元数据行，不经过核心解析。"""
        return self.article(slug).split("---\n")[1].splitlines()

    def imported(self, slug: str = S) -> list[str]:
        """四个导入字段所在行，按出现顺序返回。"""
        return [line for line in self.header(slug) if line.partition(":")[0] in FIELDS]


__all__ = ["ANALYSIS", "DRAFT", "ESSAY", "FIELDS", "ImportCase", "MARK", "ORIGINAL", "S", "STATE", "adapted", "digest", "mapped"]
