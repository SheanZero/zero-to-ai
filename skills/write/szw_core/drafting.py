"""写稿的正文规则，只处理文字，不读写文件。

逐节写稿：哪些节已写，新节插在哪里，按多大范围给方式建议。
局部修改稿：原标题统一下移，文首和标为 keep 的段落须与原稿相同，衔接改动除外。
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import re
from typing import NamedTuple

import artifacts
from artifacts import DraftLine, draft_lines
from common import Problem

# 只有这两种状态的 04 可以缺节。
OPEN = ("outline_done", "drafting")


def missing(outline: Iterable[str], draft: Iterable[str]) -> list[str]:
    """按 03 的顺序列出 04 还没有的节。"""
    written = set(draft)
    return [sid for sid in outline if sid not in written]


def coverage(materials: dict, state: dict) -> tuple[list[str] | None, list[str] | None]:
    """已写和待写的节。没有有效的 03，或 04 过期、无法解析时，节号对不上，两项都是空值。"""
    broken = {*state["changed"], *state["stale"], *materials["errors"]}
    if "outline" not in materials["files"] or "outline" in broken or {"write"} & {*state["stale"], *materials["errors"]}:
        return None, None
    waiting = missing(materials["outline"], materials["draft"])
    return [sid for sid in materials["outline"] if sid not in waiting], waiting


def complete(outline: Iterable[str], draft: Iterable[str], stale: Iterable[str], section: str | None = None) -> bool:
    """所选范围的正文是否齐全且有效。单节只看该节，全文须写齐 03 的每一节，过期稿不算。"""
    outline = list(outline)
    return bool(outline) and "write" not in stale and not missing([section] if section else outline, draft)


def _newline(text: str) -> str:
    found = re.search(r"\r\n?|\n", text)
    return found[0] if found else "\n"


def place(draft: str, order: list[str], section: str, content: str) -> str:
    """已有的节原位替换。新节插在第一个排在它后面的节之前，没有时放在最后一节之后、附录之前。其余字节不变。"""
    blocks = artifacts._sections(draft, 2)
    if section in blocks:
        return artifacts.replace_section(draft, section, content)
    artifacts.check_section(section, content)
    later = set(order[order.index(section) + 1:])
    at = next((block.start for sid, block in blocks.items() if sid in later),
              max((block.end for block in blocks.values()), default=len(draft)))
    before, after = draft[:at], draft[at:]
    # 节与节之间留一个空行，原有的空行不增不减，补的换行随各自一侧的写法。
    ending = before[len(before.rstrip(" \t\r\n")):]
    gap = _newline(draft) * max(0, 2 - len(re.findall(r"\r\n?|\n", ending))) if before else ""
    return before + gap + (content.rstrip("\r\n") + _newline(content) * 2 + after if after else content)


class Part(NamedTuple):
    """原稿的一段，含标题行。文首没有节号和标题，也须保留。"""

    section: str | None
    title: str
    mark: str
    lines: tuple[DraftLine, ...]

    @property
    def kept(self) -> bool:
        return self.mark == "keep"


def _join(lines: Iterable[DraftLine]) -> str:
    return "".join(line.text + line.newline for line in lines)


def _blank(line: DraftLine) -> bool:
    return not line.text.strip(" \t")


def _trimmed(lines: Iterable[DraftLine]) -> list[str]:
    """比较用的各行文字，不含段末的空行。换行写法在分行时已经统一。"""
    lines = list(lines)
    while lines and _blank(lines[-1]):
        lines.pop()
    return [line.text for line in lines]


def _lowered(lines: list[DraftLine]) -> list[DraftLine]:
    """全部标题下移同样的级数，使最高一级成为三级，最多到六级。没有文字的标题也计入并下移。"""
    move = max(0, 3 - min((line.level for line in lines if line.level), default=3))
    result = []
    for line in lines:
        level = min(6, line.level + move) if line.level else 0
        text = line.text.replace("#", "#" * (1 + level - line.level), 1) if level else line.text
        result.append(line._replace(text=text, level=level))
    return result


def original_parts(text: str, sections: dict) -> list[Part] | None:
    """按 03 的 Original 把下移后的原稿切段，首项为文首。升级前确认的 03 没有 Original，无法对应，返回空值。"""
    if any(not section["original"] for section in sections.values()):
        return None
    rows = [(sid, row["title"], row["mark"]) for sid, section in sections.items() for row in section["original"]]
    lines = _lowered(draft_lines(text))
    starts = [number for number, line in enumerate(lines) if line.title]
    if ([lines[start].title for start in starts] != [title for _, title, _ in rows]
            or any(mark not in ("edit", "keep") for _, _, mark in rows)):
        raise Problem(9, "03 的 Original 与原稿标题对不上，请先用 /szw-outline 核对并重新确认大纲。")
    ends = [*starts[1:], len(lines)]
    return [Part(None, "", "keep", tuple(lines[:starts[0]])),
            *(Part(*row, tuple(lines[start:end])) for row, start, end in zip(rows, starts, ends))]


def _locate(parts: list[Part], before: str) -> tuple[int, int]:
    """原句在保留文字里的唯一位置，返回行号和字符下标。"""
    lines = [(line, part.kept) for part in parts for line in part.lines]
    spots = [(number, found.start()) for number, (line, kept) in enumerate(lines) if kept
             for found in re.finditer(f"(?={re.escape(before)})", line.text)]
    where = f"衔接改动的原句「{before}」"
    if not spots:
        if any(before in line.text for line, kept in lines if not kept):
            raise Problem(9, f"{where}在修改范围内，请直接改写，不必声明。")
        raise Problem(9, f"{where}不在保留的原稿文字里，请照抄原稿中的一句，不跨行。")
    if len(spots) > 1:
        raise Problem(9, f"{where}在保留的原稿文字里出现多次，请多抄几个字，使它只对应一处。")
    line = lines[spots[0][0]][0]
    if line.level or line.fenced:
        raise Problem(9, f"{where}是标题或代码围栏里的内容，不能改动，请另选正文里的句子。")
    return spots[0]


def bridged(parts: list[Part], bridges: list[dict]) -> list[Part]:
    """全部原句都在下移后的原稿上定位，再按原位置一次套用。标题和围栏结构须保持不变。"""
    spots = sorted((*_locate(parts, item["before"]), item["before"], item["after"]) for item in bridges)
    for (row, at, before, _), (next_row, next_at, other, _) in zip(spots, spots[1:]):
        if row == next_row and next_at < at + len(before):
            raise Problem(9, f"衔接改动的原句「{before}」和「{other}」位置重叠，请合并成一条。")
    lines = [line for part in parts for line in part.lines]
    for row, at, before, after in reversed(spots):
        text = lines[row].text
        lines[row] = lines[row]._replace(text=text[:at] + after + text[at + len(before):])
    # 替换后重新识别，与原来逐行比较。
    found = draft_lines("\ufeff" + _join(lines))
    old = [(line.level, line.title, line.fenced) for part in parts for line in part.lines]
    if [(line.level, line.title, line.fenced) for line in found] != old:
        raise Problem(9, "衔接改动的新句改变了标题或围栏结构，请改成普通的一句话。")
    result, start = [], 0
    for part in parts:
        result.append(part._replace(lines=tuple(found[start:start + len(part.lines)])))
        start += len(part.lines)
    return result


def lead(parts: list[Part]) -> str:
    """按节首次保存时放在最前的文首，只有空行时为空。"""
    return _join(parts[0].lines) if _trimmed(parts[0].lines) else ""


def original_draft(parts: list[Part]) -> dict:
    """供照抄的原文。各段依次相连就是下移标题并套用衔接改动后的原稿。"""
    sections = {}
    for part in parts[1:]:
        sections.setdefault(part.section, []).append(
            {"title": part.title, "mark": part.mark, "text": _join(part.lines)})
    return {"preface": _join(parts[0].lines), "sections": sections}


def against_original(parts: list[Part], content: str, section: str | None) -> tuple[str, str]:
    """润色比对用的原稿和新稿。只取写了的节，去掉节标题，因为原稿里没有它们。单节不含文首。"""
    blocks = artifacts._sections(content, 2)
    wanted = [section] if section else list(blocks)
    lead = "" if section else content[:min(block.start for block in blocks.values())]
    before = "".join(_join(part.lines) for part in parts
                     if part.section in wanted or (part.section is None and not section))
    return before, lead + "".join(content[blocks[sid].body:blocks[sid].end] for sid in wanted)


class _Mismatch(Exception):
    """一处不符。reached 为已经对上的行数，用来在多种对法中选走得最远的一种。"""

    def __init__(self, reached: int, detail: str) -> None:
        super().__init__(detail)
        self.reached = reached


def _quote(text: str | None, at: int = 0) -> str:
    """只引第一处不同附近的文字，保留行尾空格。"""
    if text is None:
        return "没有内容"
    start = at - 20 if at > 30 else 0
    return f"「{'…' if start else ''}{text[start:start + 60]}{'…' if len(text) > start + 60 else ''}」"


def _difference(wanted: str | None, found: str | None) -> str:
    at = next((number for number, (a, b) in enumerate(zip(wanted or "", found or "")) if a != b),
              min(len(wanted or ""), len(found or "")))
    return f"应为{_quote(wanted, at)}，现在为{_quote(found, at)}"


def _follow(lines: list[tuple[int, DraftLine]], part: Part, at: int) -> int:
    """保留段从 at 起逐行相同，返回结束位置。"""
    wanted = _trimmed(part.lines)
    for offset, text in enumerate(wanted):
        number, line = _at(lines, at + offset)
        if line is None or line.text != text:
            raise _Mismatch(at + offset, f"「{part.title}」第 {number} 行{_difference(text, line.text if line else None)}")
    return at + len(wanted)


def _at(lines: list[tuple[int, DraftLine]], at: int) -> tuple[int, DraftLine | None]:
    """取一行及其在 04 正文里的行号，越过节末时没有内容。"""
    if at < len(lines):
        return lines[at]
    return (lines[-1][0] + 1 if lines else 1), None


def _match(lines: list[tuple[int, DraftLine]], parts: list[Part], step: int, at: int, failed: dict) -> None:
    """从 at 起依次对上 parts[step:]，保留段固定，改写的段落可变。对不上时抛出走得最远的不符之处。

    相邻的改写段落已由调用方合并，所以改写段之后总是保留段或节末。failed 记下试过的位置，避免同名标题多时反复重试。
    """
    before = None if step == 0 else parts[step - 1]
    while True:
        while at < len(lines) and _blank(lines[at][1]):
            at += 1
        if step == len(parts) or not parts[step].kept:
            break
        at = _follow(lines, parts[step], at)
        before, step = parts[step], step + 1
    number, line = _at(lines, at)
    if step == len(parts):
        if line is not None:
            raise _Mismatch(at, f"「{before.title}」之后第 {number} 行{_difference(None, line.text)}")
        return
    # 改写的段落紧跟保留段时先有标题，否则分不清文字属于哪一段。
    if before is not None:
        if line is None or not line.level:
            raise _Mismatch(at, f"「{before.title}」之后第 {number} 行应为改写部分的标题行，"
                                f"现在为{_quote(line.text if line else None)}")
        at += 1
    if step + 1 == len(parts):
        return
    following = parts[step + 1]
    title = following.lines[0].text
    if before is not None and line.text == title:
        failure = _Mismatch(at, f"「{before.title}」之后第 {number} 行直接到了「{title}」，缺少改写部分的标题行")
    else:
        failure = _Mismatch(at, f"没有找到「{following.title}」，应有一行「{title}」")
    for start in range(at, len(lines)):
        if not lines[start][1].level or lines[start][1].text != title:
            continue
        if (step, start) not in failed:
            try:
                return _match(lines, parts, step + 1, start, failed)
            except _Mismatch as exc:
                failed[step, start] = exc
        failure = max(failure, failed[step, start], key=lambda item: item.reached)
    raise failure


def _merged(parts: Iterable[Part]) -> list[Part]:
    """相邻的改写段落合成一段，中间没有固定文字可以对照。"""
    result = []
    for part in parts:
        if part.kept or not result or result[-1].kept:
            result.append(part)
    return result


def _blocks(draft: str, order: list[str]) -> Iterator[tuple[str | None, list[tuple[int, DraftLine]]]]:
    """04 的文首和各节正文，带正文里的行号。节标题以外的一、二级标题在这里拒绝。"""
    section, body, seen = None, [], []
    for number, line in enumerate(draft_lines(draft), 1):
        if not 1 <= line.level <= 2:
            body.append((number, line))
            continue
        found = re.fullmatch(r"§([1-9][0-9]*)\.[ \t]+.+", line.title) if line.level == 2 else None
        sid = f"S{found[1]}" if found else None
        if sid not in order or sid in seen:
            raise _Mismatch(0, f"{section or '文首'} 第 {number} 行有多余的一、二级标题「{line.text}」，"
                                    "原稿的标题要按 original_draft 下移，也不另加文章标题和附录")
        if seen and order.index(sid) < order.index(seen[-1]):
            raise _Mismatch(0, f"{sid} 的顺序与原稿不同，应在 {seen[-1]} 之前")
        yield section, body
        section, body = sid, []
        seen.append(sid)
    yield section, body


def _compare(parts: list[Part], draft: str) -> None:
    order = list(dict.fromkeys(part.section for part in parts[1:]))
    for section, body in _blocks(draft, order):
        try:
            if section is None:
                wanted, found = _trimmed(parts[0].lines), _trimmed(line for _, line in body)
                if wanted != found:
                    at = next((n for n, (a, b) in enumerate(zip(wanted, found)) if a != b), min(len(wanted), len(found)))
                    texts = (lines[at] if at < len(lines) else None for lines in (wanted, found))
                    raise _Mismatch(at, f"第 {at + 1} 行{_difference(*texts)}")
            else:
                _match(body, _merged(part for part in parts if part.section == section), 0, 0, {})
        except _Mismatch as exc:
            raise _Mismatch(exc.reached, f"{section or '文首'} {exc}") from None


def check_kept(slug: str, parts: list[Part], draft: str) -> None:
    """文首和已写各节的保留段须与原稿加上已确认的衔接改动相同，还没写的节不查。"""
    last = parts[-1]
    if last.kept:
        try:
            list(artifacts.markdown_lines(_join(last.lines)))
        except Problem:
            raise Problem(9, f"{slug} 的原稿「{last.title}」有未闭合的代码围栏，又标为保留，04 无法原样保存。"
                             f"请用 /szw-discuss {slug} 改起草方式或范围，或补齐围栏后重新导入。") from None
    try:
        _compare(parts, draft)
    except _Mismatch as exc:
        raise Problem(9, f"{slug} 的 04-draft.md 与保留的原稿不符：{exc}。请还原这处文字，"
                         "或用 bridges 逐句声明衔接改动并取得作者确认，"
                         f"或用 /szw-discuss {slug} 扩大修改范围。") from None
