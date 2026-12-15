#!/usr/bin/env python3
"""Inspect a requested batch or audit the two progress ledgers, without writing."""

from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlsplit


@dataclass
class Target:
    title: str
    acceptance: str
    dependencies: list[str]
    reference_skills: list[str]
    todos: list[str]
    completed_at: str | None
    evidence: str | None


UNITS = {f"R{i:02}" for i in range(1, 28)}
MILESTONES = {f"M{i}" for i in range(1, 5)}
TODOS = {f"W{i:02}" for i in range(1, 30)}
ROADMAP = Path("specs/roadmap.md")
STAMP = r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def require(condition: bool, message: str) -> None:
    """Reject malformed input instead of silently treating it as pending."""
    if not condition:
        raise ValueError(message)


def repository_file(path: Path, label: str) -> Path:
    """Check each path component before following links or reading file metadata."""
    root = file = Path.cwd()
    parts = list(path.parts)
    links = 0
    while parts:
        part = parts.pop(0)
        file = file.parent if part == ".." else file / part
        require(file.is_relative_to(root), f"{label} 路径超出仓库：{path}")
        if file.is_symlink():
            links += 1
            target = file.parent / file.readlink()
            require(links <= 40 and target.is_relative_to(root), f"{label} 链接过多或超出仓库：{path}")
            parts[:0] = target.relative_to(root).parts
            file = root
        elif parts:
            require(file.is_dir(), f"{label} 目录不存在：{path}")
    require(file.is_file() and file.stat().st_size > 0, f"{label} 文件不存在或为空：{path}")
    return file


def completion(key: str, cell: str, evidence: bool = False) -> tuple[str | None, str | None]:
    """Read a Japan-local minute and check evidence syntax, never its verdict."""
    if cell == "—":
        return None, None
    link = LINK.fullmatch(cell)
    if link:
        stamp, path = link.groups()
    else:
        stamp, suffix = cell[:16], cell[16:].replace("<br>", " ")
        require(not suffix or suffix[0] in " ·（(", f"{key} 完成时间格式错误：{cell}")
        path = suffix.strip(" ·（）`")
        if path.startswith("(") and path.endswith(")"):
            path = path[1:-1].strip("`")
        record = LINK.fullmatch(path)
        if record:
            path = record[2]
    require(bool(re.fullmatch(STAMP, stamp)), f"{key} 完成时间格式错误：{cell}")
    try:
        datetime.strptime(stamp, "%Y-%m-%d %H:%M")
    except ValueError as exc:
        raise ValueError(f"{key} 完成时间无效：{stamp}") from exc
    if evidence or path:
        require(bool(re.fullmatch(r"[^\s\[\]()]*[/.][^\s\[\]()]+|#\S+", path)),
                f"{key} 缺少有效验收记录：{cell}")
    return stamp, path or None


def linked_ids(cell: str, document: str, allowed: set[str]) -> list[str]:
    """Read a complete list of links, including both the labels and fragments."""
    ids = []
    for item in cell.split("、"):
        link = LINK.fullmatch(item.strip())
        require(link is not None and link[1] in allowed
                and link[2] == f"{document}#{link[1].lower()}", f"编号或链接无效：{item}")
        require(link[1] not in ids, f"重复编号：{item}")
        ids.append(link[1])
    return ids


def expand(cell: str, prefix: str) -> list[str]:
    """Expand inclusive ranges such as W08–W14."""
    match = re.fullmatch(rf"{prefix}([0-9]{{2}})–{prefix}([0-9]{{2}})", cell)
    require(match is not None and match[1] <= match[2], f"编号范围无效：{cell}")
    return [f"{prefix}{i:02}" for i in range(int(match[1]), int(match[2]) + 1)]


def groups(targets: dict[str, Target], pending: set[str]) -> list[list[str]]:
    """Layer just the requested subgraph. External blockers are reported separately."""
    layers = []
    while pending:
        ready = sorted(k for k in pending if pending.isdisjoint(targets[k].dependencies))
        require(bool(ready), f"依赖成环，无法排序：{sorted(pending)}")
        layers.append(ready)
        pending = pending.difference(ready)
    return layers


def prerequisites(targets: dict[str, Target], roots: set[str], skip: set[str]) -> set[str]:
    """Walk dependencies until reaching a previously accounted-for target."""
    found = set()
    stack = [dep for key in roots for dep in targets[key].dependencies]
    while stack:
        key = stack.pop()
        if key not in skip and key not in found:
            found.add(key)
            stack.extend(targets[key].dependencies)
    return found


def read_roadmap() -> dict[str, Target]:
    """Parse active R/M rows only. Review history must never restore a verdict."""
    text = repository_file(ROADMAP, "路线图").read_text(encoding="utf-8")
    targets = {}
    for line in text.split("\n## 复审记录")[0].splitlines():
        if not re.match(r"^\|\s*[RM][0-9]", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        require(len(cells) == 6, f"路线图列数错误：{line}")
        key, time, feature, dependencies, reference, todo = cells
        require(key not in targets and key in UNITS | MILESTONES, f"编号重复或未知：{key}")
        deps = [] if dependencies == "—" else linked_ids(dependencies, "", UNITS | MILESTONES)
        require(bool(deps) == (key != "R01"), f"{key} 依赖错误，仅 R01 无前置项")
        require(re.findall(r'<a id="([^"]+)"></a>', feature) == [key.lower()],
                f"{key} 路线图锚点错误")
        title, _, acceptance = feature.partition("<br>")
        title = title.replace(f'<a id="{key.lower()}"></a>', "").replace("**", "")
        if key in MILESTONES:
            title = LINK.sub(r"\1", title)
            acceptance = reference
            skills = []
            scope = LINK.fullmatch(todo)
            require(scope is not None and scope[2] == f"../TODO.md#{key.lower()}",
                    f"{key} 指向 TODO 的链接错误")
            todos = expand(scope[1], "W")
        else:
            skills = [] if reference == "—" else [s.strip("`") for s in reference.split("<br>")]
            todos = linked_ids(todo, "../TODO.md", TODOS)
        require(bool(title and acceptance), f"{key} 缺少标题或验收条件")
        stamp, evidence = completion(key, time, evidence=True)
        targets[key] = Target(title, acceptance, deps, skills, todos, stamp, evidence)
    require(set(targets) == UNITS | MILESTONES, f"路线图缺项：{sorted((UNITS | MILESTONES) - targets.keys())}")
    groups(targets, set(targets))
    # Compare the declared review scope with reachability before suggesting an M.
    previous = set()
    for key in sorted(MILESTONES):
        scope = set(targets[key].todos)
        units = {r for r in UNITS if not scope.isdisjoint(targets[r].todos)}
        missing = (units | previous) - prerequisites(targets, {key}, set())
        require(not missing, f"{key} 依赖未覆盖：{sorted(missing)}")
        previous.add(key)
    return targets


def milestones(targets: dict[str, Target], passed: set[str], batch: Iterable[str] = ()) -> list[str]:
    """List unrecorded milestones whose direct dependencies would be satisfied."""
    available = passed.union(batch)
    return sorted(k for k in MILESTONES - passed if set(targets[k].dependencies) <= available)


def inspect(targets: dict[str, Target], selected: list[str], passed: set[str]) -> dict:
    """Report, but never add, unselected prerequisites, including indirect ones."""
    pending = set(selected) - passed
    blockers = {}
    for key in sorted(pending):
        outside = set(targets[key].dependencies) - passed - pending
        if outside:
            blockers[key] = sorted(outside)
    return {
        "selected": selected,
        "targets": {key: asdict(targets[key]) for key in selected},
        "groups": groups(targets, pending),
        "blocked_by": blockers,
        "missing": sorted(prerequisites(targets, pending, pending | passed)),
        "already_passed": sorted(passed.intersection(selected)),
        "projected_milestones": milestones(targets, passed, pending),
    }


def audit_todo(key: str, body: str, checked: bool, owners: set[str],
               targets: dict[str, Target], passed: set[str]) -> None:
    """Check one W in both directions, including partial and final acceptance."""
    rest, anchor, description = body.partition(f'<a id="{key.lower()}"></a>')
    time, separator, links = rest.removeprefix("· ").rpartition(" · ")
    require(bool(separator and anchor and description), f"{key} 待办格式错误")
    ids = linked_ids(links.strip(), "specs/roadmap.md", UNITS | MILESTONES)
    require(set(ids) == owners, f"{key} 关联项应为 {sorted(owners)}")
    accepted = owners & passed
    done = owners == accepted
    latest = max(targets[k].completed_at for k in owners) if done else None
    require(checked == done and completion(key, time)[0] == latest,
            f"{key} 勾选或时间不一致，已通过 {sorted(accepted)}，应填 {latest or '—'}")
    if done:
        require(not re.search(r"待\s*[`\[]?R\d+", description), f"{key} 已勾选，仍有待完成的进度尾注")
    elif not accepted:
        require(not re.search(r"已通过\s*[`\[]?R\d+", description), f"{key} 尚无已通过项，进度尾注过期")
    elif accepted:
        before, _, after = description.rpartition("待")
        require(set(re.findall(r"R\d+", before)) == accepted
                and set(re.findall(r"R\d+", after)) == owners - accepted,
                f"{key} 末尾需注明已通过 {sorted(accepted)}，待 {sorted(owners - accepted)}")


def audit_evidence(key: str, evidence: str) -> None:
    """Check the local file only. Reviewers verify URLs, anchors and contents."""
    link = urlsplit(evidence)
    if evidence.startswith("#") or (link.scheme in {"http", "https"} and link.hostname):
        return
    path = Path(unquote(link.path))
    require(not (link.scheme or link.netloc or path.is_absolute()),
            f"{key} 验收记录须使用仓库内相对路径或 HTTP(S) 链接：{evidence}")
    repository_file(ROADMAP.parent / path, f"{key} 验收记录")


def audit(targets: dict[str, Target], passed: set[str]) -> dict:
    """Cross-check milestone counts, W ownership and all six integration checks."""
    review_required = []
    for key in sorted(passed):
        target = targets[key]
        missing = set(target.dependencies) - passed
        require(not missing, f"{key} 已登记通过，前置项 {sorted(missing)} 尚未通过，需复审")
        audit_evidence(key, target.evidence)
        for dep in target.dependencies:
            stamp = targets[dep].completed_at
            if stamp > target.completed_at:
                review_required.append(f"{key}（{target.completed_at}）早于前置项 {dep}（{stamp}），请核对复审记录")

    owners = {key: set() for key in TODOS}
    owners["W21"].add("M3")
    owners["W29"].add("M4")
    skills = set(targets["R01"].reference_skills)
    require(len(skills) == 6, "R01 应列齐六项开发参考 Skill")
    manifest = repository_file(Path("reference/sources.json"), "参考清单")
    sources = json.loads(manifest.read_text(encoding="utf-8"))
    require(isinstance(sources, list)
            and all(isinstance(s, dict) and isinstance(s.get("name"), str) for s in sources)
            and sorted(s["name"] for s in sources) == sorted(skills),
            "reference/sources.json 的 name 须与 R01 六项开发参考 Skill 一致")
    for key in UNITS:
        refs = targets[key].reference_skills
        require(len(refs) == len(set(refs)) and set(refs) <= skills, f"{key} 参考 Skill 重复或未知")
        for todo in targets[key].todos:
            require(todo not in {"W21", "W29"}, f"{todo} 由联合验收决定")
            owners[todo].add(key)

    counts, checks, todos = {}, set(), set()
    covered_units, covered_todos = [], []
    for line in repository_file(Path("TODO.md"), "待办").read_text(encoding="utf-8").splitlines():
        if re.match(r"^\|\s*\[M\d", line):
            cells = [c.strip() for c in line.strip("|").split("|")]
            require(len(cells) == 6, f"TODO 进度表列数错误：{line}")
            label, time, title, unit_range, count, todo_range = cells
            key, = linked_ids(label, "specs/roadmap.md", MILESTONES)
            require(re.findall(r'<a id="([^"]+)"></a>', title) == [key.lower()],
                    f"{key} TODO 锚点错误")
            units, scope = expand(unit_range, "R"), expand(todo_range, "W")
            require(key not in counts and scope == targets[key].todos
                    and set(scope) <= TODOS, f"{key} 重复或待办范围错误")
            require(set(units) == {r for w in scope for r in owners[w] if r in UNITS},
                    f"{key} 功能单元范围不一致")
            covered_units.extend(units)
            covered_todos.extend(scope)
            counts[key] = f"{len(passed.intersection(units))}/{len(units)}"
            require(counts[key] == count, f"{key} 已验收数应为 {counts[key]}")
            require(completion(key, time)[0] == targets[key].completed_at, f"{key} 完成时间不一致")
            continue

        item = re.fullmatch(r"- \[([ xX])\] \*\*([^*]+)\*\*\s+(.+)", line)
        if not item:
            continue
        mark, key, body = item.groups()
        checked = mark != " "
        if key in TODOS:
            require(key not in todos, f"重复待办：{key}")
            audit_todo(key, body, checked, owners[key], targets, passed)
            todos.add(key)
        else:
            require(key in skills and key not in checks, f"未知或重复的参考 Skill：{key}")
            ids = re.findall(r"R\d+", body.partition("。")[0])
            expected = {k for k in UNITS - {"R01"} if key in targets[k].reference_skills}
            require(sorted(ids) == sorted(expected), f"{key} 关联单元应为 {sorted(expected)}")
            require(checked == (expected | {"M3"} <= passed), f"{key} 勾选与关联单元、M3 不一致")
            checks.add(key)
    require(set(counts) == MILESTONES and sorted(covered_units) == sorted(UNITS)
            and sorted(covered_todos) == sorted(TODOS), "TODO 里程碑或范围缺失、重叠")
    require(todos == TODOS, f"缺少待办：{sorted(TODOS - todos)}")
    require(checks == skills, f"缺少参考 Skill 检查：{sorted(skills - checks)}")
    return {"counts": counts, "todos": len(todos), "reference_checks": len(checks),
            "review_required": review_required}


def main(argv: list[str]) -> int:
    """Print a single JSON response for successful, blocked and invalid requests."""
    result = {"ok": False, "errors": [], "eligible_milestones": [], "passed": []}
    code = 0
    try:
        if argv != ["audit"] and not (len(argv) > 1 and argv[0] == "inspect"):
            code = 2
            raise ValueError("用法：roadmap.py inspect R01 [R02 ...] 或 roadmap.py audit")
        selected = list(dict.fromkeys(argv[1:]))
        invalid = set(selected) - UNITS - MILESTONES
        if invalid:
            code = 2
            raise ValueError(f"仅接受路线图 R/M 编号，无效参数：{sorted(invalid)}")
        targets = read_roadmap()
        passed = {k for k, target in targets.items() if target.completed_at}
        result["passed"] = sorted(passed)
        result["eligible_milestones"] = milestones(targets, passed)
        if selected:
            result.update(inspect(targets, selected, passed))
            if result["missing"]:
                code = 1
                result["errors"].append("缺少批次外前置项，请核对 missing")
        else:
            result.update(audit(targets, passed))
        result["ok"] = code == 0
    except (ValueError, OSError) as exc:
        code = code or 3
        result["errors"].append(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
