"""03 每节的字段检查。只核对写法和引用，证据能否支撑结论由作者和宿主判断。"""

from __future__ import annotations

import re

from artifacts import (FIELD_START, SECTION_FIELDS, SOURCE_KEYS, _sections, draft_headings, fields, markdown_lines,
                       same_source, split_parts)
from common import Problem, is_blank
from diagnosis import unexplained

MARKS = ("edit", "keep")
_ORIGINAL = re.compile(FIELD_START + r"\*\*Original\*\*[:：].*")
STRUCTURES = ("infographic", "scene", "flowchart", "comparison", "framework", "timeline")


def _single(sid: str, body: str) -> None:
    """读者问题、反例和读者收获各恰有一行。没有反例时要写明原因。"""
    for name in SECTION_FIELDS.values():
        values = fields(body, name)
        if len(values) != 1 or is_blank(values[0]):
            raise Problem(9, f"{sid} 须有且只有一行非空的 {name}，请补齐或合并后重试。")
        if name == SECTION_FIELDS["counter"] and unexplained(values[0]):
            raise Problem(9, f"{sid} 的 {name} 请写明反例，没有时写明原因。")


def _sources(sid: str, body: str, claims: list[str], known: dict[str, list[dict]]) -> None:
    """每条出处须是本节某个主张自己在 02 里的出处，每个主张至少一条。"""
    cited = set()
    for value in fields(body, "Source"):
        row = split_parts(value)
        if len(row) != 3 or any(is_blank(part) for part in row):
            raise Problem(9, f"{sid} 的 Source 须写作「C 编号 | 来源 | 位置」，请照抄 02 里该主张出处的前两段。")
        cid, *place = row
        if cid not in claims:
            raise Problem(9, f"{sid} 的 Source 引用了 {cid}，但本节的 Core claim 没有它，请核对编号。")
        source = dict(zip(SOURCE_KEYS, place))
        if not any(same_source(source, item) for item in known[cid]):
            raise Problem(9, f"{sid} 的 Source 与 02 中 {cid} 的出处都对不上，请照抄 {cid} 自己的来源和位置。")
        cited.add(cid)
    if missing := [cid for cid in claims if cid not in cited]:
        raise Problem(9, f"{sid} 缺少 {', '.join(missing)} 的 Source，请为每个主张至少写一条出处。")


def _visuals(sid: str, body: str) -> None:
    for value in fields(body, "Visual"):
        row = split_parts(value)
        if len(row) != 2 or row[0] not in STRUCTURES or is_blank(row[1]):
            raise Problem(9, f"{sid} 的 Visual 须写作「结构 | 读者要看懂什么」，结构请从 {'、'.join(STRUCTURES)} 中选择，"
                             "不需要图就删去这一行。")


def _kept(sid: str, body: str) -> None:
    """保留的文字没有查证过，也不改动，不能挂上主张、出处或图位。"""
    if extra := [name for name in ("Core claim", "Source", "Visual", *SECTION_FIELDS.values()) if fields(body, name)]:
        raise Problem(9, f"{sid} 的原稿标题都标为 keep，只写 Original，请移除 {'、'.join(extra)}。")


def check(text: str, parsed: dict) -> None:
    """提交和重验共用。parsed 是同一份 03 与有效 01、02 的解析结果，缺证已在此前检查。"""
    known = parsed["research_sources"]
    sections = parsed["outline"]
    used = {cid for section in sections.values() for cid in section["claims"]}
    if bare := sorted(used - known.keys(), key=lambda cid: int(cid[1:])):
        raise Problem(5, f"02 的 {', '.join(bare)} 没有可用的 Source，请先更新 02 的诊断，再保存大纲。")
    for sid, block in _sections(text, 3).items():
        body = text[block.body:block.end]
        for row in sections[sid]["original"]:
            if row["mark"] not in MARKS or not row["title"]:
                raise Problem(9, f"{sid} 的 Original 须写作「原稿标题 | edit」或「原稿标题 | keep」，请核对标记。")
        if sections[sid]["part"] == "keep":
            _kept(sid, body)
            continue
        _single(sid, body)
        _sources(sid, body, sections[sid]["claims"], known)
        _visuals(sid, body)


def scoped(meta: dict) -> bool:
    """以标题列表为范围的局部修改稿，大纲要逐个对应原稿标题。整篇范围没有标题可对应。"""
    return isinstance(meta.get("edit_scope"), list)


def _expected(original: str, scope: list[str]) -> list[tuple[str, str]]:
    """点名的标题连同它下面的子标题都要改，到下一个同级或更高级标题为止。"""
    rows = []
    inside = None
    for level, title in draft_headings(original):
        if inside is not None and level <= inside:
            inside = None
        if inside is None and title in scope:
            inside = level
        rows.append((title, MARKS[0] if inside is not None else MARKS[1]))
    return rows


def check_original(sections: dict, meta: dict, original: str | None) -> None:
    """核对 Original 与原稿标题。提交、重验和正文未变的重交都要经过这里。"""
    if not scoped(meta):
        if used := [sid for sid, section in sections.items() if section["original"]]:
            raise Problem(9, f"{used[0]} 写了 Original，它只用于以标题为范围的局部修改稿，请移除。")
        return
    if bare := [sid for sid, section in sections.items() if not section["original"]]:
        raise Problem(9, f"{bare[0]} 没有 Original。局部修改不能新增节，请写明它对应哪个原稿标题，或先回讨论改起草方式。")
    found = [(sid, row["title"], row["mark"]) for sid, section in sections.items() for row in section["original"]]
    expected = _expected(original or "", meta["edit_scope"])
    for (sid, title, mark), (wanted, wanted_mark) in zip(found, expected):
        if title != wanted:
            raise Problem(9, f"{sid} 的 Original「{title}」与原稿不符，这里应为「{wanted}」。请按原稿顺序逐个列出标题，"
                             "不调序、不增减、不拆开，需要时先回讨论改起草方式。")
        if mark != wanted_mark:
            raise Problem(9, f"{sid} 的 Original「{title}」应标为 {wanted_mark}。请只把修改范围内的标题和它们的子标题标为 edit。")
    if len(found) > len(expected):
        sid, title, _ = found[len(expected)]
        raise Problem(9, f"{sid} 的 Original「{title}」在原稿里没有对应的标题，请移除。")
    if len(found) < len(expected):
        raise Problem(9, f"大纲漏了原稿标题「{expected[len(found)][0]}」，请按原稿顺序补上。")


def missing(sections: dict, meta: dict) -> list[str]:
    """升级前确认的旧大纲缺哪些字段，逐节列出，没有缺漏时为空。"""
    names = {"question": SECTION_FIELDS["question"], "sources": "Source", "counter": SECTION_FIELDS["counter"],
             "payoff": SECTION_FIELDS["payoff"]}
    gaps = []
    for sid, section in sections.items():
        absent = [name for key, name in names.items() if not section[key]] if section["part"] != "keep" else []
        if scoped(meta) and not section["original"]:
            absent.append("Original")
        if absent:
            gaps.append(f"{sid} 的 {'、'.join(absent)}")
    return gaps


def split_scope(sections: dict, meta: dict) -> tuple[list[str], list[str]]:
    """分出可以交给外部工具的节和留在本地的节。局部修改稿只有全部要改的节可以发送。"""
    local = [sid for sid, section in sections.items() if scoped(meta) and section["part"] != "edit"]
    return [sid for sid in sections if sid not in local], local


def without_original(text: str) -> str:
    """发送前去掉 Original 行，其余文字逐字不变。围栏和引用里的示例不动。"""
    kept, at = [], 0
    for start, end, line in markdown_lines(text):
        if _ORIGINAL.fullmatch(line):
            kept.append(text[at:start])
            at = end
    return "".join(kept) + text[at:]
