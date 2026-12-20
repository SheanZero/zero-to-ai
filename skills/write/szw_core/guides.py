"""用原始字节区间预览和刷新双指引，确认只对同一份候选有效。"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import unified_diff
from hashlib import sha256
import json
from pathlib import Path
import re

from common import (FORMAT_PREFIX, FORMAT_TAG, FORMAT_VERSION, FormatConflict, Problem,
                    check_tag, check_version, find_root, markdown_output, safe_path)
import storage

TEMPLATES = Path(__file__).resolve().parents[1] / "szw-init/templates"
GUIDES = ("CLAUDE.md", "AGENTS.md")
RECORD = ".zero/guides.json"
START = re.compile(rb"<!-- szw-init:auto-start \[section: ([a-z][a-z0-9-]*), version: \d+(?:\.\d+)*\] -->")
END = re.compile(rb"<!-- szw-init:auto-end \[section: ([a-z][a-z0-9-]*)\] -->")
# 预留整个标记前缀。带拼写错误、额外文字或空白的标记不能悄悄变成普通段落。
RESERVED = re.compile(rb"<!--\s*szw\b|szw-init\s*:|auto-(?:start|end)\s*\[section", re.I)


@dataclass(frozen=True)
class Block:
    start: int
    stop: int
    raw: bytes


def parse(raw: bytes, filename: str) -> dict[str, Block]:
    """仅识别独占一行的成对标记。结束标记后的换行也属于区外。"""
    result = {}
    current = None
    versioned = False
    offset = 0
    for number, line in enumerate(raw.splitlines(keepends=True), 1):
        body = line.rstrip(b"\r\n")
        start = START.fullmatch(body)
        end = END.fullmatch(body)
        if FORMAT_PREFIX.search(body):
            if versioned or current or result:
                raise FormatConflict(filename, "指引格式版本行重复或位置不明")
            check_tag(filename, body)
            versioned = True
        elif start and current is None and start[1].decode() not in result:
            current = start[1].decode()
            begin = offset
        elif end and end[1].decode() == current:
            stop = offset + len(body)
            result[current] = Block(begin, stop, raw[begin:stop])
            current = None
        elif RESERVED.search(body):
            raise Problem(9, f"{filename} 第 {number} 行标记损坏或重复，请修正成对标记后重新预览。")
        offset += len(line)
    if current:
        raise Problem(9, f"{filename} 区块 {current} 缺少结束标记，请修正后重新预览。")
    return result


def optional_file(root: Path, name: str) -> bytes | None:
    """只从目标内的普通文件取原字节，区分缺失和空文件。"""
    path = safe_path(root, name)
    if path.is_dir():
        raise Problem(9, f"{name} 是目录，请检查文件冲突并重试。")
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def template(name: str) -> bytes:
    """安装副本提供候选，不能从专栏动态指定模板路径。"""
    try:
        raw = safe_path(TEMPLATES, name).read_bytes()
        raw.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise Problem(9, f"无法读取指引模板 {name}，请检查同版安装。") from exc
    if not parse(raw, name):
        raise Problem(9, f"指引模板 {name} 缺少受管区，请检查同版安装。")
    return raw


def digest(raw: bytes | None) -> str | None:
    return None if raw is None else sha256(raw).hexdigest()


def encode(record: dict) -> bytes:
    return (json.dumps(record, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()


def append(original: bytes, extra: bytes) -> bytes:
    """保留无末尾换行的原文，追加时补足一个行边界。"""
    boundary = b"\n" if original and not original.endswith((b"\r", b"\n")) else b""
    return original + boundary + extra


def initial(root: Path, title: str) -> dict[str, bytes]:
    """新建时只向无标记的作者文件末尾添加指引。"""
    updates = {}
    record = {"format_version": FORMAT_VERSION}
    for name in GUIDES:
        existing = optional_file(root, name) or b""
        if parse(existing, name):
            raise Problem(9, f"{name} 已有受管区，请另选独立目录建栏。")
        content = template(name).replace(b"<column_name>", title.encode())
        updates[name] = append(existing, markdown_output(name, content))
        for section, block in parse(updates[name], name).items():
            record[f"{name}:{section}"] = digest(block.raw)
    updates[RECORD] = encode(record)
    return updates


def read_record(raw: bytes | None) -> dict:
    """缺失、格式错误或摘要不匹配，均不能证明区块未经手改。"""
    trusted = True

    def unique(items: list[tuple[str, object]]) -> dict:
        nonlocal trusted
        result = dict(items)
        if len(result) != len(items):
            if sum(key == "format_version" for key, _ in items) > 1:
                raise FormatConflict(RECORD, "format_version 字段重复")
            trusted = False
        return result

    try:
        data = json.loads(raw or b"{}", object_pairs_hook=unique)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(data, dict):
        return {}
    if "format_version" in data:
        check_version(RECORD, data["format_version"])
    if not trusted:
        return {}
    return {key: value for key, value in data.items()
            if re.fullmatch(r"(CLAUDE|AGENTS)\.md:[a-z][a-z0-9-]*", key)
            and (value is None or isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value))}


def diff(key: str, before: bytes, after: bytes) -> str:
    """仅展示目标区块，区外原文不会被带进对话。"""
    def lines(blob: bytes) -> list[str]:
        return blob.decode("utf-8", "backslashreplace").splitlines(keepends=True)

    return "".join(line if line.endswith("\n") else line + "\n"
                   for line in unified_diff(lines(before), lines(after), key, key))


def preview(root: Path, only: list[str] | None) -> tuple[dict, dict[str, bytes]]:
    """两份文件全部通过结构检查后才给出可提交的版本。"""
    previous = optional_file(root, RECORD)
    record = read_record(previous)
    changes = []
    required = []
    updates = {}
    inputs = {RECORD: digest(previous)}
    selected = set(only or [])
    for filename in GUIDES:
        original = optional_file(root, filename)
        source = template(filename)
        inputs[filename] = digest(original)
        inputs["template/" + filename] = digest(source)
        raw = original or b""
        old = parse(raw, filename)
        first = not old and not FORMAT_PREFIX.search(raw)
        new = parse(source, filename)
        result = bytearray()
        cursor = 0
        for section in [*old, *(s for s in new if s not in old)]:
            key = f"{filename}:{section}"
            block = old.get(section)
            before = block.raw if block else b""
            after = new[section].raw if section in new else b""
            eol = b"\r\n" if b"\r\n" in (before or raw) else b"\n"
            after = after.replace(b"\r\n", b"\n").replace(b"\n", eol)
            active = not selected or key in selected
            if before == after:
                action = "keep"
            elif not before:
                action = "add"
            elif not after:
                action = "remove"
            elif digest(before) == record.get(key):
                action = "update"
            else:
                action = "edited"
            changes.append({"key": key, "action": action, "selected": active,
                            "diff": diff(key, before, after) if active else ""})
            if not active or action == "keep":
                continue
            if action in ("edited", "remove"):
                required.append(key)
            if block:
                result.extend(raw[cursor:block.start])
                result.extend(after)
                cursor = block.stop
            else:
                if cursor < len(raw):
                    result.extend(raw[cursor:])
                    cursor = len(raw)
                if result and not result.endswith((b"\n", b"\r")):
                    result.extend(eol)
                if first:
                    result.extend(FORMAT_TAG + eol)
                    first = False
                result.extend(after + eol)
            # null 记住已经确认删除的区块。重复预览同一选区时不误报为拼写错误。
            record[key] = digest(after) if after else None
        result.extend(raw[cursor:])
        if result != raw:
            parse(bytes(result), filename)
            updates[filename] = bytes(result)
    removed = {key for key, value in record.items() if value is None}
    if selected.difference(removed, (item["key"] for item in changes)):
        raise Problem(9, "指引选区不存在，请先运行 guides 核对文件和区块名。")
    record["format_version"] = FORMAT_VERSION
    if updates and encode(record) != previous:
        updates[RECORD] = encode(record)
    binding = {
        "root": digest(str(root.resolve()).encode()), "operation": "guides",
        "inputs": inputs, "only": sorted(selected), "required": required,
        "candidate": {key: digest(value) for key, value in updates.items()},
    }
    return {"version": digest(encode(binding)), "changes": changes, "required": required}, updates


def refresh(root: Path, only: list[str] | None, request: dict | None) -> dict:
    """确认和候选在锁内重新核对。强制选项也没有越过确认的路径。"""
    report, updates = preview(root, only)
    if request is None:
        return report

    def verify(current: dict) -> None:
        if request.get("version") != current["version"]:
            raise Problem(10, "双指引缺少版本或预览已过期，请重新运行 guides 预览并确认。")
        confirmed = request.get("confirm", [])
        if (not isinstance(confirmed, list) or not all(isinstance(k, str) for k in confirmed)
                or sorted(confirmed) != sorted(current["required"])):
            raise Problem(9, "双指引确认与需要改写或移除的区块不符，请逐块确认或用 --only 重新预览。")

    def check() -> None:
        verify(preview(find_root(root), only)[0])

    verify(report)
    if updates:
        storage.apply(root, updates, check=check)
    return {"updated": list(updates), "changes": report["changes"]}
