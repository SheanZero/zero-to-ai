"""只从本轮有效原件选取交接材料。主张、证据卡和节号均采用本地解析规则。"""

from __future__ import annotations

from html import unescape
from pathlib import Path
import re
from unicodedata import normalize
from urllib.parse import urlsplit

import artifacts
from common import Problem, is_blank
import outline
import reading
import rules


def _public_url(url: str) -> None:
    """只接受可辨认的公开域名和简单路径，无法判断的链接留在本地核对。"""
    error = Problem(9, "出处含不明站点、身份信息、参数或私有路径。")
    try:
        parsed = urlsplit(url)
    except ValueError:
        raise error from None
    host = parsed.netloc.lower()
    if (parsed.scheme not in ("https", "http")
            or not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,63}", host)
            or host.endswith((".local", ".localhost", ".lan", ".internal", ".home", ".private"))
            or "?" in url or "#" in url
            or not re.fullmatch(r"[/A-Za-z0-9._~-]*", parsed.path)
            or re.search(r"/(?:\.|~|/|(?:users?|home|private|tmp|etc|var|root|volumes)(?:/|$))",
                         parsed.path, re.I)):
        raise error


def _check_text(text: str, root: Path) -> None:
    """检查全部选中字段，不能只查证据库中的 URL。诊断不引用命中内容。"""
    error = Problem(9, "所选材料疑含私有路径、凭据或非公开链接。请在本地核对。")
    value = normalize("NFKC", unescape(text))
    if (str(root) in value
            or re.search(r"(?i)(?:(?<![a-z0-9])(?:file|data|mailto|ssh|ftp|javascript):|"
                         r"%[0-9a-f]{2}|[\x00-\x08\x0b\x0c\x0e-\x1f\\]|"
                         r"(?:token|secret|password|passwd|api[_-]?key|authorization|"
                         r"access[_-]?key|cookie|令牌|密钥|密码)['\"]?\s*[:=]|"
                         r"bearer\s+\S+|-----BEGIN [A-Z ]*PRIVATE KEY|"
                         r"(?:sk-|gh[pousr]_|AKIA|eyJ)[A-Za-z0-9_.-]{12,}|"
                         r"[\w.+-]@[\w.-]+\.)", value)):
        raise error

    # 实体也能解码成空白。后面仍像身份、端口、查询或片段时，不能认定链接已结束。
    continuation = re.compile(r"\s+(?:[^/\s]*@|:\d|[?#][^#\s])")

    def public(match: re.Match) -> str:
        if continuation.match(value, match.end()):
            raise error
        # 只忽略末尾的标点和 Markdown 闭合符。中途截断会漏掉后面的凭据、查询或片段。
        _public_url(match[0].rstrip(""".,;!。、)]>'"`*】》」』”’"""))
        return " "

    plain = re.sub(r"https?://\S*", public, value, flags=re.I)
    if re.search(r"(?i)(?<![a-z0-9])/(?=\S)|/(?:users?|home|tmp|private|var|etc|volumes|root)/|"
                 r"\.zero\b", plain):
        raise error


def _check_material(item: object, root: Path) -> None:
    """发送材料只含文本、列表及由固定字段或 C/S 编号索引的对象。"""
    if isinstance(item, str):
        _check_text(item, root)
    elif isinstance(item, (dict, list)):
        for part in item.values() if isinstance(item, dict) else item:
            _check_material(part, root)
    else:
        raise Problem(9, "交接材料结构异常，请核对原件。")


def _check_all(data: dict, root: Path) -> None:
    """题材说明和已确认风格由作者另行维护，未通过时先指明是哪一份。"""
    for key, name in (("article_type", "题材说明"), ("style", "已确认风格")):
        if key in data:
            try:
                _check_material(data[key], root)
            except Problem as exc:
                raise Problem(exc.code, f"{name}未通过外发检查。{exc}") from None
    _check_material(data, root)


def _sources(root: Path, slug: str, claims: dict) -> list[dict]:
    """逐条匹配 Used in。位置和核验日只留在本地。旧条目不含主张摘要，01 重做后不能凭相同编号推断关系。"""
    article = reading._text(root, f"articles/{slug}/ARTICLE.md") or ""
    log = article.rpartition("## Status Log")[2]
    if len(re.findall(r"(?m)^- \d{4}-\d\d-\d\d: brief_done via /szw-discuss ", log)) != 1:
        return []
    record = re.compile(
        r"- \*\*URL\*\*: ([^\r\n]+)\r?\n"
        r"- \*\*Quote\*\*: > ([^\r\n]+)\r?\n"
        r"(?:- \*\*Locator\*\*: [^\r\n]+\r?\n)?"
        r"- \*\*Confidence\*\*: (high|medium|low)\r?\n"
        r"(?:- \*\*Checked\*\*: \d{4}-\d\d-\d\d\r?\n)?"
        r"- \*\*Used in\*\*: `([a-z0-9-]+)` \(claim (C[1-9][0-9]*), added \d{4}-\d\d-\d\d\)"
    )
    result = []
    for text in reading._documents(root, ".zero/evidence").values():
        for h in artifacts.headings(text, 3):
            item = record.fullmatch(text[h.body:h.end].strip())
            if not item or item[4] != slug or item[5] not in claims:
                continue
            url = unescape(item[1])
            _public_url(url)
            result.append({"claim": item[5], "title": unescape(h.title), "url": url,
                           "quote": unescape(item[2]), "confidence": item[3]})
    return result


def _cards(report: str, claims: dict) -> list[str]:
    """只取全部编号都属于所选节的卡片，无法拆分的合并卡不能整张转交。"""
    cards = []
    for h in artifacts.headings(report, 3):
        if not re.match(r"C[0-9]", h.title):
            continue
        ids = set(artifacts._references(h.title.partition("—")[0], None))
        if ids & claims.keys():
            if ids - claims.keys():
                raise Problem(9, "合并证据卡含范围外主张，无法单独提取。")
            cards.append(report[h.start:h.end].strip())
    return cards


def _feedback(report: str, parsed: dict, scope: list[str] | None) -> list[str]:
    """按已校验的位置截取第一部分的返修意见，不带审稿中的风格候选。

    scope 为空表示整篇，含 overall。限定范围时 overall 可能引用范围外的原句，不能带出。
    """
    result = []
    ids = {issue["id"] for issue in parsed["issues"] if scope is None or issue["section"] in scope}
    for h in artifacts.headings(report):
        if h.title.startswith("§1 Phase 1"):
            body = report[h.body:h.end]
            for issue in artifacts.headings(body, 4):
                if issue.title.partition("·")[0].strip() in ids:
                    result.append(body[issue.start:issue.end].strip())
    return result


def _brief(text: str) -> dict[str, str]:
    """01 的承诺和读者收获。升级前确认的旧 01 可能没有这两节，没有就不带。"""
    found = {}
    for key, title in (("promise", "Promise"), ("payoff", "Reader Payoff")):
        blocks = [text[h.body:h.end].strip() for h in artifacts.headings(text) if h.title == title]
        if len(blocks) == 1 and not is_blank(blocks[0]):
            found[key] = blocks[0]
    return found


def _slice(text: str, partial: bool) -> str:
    return (outline.without_original(text) if partial else text).strip()


def select(root: Path, meta: dict, files: dict, stage: str, section: str | None,
           selected: list[str] | None, kind: dict, mode: str | None = None) -> dict:
    """只在确认提交前置后调用。重写时不将失效稿、手改或历史快照当作依据。

    kind 是当前文章的题材，只取名称和说明，不带键名、其他题材或编辑规则。mode 只用于写稿。
    """
    if stage == "research":
        claims = artifacts.parse_artifacts({"discuss": files["discuss"]})["claims"]
        if selected is not None:
            if set(selected) - claims.keys():
                raise Problem(9, "claims 含未知编号，请核对 01。")
            claims = {cid: claims[cid] for cid in selected}
        data = {"claims": claims, "evidence": _sources(root, meta["slug"], claims)}
    else:
        state = rules.inspect_stages(meta, files)
        valid = {key: text for key, text in files.items()
                 if key not in state["changed"] and key not in state["stale"]}
        parsed = artifacts.parse_artifacts(valid)
        blocks = artifacts._sections(valid["outline"], 3)
        sent, local = outline.split_scope(parsed["outline"], meta)
        if section in local or not sent:
            raise Problem(9, f"{section or '全部章节'} 含有保留的原稿或没有写明原稿标题，不能交给外部工具。")
        # 局部修改稿的文首、附录和其他节都是保留的原稿，只按节取材。
        partial = outline.scoped(meta)
        scope = [section] if section else sent
        ids = {cid for sid in scope for cid in parsed["outline"][sid]["claims"]}
        claims = {cid: claim for cid, claim in parsed["claims"].items() if cid in ids}
        data = {
            "intent": artifacts.brief_thesis(valid["discuss"]),
            "outline": {sid: _slice(valid["outline"][blocks[sid].start:blocks[sid].end], partial) for sid in scope},
            "claims": claims, "evidence": _cards(valid["research"], claims),
        }
        if section:
            data["section"] = section
        # 按节取材时可能还没写到所选的节，没有现稿就不带这一项。
        if "write" in valid and (draft := "".join(
                item["content"] for sid, item in parsed["draft"].items() if sid in scope)
                if section or partial else valid["write"]):
            data["draft"] = draft
        if stage == "write":
            data.update(_brief(valid["discuss"]), mode=mode)
            if style := reading._confirmed_style(root):
                data["style"] = style
            if "review" in valid and (feedback := _feedback(
                    valid["review"], parsed, scope if section or partial else None)):
                data["feedback"] = feedback
    data = {"article_type": {key: kind[key] for key in ("label", "note")}, **data}
    _check_all(data, root)
    return data
