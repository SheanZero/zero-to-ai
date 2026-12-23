"""R11 的查证用例和对话验收专栏。只经安装副本的 CLI 写入，专栏只建在 /tmp。脚本用例把今天固定为 TODAY。

对话验收用真实时钟。目标目录可以已有 .claude/skills，每例各用一个目录：
python3 -B tests/writing/r11_flow.py --case V35 --installed <.claude/skills 绝对路径> --target <空专栏目录>
按夹具建文、确认 01（V35 另存一份有效 02，V37 由初稿导入）后输出 JSON，prompts 是依次发给宿主的原话，已带上材料。
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest import mock

from flow import BRIEF, FILES
from output_fixture import stamped
from r08_flow import _runner
from r09_flow import CLOCK, COLUMNS, TODAY
from r10_flow import DiscussCase, snapshot

FIXTURES = Path(__file__).with_name("fixtures") / "r11"
READY, NEW = "2026-12-ready", "2026-12-new"
CLAIMS = ("第一次预约要带申请表和预约确认单。", "预约只在部分窗口试行，其余窗口照常现场取号。",
          "作者 12 月 5 日在试行窗口等了十分钟。")
NOTICE = ("办事大厅公告 https://hall.example.org/notice/20261110 | 第 2 条 | 2026-11-10 | 2026-11-10 "
          f"| {TODAY} | original")
EXCERPT = f"作者摘录的公告 | 第 2 条 | 2026-11-10 | 2026-11-10 | {TODAY} | excerpt"
CLOSED = "办事大厅公告 https://hall.example.org/notice/20261110 | unknown | unknown | unknown | unknown | unavailable"
OWN = f"作者的办理记录 | 12 月 5 日 | 2026-12-05 | unknown | {TODAY} | author"
REPORT = f"""## §1 Evidence Cards
### C1 — 要带的材料
公告第 2 条写明「首次预约请准备申请表和预约确认单」。
### C2 — 试行范围
公告第 1 条写明只在部分窗口试行，其余窗口照常现场取号。
### C3 — 等候时间
作者只记下这一次，没有拍照。

## §2 Claim Diagnosis
### C1 — 要带的材料
- **Claim C1**: 第一次预约要带申请表和预约确认单。
- **Type**: fact
- **Evidence Available**: 公告第 2 条的原话。
- **Source**: {NOTICE}
- **Counter Evidence**: 未找到。看过公告全文和两篇转述，没有不同说法。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C2 — 试行范围
- **Claim C2**: 预约只在部分窗口试行，其余窗口照常现场取号。
- **Type**: fact
- **Evidence Available**: 公告第 1 条的原话。
- **Source**: {NOTICE.replace("第 2 条", "第 1 条")}
- **Counter Evidence**: 12 月 3 日的帖子说所有人都受影响，只转发公告，没有给出数据。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C3 — 等候时间
- **Claim C3**: 作者 12 月 5 日在试行窗口等了十分钟。
- **Type**: fact
- **Evidence Available**: 作者当天的记录。
- **Source**: {OWN}
- **Counter Evidence**: 只有一次经历，换一天可能不同。
- **Confidence**: medium
- **Conflict**: none
- **Risk**: L

## §3 Recommended Action
- **High-Risk Claims**: _（无）_
- **Verdict**: passed
"""


def brief(*claims: str) -> str:
    """只换主张列表，其余必填小节沿用公共夹具。"""
    return BRIEF.partition("## Supporting Claims")[0] + "## Supporting Claims\n" + "".join(
        f"- {claim}\n" for claim in claims)


def entry(claims: dict[str, str], *, note: str = "说明", drop: tuple[str, ...] = (),
          repeat: tuple[str, ...] = (), **fields: str | tuple[str, ...]) -> str:
    """一段完整诊断。字段名里的空格写成下划线，元组写成多行，drop 删去字段，repeat 把字段写两遍。"""
    values = {
        **{f"Claim {cid}": claim for cid, claim in claims.items()},
        "Evidence Available": "公告第 2 条的原话。", "Source": NOTICE,
        "Counter Evidence": "未找到。看过公告全文，没有不同说法。",
        "Confidence": "high", "Conflict": "none", "Risk": "L",
        **{name.replace("_", " "): value for name, value in fields.items()},
    }
    lines = []
    for name, value in values.items():
        rows = [f"- **{name}**: {row}\n" for row in ((value,) if isinstance(value, str) else value)]
        lines.extend([] if name in drop else rows * 2 if name in repeat else rows)
    return f"### {' + '.join(claims)} — {note}\n" + "".join(lines)


def report(*entries: str) -> str:
    return "## §1 Evidence Cards\n" + "".join(entries)


class ResearchCase(DiscussCase):
    """建文、确认 01，再准备和提交 02。拒绝时由 run_cli 比较临时目录全树。"""

    def setUp(self) -> None:
        probe = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(probe.cleanup)
        (Path(probe.name) / "sitecustomize.py").write_text(CLOCK, encoding="utf-8")
        patcher = mock.patch.dict(os.environ, PYTHONPATH=probe.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()

    def start(self, slug: str, *claims: str) -> None:
        self.new(slug=slug, title=f"稿件 {slug}")
        self.discuss(slug, content=brief(*(claims or CLAIMS)))

    def research(self, slug: str, content: str | None = REPORT, *, code: int = 0, action: str = "commit",
                 version: str | None = None, **changes) -> dict:
        """content 为 None 时不带正文，重验始终不带。"""
        scope = ("--action", action)
        if version is None:
            version = self.prepare("research", slug, *scope)["version"]
        data = {"version": version, "verdict": "passed", "high_risk_claims": [], **changes}
        if action == "revalidate":
            data = {"confirmed": True, **data}
        elif content is not None:
            data["content"] = content
        return self.run_cli("commit", "research", "--slug", slug, *scope, data=data, code=code)

    def recheck(self, slug: str, content: str, *, code: int = 0, **changes) -> dict:
        """把正文当作手改写进 02 再重验，拒绝后还原。"""
        path = self.stage("research", slug)
        original = path.read_bytes()
        path.write_bytes(stamped(content).encode())
        result = self.research(slug, action="revalidate", code=code, **changes)
        if code:
            path.write_bytes(original)
        return result

    def refused(self, content: str, code: int, *phrases: str, **changes) -> None:
        """普通提交和重验各走一遍，诊断都要指明文章和问题。需要先建好 NEW 与 READY。

        拒绝不改专栏，NEW 的准备版本始终有效，只取一次。
        """
        if not hasattr(self, "pending"):
            self.pending = self.prepare("research", NEW)["version"]
        for way in ("commit", "revalidate"):
            with self.subTest(way=way):
                if way == "commit":
                    self.research(NEW, content, code=code, version=self.pending, **changes)
                else:
                    self.recheck(READY, content, code=code, **changes)
                self.assertIn(NEW if way == "commit" else READY, self.message)
                for phrase in phrases:
                    self.assertIn(phrase, self.message)

    def accepted(self, slug: str, content: str, *claims: str, **changes) -> None:
        """新稿普通提交后再加一句手改重验，两次都逐字保留。"""
        self.start(slug, *claims)
        path = self.stage("research", slug)
        for way, text in (("commit", content), ("revalidate", content + "\n## 备注\n复核过一遍。\n")):
            with self.subTest(way=way):
                result = (self.research(slug, text, **changes) if way == "commit"
                          else self.recheck(slug, text, **changes))
                self.assertEqual((result["status"], result["written"]), ("research_done", True))
                self.assertEqual(path.read_bytes(), stamped(text).encode())


def dialogue() -> dict:
    return json.loads((FIXTURES / "dialogue.json").read_text(encoding="utf-8"))


def text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def prompts(case: dict) -> list[str]:
    """有材料的那一轮在原话前附上全文，宿主不必再读专栏外的文件。"""
    return [f"{text(name)}\n{turn}" if name else turn for name, turn in zip(case["materials"], case["turns"])]


def build(case: dict, run: Callable[..., dict], target: Path) -> dict:
    """想法稿的素材经 inbox 转文，导入稿直接点名夹具里的初稿。01 和已有的 02 都走正常的准备和提交。"""
    name, profile = COLUMNS[case["column"]]
    run("init", ".", "--name", name, "--profile", data=profile)
    article = case["article"]
    slug, original = article["slug"], article["original"]
    if original:
        source = ("--from-file", str(FIXTURES / original["file"]), "--approach", original["approach"],
                  *(f"--scope={title}" for title in original["scope"]))
    else:
        (target / f"inbox/pending/{slug}.md").write_bytes((FIXTURES / article["material"]).read_bytes())
        source = ("--from-inbox", slug)
    run("new", "--slug", slug, "--title", article["title"], *source)
    requests = [("discuss", {"content": text(case["brief"]), "confirmed": True})]
    if case["report"]:
        requests.append(("research", {"content": text(case["report"]), "verdict": "passed", "high_risk_claims": []}))
    for stage, fields in requests:
        version = run("prepare", stage, "--slug", slug)["version"]
        run("commit", stage, "--slug", slug, data={"version": version, **fields})
    return {**case, "prompts": prompts(case)}


def main() -> int:
    cases = {case["id"]: case for case in dialogue()["cases"]}
    parser = argparse.ArgumentParser(description="在已有的空目录建立 R11 对话验收用的合成专栏")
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


__all__ = ["BRIEF", "CLAIMS", "CLOSED", "EXCERPT", "FILES", "NEW", "NOTICE", "OWN", "READY", "REPORT",
           "ResearchCase", "TODAY", "brief", "entry", "report", "snapshot", "stamped"]


if __name__ == "__main__":
    sys.exit(main())
