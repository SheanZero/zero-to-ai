"""R12 的大纲用例和对话验收专栏。只经安装副本的 CLI 写入，专栏只建在 /tmp，脚本用例把今天固定为 TODAY。

对话验收用真实时钟。目标目录可以已有 .claude/skills，每例各用一个目录：
python3 -B tests/writing/r12_flow.py --case V17 --installed <.claude/skills 绝对路径> --target <空专栏目录>
V17–V20 按夹具写到有效的 02，M2 的三份脚本只建栏。输出 JSON 的 prompts 是依次发给宿主的原话，已带上材料。
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path
import sys

import r11_flow
from r08_flow import _runner
from r09_flow import COLUMNS, NOTES
from r11_flow import CLAIMS, NEW, NOTICE, OWN, READY, ResearchCase, brief, entry, report, snapshot, stamped

NAME = "办事大厅公告 https://hall.example.org/notice/20261110"
SECOND = NOTICE.replace("第 2 条", "第 1 条")
POST = f"论坛转述帖 | unknown | 2026-11-10 | 2026-12-02 | {NOTICE.split(' | ')[4]} | excerpt"
# C1 有两条出处，C2 与 C3 合并诊断，共用两条出处。
REPORT = report(entry({"C1": CLAIMS[0]}, Source=(NOTICE, POST)),
                entry({"C2": CLAIMS[1], "C3": CLAIMS[2]}, Source=(SECOND, OWN)))
C1, C1_POST = f"C1 | {NAME} | 第 2 条", "C1 | 论坛转述帖 | unknown"
C2, C3 = f"C2 | {NAME} | 第 1 条", "C3 | 作者的办理记录 | 12 月 5 日"
MAP = "## §1 Thesis Map\n### Supporting\n#### S2 · C2\n#### S1 · C1\n"
FIELDS = {"Reader question": "第一次去要带什么？", "Core claim": "C1", "Source": C1,
          "Counterargument": "公告只涉及部分窗口。", "Reader payoff": "出门前能备齐两份材料。"}


def section(number: int, title: str, *, drop: tuple[str, ...] = (), repeat: tuple[str, ...] = (),
            extra: str = "", **changes: str | tuple[str, ...]) -> str:
    """一节大纲。字段名里的空格写成下划线，元组写成多行，drop 删去字段，repeat 把字段写两遍。"""
    values = {**FIELDS, **{name.replace("_", " "): value for name, value in changes.items()}}
    lines = []
    for name, value in values.items():
        rows = [f"- **{name}**：{row}\n" for row in ((value,) if isinstance(value, str) else value)]
        lines.extend([] if name in drop else rows * 2 if name in repeat else rows)
    return f"### §{number}. {title}\n" + "".join(lines) + extra


S1 = section(1, "要带的两份材料")
S2 = section(2, "先看窗口在不在试行范围", Reader_question="我去的窗口能预约吗？", Core_claim="C2 + C3", Source=(C2, C3),
             Counterargument="试行范围以后可能扩大。", Reader_payoff="能先确认窗口再出门。")


def outline(*sections: str, head: str = MAP, tail: str = "\n## §3 Decision Log\n没有搁置的主张。\n") -> str:
    return head + "## §2 Section Slices\n" + "".join(sections) + tail


# 局部修改用的原稿。标题有三级，两个「示例」同名，另有带竖线、像占位词和围栏里的标题。
ORIGINAL_TEXT = """开头一句，还没有标题。

# 办证记
## 背景
旧的背景。
## 带什么
先带材料。
### 材料
申请表。
### 示例
甲。
## 待定
还没想好。
```md
## 围栏里的标题
```
## 费用 | 时间
都不清楚。
## 我的感受
等了十分钟。
### 示例
乙。
"""
ORIGINALS = ["办证记", "背景", "带什么", "材料", "示例", "待定", "费用 | 时间", "我的感受", "示例"]


def kept(number: int, title: str, *titles: str) -> str:
    """全是保留标题的一节，只写 Original。"""
    return f"### §{number}. {title}\n" + "".join(f"- **Original**：{name} | keep\n" for name in titles)


class OutlineCase(ResearchCase):
    """READY 已有有效 02。拒绝时由 run_cli 比较临时目录全树。"""

    REPORT = REPORT

    def setUp(self) -> None:
        super().setUp()
        self.start(READY)
        self.research(READY, self.REPORT)

    def save(self, content: str, *, slug: str = READY, code: int = 0, **changes) -> dict:
        """准备并普通提交。拒绝不改专栏，同一篇的准备版本可以重复使用。"""
        version = self.prepare("outline", slug)["version"]
        data = {"version": version, "content": content, "confirmed": True, "verdict": "passed", **changes}
        return self.run_cli("commit", "outline", "--slug", slug, code=code,
                            data={key: value for key, value in data.items() if value is not None})

    def recheck_outline(self, content: str, *, slug: str = READY, code: int = 0) -> dict:
        """把正文当作手改写进 03 再重验，拒绝后还原。"""
        path = self.stage("outline", slug)
        original = path.read_bytes() if path.exists() else None
        path.write_bytes(stamped(content).encode())
        scope = ("--action", "revalidate")
        version = self.prepare("outline", slug, *scope)["version"]
        result = self.run_cli("commit", "outline", "--slug", slug, *scope, code=code,
                              data={"version": version, "confirmed": True, "verdict": "passed"})
        if code and original is None:
            path.unlink()
        elif code:
            path.write_bytes(original)
        return result

    def refused_outline(self, content: str, code: int, *phrases: str, slug: str = READY) -> None:
        """普通提交和手改重验各走一遍，诊断都要指明文章和问题。"""
        for way in (self.save, self.recheck_outline):
            way(content, slug=slug, code=code)
            for phrase in (slug, *phrases):
                self.assertIn(phrase, self.message, way.__name__)

    def adopt(self, stage: str, content: str, *, slug: str = READY) -> None:
        """直接写盘，并把 ARTICLE.md 里这一阶段及下游依赖的摘要改成新正文的，模拟升级前确认的旧稿。"""
        path = self.stage(stage, slug)
        old, new = sha256(path.read_bytes().partition(b"\n")[2]).hexdigest(), sha256(content.encode()).hexdigest()
        path.write_bytes(stamped(content).encode())
        article = self.folder(slug) / "ARTICLE.md"
        data = article.read_text(encoding="utf-8")
        self.assertIn(old, data)
        article.write_text(data.replace(old, new), encoding="utf-8")

    def sections(self, slug: str = READY) -> dict:
        return self.run_cli("progress", "article", "--slug", slug, readonly=True)["artifacts"]["outline"]


FIXTURES = Path(__file__).with_name("fixtures") / "r12"
# M2 的专栏声明两个题材，第一个与 plain 相同。
PAIR = ("灰鹭手记", {**COLUMNS["plain"][1], "article_types": [
    *NOTES, {"key": "analysis", "label": "分析", "note": "比较几种说法或做法，写清依据和适用条件。"}]})


def text(name: str) -> str:
    """本批没有的材料沿用 R11 的同名夹具。"""
    path = FIXTURES / name
    return path.read_text(encoding="utf-8") if path.exists() else r11_flow.text(name)


def dialogue() -> dict:
    return json.loads(text("dialogue.json"))


def prompts(case: dict, draft: str = "") -> list[str]:
    """有材料的那一轮在原话前附上全文，初稿路径换成专栏外的绝对路径。"""
    turns = [turn.replace("<初稿路径>", draft) for turn in case["turns"]]
    return [f"{text(name)}\n{turn}" if name else turn for name, turn in zip(case["materials"], turns)]


def build(case: dict, run: Callable[..., dict], target: Path) -> dict:
    """想法稿的素材经 inbox 转文，导入稿直接点名初稿。01 和 02 都走正常的准备和提交。"""
    name, profile = PAIR if case["column"] == "pair" else COLUMNS[case["column"]]
    run("init", ".", "--name", name, "--profile", data=profile)
    article = case["article"]
    if article is None:
        draft = ""
        if case.get("draft"):
            path = target.with_name(target.name + "-draft") / "我的旧稿.md"
            path.parent.mkdir()
            path.write_text(text(case["draft"]), encoding="utf-8")
            draft = str(path)
        return {**case, "prompts": prompts(case, draft)}
    slug, original = article["slug"], article["original"]
    if original:
        source = ("--from-file", str(FIXTURES / original["file"]), "--approach", original["approach"],
                  *(f"--scope={title}" for title in original["scope"]))
    else:
        (target / f"inbox/pending/{slug}.md").write_text(text(article["material"]), encoding="utf-8")
        source = ("--from-inbox", slug)
    run("new", "--slug", slug, "--title", article["title"], *source)
    for stage, fields in (("discuss", {"content": text(case["brief"]), "confirmed": True}),
                          ("research", {"content": text(case["report"]), "verdict": "passed", "high_risk_claims": []})):
        version = run("prepare", stage, "--slug", slug)["version"]
        run("commit", stage, "--slug", slug, data={"version": version, **fields})
    return {**case, "prompts": prompts(case)}


def main() -> int:
    cases = {case["id"]: case for case in dialogue()["cases"]}
    parser = argparse.ArgumentParser(description="在已有的空目录建立 R12 和 M2 对话验收用的合成专栏")
    parser.add_argument("--case", choices=tuple(cases), required=True)
    parser.add_argument("--installed", type=Path, required=True, help="已安装套件的 .claude/skills 绝对路径")
    parser.add_argument("--target", type=Path, required=True, help="/tmp 下已存在的空专栏目录")
    args = parser.parse_args()
    target = args.target.resolve()
    if not args.installed.is_absolute() or not (args.installed / "szw_core/cli.py").is_file():
        parser.error("--installed 须为含 szw_core/cli.py 的绝对路径")
    if not target.is_dir() or Path("/tmp").resolve() not in target.parents:
        parser.error("--target 须为 /tmp 下已存在的目录")
    try:
        result = build(cases[args.case], _runner(args.installed, target), target)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps({"root": str(target), **result}, ensure_ascii=False, indent=2))
    return 0


__all__ = ["C1", "C1_POST", "C2", "C3", "CLAIMS", "FIELDS", "MAP", "NAME", "NEW", "NOTICE", "ORIGINALS", "ORIGINAL_TEXT", "OWN",
           "OutlineCase", "POST", "READY", "REPORT", "S1", "S2", "SECOND", "brief", "entry", "kept",
           "outline", "report", "section", "snapshot",
           "stamped"]


if __name__ == "__main__":
    sys.exit(main())
