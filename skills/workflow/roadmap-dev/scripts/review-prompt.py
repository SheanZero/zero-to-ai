#!/usr/bin/env python3
"""Render one independent review prompt against a validated version of the specs."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

SKILL = Path(__file__).resolve().parents[1]
ROLES = {"consistency": "项目一致性", "feasibility": "可实施性与验收"}


def bounds(recheck: bool, goal: str | None, rounds: str | None) -> dict[str, str]:
    """A recheck needs an agreed goal and a round within the agreed limit. The first review takes neither."""
    if not recheck:
        if goal is not None or rounds is not None:
            raise ValueError("只有加 --recheck 的复核才接受 --goal 和 --round")
        return {}
    if goal is None or rounds is None:
        raise ValueError("复核须用 --goal 写明访谈约定的目标，用 --round 写明「第几轮/上限」")
    goal = goal.strip()
    if not goal or not goal.isprintable() or "{{" in goal or "}}" in goal:
        raise ValueError("--goal 须为非空单行文字，且不含模板占位符")
    match = re.fullmatch(r"([0-9]+)/([0-9]+)", rounds)
    if not match or not 2 <= int(match[1]) <= int(match[2]):
        raise ValueError("--round 须写成「第几轮/上限」，初审算第 1 轮，复核不得超过约定的上限")
    return {"复核目标": goal, "复核轮次": f"{int(match[1])}/{int(match[2])}"}


def render(role: str, directory: Path, targets: list[str], recheck: bool,
           goal: str | None = None, rounds: str | None = None) -> str:
    """Bind one role to one feature. Hash the templates before substituting inputs."""
    limits = bounds(recheck, goal, rounds)
    root = Path.cwd()
    spec = directory.absolute()
    if spec.parent != root / "specs" or spec.resolve() != spec:
        raise ValueError("请从工作树根目录指定本树 specs/ 下的功能目录")
    check = subprocess.run(
        [sys.executable, "-B", str(SKILL / "scripts/check-spec.py"), str(spec), *targets],
        text=True, capture_output=True, check=False,
    )
    if check.returncode:
        raise ValueError((check.stdout or check.stderr).strip())
    digest = json.loads(check.stdout)["digest"]
    names = ["common", role] + (["recheck"] if recheck else [])
    template = "\n\n".join((SKILL / "prompts" / f"{n}.md").read_text(encoding="utf-8").strip()
                           for n in names)
    values = {
        "工作树": str(root),
        "文档目录": str(spec),
        "相对目录": spec.relative_to(root).as_posix(),
        "任务": " ".join(dict.fromkeys(targets)),
        "文档摘要": digest,
        "轮次": "复核" if recheck else "初审",
        "角色": ROLES[role],
        "提示词版本": hashlib.sha256(template.encode("utf-8")).hexdigest()[:12],
        **limits,
    }
    keys = set(re.findall(r"\{\{([^{}\n]+)\}\}", template))
    if keys != set(values):
        raise ValueError(f"提示词参数不一致 {sorted(keys ^ set(values))}")
    return re.sub(r"\{\{([^{}\n]+)\}\}", lambda m: values[m[1]], template)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLES)
    parser.add_argument("directory", type=Path)
    parser.add_argument("targets", nargs="+")
    parser.add_argument("--recheck", action="store_true",
                        help="仅在访谈约定多轮审阅时使用，在当前角色提示词末尾加入修复复核要求")
    parser.add_argument("--goal", help="复核的目标，取自需求文档的审阅方式")
    parser.add_argument("--round", dest="rounds", metavar="N/M", help="第几轮/上限，初审算第 1 轮")
    args = parser.parse_args()
    try:
        print(render(args.role, args.directory, args.targets, args.recheck, args.goal, args.rounds))
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
