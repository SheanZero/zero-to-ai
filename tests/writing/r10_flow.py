"""R10 的讨论用例和对话验收专栏。只经安装副本的 CLI 写入，专栏只建在 /tmp。

对话验收用真实时钟。目标目录可以已有 .claude/skills，每例各用一个目录：
python3 -B tests/writing/r10_flow.py --case V20 --installed <.claude/skills 绝对路径> --target <空专栏目录>
按夹具建好专栏、存好预研、登记想法稿后输出 JSON，prompts 是依次发给宿主的原话。
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import sys

from flow import BRIEF, FILES, payload
from output_fixture import stamped
from r07_flow import DRAFT, ORIGINAL, S, STATE, ImportCase
from r08_flow import _runner
from r09_flow import COLUMNS
from test_r02_scope import snapshot

FIXTURES = Path(__file__).with_name("fixtures") / "r10"
SECTIONS = ("Reader Payoff", "Promise", "Evidence Needed", "Out of Scope")
UNTITLED = "那天的水位比平时高。\n我沿着河堤走了四十分钟。\n".encode()


def replaced(title: str, body: str) -> str:
    """只换掉简报里一节的正文，其余各节照旧。"""
    before, _, rest = BRIEF.partition(f"## {title}\n")
    _, mark, after = rest.partition("\n## ")
    return f"{before}## {title}\n{body}\n{mark.lstrip()}{after}"


class DiscussCase(ImportCase):
    """准备和提交讨论。拒绝时由 run_cli 比较临时目录全树。"""

    def discuss(self, slug: str = S, *, code: int = 0, action: str = "commit", rerun: bool = False,
                version: str | None = None, **changes) -> dict:
        scope = ("--action", action, *(("--rerun",) if rerun else ()))
        if version is None:
            version = self.prepare("discuss", slug, *scope)["version"]
        return self.run_cli("commit", "discuss", "--slug", slug, *scope, code=code,
                            data=payload("discuss", version, action=action, **changes))

    def import_as(self, approach: str, *options: str, slug: str = S, data: bytes = DRAFT) -> bytes:
        """每篇用不同的原稿字节，避开同稿重复检查。返回原件字节。"""
        data += slug.encode()
        self.bring(self.write(f"{slug}.md", data), approach, *options, slug=slug, title=f"稿件 {slug}")
        return data

    def tree(self) -> dict:
        return {str(path.relative_to(self.root)): value for path, value in snapshot(self.root).items()}

    def changed(self, before: dict) -> set[str]:
        after = self.tree()
        return {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}

    def meta(self, slug: str = S) -> dict:
        """直接解析磁盘元数据里的 JSON 或裸值，不经过核心。"""
        fields = {}
        for line in self.header(slug):
            key, _, value = line.partition(": ")
            fields[key] = json.loads(value) if value[:1] in ('"', "[", "{") or value == "null" else value
        return fields

    def log(self, slug: str = S) -> str:
        """最后一条状态日志。"""
        return self.article(slug).splitlines()[-1]

    def stage(self, name: str, slug: str = S) -> Path:
        return self.folder(slug) / FILES[name]



def dialogue() -> dict:
    return json.loads((FIXTURES / "dialogue.json").read_text(encoding="utf-8"))


def build(case: dict, run: Callable[..., dict], target: Path) -> dict:
    """想法稿的素材经 inbox 转文，预研经 scout save 保存，与作者平时的做法相同。"""
    name, profile = COLUMNS[case["column"]]
    run("init", ".", "--name", name, "--profile", data=profile)
    for record in case["records"]:
        fields = {key: value for key, value in record.items() if key != "file"}
        content = (FIXTURES / record["file"]).read_text(encoding="utf-8")
        run("scout", "save", data={**fields, "confirmed": True, "content": content})
    if case["article"]:
        slug = case["article"]["slug"]
        (target / f"inbox/pending/{slug}.md").write_bytes((FIXTURES / case["article"]["material"]).read_bytes())
        run("new", "--slug", slug, "--title", case["article"]["title"], "--from-inbox", slug)
    return {**case, "prompts": case["turns"]}


def main() -> int:
    cases = {case["id"]: case for case in dialogue()["cases"]}
    parser = argparse.ArgumentParser(description="在已有的空目录建立 R10 对话验收用的合成专栏")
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


__all__ = ["BRIEF", "DRAFT", "DiscussCase", "FILES", "ORIGINAL", "S", "SECTIONS", "STATE", "UNTITLED",
           "payload", "replaced", "snapshot", "stamped"]


if __name__ == "__main__":
    sys.exit(main())
