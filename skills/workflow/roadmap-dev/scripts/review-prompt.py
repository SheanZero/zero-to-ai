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


def render(role: str, directory: Path, targets: list[str], recheck: bool) -> str:
    """Bind one role to one feature. Hash the templates before substituting inputs."""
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
    parser.add_argument("--recheck", action="store_true", help="在当前角色提示词末尾加入修复复核要求")
    args = parser.parse_args()
    try:
        print(render(args.role, args.directory, args.targets, args.recheck))
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
