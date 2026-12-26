"""润色前后的机械比对，只处理文字，不读写文件。

列出数字、链接、直接引语和代码的增减供作者核对，不判断对错。否定、归因、条件和口吻由写稿的工具对照原文检查。
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
import re

from artifacts import _FENCE, DraftLine, draft_lines

GROUPS = ("numbers", "links", "quotes", "code")
# 已经归入代码或链接的文字换成等长的占位，后面的提取不再看到它，位置不变。
_FILL = "\x00"
_CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
# 依次为行内链接和图片的地址，引用式链接的定义，正文里的裸链接。
_LINK = re.compile(
    r"\]\([ \t]*(?:<(?P<angle>[^<>\n]*)>|(?P<inline>(?:[^\s()\x00]|\([^\s()]*\))+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
    r"|(?m:^) {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*<?(?P<defined>[^\s<>\x00]*[/.#][^\s<>\x00]*)"
    r"|(?P<bare>https?://[!#-;=?-_a-~]+)", re.I)
_TRAIL = ".,;:!?'*_~|]"
_QUOTE = re.compile("|".join((*(
    f"{start}[^{start}{end}]*(?:{start}[^{start}{end}]*{end}[^{start}{end}]*)*{end}" for start, end in ("“”", "「」", "『』")),
    # 英文撇号与右单引号同形，后面紧跟字母时不算收尾。
    r"‘(?:[^‘’]|’(?=[A-Za-z]))*’(?![A-Za-z])", r'"[^"]*"')))
_BLOCK = re.compile(r" {0,3}(?:>[ \t]?)+")
# 节号和有序列表的序号随结构变动，不算正文里的数字。
_ORDINAL = re.compile(r"§[0-9]+(?:\.[0-9]+)*|(?m:^)[ \t]*(?:>[ \t]?)*[ \t]*(?:[-*+][ \t]+)*[0-9]{1,9}[.)](?=[ \t]|$)")
_NUMBER = re.compile(r"(?:[0-9]{1,3}(?:,[0-9]{3})+(?![0-9])|[0-9]+)(?:\.[0-9]+)*(?:[ \u00a0]?%)?")
_HALF = str.maketrans("０１２３４５６７８９．％", "0123456789.%")


def _blocks(lines: Iterable[DraftLine]) -> Iterator[tuple[str, str]]:
    """依次给出围栏、引用块和普通段落，段落以空行为界，引语不会跨段配对。"""
    kind, body, close = "", [], None
    for line in lines:
        if close:
            if close.fullmatch(line.text):
                yield "fence", "\n".join(body)
                body, close = [], None
            else:
                body.append(line.text)
            continue
        found = "" if line.fenced or not line.text.strip() else "quote" if _BLOCK.match(line.text) else "text"
        if found != kind and body:
            yield kind, "\n".join(body)
            body = []
        kind = found
        if line.fenced:
            mark = _FENCE.fullmatch(line.text)[1]
            close = re.compile(r" {0,3}" + mark[0] + "{" + str(len(mark)) + r",}[ \t]*")
        elif found:
            body.append(line.text)
    if body:
        yield "fence" if close else kind, "\n".join(body)


def _fill(text: str, start: int, end: int) -> str:
    return text[:start] + _FILL * (end - start) + text[end:]


def _codes(text: str) -> tuple[list[str], str]:
    items, masked = [], text
    for found in _CODE.finditer(text):
        items.append(found[2].strip() or found[2])
        masked = _fill(masked, *found.span())
    return items, masked


def _bare(url: str) -> str:
    """去掉句末标点和不属于地址的右括号。"""
    while url and (url[-1] in _TRAIL or (url[-1] == ")" and url.count(")") > url.count("("))):
        url = url[:-1]
    return url


def _links(text: str) -> tuple[list[str], str]:
    items, masked = [], text
    for found in _LINK.finditer(text):
        start, end = found.span()
        url = next(value for value in found.groupdict().values() if value is not None)
        if found["bare"]:
            url = _bare(url)
            end = start + len(url)
        if url:
            items.append(url)
        masked = _fill(masked, start, end)
    return items, masked


def _numbers(text: str) -> list[str]:
    """全角按半角比较。全角逗号只有夹在全角数字中间才是千分位。"""
    text = re.sub(r"(?<=[０-９])，(?=[０-９]{3}(?![０-９]))", ",", text).translate(_HALF)
    return [re.sub(r"\s", "", item) for item in _NUMBER.findall(_ORDINAL.sub(_FILL, text))]


def extract(text: str) -> dict[str, list[str]]:
    """按出现先后取出四组内容。引语不含引号，链接只取地址，代码不含标记。换行写法不影响结果。"""
    result = {name: [] for name in GROUPS}
    for kind, body in _blocks(draft_lines(text)):
        if kind == "fence":
            result["code"].append(body)
            continue
        codes, masked = _codes(body)
        links, masked = _links(masked)
        if kind == "quote":
            quotes = ["\n".join(_BLOCK.sub("", line, count=1) for line in body.split("\n"))]
        else:
            quotes = [body[found.start() + 1:found.end() - 1] for found in _QUOTE.finditer(masked)]
        for name, items in (("numbers", _numbers(masked)), ("links", links), ("quotes", quotes), ("code", codes)):
            result[name].extend(item.strip() for item in items if item.strip())
    return result


def _rest(items: list[str], other: list[str]) -> list[str]:
    """items 比 other 多出来的部分，同一项按次数算。"""
    left = Counter(other)
    result = []
    for item in items:
        if left[item]:
            left[item] -= 1
        else:
            result.append(item)
    return result


def compare(before: str, after: str) -> dict[str, dict[str, list[str]]]:
    """四组各列出删去的和新增的，改动的一项在两边各出现一次。"""
    old, new = extract(before), extract(after)
    return {name: {"removed": _rest(old[name], new[name]), "added": _rest(new[name], old[name])} for name in GROUPS}
