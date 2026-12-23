"""R09 的预研用例和对话验收专栏。今天的日期在脚本用例的子进程里固定，专栏只建在 /tmp。

对话验收用真实时钟。目标目录可以已有 .claude/skills，每例各用一个目录：
python3 -B tests/writing/r09_flow.py --case V09 --installed <.claude/skills 绝对路径> --target <空专栏目录>
按夹具建好专栏后输出 JSON，prompts 是依次发给宿主的原话，已带上材料。V11甲 不建栏。
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
import os
from pathlib import Path
import sys
from unittest import mock

from r06_flow import ESSAY, ColumnCase
from r08_flow import _runner

TODAY = "2026-12-15"
S = "2026-12-river"
FOLDER = ".zero/scouting"
SECTIONS = ("Angles", "Events", "Discussion", "Counterexamples", "Access Limits")
CONTENT = """## Angles
1. 第一次预约的人要带什么。依据为公告第 2 条，2026-11-10 发布。
## Events
- 2026-11-10，社区医院公布预约试点公告，早于时间窗，只作背景。
## Discussion
- 2026-12-02 和 12-03 的两篇转述都来自该公告，算一个来源。
## Counterexamples
- 作者 12 月 5 日等了十分钟，只是一次经历，不能说明所有人少等一半。
## Access Limits
- 作者要求不上网，没有核对公告原网页。
"""
RECORD = {"name": "visit-pilot", "object": "社区医院预约试点", "region": "本市", "since": "2026-11-16",
          "until": "2026-12-15", "as_of": "2026-12-15", "confirmed": True, "content": CONTENT}
MISSING = object()
FIXTURES = Path(__file__).with_name("fixtures") / "r09"
NOTES = [{"key": "field-notes", "label": "实践记录", "note": "写明时间、条件和实际结果，再给出可照做的步骤。"}]
# plain 的专栏名不该出现在搜索词里。broad 的定位没有给出对象，用来核对只追问对象这一项。
COLUMNS = {
    "plain": ("灰鹭手记", {"article_types": NOTES, "vision": "记下亲手试过的事，让读者少走弯路。",
                        "positioning": "从一次真实经历或一份公开材料写起，不限地区，说明条件、结果和还没弄清的地方。",
                        "primary": "准备第一次尝试的读者"}),
    "broad": ("随手写", {"article_types": NOTES, "vision": "写下值得说的事。",
                      "positioning": "想到什么写什么，不限地区。", "primary": "对生活有好奇心的读者"}),
}

# 只由临时子进程加载。核心各处的 date.today() 都落在这一天。
CLOCK = f"""
import datetime

class Date(datetime.date):
    @classmethod
    def today(cls):
        return cls.fromisoformat("{TODAY}")

datetime.date = Date
"""


class ScoutCase(ColumnCase):
    """已建栏的合成专栏 N，今天固定为 TODAY。"""

    def setUp(self) -> None:
        super().setUp()
        probe = self.empty("clock")
        (probe / "sitecustomize.py").write_text(CLOCK, encoding="utf-8")
        patcher = mock.patch.dict(os.environ, PYTHONPATH=str(probe))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.init()

    def window(self, *options: str, items: tuple[str, ...] = (), **rest) -> dict:
        """每条材料写成 --item='<发文日> <事件日> <链接>'，成功和失败都不得改动任何文件。"""
        return self.run_cli("scout", "window", *options, *(f"--item={item}" for item in items),
                            readonly=True, **rest)

    def article(self, slug: str = S) -> None:
        self.run_cli("new", "--slug", slug, "--type", ESSAY["key"], "--title", "雨后的河堤")

    def save(self, *, code: int = 0, cwd=None, **changes) -> dict:
        """按完整请求保存。值为 MISSING 的字段从请求里删去。"""
        data = {key: value for key, value in {**RECORD, **changes}.items() if value is not MISSING}
        return self.run_cli("scout", "save", data=data, code=code, cwd=cwd)

    def listed(self, **options) -> list[dict]:
        return self.run_cli("scout", "list", readonly=True, **options)["records"]

    def show(self, name: str, **options) -> dict:
        return self.run_cli("scout", "show", "--name", name, readonly=True, **options)

    def record(self, name: str = "visit-pilot"):
        return self.root / FOLDER / f"{name}.md"


def dialogue() -> dict:
    return json.loads((FIXTURES / "dialogue.json").read_text(encoding="utf-8"))


def prompts(case: dict) -> list[str]:
    """第一句话前附上材料全文，宿主不必再读专栏外的文件。"""
    first, *rest = case["turns"]
    if case["material"]:
        first = f"{(FIXTURES / case['material']).read_text(encoding='utf-8')}\n{first}"
    return [first, *rest]


def build(case: dict, run: Callable[..., dict]) -> dict:
    """只建栏，不建文。未建栏的用例保持目录原样。"""
    if case["column"]:
        name, profile = COLUMNS[case["column"]]
        run("init", ".", "--name", name, "--profile", data=profile)
    return {**case, "prompts": prompts(case)}


def main() -> int:
    cases = {case["id"]: case for case in dialogue()["cases"]}
    parser = argparse.ArgumentParser(description="在已有的空目录建立 R09 对话验收用的合成专栏")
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
        result = build(cases[args.case], _runner(args.installed, target))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps({"root": str(target), **result}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
