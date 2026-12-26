"""读写端共用的阶段引用规则。files 按 discuss/research/outline/write/review 存原文。

01  ## Supporting Claims 下顶格的 - 列表按顺序定义 C1…Cn，续行可缩进。提交时另查必填小节。
02  ### C1 + C2 — 说明。证据与诊断可各提一次。同一组编号可用逗号分隔。
    诊断字段另由 diagnosis.py 在提交和重验时检查。
03  #### S1 · C1 是论点小标题。每节 ### §2. 标题 下有且只有一条
    - **Core claim**：C1 + C2。可把编号放在接下来的缩进行。全是保留标题的节除外。
    其余字段在这里从宽读取，提交和重验时由 outline.py 检查。
04  ## §2. 标题 定义 S2，到下一个 H1、H2 或文末为止。允许普通标题。
05  #### I1 · HIGH · `fact` · `S2 §3`。位置用单个 S 编号加可选说明或 overall。

仅约定的结构字段建立关系，正文按原文保留。此处校验引用，不裁决阶段是否
就绪。提交应严格解析截至本阶段的原文，核验必需阶段、确认和业务条件。
tolerant 仅供展示过期材料，调用方必须显示 errors，不能据此放行。
"""

from __future__ import annotations

from collections.abc import Iterator
from html import unescape
from pathlib import Path
import re
from typing import NamedTuple
from unicodedata import category, normalize

from common import Problem, find_root, identifier, is_blank, read_markdown, safe_path


FILES = {
    "discuss": "01-brief.md",
    "research": "02-research.md",
    "outline": "03-outline.md",
    "write": "04-draft.md",
    "review": "05-review.md",
}
# 01 除主旨和主张外的必填小节，依次为读者收获、承诺、待查证据和不写的范围。
BRIEF_SECTIONS = ("Reader Payoff", "Promise", "Evidence Needed", "Out of Scope")
# 03 每节恰有一行的字段，键为返回结果里的名称。
SECTION_FIELDS = {"question": "Reader question", "counter": "Counterargument", "payoff": "Reader payoff"}
# 02 的 Source 六段在返回结果里的名称，前两段用来与 03 对照。
SOURCE_KEYS = ("name", "place", "event", "published", "checked", "state")
SEPARATOR = " | "

_HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*))?$")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)$")
# 字段行的开头。三种列表符号都算，也可以不用列表。
FIELD_START = r" {0,3}(?:[-+*][ \t]+)?"


class Heading(NamedTuple):
    """原文字符下标。text[start:end] 含标题，text[body:end] 只含正文。"""

    title: str
    start: int
    body: int
    end: int


def markdown_lines(text: str) -> Iterator[tuple[int, int, str]]:
    """只分割 CR/LF，不让引用、围栏示例及缩进代码中的标记参与解析。"""
    close = None
    for line in re.finditer(r"([^\r\n]*)(?:\r\n?|\n|$)", text):
        raw = line[1]
        if close:
            if close.fullmatch(raw):
                close = None
            continue
        if raw.startswith(("    ", "\t")) or raw.lstrip().startswith(">"):
            continue
        fence = _FENCE.fullmatch(raw)
        if fence and (fence[1][0] == "~" or "`" not in fence[2]):
            mark = fence[1]
            close = re.compile(r" {0,3}" + mark[0] + "{" + str(len(mark)) + r",}[ \t]*")
            continue
        yield line.start(), line.end(), raw
    if close:
        raise Problem(9, "代码围栏未闭合，请补齐结束标记后重试。")


def headings(text: str, level: int = 2) -> list[Heading]:
    """按出现顺序列出指定级别的 ATX 标题。遇到同级或更高级的标题结束。"""
    result = []
    current = None
    for start, body, raw in markdown_lines(text):
        match = _HEADING.fullmatch(raw)
        if not match or len(match[1]) > level:
            continue
        if current:
            result.append(Heading(*current, start))
            current = None
        if len(match[1]) == level:
            title = re.sub(r"[ \t]+#+[ \t]*$", "", match[2] or "").strip()
            current = (title, start, body)
    if current:
        result.append(Heading(*current, len(text)))
    return result


def fields(text: str, name: str) -> list[str]:
    """只取结构字段，忽略围栏代码及引用里的示例。"""
    pattern = re.compile(FIELD_START + r"\*\*" + re.escape(name) + r"\*\*[:：]\s*(.*)")
    return [match[1].strip() for _, _, line in markdown_lines(text) if (match := pattern.fullmatch(line))]


def draft_titles(text: str) -> list[str]:
    """列出作者原稿的 ATX 标题文字。"""
    return [title for _, title in draft_headings(text)]


def draft_headings(text: str) -> list[tuple[int, str]]:
    """按先后列出作者原稿标题的级别和文字，不含没有文字的标题。"""
    return [(line.level, line.title) for line in draft_lines(text) if line.title]


class DraftLine(NamedTuple):
    """作者原稿的一行。level 为 0 表示不是标题，fenced 含围栏的起止行。"""

    text: str
    newline: str
    level: int = 0
    title: str = ""
    fenced: bool = False


def draft_lines(text: str) -> list[DraftLine]:
    """逐行识别原稿的标题和围栏。原稿不是受管文件，未闭合的围栏到文末都算代码，不报错。"""
    parts = re.split(r"(\r\n?|\n)", text.removeprefix("\ufeff"))
    lines = []
    close = None
    for raw, newline in zip(parts[::2], (*parts[1::2], "")):
        fence = None if close else _FENCE.fullmatch(raw)
        if close:
            close = None if close.fullmatch(raw) else close
            lines.append(DraftLine(raw, newline, fenced=True))
        elif fence and (fence[1][0] == "~" or "`" not in fence[2]):
            close = re.compile(r" {0,3}" + fence[1][0] + "{" + str(len(fence[1])) + r",}[ \t]*")
            lines.append(DraftLine(raw, newline, fenced=True))
        elif match := _HEADING.fullmatch(raw):
            title = re.sub(r"[ \t]+#+[ \t]*$", "", f" {match[2] or ''}").strip()
            lines.append(DraftLine(raw, newline, len(match[1]), title))
        else:
            lines.append(DraftLine(raw, newline))
    return lines


def rule_index(text: str) -> list[dict[str, str]]:
    """列出 ## N. 标题 下顶格的 M. 条目，引用写作 §N.M。紧随条目的缩进行并入同一条。"""
    rules = []
    chapters = set()
    for h in headings(text):
        chapter = re.fullmatch(r"([0-9]+)\.[ \t]+(.+)", h.title)
        if not chapter:
            continue
        number = int(chapter[1])
        if number in chapters:
            raise Problem(9, f"第 {number} 章的编号重复，请改为不同的章节编号。")
        chapters.add(number)
        items = {}
        current = end = None
        for start, stop, line in markdown_lines(text[h.body:h.end]):
            item = re.fullmatch(r"([0-9]+)\.[ \t]+(.*\S)[ \t]*", line)
            if item:
                current = int(item[1])
                if current in items:
                    raise Problem(9, f"§{number}.{current} 的条目编号重复，请改为不同的编号。")
                items[current] = item[2]
            elif current is not None and start == end and line.startswith("  ") and line.strip():
                items[current] += " " + line.strip()
            else:
                current = None
            end = stop
        rules.extend({"id": f"{number}.{key}", "section": chapter[2], "text": value}
                     for key, value in items.items())
    return rules


def brief_thesis(text: str) -> str:
    """提交与回填共用同一个主旨。仅提取 C 编号时不要求 01 已写完。"""
    blocks = [h for h in headings(text) if h.title == "Thesis"]
    if len(blocks) != 1 or not (thesis := text[blocks[0].body:blocks[0].end].strip()):
        raise Problem(9, "01-brief.md 请只保留一个非空的 ## Thesis。")
    return thesis


def check_brief(text: str) -> None:
    """只在提交和重验 01 时检查有无，内容是否成立由作者确认。旧 01 缺节不拦下游准备。"""
    found = headings(text)
    for title in BRIEF_SECTIONS:
        blocks = [text[h.body:h.end] for h in found if h.title == title]
        if len(blocks) != 1:
            raise Problem(9, f"01-brief.md 须有且只有一个 ## {title}，请补齐或合并后重试。")
        if is_blank(blocks[0]):
            raise Problem(9, f"01-brief.md 的 ## {title} 没有内容，请补充，确实没有时写明原因。")


def _brief(text: str) -> dict[str, str]:
    blocks = [h for h in headings(text) if h.title == "Supporting Claims"]
    if len(blocks) != 1:
        raise Problem(9, "需要唯一的 ## Supporting Claims。")
    body = text[blocks[0].body:blocks[0].end]
    starts = [start for start, _, line in markdown_lines(body) if re.match(r"[-+*](?:[ \t]|$)", line)]
    if not starts:
        raise Problem(9, "Supporting Claims 需要顶格的主张列表。")
    claims = {}
    for n, (start, end) in enumerate(zip(starts, starts[1:] + [len(body)]), 1):
        claim = re.sub(r"(?m)^  ", "", body[start + 1:end].strip())
        if not claim:
            raise Problem(9, f"主张 C{n} 为空。")
        claims[f"C{n}"] = claim
    return claims


def _references(value: str, claims: dict | None) -> list[str]:
    """整项解析，不能从非法组合中只取合法片段。"""
    ids = re.split(r"\s*(?:\+|,|，|、|/)\s*", value.strip())
    seen = set()
    for cid in ids:
        if not re.fullmatch(r"C[1-9][0-9]*", cid):
            raise Problem(9, "主张编号无效，请使用 C1 或 C1 + C2。")
        if claims is not None and cid not in claims:
            raise Problem(9, f"未知主张 {cid}，请核对 01。")
        if cid in seen:
            raise Problem(9, f"同一引用内重复指定 {cid}。")
        seen.add(cid)
    return ids


def research_report(text: str, claims: dict | None = None) -> tuple[list[str], list, list[str] | None]:
    """共享主张分组与录入区间。未传 01 时只核对编号语法，正式推进时必须关联 01。"""
    seen = set()
    result = {}
    entries = []
    declared = None
    group = "证据"
    blocks = {h.start: h for h in headings(text, 3)}
    for start, _, line in markdown_lines(text):
        heading = _HEADING.fullmatch(line)
        if heading and heading[1] == "##":
            if "Claim Diagnosis" in line:
                group = "诊断"
            elif "Evidence Cards" in line:
                group = "证据"
        block = blocks.get(start)
        if block and re.match(r"C[0-9]", block.title):
            ids = _references(block.title.partition("—")[0], claims)
            for cid in ids:
                if (group, cid) in seen:
                    raise Problem(9, f"{group}重复定义 {cid}。")
                seen.add((group, cid))
                result[cid] = None
            entries.append((ids, text[block.body:block.end]))
        risk = re.fullmatch(r" {0,3}- \*\*High-Risk Claims\*\*[:：]\s*(.*)", line)
        if risk:
            if declared is not None:
                raise Problem(9, "High-Risk Claims 重复，请只列出一次高风险编号。")
            declared = [] if risk[1].strip() == "_（无）_" else _references(risk[1], claims)
    if not result:
        raise Problem(9, "缺少 ### C1 — 说明 形式的主张引用。")
    return list(result), entries, declared


def _research(text: str, claims: dict) -> list[str]:
    return research_report(text, claims)[0]


def split_parts(value: str) -> list[str]:
    """按两侧带空格的竖线分段。"""
    return [part.strip() for part in f" {value} ".split(SEPARATOR)]


def research_sources(text: str) -> dict[str, list[dict[str, str]]]:
    """按编号列出 02 的出处。合并诊断的出处对其中每个编号各列一次，写法不合规的跳过。"""
    found = {}
    for ids, body in research_report(text)[1]:
        rows = [split_parts(line) for line in fields(body, "Source")]
        sources = [dict(zip(SOURCE_KEYS, row)) for row in rows if len(row) == len(SOURCE_KEYS) and all(row)]
        for cid in ids:
            found.setdefault(cid, []).extend(dict(source) for source in sources)
    return {cid: sources for cid, sources in found.items() if sources}


def same_source(one: dict[str, str], other: dict[str, str]) -> bool:
    """来源和位置都相同才算同一条出处，只忽略连续空白的差异。"""
    return all(one[key].split() == other[key].split() for key in SOURCE_KEYS[:2])


def original_part(marks: list[str | None]) -> str | None:
    """一节的归类。写法不明的标记不能当作可以改，按混合处理。"""
    if not marks:
        return None
    return marks[0] if set(marks) in ({"edit"}, {"keep"}) else "mixed"


def original_lines(body: str) -> list[dict]:
    """一节里的原稿标题和标记。标题本身可以含竖线，以最后一个为界，缺标记时为空值。"""
    rows = []
    for value in fields(body, "Original"):
        title, bar, mark = value.rpartition(SEPARATOR)
        rows.append({"title": title.strip(), "mark": mark.strip()} if bar else {"title": value, "mark": None})
    return rows


def section_details(body: str, known: dict[str, list[dict]]) -> dict:
    """从宽读取一节的字段。缺少、重复、为空或写法不合规时返回空值，不使查询失败。"""
    details = {}
    for key, name in SECTION_FIELDS.items():
        values = fields(body, name)
        details[key] = values[0] if len(values) == 1 and not is_blank(values[0]) else None
    sources = []
    for row in map(split_parts, fields(body, "Source")):
        if len(row) == 3 and all(row):
            cited = dict(zip(("claim", *SOURCE_KEYS[:2]), row))
            matches = [source for source in known.get(row[0], []) if same_source(cited, source)]
            rest = matches or [dict.fromkeys(SOURCE_KEYS[2:])]
            sources.extend({**cited, **{key: match[key] for key in SOURCE_KEYS[2:]}} for match in rest)
    visuals = [row for row in map(split_parts, fields(body, "Visual")) if len(row) == 2 and all(row)]
    original = original_lines(body)
    return {
        "question": details["question"], "sources": sources, "counter": details["counter"],
        "payoff": details["payoff"], "visuals": [dict(zip(("structure", "purpose"), row)) for row in visuals],
        "original": original, "part": original_part([item["mark"] for item in original]),
    }


def _sections(text: str, level: int) -> dict[str, Heading]:
    result = {}
    for h in headings(text, level):
        if not h.title.startswith("§"):
            continue
        match = re.fullmatch(r"§([1-9][0-9]*)\.[ \t]+(.+)", h.title)
        if not match:
            raise Problem(9, "节标题必须使用 §正整数. 标题。")
        sid = "S" + match[1]
        if sid in result:
            raise Problem(9, f"重复定义 {sid}。")
        result[sid] = h._replace(title=match[2])
    return result


def thesis_map_claims(text: str, claims: dict) -> set[str]:
    """论点图的 S 编号不定义章节，但其中的每个 C 引用都必须核对。"""
    cited = set()
    for h in headings(text, 4):
        thesis = re.fullmatch(r"S[0-9]+\s*·\s*(.*)", h.title)
        if thesis:
            cited.update(_references(thesis[1], claims))
    return cited


def _outline(text: str, claims: dict) -> dict:
    thesis_map_claims(text, claims)
    sections = _sections(text, 3)
    if not sections:
        raise Problem(9, "缺少 ### §n. 标题 形式的大纲节。")
    # 仅把紧随字段的缩进行作为续行，避免把后面的证据说明拼入主张编号。
    positions = {h.start: sid for sid, h in sections.items()}
    sid = None
    found = {}
    continuation = None
    for start, end, line in markdown_lines(text):
        if start in positions:
            sid = positions[start]
            continuation = None
            continue
        field = re.fullmatch(r" {0,3}- \*\*Core claim\*\*[:：][ \t]*(.*)", line)
        if field:
            if not sid or start >= sections[sid].end:
                raise Problem(9, "Core claim 不在编号章节中。")
            if sid in found:
                raise Problem(9, f"{sid} 需要唯一的 - **Core claim**：引用。")
            found[sid] = field[1]
            continuation = end
        elif start == continuation and line.startswith("  ") and line.strip():
            found[sid] += " " + line.strip()
            continuation = end
        else:
            continuation = None
    result = {}
    for sid, h in sections.items():
        # 全是保留标题的节不写主张，能否这样写由提交时的检查判断。
        marks = [row["mark"] for row in original_lines(text[h.body:h.end])]
        if sid not in found and original_part(marks) != "keep":
            if set(marks) - {"edit", "keep"}:
                raise Problem(9, f"{sid} 的 Original 须写作「原稿标题 | edit」或「原稿标题 | keep」，请核对标记。")
            raise Problem(9, f"{sid} 缺少 - **Core claim**：引用。只有原稿标题全部标为 keep 的节可以省略。")
        result[sid] = {"title": h.title, "claims": _references(found[sid], claims) if sid in found else []}
    return result


def _draft(text: str, outline: dict) -> dict:
    result = {}
    for sid, h in _sections(text, 2).items():
        if sid not in outline:
            raise Problem(9, f"正文引用未知章节 {sid}，请核对 03。")
        result[sid] = {"title": h.title, "content": text[h.start:h.end]}
    return result


def _review_fields(line: str) -> list[str]:
    """仅用于识别错位问题和通过声明，不用规范化后的字段建立返修关系。"""
    item = normalize("NFKC", unescape(line)).upper()
    item = "".join(c for c in item if category(c) not in ("Cf", "Mn"))
    item = re.sub(r"</?[A-Z][^<>]*>|\]\([^()]*\)", "", item)
    item = re.sub(r"^\s*(?:(?:#+|[-+*]|\d+[.)]|\[[ X-]?\])\s+)+", "", item)
    # 标点或符号隔开列。保留词间空格，避免将正文中提到的编号拆成单独一列。
    parts = re.findall(r"\w+(?:-\d+)?(?:\s+\w+)*", item)
    return [field for part in parts if (field := part.strip("_"))]


def _issues(text: str, draft: dict) -> list[dict]:
    issues = []
    seen = set()
    titles = {h.start: h.title for h in headings(text, 4)}
    misplaced = set()
    passed = False
    for start, _, line in markdown_lines(text):
        title = titles.get(start, "")
        match = re.fullmatch(
            r"([^·\s]+)\s*·\s*(?:[🔴🟡🟢]\s*)?(HIGH|MEDIUM|LOW)\s*·\s*"
            r"`([^`]+)`\s*·\s*`([^`]+)`", title)
        if not match:
            fields = _review_fields(line)
            if fields == ["VERDICT", "REVIEW_PASSED"]:
                passed = True
            # 数字编号或节号表明是问题行。级别说明（如“分级：HIGH、MEDIUM、LOW”）不参与。
            elif (len(fields) >= 4 and re.fullmatch(r"\S+", fields[0])
                  and fields[1] in ("HIGH", "MEDIUM", "LOW")
                  and (re.search(r"\d", fields[0]) or re.match(r"S\d|OVERALL", fields[3]))):
                misplaced.add(fields[1])
            elif title.count("·") >= 2 or re.search(r"\b(HIGH|MEDIUM|LOW)\b.*`S[0-9]", title):
                raise Problem(9, "问题标题格式无效，请核对编号、级别、类别和位置。")
            continue
        iid, severity, category, location = match.groups()
        if iid in seen:
            raise Problem(9, f"重复定义问题 {iid}。")
        seen.add(iid)
        section = None
        if location != "overall":
            target = re.fullmatch(r"(S[1-9][0-9]*)(?:\s+(.+))?", location)
            if not target or re.search(r"S[0-9]", target[2] or ""):
                raise Problem(9, f"{iid} 定位不明确，请使用唯一的 S 编号或 overall。")
            section = target[1]
            if section not in draft:
                raise Problem(9, f"{iid} 定位到未知章节 {section}，请核对 04。")
        issues.append({"id": iid, "severity": severity, "category": category,
                       "location": location, "section": section})
    if passed and ("HIGH" in misplaced or any(issue["severity"] == "HIGH" for issue in issues)):
        raise Problem(5, "仍有 HIGH 问题，请改为退回或解决后复审。")
    if misplaced:
        raise Problem(9, "问题请用四级标题，按编号、级别、类别和位置用中点分隔。")
    return issues


def parse_artifacts(files: dict[str, str], *, tolerant: bool = False) -> dict:
    """只解析已提供的阶段。严格模式遇错即停，展示模式保留原文及分阶段诊断。"""
    if files.keys() - FILES.keys():
        raise Problem(9, "阶段名称无效，请按 discuss 至 review 提供稿件。")
    result = {"files": dict(files), "claims": {}, "research_claims": [], "research_sources": {}, "outline": {},
              "draft": {}, "issues": [], "repair_section": None, "errors": {}}
    for stage, field, parser, needs in (
        ("discuss", "claims", _brief, None),
        ("research", "research_claims", _research, "claims"),
        ("outline", "outline", _outline, "claims"),
        ("write", "draft", _draft, "outline"),
        ("review", "issues", _issues, "draft"),
    ):
        if stage not in files:
            continue
        try:
            text = files[stage]
            if not isinstance(text, str) or not text.strip():
                raise Problem(9, "材料为空或格式不正确。")
            result[field] = parser(text, result[needs]) if needs else parser(text)
            if stage == "research":
                result["research_sources"] = research_sources(text)
            elif stage == "outline":
                blocks = _sections(text, 3)
                result[field] = {sid: {**section, **section_details(text[blocks[sid].body:blocks[sid].end],
                                                                    result["research_sources"])}
                                 for sid, section in result[field].items()}
        except Problem as exc:
            message = f"{FILES[stage]} 解析失败，{exc} 请核对该文件后重试。"
            if not tolerant:
                raise Problem(exc.code, message) from exc
            result["errors"][stage] = message
    result["repair_section"] = next((issue["section"] for issue in result["issues"]
                                     if issue["severity"] == "HIGH" and issue["section"]), None)
    return result


def read_files(root: Path, slug: str, *, headers: dict[str, bytes] | None = None) -> dict[str, str]:
    """逐字节读取存在的材料，保留换行，拒绝链接、越界、非法编码及未恢复现场。"""
    if find_root(root) != root.absolute():
        raise Problem(9, "请从已核验的专栏根目录读取稿件。")
    directory = f"articles/{identifier(slug)}"
    result = {}
    for stage, name in FILES.items():
        relative = f"{directory}/{name}"
        path = safe_path(root, relative)
        try:
            with path.open("rb") as stream:
                header, body = read_markdown(stream, relative)
            result[stage] = body.decode("utf-8")
            if headers is not None:
                headers[stage] = header
        except FileNotFoundError:
            continue
        except (OSError, UnicodeError) as exc:
            raise Problem(9, f"无法读取 {slug}/{name}，请检查文件类型、权限和 UTF-8 编码。") from exc
    return result


def read_artifacts(root: Path, slug: str, *, tolerant: bool = False) -> dict:
    """查询和准备共用同一份与工作目录无关的结果。"""
    files = read_files(root, slug)
    try:
        return parse_artifacts(files, tolerant=tolerant)
    except Problem as exc:
        raise Problem(exc.code, f"{slug} 的 {exc}") from exc


def _located(text: str, section: str) -> Heading | None:
    try:
        return _sections(text, 2).get(section)
    except Problem as exc:
        raise Problem(5, f"04-draft.md 的 {section} 无法写入，{exc} 请核对节标题和围栏。") from exc


def check_section(section: str, content: str) -> None:
    """单节提交只含该节的标题和正文，不夹带其他节或一二级标题。"""
    block = _located(content, section)
    if not block or block.start != 0 or block.end != len(content) or not content[block.body:].strip():
        raise Problem(5, f"04-draft.md 请只提供 {section} 的完整节标题和正文。")


def replace_section(draft: str, section: str, content: str) -> str:
    """仅替换 04 的一个完整编号节，保留原有节间空行及其余字节。"""
    original = _located(draft, section)
    if not original:
        raise Problem(5, f"04-draft.md 找不到 {section}，请指定已有节。")
    check_section(section, content)
    # 取原稿的换行分隔，防止替换内容末行与下一节标题粘连。
    body = draft[original.start:original.end]
    tail = body[len(body.rstrip("\r\n")):]
    return draft[:original.start] + content.rstrip("\r\n") + tail + draft[original.end:]
