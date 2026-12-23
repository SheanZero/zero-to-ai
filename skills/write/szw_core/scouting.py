"""近期选题预研。时间窗和链接归一只读计算，核心不联网，也不判断两篇材料是否同源。

记录存为 .zero/scouting/<名称>.md，首部固定，正文是作者确认过的原文。不提供修改和删除。
记录含外部文字，读取方只当材料读。
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import re

from artifacts import headings
from column import SLUG
from common import (FORMAT_PREFIX, SCOUTING, Problem, calendar_day, is_blank, markdown_output,
                    read_markdown, safe_path, visible_line)
import storage

DEFAULT_DAYS = 30
MAX_DAYS = 366
UNKNOWN = "-"
PORTS = {"http": "80", "https": "443"}
# 只列确定用于跟踪的参数。ref、from、source 等可能改变页面内容，不移除。
TRACKING = frozenset({"gclid", "dclid", "fbclid", "msclkid", "yclid", "igshid", "mc_cid", "mc_eid"})
LINK = re.compile(r"(https?)://([^/?#\\]*)((?:/[^?#]*)?)(\?[^#]*)?(#.*)?", re.I | re.A)
AUTHORITY = re.compile(r"(.*@)?(\[[0-9a-f:.]+\]|[^\[\]:@]+)(?::([0-9]{0,5}))?", re.I | re.A)
SECTIONS = ("Angles", "Events", "Discussion", "Counterexamples", "Access Limits")
FIELDS = ("name", "object", "region", "since", "until", "as_of", "confirmed", "content")
# 元数据只在文件开头的固定位置读取，正文里同形的行不起作用。
HEADER = re.compile(r"# Scouting: ([^\r\n]+)\r?\n\r?\n- \*\*Region\*\*: ([^\r\n]+)\r?\n"
                    r"- \*\*Window\*\*: (\S+) to (\S+)\r?\n- \*\*As of\*\*: (\S+)\r?\n"
                    r"- \*\*Saved\*\*: (\S+)\r?\n\r?\n")


def _bound(option: str, value: str) -> date:
    found = calendar_day(value)
    if found is None:
        raise Problem(9, f"{option} 不是有效日期，请写成 YYYY-MM-DD。")
    return found


def _span(as_of: date, days: str | None, since: str | None, until: str | None) -> tuple[date, date]:
    """未指定区间时从截止日往前数，截止日本身算一天。"""
    if since is None and until is None:
        count = DEFAULT_DAYS if days is None else int(days) if re.fullmatch(r"[1-9][0-9]{0,2}", days) else 0
        if not 1 <= count <= MAX_DAYS:
            raise Problem(9, f"--days 无效，请提供 1 到 {MAX_DAYS} 的整数。")
        try:
            return as_of - timedelta(days=count - 1), as_of
        except OverflowError as exc:
            raise Problem(9, "--days 超出可用的日期范围，请核对 --as-of 和 --days。") from exc
    if days is not None:
        raise Problem(9, "--days 不能与 --since、--until 同时使用，请只选一种写法。")
    if since is None or until is None:
        missing = "--since" if since is None else "--until"
        raise Problem(9, f"缺少 {missing}，指定区间时请同时给出 --since 和 --until。")
    first, last = _bound("--since", since), _bound("--until", until)
    if first > last:
        raise Problem(9, "--since 晚于 --until，请核对区间的先后。")
    if last > as_of:
        raise Problem(9, "--until 晚于截止日 --as-of，请核对区间或截止日。")
    return first, last


def normalize(link: str) -> str | None:
    """去掉跟踪参数，统一协议、主机的大小写和默认端口，其余逐字保留。无法解析时返回 None。"""
    match = LINK.fullmatch(link)
    place = AUTHORITY.fullmatch(match[2]) if match else None
    if not place or int(place[3] or 0) > 65535:
        return None
    scheme = match[1].lower()
    port = f":{place[3]}" if place[3] and place[3] != PORTS[scheme] else ""
    query = match[4] or ""
    if query:
        fields = query[1:].split("&")
        kept = [field for field in fields if not _tracking(field.partition("=")[0].lower())]
        if len(kept) != len(fields):
            query = "?" + "&".join(kept) if kept else ""
    return f"{scheme}://{place[1] or ''}{place[2].lower()}{port}{match[3]}{query}{match[5] or ''}"


def _tracking(name: str) -> bool:
    return name.startswith("utm_") or name in TRACKING


def _status(value: str, since: date, until: date, as_of: date) -> str:
    """after 晚于窗口但不晚于截止日，future 晚于截止日，两者不能混为一类。"""
    if value == UNKNOWN:
        return "unknown"
    found = calendar_day(value)
    if found is None:
        return "invalid"
    if found > as_of:
        return "future"
    return "before" if found < since else "after" if found > until else "in_window"


def _groups(items: list[dict]) -> list[dict]:
    """按首次出现的顺序归组。条目序号从 1 开始，日期只比较有效的发文日。"""
    members: dict[str, list[int]] = {}
    for number, item in enumerate(items, 1):
        if item["normalized"] is not None:
            members.setdefault(item["normalized"], []).append(number)
    groups = []
    for link, numbers in members.items():
        dates = sorted({items[n - 1]["published"] for n in numbers
                        if items[n - 1]["published_status"] not in ("unknown", "invalid")})
        groups.append({"link": link, "items": numbers, "published": dates,
                       "published_differs": len(dates) > 1})
    return groups


def window(*, as_of: str | None = None, days: str | None = None, since: str | None = None,
           until: str | None = None, items: list[str] | None = None) -> dict:
    """计算含两端的时间窗，按发文日和事件日分别归类。非法日期只标明，不丢弃材料。"""
    today = date.today()
    limit = today if as_of is None else _bound("--as-of", as_of)
    if limit > today:
        raise Problem(9, "--as-of 晚于今天，请使用今天或更早的截止日。")
    first, last = _span(limit, days, since, until)
    found = []
    for number, value in enumerate(items or [], 1):
        parts = value.split()
        if len(parts) != 3:
            raise Problem(9, f"--item 第 {number} 条应为三段，请写成 --item='<发文日> <事件日> <链接>'，"
                             f"不知道的写 {UNKNOWN}。")
        published, event, link = parts
        found.append({
            "published": None if published == UNKNOWN else published,
            "published_status": _status(published, first, last, limit),
            "event": None if event == UNKNOWN else event,
            "event_status": _status(event, first, last, limit),
            "link": None if link == UNKNOWN else link,
            "normalized": normalize(link),
        })
    return {"as_of": limit.isoformat(), "since": first.isoformat(), "until": last.isoformat(),
            "items": found, "groups": _groups(found)}


def _path(name: str) -> str:
    return f"{SCOUTING}/{name}.md"


def _folder(root: Path) -> Path:
    """目录本身有问题时整体停下，单份记录的问题留给逐条检查。"""
    folder = safe_path(root, SCOUTING)
    if folder.exists() and not folder.is_dir():
        raise Problem(9, f"{SCOUTING} 不是目录，请核对预研记录的位置。")
    return folder


def _validate(request: dict) -> None:
    """先核对字段和取值，再看作者确认，最后检查正文的小节。"""
    unknown = sorted(request.keys() - set(FIELDS))
    if unknown:
        raise Problem(4, f"scout save 含未知字段 {'、'.join(unknown)}，请只提交约定的字段。")
    name = request.get("name")
    if not isinstance(name, str) or not SLUG.fullmatch(name):
        raise Problem(4, "scout save 的 name 无效，请以小写字母或数字开头，只用小写字母、数字和连字符。")
    for key in ("object", "region"):
        value = request.get(key)
        if not visible_line(value) or FORMAT_PREFIX.search(value.encode()):
            raise Problem(4, f"scout save 的 {key} 无效，请提供非空的单行文字。")
    days = {key: calendar_day(request.get(key)) for key in ("since", "until", "as_of")}
    for key, value in days.items():
        if value is None:
            raise Problem(4, f"scout save 的 {key} 无效，请写成 YYYY-MM-DD。")
    if not days["since"] <= days["until"] <= days["as_of"] <= date.today():
        raise Problem(4, "scout save 的日期顺序有误，请核对 since、until、as_of 依次不减，且 as_of 不晚于今天。")
    content = request.get("content")
    if not isinstance(content, str) or not content.strip():
        raise Problem(4, "scout save 请提供非空的 Markdown content。")
    if request.get("confirmed") is not True:
        raise Problem(9, f"预研 {name} 尚未确认，请先向作者展示全文，得到同意后再提交 confirmed。")
    if FORMAT_PREFIX.search(content.encode()):
        raise Problem(9, f"预研 {name} 的正文含受管的格式标记，请移除后再保存。")
    _check_sections(name, content)


def _check_sections(name: str, content: str) -> None:
    found = headings(content)
    for title in SECTIONS:
        blocks = [content[h.body:h.end] for h in found if h.title == title]
        if len(blocks) != 1:
            raise Problem(9, f"预研 {name} 须有且只有一个 ## {title}，请补齐或合并后再保存。")
        if is_blank(blocks[0]):
            raise Problem(9, f"预研 {name} 的 ## {title} 没有内容，请补充，确实没有时写明原因。")


def save(root: Path, request: dict) -> dict:
    """作者确认后写一份新记录。同名拒绝，不建文，不改索引和素材。"""
    _validate(request)
    name = request["name"]
    path = _path(name)
    meta = {key: request[key] for key in ("object", "region", "since", "until", "as_of")}
    meta["saved"] = date.today().isoformat()

    def check() -> None:
        _folder(root)
        if safe_path(root, path).exists():
            raise Problem(9, f"{path} 已存在，不会覆盖。请换一个名称，或由作者自己处理原文件。")

    def build() -> tuple:
        check()
        head = (f"# Scouting: {meta['object']}\n\n- **Region**: {meta['region']}\n"
                f"- **Window**: {meta['since']} to {meta['until']}\n- **As of**: {meta['as_of']}\n"
                f"- **Saved**: {meta['saved']}\n\n")
        data = markdown_output(path, (head + request["content"]).encode())
        return {path: data}, (SCOUTING,), None, check, _summary(name, meta)

    return storage.transaction(root, build)


def _summary(name: str, meta: dict) -> dict:
    """距今天数只供提示，记录不因此失效。"""
    age = (date.today() - date.fromisoformat(meta["as_of"])).days
    return {"name": name, "path": _path(name), **meta, "age_days": age}


def _read(root: Path, name: str) -> tuple[dict, str]:
    """返回首部元数据和逐字的正文。任何损坏都指明文件，由调用者决定停下还是只标注。"""
    path = _path(name)
    if not SLUG.fullmatch(name):
        raise Problem(9, "预研记录的文件名无效，请只用小写字母、数字和连字符。")
    target = safe_path(root, path)
    if not target.is_file():
        raise Problem(9, f"{path} 不存在或不是普通文件，请用 scout list 核对名称。")
    try:
        with target.open("rb") as stream:
            text = read_markdown(stream, path)[1].decode()
    except UnicodeError as exc:
        raise Problem(9, f"{path} 无法解码，请核对文件的 UTF-8 编码。") from exc
    except OSError as exc:
        raise Problem(9, f"{path} 不可读，请核对访问权限。") from exc
    match = HEADER.match(text)
    values = dict(zip(("object", "region", "since", "until", "as_of", "saved"), match.groups())) if match else {}
    days = [calendar_day(values.get(key)) for key in ("since", "until", "as_of", "saved")]
    if None in days or not days[0] <= days[1] <= days[2]:
        raise Problem(9, f"{path} 的首部损坏，请核对标题、地区、时间窗、截止日和保存日。")
    if days[2] > date.today():
        raise Problem(9, f"{path} 的截止日晚于今天，首部可能被改动，请核对截止日。")
    return values, text[match.end():]


def records(root: Path) -> list[dict]:
    """按截止日从新到旧列出元数据，不含正文。坏记录排在最后，只注明原因。"""
    folder = _folder(root)
    found, broken = [], []
    for name in sorted(path.stem for path in folder.glob("*.md")) if folder.exists() else ():
        try:
            found.append(_summary(name, _read(root, name)[0]))
        except Problem as exc:
            broken.append({"name": name, "path": _path(name), "error": str(exc)})
    return sorted(found, key=lambda item: item["as_of"], reverse=True) + broken


def show(root: Path, name: str) -> dict:
    """读取作者点名的一份。"""
    _folder(root)
    meta, content = _read(root, name)
    return {**_summary(name, meta), "content": content}
