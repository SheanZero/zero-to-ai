#!/usr/bin/env python3
"""Check feature document coverage and fingerprint the agreements above the logs."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys

from roadmap import read_roadmap

LOG = "<!-- execution-log -->"
TABLES = {
    "requirements.md": ("REQ-", ["编号", "目标", "可观察的结果和约束"]),
    "plan.md": ("G", ["编号", "覆盖需求", "前置组", "实施步骤与可写路径", "完成产物"]),
    "validation.md": ("V", ["编号", "需求", "组号", "操作或命令", "可判定的预期结果"]),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_contract(path: Path) -> tuple[str, dict[str, list[str]]]:
    """Read one numbered Markdown table. Keep the mutable log out of the digest."""
    require(path.is_file() and not path.is_symlink(), f"缺少常规文件 {path}")
    text = path.read_text(encoding="utf-8")
    require(text.count(LOG) == 1 and LOG in text.splitlines(),
            f"{path.name} 应有且仅有一处独立的日志分隔线")
    body, _, log = text.partition(LOG)
    require(bool(log.strip()), f"{path.name} 缺少执行日志区")
    require(not re.search(r"\{\{[^{}\n]+\}\}", body), f"{path.name} 仍有模板占位符")
    prefix, columns = TABLES[path.name]
    if path.name == "validation.md":
        require(bool(re.search(r"^## 合并条件\s*\n\s*[^#\s]", body, re.MULTILINE)),
                "validation.md 的约定区缺少合并条件")
    rows = {}
    lines = body.splitlines()
    header = [i for i, line in enumerate(lines) if re.match(r"^\|\s*编号\s*\|", line)]
    require(len(header) == 1, f"{path.name} 须有一个编号表")
    start = header[0]
    require(not any(re.match(rf"^\s*\|\s*{prefix}[0-9]", line) for line in lines[:start]),
            f"{path.name} 有编号行落在表格之前")
    for i, line in enumerate(lines[start:], start):
        if not line.startswith("|"):
            require(not any(re.match(rf"^\s*\|\s*{prefix}[0-9]", rest) for rest in lines[i:]),
                    f"{path.name} 有编号行落在表格之外")
            break
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip()[1:-1])]
        where = f"{path.name} 第 {i+1} 行"
        require(line.rstrip().endswith("|") and len(cells) == len(columns) and all(cells),
                f"{where} 列数或内容有误，单元格内的竖线请转义")
        if i == start:
            require(cells == columns, f"{where} 表头应与模板一致")
            continue
        if i == start + 1:
            require(all(re.fullmatch(r":?-{3,}:?", c) for c in cells), f"{where} 缺少表头分隔线")
            continue
        key = cells[0]
        require(bool(re.fullmatch(prefix + r"[0-9]{2,}", key)), f"{where} 编号无效 {key}")
        require(key not in rows, f"{where} 重复编号 {key}")
        rows[key] = cells[1:]
    require(bool(rows), f"{path.name} 编号表无内容")
    return body, rows


def ids(cell: str) -> set[str]:
    """Parse a comma-separated list of IDs in a single table cell."""
    values = [s.strip() for s in re.split("[,、，]", cell)]
    require(all(values) and len(set(values)) == len(values), f"编号列表无效 {cell}")
    return set(values)


def check(directory: Path, targets: list[str], approved: str | None) -> dict:
    """Validate references in both directions, without inferring approval or test results."""
    require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*", directory.name)),
            "目录须为 YYYY-MM-DD-feature-name")
    date.fromisoformat(directory.name[:10])
    require(directory.is_dir() and not directory.is_symlink(), "找不到常规功能目录")
    require(all(re.fullmatch(r"R[0-9]{2}|M[0-9]+", t) for t in targets), "请提供本批 R/M 编号")
    digest = hashlib.sha256()
    tables = {}
    for filename in TABLES:
        body, tables[filename] = read_contract(directory / filename)
        digest.update((filename + "\0" + body + "\0").encode("utf-8"))
    requirements, groups, cases = (tables[name] for name in TABLES)
    actual = {row[0] for row in requirements.values()}
    require(actual == set(targets), f"需求与本批范围不符，差异为 {sorted(actual ^ set(targets))}")
    roadmap = read_roadmap()
    require(actual <= roadmap.keys(), f"路线图无此目标 {sorted(actual - roadmap.keys())}")
    before = {}
    by_target = {target: set() for target in actual}
    expected = set()
    for group, (reqs, deps, _, _) in groups.items():
        scope = ids(reqs)
        unknown = scope - requirements.keys()
        require(not unknown, f"{group} 引用了未知需求 {sorted(unknown)}")
        direct = set() if deps == "—" else ids(deps)
        require(direct <= before.keys(), f"{group} 前置组必须已在上文定义")
        before[group] = direct.union(*(before[key] for key in direct))
        for req in scope:
            by_target[requirements[req][0]].add(group)
            expected.add((req, group))
    unplanned = requirements.keys() - {req for req, _ in expected}
    require(not unplanned, f"需求缺少任务组 {sorted(unplanned)}")
    for target, assigned in by_target.items():
        for dependency in actual.intersection(roadmap[target].dependencies):
            for group in assigned:
                missing = by_target[dependency] - before[group]
                require(not missing, f"{group} 缺少 {dependency} 的前置组 {sorted(missing)}")
    covered = set()
    for case, (req, group, _, _) in cases.items():
        require((req, group) in expected, f"{case} 的 {req} 与 {group} 在计划中不对应")
        covered.add((req, group))
    require(covered == expected, f"缺少验收用例 {sorted(expected - covered)}")
    signature = digest.hexdigest()
    require(approved is None or approved == signature, "批准版本与当前三份约定不一致，需复核")
    return {"ok": True, "targets": sorted(actual), "requirements": len(requirements),
            "groups": len(groups), "cases": len(cases), "digest": signature}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("targets", nargs="+")
    parser.add_argument("--approved", help="用户审阅时三份约定的 SHA-256")
    args = parser.parse_args()
    try:
        result = check(args.directory, args.targets, args.approved)
    except (OSError, ValueError) as error:
        print(json.dumps({"ok": False, "error": str(error)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
