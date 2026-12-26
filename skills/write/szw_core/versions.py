"""阶段准备版本。只核对输入和可能写入的原始字节，不用状态摘要代替原件。"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

from artifacts import FILES
from column import CONFIG, SLUG, STATE, index_row, parse_config
from common import (ORIGINAL, FormatConflict, Problem, article_header, article_version, checked_directory,
                    find_root, managed_document, markdown_prefix, read_markdown, safe_path)


def _file(root: Path, name: str) -> str | None:
    """None 专指尚不存在，空文件也有独立摘要。"""
    path = safe_path(root, name)
    try:
        with path.open("rb") as stream:
            parts = name.split("/")
            article = len(parts) == 3 and parts[0] == "articles"
            if name == CONFIG:
                data = stream.read()
                parse_config(data)
                return sha256(data).hexdigest()
            prefix = b""
            if managed_document(name) or (article and parts[-1] in FILES.values()):
                prefix = b"".join(markdown_prefix(stream, name))
            elif article and parts[-1] == "ARTICLE.md":
                prefix = article_header(stream)
                article_version(name, prefix)
            # 版本绑定整个原件，归档附件和历史快照保持流式读取。
            digest = sha256(prefix)
            for block in iter(lambda: stream.read(1 << 20), b""):
                digest.update(block)
            return digest.hexdigest()
    except FileNotFoundError:
        return None


def _original(root: Path, slug: str) -> str | None:
    """绑定导入原件的原字节。是否与记录相符由准备判断，这里只保证变化后旧版本失效。"""
    path = root / "articles" / slug / ORIGINAL
    try:
        return sha256(path.read_bytes()).hexdigest() if stat.S_ISREG(path.lstat().st_mode) else "special"
    except FileNotFoundError:
        return None
    except OSError:
        return "unreadable"


def _documents(root: Path, folder: str, *, history: bool = False) -> dict[str, str | None]:
    """签入单层 Markdown 的名称与内容，包括证据追加和下一份快照的候选位置。"""
    directory = checked_directory(root, folder)
    if not directory.exists():
        return {folder: None}
    files: dict[str, str | None] = {folder: "dir"}
    for path in directory.iterdir():
        if history and path.name != "INDEX.md" and not re.match(r"^[0-9]+-", path.name):
            continue
        if path.name.endswith(".md"):
            name = f"{folder}/{path.name}"
            files[name] = _file(root, name)
    return files


def _archive(root: Path, slug: str) -> dict[str, str | None]:
    """归档移动整个目录，包含作者的附件、隐藏文件和空目录。不能穿过链接或嵌套专栏。"""
    destination = f"articles/archived/{slug}"
    target = safe_path(root, destination)
    # 目标已占用时由归档命令拒绝移动，不打开冲突目录里的其他稿件。
    files = {destination: "occupied" if target.exists() else None}
    todo = [f"articles/{slug}"]
    while todo:
        folder = todo.pop()
        directory = checked_directory(root, folder)
        files[folder] = "dir"
        for child in directory.iterdir():
            name = f"{folder}/{child.name}"
            if safe_path(root, name).is_dir():
                todo.append(name)
            else:
                files[name] = _file(root, name)
    return files


def _inputs(root: Path, slug: str, stage: str, action: str) -> dict[str, str | None]:
    """与 reading.prepare 的资料范围同步。只绑定索引格式和本篇的索引行，允许其他行移动或更新。"""
    with safe_path(root, STATE).open("rb") as stream:
        header, state = read_markdown(stream, STATE)
    row = index_row(state, slug)
    if row is None:
        raise Problem(9, f"{slug} 缺少索引行，请核对 STATE.md。")
    inputs = {STATE: sha256(header + row).hexdigest()}
    if action == "abort":
        inputs.update(_archive(root, slug))
        return inputs

    # 01–05 都要参与定位、C/S 引用与过期判定，即使只重写其中一节。
    names = [f"articles/{slug}/{file}" for file in ("ARTICLE.md", *FILES.values())]
    names.extend((CONFIG, "COLUMN.md", "EDITORIAL_CONTEXT.md"))
    inputs.update((name, _file(root, name)) for name in names)
    inputs[f"articles/{slug}/{ORIGINAL}"] = _original(root, slug)
    inputs.update(_documents(root, "editorial-adr"))
    if stage in ("research", "review"):
        inputs.update(_documents(root, ".zero/evidence"))
    if stage in ("write", "review"):
        inputs.update(_documents(root, "glossary"))
        inputs.update(_documents(root, f".zero/writing-history/{slug}", history=True))
        inputs[".zero/style-profile.md"] = _file(root, ".zero/style-profile.md")
    return inputs


def _target(root: Path, slug: str, stage: str) -> Path:
    """先检查根目录和恢复现场，再核实名字，错误中不输出传入路径。"""
    try:
        root = find_root(root)
    except Problem as exc:
        if exc.code == 11:
            raise Problem(11, "专栏写入尚未完成，请用 recover 检查。") from None
        raise Problem(exc.code, "请检查专栏格式和配置，旧版请另建专栏。") from None
    if (not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in ("archived", "quick")
            or not isinstance(stage, str) or stage not in FILES):
        raise Problem(9, "目标无效，请核对文章与阶段。")
    return root


def validate_scope(stage: str, action: str, section: str | None, rerun: bool) -> None:
    """先检查调用端指定的操作。合法范围间的版本错用由 verify 单独报告。"""
    if action not in ("commit", "revalidate", "abort") or (action == "abort" and stage != "discuss"):
        raise Problem(9, "操作无效，请核对阶段和操作名，只有讨论可以归档。")
    if section is not None and (stage != "write" or action != "commit"
                                or not isinstance(section, str) or not re.fullmatch(r"S[1-9][0-9]*", section)):
        raise Problem(9, "仅写稿提交可以只写一节，请指定 03 里的节号，例如 S2。")
    if not isinstance(rerun, bool) or (rerun and action != "commit"):
        raise Problem(9, f"{action} 与重做不兼容，请去掉 --rerun。")


def _version(root: Path, slug: str, stage: str, action: str, section: str | None, rerun: bool) -> str:
    validate_scope(stage, action, section, rerun)
    try:
        data = {
            "format": _file(root, ".zero/FORMAT"),
            "root": sha256(os.fsencode(root.resolve(strict=True))).hexdigest(),
            "slug": slug, "stage": stage, "action": action, "section": section, "rerun": rerun,
            "inputs": _inputs(root, slug, stage, action),
        }
        return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    except FormatConflict:
        raise
    except Problem as exc:
        raise Problem(exc.code, str(exc).replace(str(root) + os.sep, "")) from None
    except OSError:
        raise Problem(9, f"{slug} 资料不可读，请检查路径和访问权限并重新准备。") from None


def issue(root: Path, slug: str, stage: str, *, action: str = "commit",
          section: str | None = None, rerun: bool = False) -> str:
    """选稿后、读取准备材料前签发。读完后再核对，防止给旧上下文签发新版本。"""
    root = _target(root, slug, stage)
    return _version(root, slug, stage, action, section, rerun)


def verify(root: Path, slug: str, stage: str, version: object, *, action: str = "commit",
           section: str | None = None, rerun: bool = False) -> None:
    """按实际操作复算，不从请求中的版本推断操作、目标或范围，也不补签。"""
    root = _target(root, slug, stage)
    stale = Problem(10, f"{slug} 的 {stage} 版本缺失、过期或范围不符，请重新准备并确认。")
    if not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{64}", version):
        raise stale
    try:
        current = _version(root, slug, stage, action, section, rerun)
    except FormatConflict:
        raise
    except Problem as exc:
        if exc.code in (1, 3, 11):
            raise
        raise stale from None
    if current != version:
        raise stale
