"""02 的诊断字段和更新保护。只查字段是否齐全、取值、限制和未声明的改动，证据真伪由查证者判断。"""

from __future__ import annotations

from datetime import date
import re
from typing import NamedTuple

from artifacts import FIELD_START, _references, fields, headings, markdown_lines, research_report
from common import Problem, calendar_day, is_blank

# 每个诊断恰有一行的字段。另须为每个编号写一行 Claim Cn，并至少写一行 Source。
SINGLE = ("Evidence Available", "Counter Evidence", "Confidence", "Conflict", "Risk")
CONFIDENCE = ("high", "medium", "low")
PARTS = ("来源", "位置", "事件日", "发文日", "核验日", "核验状态")
STATES = ("original", "excerpt", "unavailable", "author")
UNKNOWN = "unknown"
_CLAIM = re.compile(FIELD_START + r"\*\*Claim (C[1-9][0-9]*)\*\*[:：].*")
_FIELD = re.compile(FIELD_START + r"\*\*(?:Claim C[1-9][0-9]*|Source|Safer Rewrite|Type|Evidence Required|"
                    + "|".join(SINGLE) + r")\*\*[:：]")
_NONE = re.compile(FIELD_START + r"\*\*Conflict\*\*[:：]\s*none\s*")
# 不缩进而仍接着上一行的普通文字，另起标题、列表、引用、围栏、表格或字段的不算。
_PLAIN = re.compile(r"(?![#>`~|<]|[-+*](?:\s|$)|[0-9]+[.)]\s|\*\*|[-*_]{3})\S")
_RISK = re.compile(r"(?:[🟢🟡🔴]\s*)?([LMH])")
_CONFLICT = re.compile(r"(unresolved|author_decided)[:：]\s*(.+)")
# 只由这些词组成的反证，等于没有交代查过什么。
_NOT_FOUND = re.compile(r"没有|没|未能|未|暂时|暂|无|目前|至今|本次|这次|尚|还|仍|也|已经|已|经|曾|任何|明显|直接|相关|其他|的|过|了"
                        r"|找到|查到|查找|查出|查|发现|见到|见|看到|搜到|检索到|反证|反例|(?:反面|相反|反对|不同)的?"
                        r"|证据|材料|说法|意见|观点|例子|[，,、。；;：:\s]")


class Source(NamedTuple):
    """一条出处。日期已核对写法，未知时保留 unknown。"""

    name: str
    place: str
    event: str
    published: str
    checked: str
    state: str


def unexplained(text: str) -> bool:
    """只说没有或没找到，没有交代原因或范围。02 的反证和 03 的反例共用。"""
    return is_blank(_NOT_FOUND.sub("", text))


def _single(where: str, body: str) -> dict[str, str]:
    """先认缺证，再查其余字段。缺少、重复和空值都指出是哪个字段。"""
    values = {}
    for name in SINGLE:
        found = fields(body, name)
        if name == "Evidence Available" and (
                not found or is_blank(found[0]) or found[0].strip("_（）() `-") in ("缺证", "无证据")):
            raise Problem(5, f"{where} 缺证，请补齐唯一的 Evidence Available 后重新查证。")
        # none 是冲突的合法取值，不按空值处理。
        if len(found) != 1 or (is_blank(found[0]) and (name, found[0]) != ("Conflict", "none")):
            raise Problem(4, f"{where} 须有且只有一行非空的 {name}，请补齐或合并后重试。")
        values[name] = found[0]
    return values


def _claims(where: str, ids: list[str], body: str) -> dict[str, str]:
    """每个编号恰有一行主张原文，不能夹带本段标题以外的编号。"""
    named = [match[1] for _, _, line in markdown_lines(body) if (match := _CLAIM.fullmatch(line))]
    for cid in named:
        if cid not in ids:
            raise Problem(4, f"{where} 混入了 Claim {cid}，请移到 {cid} 自己的诊断。")
    found = {}
    for cid in ids:
        lines = fields(body, f"Claim {cid}")
        if len(lines) != 1 or is_blank(lines[0]):
            raise Problem(4, f"{where} 须有且只有一行非空的 Claim {cid}，请照抄 01 的主张原文。")
        found[cid] = lines[0]
    return found


def _source(where: str, value: str) -> Source:
    """六段都要写，不知道的写 unknown。日期只接受 YYYY-MM-DD 或 unknown。"""
    parts = [part.strip() for part in value.split(" | ")]
    if len(parts) != len(PARTS):
        raise Problem(4, f"{where} 的 Source 须用「 | 」分成{'、'.join(PARTS)}六段，"
                         "请核对，文字里的竖线改用全角「｜」。")
    for name, part in zip(PARTS, parts):
        if is_blank(part):
            raise Problem(4, f"{where} 的 Source 缺少{name}，请补充，不知道时写 {UNKNOWN}。")
    source = Source(*parts)
    if source.state not in STATES:
        raise Problem(4, f"{where} 的 Source 核验状态无效，请从 {'、'.join(STATES)} 中选择。")
    days = [None if part == UNKNOWN else calendar_day(part) for part in parts[2:5]]
    for name, part, day in zip(PARTS[2:5], parts[2:5], days):
        if day is None and part != UNKNOWN:
            raise Problem(4, f"{where} 的 Source {name}无效，请写真实存在的 YYYY-MM-DD 或 {UNKNOWN}。")
    _, published, checked = days
    if checked and checked > date.today():
        raise Problem(4, f"{where} 的 Source 核验日晚于今天，请核对日期。")
    if checked and published and published > checked:
        raise Problem(4, f"{where} 的 Source 发文日晚于核验日，请核对日期。")
    if source.state == "original" and UNKNOWN in (source.place.casefold(), source.checked):
        raise Problem(4, f"{where} 的 Source 标为 original，请写明原文位置和核验日。")
    return source


def _continued(body: str) -> bool:
    """冲突写 none 之后，是否还有属于这一条的文字。缩进的行都算，紧接着的普通文字也算。"""
    for _, end, line in markdown_lines(body):
        if _NONE.fullmatch(line):
            break
    else:
        return False
    after = re.split(r"\r\n?|\n", body[end:])
    number, found = next(((n, text) for n, text in enumerate(after) if text.strip()), (0, ""))
    if not found or _FIELD.match(found):
        return False
    deeper = len(found) - len(found.lstrip()) > len(line) - len(line.lstrip())
    return deeper or (number == 0 and bool(_PLAIN.match(found)))


def _values(where: str, body: str, values: dict[str, str]) -> tuple[str, str | None]:
    """返回风险等级和冲突状态，没有冲突时后者为 None。冲突的其他写法都不能当作没有冲突。"""
    if unexplained(values["Counter Evidence"]):
        raise Problem(4, f"{where} 的 Counter Evidence 请写明反证，没有找到时写明查过的范围，没有查时写明原因。")
    if values["Confidence"] not in CONFIDENCE:
        raise Problem(4, f"{where} 的 Confidence 无效，请从 {'、'.join(CONFIDENCE)} 中选择。")
    risk = _RISK.fullmatch(values["Risk"])
    if not risk:
        raise Problem(4, f"{where} 的 Risk 无效，请写 L、M 或 H。")
    conflict = _CONFLICT.fullmatch(values["Conflict"])
    clear = not _continued(body) if values["Conflict"] == "none" else conflict and not is_blank(conflict[2])
    if not clear:
        raise Problem(4, f"{where} 的 Conflict 无效，请写 none、unresolved：<分歧> 或 author_decided：<决定>，"
                         "区分大小写，不附加其他文字，none 后面不续写。")
    return risk[1], conflict[1] if conflict else None


def _limits(where: str, body: str, values: dict[str, str], risk: str, sources: list[Source]) -> None:
    """有外部出处却都没有核对原文时，不能给最高可信度和最低风险。作者自述不受此限。"""
    states = {source.state for source in sources}
    if "original" in states or states == {"author"}:
        return
    if values["Confidence"] == "high":
        raise Problem(5, f"{where} 没有核对原文，请把 Confidence 改为 medium 或 low，或核对原文后再提交。")
    if risk == "L":
        raise Problem(5, f"{where} 没有核对原文，请把 Risk 改为 M 或 H，或核对原文后再提交。")
    safer = fields(body, "Safer Rewrite")
    if len(safer) != 1 or is_blank(safer[0]):
        raise Problem(5, f"{where} 没有核对原文，请用唯一的 Safer Rewrite 写出更稳妥的说法。")


def _diagnose(slug: str, ids: list[str], body: str, claims: dict[str, str], candidate: bool) -> str:
    """检查一段诊断并返回风险等级。先查写法，再对照 01，最后看能否放行。"""
    where = f"{slug} 的 {' + '.join(ids)}"
    values = _single(where, body)
    quoted = _claims(where, ids, body)
    lines = fields(body, "Source")
    if not lines:
        raise Problem(4, f"{where} 缺少 Source，请逐条写出处。")
    sources = [_source(where, line) for line in lines]
    risk, conflict = _values(where, body, values)
    if candidate and (conflict == "author_decided" or any(source.state == "original" for source in sources)):
        raise Problem(9, f"{where} 是外部候选，请去掉 original 和 author_decided，由原宿主核对原文，由作者决定。")
    for cid, text in quoted.items():
        # 01 的主张可以跨行，02 写成一行，只把连续空白当作一个空格。
        if text.split() != claims[cid].split():
            raise Problem(9, f"{slug} 的 {cid} 主张原文与 01 不一致。请照抄当前 01 的 {cid}，换行处写一个空格。"
                             "主张改过的，重新查证后再提交。")
    _limits(where, body, values, risk, sources)
    if conflict == "unresolved" and not candidate:
        raise Problem(5, f"{where} 的来源冲突尚未解决，请列出双方口径和选项，由作者决定后改写 Conflict。")
    return risk


def check(slug: str, content: str, claims: dict[str, str], *,
          candidate: bool = False) -> tuple[dict[str, str], list[str] | None]:
    """返回各编号的风险和高风险清单，不在这里代作者接受风险。合并诊断对所列编号同时生效。

    candidate 用于外部工具的候选。候选可以报告未解决的冲突，不能自称核过原文或作者已决定。
    """
    cited, entries, summary = research_report(content, claims)
    risks, stray = {}, []
    for ids, body in entries:
        if not fields(body, "Risk") and not fields(body, "Evidence Available"):
            if any(fields(body, name) for name in (*SINGLE, *(f"Claim {cid}" for cid in ids))):
                stray.append(" + ".join(ids))
            continue
        if risks.keys() & set(ids):
            raise Problem(4, f"{slug} 的 {' + '.join(ids)} 请只诊断一次，把重复的 Risk 和证据合并。")
        risks.update(dict.fromkeys(ids, _diagnose(slug, ids, body, claims, candidate)))
    missing = [cid for cid in cited if cid not in risks]
    if missing:
        raise Problem(5, f"{slug} 的 {', '.join(sorted(missing))} 缺少证据和诊断，请补充后重新查证。")
    if stray:
        raise Problem(4, f"{slug} 的 {stray[0]} 有诊断字段写在诊断之外，请移到含 Evidence Available 的那一段。")
    return risks, summary


def _passages(text: str) -> dict[str, list[str]]:
    """每个编号所在的整段原文，含标题，只去掉段尾空行。合并段对其中每个编号各记一次。"""
    found = {}
    for h in headings(text, 3):
        if re.match(r"C[0-9]", h.title):
            passage = re.sub(r"[\r\n][ \t\r\n]*\Z", "", text[h.start:h.end])
            for cid in _references(h.title.partition("—")[0], None):
                found.setdefault(cid, []).append(passage)
    return found


def check_update(slug: str, old: str | None, new: str, updated: list[str] | None) -> None:
    """已有 02 时，正文变化须声明编号。没有声明的编号，所在段落在新旧两份里必须逐字相同。"""
    if old is None:
        if updated is not None:
            raise Problem(4, f"{slug} 还没有 02-research.md，请移除 updated_claims 后提交完整报告。")
        return
    if updated is None:
        if new == old:
            return
        raise Problem(4, f"{slug} 已有 02-research.md，请用 updated_claims 列出这次更新的主张编号，"
                         "只改汇总文字时写空数组。")
    before, after = _passages(old), _passages(new)
    known = before.keys() | after.keys()
    if unknown := [cid for cid in updated if cid not in known]:
        raise Problem(9, f"{slug} 的 updated_claims 含新旧 02 都没有的 {', '.join(unknown)}，请核对编号。")
    lost = [cid for cid in known.difference(updated) if before.get(cid) != after.get(cid)]
    if lost:
        names = ", ".join(sorted(lost, key=lambda cid: int(cid[1:])))
        raise Problem(9, f"{slug} 的 {names} 有改动、增删或移动，但没有写进 updated_claims。"
                         "请从现有 02 逐字带回这些段落，确实要更新的再补进声明。")
