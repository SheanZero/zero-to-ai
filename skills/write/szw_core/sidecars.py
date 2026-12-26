"""五阶段提交的附属资料。只生成候选字节，随阶段稿和索引一次发布。"""

from __future__ import annotations

from datetime import date, datetime
from html import escape
from pathlib import Path
import re
from typing import NamedTuple

from artifacts import _sections, headings, markdown_lines, research_report
from column import SLUG, read_config
from common import Problem, calendar_day, checked_directory, markdown_output, plain_line, safe_path
from reading import CONFIRMED_STYLE, SNAPSHOT_HEAD, _snapshots, _text

PROFILE = ".zero/style-profile.md"
PENDING = "Recent Edits（待确认）"
CATEGORIES = ("vocab", "sentence", "rhythm", "punctuation", "anti-pattern")
HABIT_FIELDS = ("category", "pattern", "source")
PENDING_TABLE = ("## " + PENDING + "\n\n"
                 "| 日期 | Article | Category | Detail | Frequency |\n|---|---|---|---|---|\n")
CHECKED = re.compile(r"(?m)^- \*\*Checked\*\*: \d{4}-\d\d-\d\d\n")
INDEX_HEADER = "| # | When | Mode | Target | Sections | Diff summary |"
INDEX_RULE = "|---|---|---|---|---|---|"


def _line(value: object) -> bool:
    return (isinstance(value, str) and bool(value.strip())
            and not re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", value))


def _inline(value: str) -> str:
    """把引文、候选及摘要当作单行文字，不能闭合注释、插列或嵌入链接。"""
    return escape(value.strip(), quote=False).translate(str.maketrans({
        "|": "&#124;", "[": "&#91;", "]": "&#93;", "\\": "&#92;",
    }))


def _source_name(value: object) -> bool:
    """来源是作者确认的名称，不接受任何形式的路径。"""
    return (plain_line(value) and not re.search(r"[/\\~]", value)
            and not re.match(r"[A-Za-z]:", value.strip()))


def check_habits(habits: object) -> None:
    """建栏时作者逐条接受的样稿习惯。诊断只给位置和字段，不回显样稿内容。"""
    if not isinstance(habits, list):
        raise Problem(9, "建栏字段 style_patterns 须为数组，请核对，没有接受的习惯时省略。")
    checks = {"category": lambda value: isinstance(value, str) and value in CATEGORIES,
              "pattern": plain_line, "source": _source_name}
    hints = {"category": f"请从 {'、'.join(CATEGORIES)} 中选择",
             "pattern": "请提供不含标记或控制字符的单行文字",
             "source": "请提供作者确认的单行来源名称，不能是路径"}
    for number, item in enumerate(habits, 1):
        where = f"建栏字段 style_patterns 第 {number} 项"
        if not isinstance(item, dict):
            raise Problem(9, f"{where}无效，请提供含 category、pattern 和 source 的对象。")
        extra = [key for key in item if key not in HABIT_FIELDS]
        if extra:
            raise Problem(9, f"{where}含多余字段 {', '.join(map(ascii, extra))}，请核对后重试。")
        for field in HABIT_FIELDS:
            if not checks[field](item.get(field)):
                raise Problem(9, f"{where}的 {field} 无效，{hints[field]}。")


def confirmed_profile(habits: list[dict], day: str) -> bytes:
    """建栏时的逐条接受即为确认。每条后标注类别、来源名和日期，待确认区留空。"""
    rows = "".join(f"- {item['pattern'].strip()}（类别：{item['category']}，"
                   f"来源：{item['source'].strip()}，{day}）\n" for item in habits)
    body = f"# Author Style Profile\n\n## {CONFIRMED_STYLE}\n\n{rows}\n{PENDING_TABLE}"
    return markdown_output(PROFILE, body.encode())


def validate(stage: str, request: dict) -> None:
    """不读取专栏，供提交端在版本校验前识别字段错误。"""
    if stage == "write":
        section = request.get("section")
        changed = request.get("sections_changed", [])
        if (request.get("mode") not in ("draft", "polish", "both")
                or not _line(request.get("diff_summary"))
                or not isinstance(changed, list)
                or any(not isinstance(s, str) or not re.fullmatch(r"S[1-9][0-9]*", s)
                       for s in changed + ([] if section is None else [section]))
                or len(changed) != len(set(changed))):
            raise Problem(4, "write 请核对 mode、单行 diff_summary 和不重复的 sections_changed 节号。")
    if stage == "review":
        candidates = request.get("style_candidates", [])
        error = Problem(4, "review 请为 style_candidates 提供类别、单行 detail 和可选的正整数 frequency。")
        if not isinstance(candidates, list):
            raise error
        for item in candidates:
            if (not isinstance(item, dict) or item.keys() - {"category", "detail", "frequency"}
                    or item.get("category") not in CATEGORIES or not _line(item.get("detail"))
                    or type(item.get("frequency", 1)) is not int or item.get("frequency", 1) < 1):
                raise error
    if stage == "research":
        bank = request.get("evidence_bank_writes", [])
        error = Problem(4, "research 请核对 evidence_bank_writes 的 topic 和非空 sources 列表。")
        if not isinstance(bank, list):
            raise error
        for entry in bank:
            if (not isinstance(entry, dict) or not isinstance(entry.get("topic"), str)
                    or not SLUG.fullmatch(entry["topic"])
                    or not isinstance(entry.get("sources"), list) or not entry["sources"]):
                raise error
            for source in entry["sources"]:
                if (not isinstance(source, dict)
                        or not all(_line(source.get(k)) for k in ("title", "url", "quote", "from_claim"))
                        or not re.fullmatch(r"C[1-9][0-9]*", source["from_claim"])
                        or source.get("confidence") not in ("high", "medium", "low")):
                    raise Problem(4, "research 请核对证据 title、url、quote、from_claim 和 confidence。")
                if "date" in source and not calendar_day(source["date"]):
                    raise Problem(4, "research 证据日期有误，请使用 YYYY-MM-DD 或省略。")
                if "locator" in source and not _line(source["locator"]):
                    raise Problem(4, "research 证据 locator 有误，请写单行原文位置或省略。")
                if "checked" in source:
                    checked = calendar_day(source["checked"])
                    if not checked or checked > date.today():
                        raise Problem(4, "research 证据 checked 有误，请写不晚于今天的 YYYY-MM-DD 核验日或省略。")


def _evidence(root: Path, slug: str, content: str, bank: list[dict]) -> dict[str, bytes]:
    """同主题可分批提交。同一来源的不同引文、位置、主张和文章分别保留，只差核验日或加入日的算同一条。"""
    claims, _, _ = research_report(content)
    grouped = {}
    for entry in bank:
        grouped.setdefault(entry["topic"], []).extend(entry["sources"])
    updates = {}
    today = date.today().isoformat()
    for topic, sources in grouped.items():
        path = f".zero/evidence/{topic}.md"
        old = _text(root, path) or f"# Evidence: {topic}\n\n## Sources\n"
        existing = CHECKED.sub("", "\n" + old.replace("\r\n", "\n"))
        additions = {}
        for source in sources:
            claim = source["from_claim"]
            if claim not in claims:
                raise Problem(9, f"{slug} 的 {path} 引用了未知主张 {claim}，请核对 02。")
            locator = f"- **Locator**: {_inline(source['locator'])}\n" if "locator" in source else ""
            checked = f"- **Checked**: {source['checked']}\n" if "checked" in source else ""
            body = (
                f"### {_inline(source['title'])} ({source.get('date', 'unknown')})\n"
                f"- **URL**: {_inline(source['url'])}\n"
                f"- **Quote**: > {_inline(source['quote'])}\n{locator}"
                f"- **Confidence**: {source['confidence']}\n"
            )
            used = f"- **Used in**: `{slug}` (claim {claim}, added "
            key = body + used
            if "\n" + key not in existing and key not in additions:
                additions[key] = f"{body}{checked}{used}{today})"
        if additions:
            gap = "\n" if old.endswith("\n") else "\n\n"
            updates[path] = (old + gap + "\n\n".join(additions.values()) + "\n").encode()
    return updates


def _style(root: Path, slug: str, candidates: list[dict]) -> dict[str, bytes]:
    """只向待确认区追加，保留作者原文及其后可能存在的确认区。"""
    if not read_config(root).get("style_capture", {}).get("enabled", True):
        return {}
    text = _text(root, PROFILE) or f"# Author Style Profile\n\n## {CONFIRMED_STYLE}\n"
    blocks = headings(text)
    pending = [h for h in blocks if h.title == PENDING]
    if len(pending) > 1 or sum(h.title == CONFIRMED_STYLE for h in blocks) > 1:
        raise Problem(9, f"{PROFILE} 存在重复的风格区，请合并同名标题后重试。")
    if pending:
        end = pending[0].end
        before, after = text[:end], text[end:]
        rows = text[pending[0].body:end]
    else:
        gap = "\n" if text.endswith("\n") else "\n\n"
        before = text + gap + PENDING_TABLE
        after = rows = ""
    # 同篇、同类、同一条观察只收一次。重审日期或频次不同也不重复记账。
    seen = {tuple(cell.strip() for cell in line.split("|")[2:5])
            for _, _, line in markdown_lines(rows) if line.startswith("|") and line.count("|") == 6}
    additions = []
    today = date.today().isoformat()
    for item in candidates:
        key = (slug, item["category"], _inline(item["detail"]))
        if key not in seen:
            additions.append(f"| {today} | {' | '.join(key)} | {item.get('frequency', 1)} |\n")
            seen.add(key)
    if not additions:
        return {}
    if not before.endswith("\n"):
        before += "\n"
    return {PROFILE: (before + "".join(additions) + after).encode()}


class Entry(NamedTuple):
    """一份待存的写稿快照。label 和 summary 已处理成单行文字。"""

    mode: str
    target: str
    label: str
    summary: str
    content: str


def _written(slug: str, content: str, request: dict) -> Entry:
    """快照与审稿共用章节边界，取最终正文的范围和换行。"""
    target = request.get("section") or "full"
    changed = request.get("sections_changed", [])
    sections = _sections(content, 2)
    if target != "full":
        if target not in sections or (changed and changed != [target]):
            raise Problem(9, f"{slug} 请核对快照范围与 {target} 的修改声明。")
        h = sections[target]
        content = content[h.start:h.end]
        changed = [target]
    if set(changed) - sections.keys():
        raise Problem(9, f"{slug} 请核对 sections_changed 与 04 的章节编号。")
    return Entry(request["mode"], target, ", ".join(changed) or "—", _inline(request["diff_summary"]), content)


def _saved(root: Path, slug: str, content: str) -> bool:
    """同样的全文是否已有快照。读不出的快照不能当作留存，按没有处理。"""
    for name in _snapshots(root, slug).values():
        if re.match(r"[0-9]+-[a-z]+-full-", name):
            try:
                text = _text(root, f".zero/writing-history/{slug}/{name}") or ""
            except Problem:
                continue
            if (head := SNAPSHOT_HEAD.match(text)) and text[head.end():] == content:
                return True
    return False


def _store(root: Path, slug: str, entries: list[Entry]) -> tuple[dict[str, bytes], list[str]]:
    """依次续编序号，与索引一起发布，较新的排在索引前面。序号与时间无关。"""
    folder = f".zero/writing-history/{slug}"
    snapshots = _snapshots(root, slug)
    first = max(snapshots, default=0) + 1
    index = _text(root, f"{folder}/INDEX.md") or f"# Writing History — {slug}\n\n{INDEX_HEADER}\n{INDEX_RULE}\n"
    when = datetime.now()
    stamp = when.strftime("%Y-%m-%dT%H-%M")
    updates, rows = {}, []
    for number, entry in enumerate(entries, first):
        path = f"{folder}/{number:02d}-{entry.mode}-{entry.target}-{stamp}.md"
        if safe_path(root, path).exists():
            raise Problem(10, f"{path} 已出现，请重新准备。")
        header = (f"<!--\nmode: {entry.mode}\ntarget: {entry.target}\ntimestamp: {stamp}\n"
                  f"sections_changed: {entry.label}\ndiff_summary: {entry.summary}\n-->\n\n")
        updates[path] = markdown_output(path, (header + entry.content).encode())
        rows.insert(0, f"| {number:02d} | {when:%Y-%m-%d %H:%M} | {entry.mode} | {entry.target} | "
                       f"{entry.label} | {entry.summary} |\n")
    lines = list(markdown_lines(index))
    rules = [end for i, (_, end, line) in enumerate(lines)
             if i and line == INDEX_RULE and lines[i - 1][2] == INDEX_HEADER]
    taken = {int(match[1]) for _, _, line in lines if (match := re.match(r"\| ([0-9]+) \|", line))}
    if len(rules) != 1 or taken & set(range(first, first + len(entries))):
        raise Problem(9, f"{folder}/INDEX.md 表头或快照序号有冲突，请核对历史。")
    before, after = index[:rules[0]], index[rules[0]:]
    if not before.endswith("\n"):
        before += "\n"
    name = f"{folder}/INDEX.md"
    updates[name] = markdown_output(name, (before + "".join(rows) + after).encode())
    return updates, [".zero/writing-history", folder]


def manual(root: Path, slug: str, content: str) -> tuple[dict[str, bytes], list[str]]:
    """作者手改经重验后留一份全文，以后重写仍能取回。"""
    return _store(root, slug, [Entry("manual", "full", "—", "作者手改，重验后留存", content)])


def _previous_report(root: Path, slug: str, old: str) -> dict[str, bytes]:
    """覆盖前留下旧 02 的正文。文件名带 research- 前缀，不参与写稿快照的编号、索引和审稿对比。"""
    folder = f".zero/writing-history/{slug}"
    directory = checked_directory(root, folder)
    found = [re.match(r"research-([0-9]+)-", path.name) for path in directory.iterdir()] if directory.exists() else []
    number = max((int(match[1]) for match in found if match), default=0) + 1
    return {f"{folder}/research-{number:02d}-{datetime.now():%Y-%m-%dT%H-%M}.md": old.encode()}


def outputs(root: Path, slug: str, stage: str, content: str, request: dict,
            old: str | None = None) -> tuple[dict[str, bytes], list[str]]:
    """仅用于通过版本与阶段检查的实质提交。重验、重放均不追加附属资料。old 是将被覆盖的阶段稿。"""
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        raise Problem(9, "请核对文章标识。")
    if stage == "write":
        entries = [_written(slug, content, request)]
        if request.get("section") is None and old is not None and not _saved(root, slug, old):
            entries.insert(0, Entry("kept", "full", "—", "整篇替换前的旧稿", old))
        return _store(root, slug, entries)
    if stage == "research":
        updates, dirs = {}, []
        if old is not None:
            updates.update(_previous_report(root, slug, old))
            dirs += [".zero/writing-history", f".zero/writing-history/{slug}"]
        if request.get("evidence_bank_writes"):
            updates.update(_evidence(root, slug, content, request["evidence_bank_writes"]))
            dirs.append(".zero/evidence")
    elif stage == "review" and request.get("style_candidates"):
        updates = _style(root, slug, request["style_candidates"])
        dirs = []
    else:
        return {}, []
    return {path: markdown_output(path, body) for path, body in updates.items()}, dirs
