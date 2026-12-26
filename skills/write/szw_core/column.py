"""新版专栏的只读定位和解析。所有 render/update 函数只生成候选字节。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from io import BytesIO
import json
from pathlib import Path
import re
import unicodedata

from artifacts import markdown_lines
from common import (FORMAT_VERSION, FormatConflict, Problem, article_header, article_version,
                    check_version, clean_config, find_root, identifier, markdown_output,
                    markdown_prefix, plain_line, read_markdown, safe_path, visible_line)

CONFIG = ".zero/szw-config.json"
STATE = ".zero/STATE.md"
PAUSE = ".zero/.continue-here"
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
TYPE_FIELDS = ("key", "label", "note")
MAX_TYPES = 12
PLATFORMS = ("blog", "wechat", "x", "xhs")
HANDOFF_STAGES = ("research", "write", "review")
STAGE_DEFAULTS = {"tool": "current", "model": "default", "auto": False}
STEPS = {"created": "discuss", "brief_done": "research", "research_done": "outline",
         "outline_done": "write", "drafting": "write", "draft_done": "review"}
PAUSABLE = frozenset(STEPS) | {"review_failed", "review_passed"}
ACTIVE = PAUSABLE | {"paused", "published"}
DISPOSITIONS = {"completed": "published", "archived": "archived"}
APPROACHES = ("from_scratch", "keep_stance", "partial_edit")
SCOPED = "partial_edit"
WHOLE = "whole"
IMPORTED = ("approach", "edit_scope", "original_source", "original_sha256")
FRAMING = ("approach", "edit_scope")  # 只有讨论提交可以改，来源和校验值始终不变。
BRIDGE_FIELDS = ("before", "after")


def _check_root(root: Path) -> None:
    if find_root(root) != root.absolute():
        raise Problem(9, f"{root} 不是专栏根目录，请重新定位。")


def parse_json(text: str, *, source: str | None = None) -> object:
    """拒绝重复键和 JSON 以外的浮点常量，避免同一份输入产生歧义。"""
    def unique(pairs: list[tuple]) -> dict:
        result = dict(pairs)
        if source and sum(key == "format_version" for key, _ in pairs) > 1:
            raise FormatConflict(source, "format_version 字段重复")
        if len(result) != len(pairs):
            raise ValueError("重复键")
        return result

    value = json.loads(text, object_pairs_hook=unique)
    json.dumps(value, allow_nan=False, ensure_ascii=False).encode()
    return value


def parse_config(data: bytes) -> dict:
    """仅供配置更新保留所有原字段。对外返回前必须调用 clean_config。"""
    try:
        result = parse_json(data.decode(), source=CONFIG)
        if isinstance(result, dict):
            if "format_version" in result:
                check_version(CONFIG, result["format_version"])
            return result
    except (ValueError, RecursionError):
        pass
    raise Problem(4, f"{CONFIG} 解析失败，请检查 UTF-8、重复键和 JSON 对象格式。")


def valid_platforms(values: object) -> bool:
    return (isinstance(values, list) and bool(values)
            and all(item in PLATFORMS for item in values) and len(set(values)) == len(values))


def valid_type_key(value: object) -> bool:
    return isinstance(value, str) and bool(SLUG.fullmatch(value))


def types_error(values: object) -> str | None:
    """建栏和配置共用的题材校验。返回首个无效项的位置和字段，不回显取值。"""
    if not isinstance(values, list) or not 1 <= len(values) <= MAX_TYPES:
        return f"须为 1 至 {MAX_TYPES} 项题材的数组"
    seen = set()
    for number, item in enumerate(values, 1):
        where = f"第 {number} 项"
        if not isinstance(item, dict):
            return f"{where}须为含 key、label 和 note 的对象"
        extra = [key for key in item if key not in TYPE_FIELDS]
        if extra:
            return f"{where}含多余字段 {', '.join(map(ascii, extra))}，只接受 key、label 和 note"
        if not valid_type_key(item.get("key")):
            return f"{where}的 key 无效，须以小写字母或数字开头，只含小写字母、数字和连字符"
        if item["key"] in seen:
            return f"{where}的 key 与前面的题材重复"
        seen.add(item["key"])
        for field in ("label", "note"):
            if not plain_line(item.get(field)):
                return f"{where}的 {field} 无效，须为非空单行文字，不含尖括号、控制字符或受管标记"
    return None


def require_types(config: dict) -> list[dict]:
    """题材没有内置默认值，缺少或无效时不猜测。"""
    error = types_error(config.get("article_types"))
    if error:
        raise Problem(3, f"{CONFIG} 的 article_types {error}。请用 config set article_types 提交完整清单。")
    return config["article_types"]


def article_type(config: dict, meta: dict) -> dict:
    """取当前文章的题材说明。读取元数据时只查写法，用到说明时才要求已登记。"""
    for item in require_types(config):
        if item["key"] == meta["type"]:
            return item
    raise Problem(9, f"{meta['slug']} 的题材 {meta['type']} 未在 article_types 登记，"
                     "请核对 ARTICLE.md 的 type 或补充题材清单。")


def stage_settings(config: dict, stage: str) -> dict:
    """核对单阶段的有效目标。缺项只在内存取默认值，不沿用残缺授权。"""
    stages = config.get("stages", {})
    if (stage not in HANDOFF_STAGES or not isinstance(stages, dict)
            or stages.keys() - HANDOFF_STAGES):
        raise Problem(3, f"{CONFIG} 的 stages 无效，请核对 research、write 和 review。")
    values = stages.get(stage, {})
    path = f"{CONFIG} 的 stages.{stage}"
    if not isinstance(values, dict) or values.keys() - STAGE_DEFAULTS.keys():
        raise Problem(3, f"{path} 无效，请核对 tool、model 和 auto。")
    result = {**STAGE_DEFAULTS, **values}
    tool, model = result["tool"], result["model"]
    if tool not in ("current", "claude", "codex", "gemini"):
        raise Problem(3, f"{path}.tool 无效，请核对工具名。")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", model):
        raise Problem(3, f"{path}.model 无效，请使用 default 或最多 64 字符的模型标识。")
    if type(result["auto"]) is not bool:
        raise Problem(3, f"{path}.auto 无效，请核对布尔值。")
    if "tool" not in values:
        return STAGE_DEFAULTS.copy()
    if tool == "current" and model != "default":
        raise Problem(3, f"{path}.model 无效，current 只能沿用默认模型，请重置模型。")
    if result["auto"] and tool not in ("claude", "codex"):
        raise Problem(3, f"{path}.auto 无效，只有 claude、codex 支持自动调用，请关闭后手动处理。")
    if "model" not in values:
        result["auto"] = False
    return result


def validate_config(config: dict, *, template: bool = False) -> None:
    """校验已有的已知字段。阶段设置限定字段名，其他自定义设置原样保留。只有安装模板可以不含题材。"""
    groups = {
        "hooks": {"pre_tool_use": bool, "post_tool_use": bool, "stop": bool},
        "gates": {"block_draft_on_missing_brief": bool, "block_publish_on_missing_review": bool,
                  "auto_archive_grill_failed": bool},
        "limits": {"review_revision_max": (1, 5), "diagnose_revision_max": (1, 5),
                   "quick_word_limit": (200, 3000)},
        "style_capture": {"enabled": bool, "diff_threshold_pct": (0, 100),
                          "merge_after_n_reviews": (1, 100), "min_pattern_frequency": (1, 50)},
    }

    def invalid(field: str) -> Problem:
        return Problem(3, f"{CONFIG} 的 {field} 取值无效，请核对配置说明。")

    if not isinstance(config.get("version", ""), str):
        raise invalid("version")
    if "default_platforms" in config and not valid_platforms(config["default_platforms"]):
        raise invalid("default_platforms")
    if not template:
        require_types(config)
    if config.get("writing_lang", "zh") not in ("zh", "en", "mixed"):
        raise invalid("writing_lang")
    for stage in HANDOFF_STAGES:
        stage_settings(config, stage)
    for group, rules in groups.items():
        fields = config.get(group, {})
        if not isinstance(fields, dict):
            raise invalid(group)
        for key in fields.keys() & rules.keys():
            value, rule = fields[key], rules[key]
            if isinstance(rule, tuple):
                ok = type(value) is int and rule[0] <= value <= rule[1]
            else:
                ok = type(value) is bool
            if not ok:
                raise invalid(f"{group}.{key}")


def read_config(root: Path) -> dict:
    """不访问本机配置，错误中不包含配置值。"""
    _check_root(root)
    config = clean_config(parse_config(safe_path(root, CONFIG).read_bytes()))
    validate_config(config)
    return config


def _day(value: object) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def _slug(value: object) -> bool:
    return isinstance(value, str) and bool(SLUG.fullmatch(value)) and value not in ("archived", "quick")


def source_name(value: object) -> bool:
    """来源只记文件名。目录部分不进入专栏，也不进入诊断。"""
    return visible_line(value) and "/" not in value and "\\" not in value


def bridges_error(values: object) -> str | None:
    """衔接改动的写法。元数据每项占一行，换行、控制字符和 Unicode 分行符都不接受。不回显原文。"""
    if not isinstance(values, list):
        return "须为数组，每项含 before 和 after，没有衔接改动时用空数组"
    for number, item in enumerate(values, 1):
        where = f"第 {number} 项"
        if not isinstance(item, dict) or item.keys() != set(BRIDGE_FIELDS):
            return f"{where}须只含 before 和 after"
        for key in BRIDGE_FIELDS:
            value = item[key]
            if (not isinstance(value, str) or not value.strip()
                    or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029]", value)):
                return f"{where}的 {key} 须为非空的单行文字，不含换行和控制字符"
        if item["before"] == item["after"]:
            return f"{where}的 before 和 after 相同"
    return None


def _check_import(meta: dict) -> None:
    """导入字段要么都没有，要么成组有效。只有局部修改带范围，只有以标题为范围时才有衔接改动。"""
    scope = meta.get("edit_scope")
    if "bridges" in meta and (bridges_error(meta["bridges"]) or (meta["bridges"] and not isinstance(scope, list))):
        raise ValueError("bridges 无效")
    if not any(key in meta for key in IMPORTED):
        return
    listed = isinstance(scope, list) and bool(scope) and all(map(visible_line, scope))
    checks = {
        "approach": meta.get("approach") in APPROACHES,
        "edit_scope": (listed or scope == WHOLE if meta.get("approach") == SCOPED
                       else "edit_scope" not in meta),
        "original_source": source_name(meta.get("original_source")),
        "original_sha256": (isinstance(meta.get("original_sha256"), str)
                            and bool(re.fullmatch(r"[0-9a-f]{64}", meta["original_sha256"]))),
    }
    for key, valid in checks.items():
        if not valid:
            raise ValueError(f"{key} 缺失或无效")


def _fields(lines: list[str]) -> dict:
    """单行 key: value，支持字符串、null、模板平台列表及内联 JSON 摘要。"""
    result = {}
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition(":")
        value = value.strip()
        if (not sep or not re.fullmatch(r"[a-zA-Z][\w-]*", key)
                or key in result or not value):
            raise ValueError("字段缺失、重复或格式错误")
        if key == "target_platforms" and re.fullmatch(r"\[[a-z, ]+\]", value):
            result[key] = [part.strip() for part in value[1:-1].split(",")]
        elif value.startswith(("\"", "[", "{")) or value == "null":
            result[key] = parse_json(value)
        elif value.startswith("'"):
            if not re.fullmatch(r"'(?:[^']|'')*'", value):
                raise ValueError("引号未匹配")
            result[key] = value[1:-1].replace("''", "'")
        else:
            result[key] = value
    return result


def _frontmatter(data: bytes) -> tuple[list[str], int, dict]:
    version = article_version("ARTICLE.md", data)
    lines = data.decode().splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        raise ValueError("缺少元数据起始行")
    end = next((i for i, line in enumerate(lines[1:], 1) if line.rstrip("\r\n") == "---"), None)
    if end is None:
        raise ValueError("缺少元数据结束行")
    meta = _fields(lines[1:end])
    if version is not None:
        meta["format_version"] = version
    title = meta.get("title")
    checks = {
        "slug": _slug(meta.get("slug")),
        "title": isinstance(title, str) and bool(title.strip()) and title.isprintable(),
        "type": valid_type_key(meta.get("type")),
        "target_platforms": valid_platforms(meta.get("target_platforms")),
        "status": isinstance(meta.get("status"), str) and meta["status"] in ACTIVE | DISPOSITIONS.keys(),
        "created_at": _day(meta.get("created_at")),
    }
    for key, valid in checks.items():
        if not valid:
            raise ValueError(f"{key} 缺失或无效")
    for key in ("linked_inbox", "linked_series"):
        value = meta.get(key)
        if value is not None:
            if not isinstance(value, str) or not value.isprintable():
                raise ValueError(f"{key} 无效")
            identifier(value)
    _check_import(meta)
    return lines, end, meta


def _article(data: bytes) -> tuple[list[str], int, dict]:
    try:
        return _frontmatter(data)
    except (ValueError, RecursionError) as exc:
        raise Problem(9, f"ARTICLE.md 元数据错误（{exc}），请核对字段和分隔行。") from exc


def parse_article(data: bytes) -> dict:
    """解析 ARTICLE.md 的轻量 frontmatter，不把正文视作字段。"""
    return _article(data)[2]


def article_body(data: bytes) -> bytes:
    """保留结束分隔行之后的原始字节，含空行。"""
    lines, end, _ = _article(data)
    return "".join(lines[end + 1:]).encode()


def _field(key: str, value: object) -> str:
    if not re.fullmatch(r"[a-zA-Z][\w-]*", key):
        raise Problem(9, "ARTICLE.md 字段名无效，请核对元数据。")
    if isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value) and value != "null":
        return f"{key}: {value}"
    return f"{key}: {json.dumps(value, ensure_ascii=False, allow_nan=False)}"


def render_article(meta: dict, body: bytes) -> bytes:
    """生成完整 ARTICLE.md，正文含作者要求的前导空行。"""
    fields = "\n".join(_field(k, v) for k, v in meta.items() if k != "format_version")
    fields = f"format_version: {FORMAT_VERSION}\n{fields}"
    data = f"---\n{fields}\n---\n".encode() + body
    parse_article(data)
    return data


def _eol(line: str) -> str:
    return line[len(line.rstrip("\r\n")):]


def update_article(data: bytes, changes: dict, *, reframing: bool = False, bridging: bool = False) -> bytes:
    """只替换变化字段或在末尾追加新字段，保留原文、注释和逐行换行符。

    reframing 只由讨论提交打开，放行起草方式和范围。此时 edit_scope 为 None 表示删去整行。
    bridging 只由写稿提交和重验打开，放行衔接改动。讨论提交只能把它清空。
    """
    lines, end, meta = _article(data)
    for key in ("format_version", "slug", "created_at", "linked_inbox", *IMPORTED):
        if key in changes and changes[key] != meta.get(key) and not (reframing and key in FRAMING):
            raise Problem(9, f"ARTICLE.md 的 {key} 不可修改，请核对目标文章。")
    if (changes.get("bridges", meta.get("bridges")) != meta.get("bridges") and not bridging
            and not (reframing and changes["bridges"] == [])):
        raise Problem(9, "ARTICLE.md 的 bridges 只能由写稿提交和重验修改，请核对操作。")
    removed = reframing and "edit_scope" in changes and changes["edit_scope"] is None
    if removed:
        changes = {key: value for key, value in changes.items() if key != "edit_scope"}
        removed = "edit_scope" in meta
    if not removed and all(key in meta and meta[key] == value for key, value in changes.items()):
        return data
    changes = {**changes, "format_version": FORMAT_VERSION}
    positions = {line.partition(":")[0]: i for i, line in enumerate(lines[1:end], 1)}
    for key, value in changes.items():
        if key in meta and value == meta[key]:
            continue
        if key in positions:
            i = positions[key]
            lines[i] = _field(key, value) + _eol(lines[i])
        else:
            lines.insert(end, _field(key, value) + _eol(lines[0]))
            end += 1
    if removed:
        # 新字段都加在末尾，此处的行号仍与原文一致。
        del lines[positions["edit_scope"]]
    result = "".join(lines).encode()
    parse_article(result)
    return result


def _read_article(root: Path, slug: str, *, archived: bool = False) -> dict:
    if not _slug(slug):
        raise Problem(9, "文章 slug 无效，请使用小写字母、数字和连字符。")
    name = ("articles/archived/" if archived else "articles/") + slug + "/ARTICLE.md"
    path = safe_path(root, name)
    try:
        with path.open("rb") as stream:
            meta = parse_article(article_header(stream))
    except OSError as exc:
        raise Problem(9, f"{name} 缺失或不可读，请核对索引和文章目录。") from exc
    except Problem as exc:
        raise Problem(9, f"{name}：{exc}") from exc
    if meta["slug"] != slug:
        raise Problem(9, f"{name} 的 slug 为 {meta['slug']}，请核对目录与索引的 {slug}。")
    return meta


def read_article(root: Path, slug: str) -> dict:
    """读取活动目录的元数据，无需打开任何阶段文件。"""
    _check_root(root)
    return _read_article(root, slug)


@dataclass
class _Table:
    start: int
    entries: dict[str, dict]
    numbers: dict[str, int]


def _visible(lines: list[str]) -> list[str]:
    """跳过围栏、引文及缩进示例，保留原行号供局部更新使用。"""
    by_offset = {start: line for start, _, line in markdown_lines("".join(lines))}
    result = []
    offset = 0
    for line in lines:
        result.append(by_offset.get(offset, ""))
        offset += len(line)
    return result


def _table(lines: list[str], name: str, headers: str) -> _Table:
    headings = [i for i, line in enumerate(lines) if line.rstrip() == "## " + name]
    if len(headings) != 1:
        raise ValueError(f"{name} 标题缺失或重复")
    first = headings[0] + 1
    end = next((i for i in range(first, len(lines)) if lines[i].startswith("## ")), len(lines))
    rows = [i for i in range(first, end)
            if lines[i].strip().startswith("|") or lines[i].strip().endswith("|") or lines[i].count("|") >= 2]
    if len(rows) < 2 or rows[-1] - rows[0] + 1 != len(rows):
        raise ValueError(f"{name} 表头、分隔行或连续数据行缺失")

    if rows[-1] + 1 < end and lines[rows[-1] + 1].strip():
        raise ValueError(f"{name} 表尾残缺，请用空行分隔说明文字")

    def cells(i: int) -> list[str]:
        parts = lines[i].strip().split("|")
        if len(parts) != 6 or parts[0] or parts[-1]:
            raise ValueError(f"{name} 第 {i + 1} 行应为四列")
        return [part.strip() for part in parts[1:-1]]

    columns = headers.split("|")
    if cells(rows[0]) != columns or not all(re.fullmatch(r":?-{3,}:?", v) for v in cells(rows[1])):
        raise ValueError(f"{name} 表头或分隔行无效")
    keys = [key.lower().replace(" ", "_") for key in columns]
    result = _Table(rows[1] + 1, {}, {})
    for i in rows[2:]:
        entry = dict(zip(keys, cells(i)))
        slug = entry["slug"]
        if not _slug(slug) or slug in result.entries:
            raise ValueError(f"{name} 第 {i + 1} 行 slug 无效或重复")
        if "status" in entry:
            valid = entry["status"] in ACTIVE and _day(entry["last_touched"])
        else:
            platforms = entry["platforms"]
            valid = (_day(entry["completed_at"]) and entry["disposition"] in DISPOSITIONS.values()
                     and (platforms in ("", "-") or
                          valid_platforms([p.strip() for p in platforms.split(",")])))
        if not valid:
            raise ValueError(f"{name} 的 {slug} 日期、状态或平台无效")
        result.entries[slug] = entry
        result.numbers[slug] = i
    return result


def _tables(data: bytes, code: int) -> tuple[list[str], _Table, _Table]:
    markdown_prefix(BytesIO(data), STATE)
    try:
        lines = [line.decode() for line in data.splitlines(keepends=True)]
        visible = _visible(lines)
        active = _table(visible, "Active Articles", "Slug|Status|Last touched|Next action")
        done = _table(visible, "Recently Completed", "Slug|Completed at|Disposition|Platforms")
        duplicated = active.entries.keys() & done.entries.keys()
        if duplicated:
            raise ValueError(f"跨表重复的 slug {sorted(duplicated)[0]}")
        return lines, active, done
    except (ValueError, Problem) as exc:
        raise Problem(code, f"{STATE} 损坏（{exc}），请核对索引模板及原始记录。") from exc


def index_row(data: bytes, slug: str) -> bytes | None:
    """版本只绑定目标行原字节（含换行），无记录时显式返回 None。"""
    lines, active, done = _tables(data, 3)
    number = active.numbers.get(slug, done.numbers.get(slug))
    return lines[number].encode() if number is not None else None


def _read_pause(root: Path, articles: dict[str, dict]) -> dict | None:
    path = safe_path(root, PAUSE)
    if not path.exists():
        return None
    try:
        text = path.read_bytes().decode().strip()
        record = parse_json(text) if text.startswith("{") else _fields(text.splitlines())
        if not isinstance(record, dict) or not _slug(record.get("slug")):
            raise ValueError
        slug, original = record["slug"], record.get("paused_from")
        if not isinstance(original, str) or original not in PAUSABLE:
            raise ValueError
    except (ValueError, OSError, RecursionError) as exc:
        raise Problem(9, f"{PAUSE} 无效，请核对唯一的 slug 和原状态 paused_from。") from exc
    meta = articles.get(slug, {})
    if meta.get("status") != "paused" or meta.get("paused_from", original) != original:
        raise Problem(9, f"{PAUSE} 的 {slug} 暂停前为 {original}，"
                         f"ARTICLE.md 与索引当前为 {meta.get('status', '未登记')}，请核对暂停记录。")
    return {"slug": slug, "paused_from": original}


def read_column(root: Path, *, invalid_code: int = 3,
                unused_source: str | None = None) -> tuple[dict, list[dict], dict, dict | None]:
    """一次校验索引和元数据，返回活动行、完成行、活动稿元数据及暂停记录。"""
    _check_root(root)
    try:
        with safe_path(root, STATE).open("rb") as stream:
            _, data = read_markdown(stream, STATE)
    except OSError as exc:
        raise Problem(invalid_code, f"{STATE} 缺失或不可读，请核对索引和访问权限。") from exc
    _, active, done = _tables(data, invalid_code)

    def check_source(meta: dict) -> None:
        linked = meta.get("linked_inbox")
        if unused_source is not None and linked is not None:
            if unicodedata.normalize("NFD", linked.casefold()) == unicodedata.normalize("NFD", unused_source.casefold()):
                raise Problem(9, f"inbox/pending/{unused_source}.md 已用于 {meta['slug']}，请核对来源，避免重复转文。")

    articles = {}
    for entry in (*active.entries.values(), *done.entries.values()):
        slug = entry["slug"]
        status = entry.get("status") or ("archived" if entry["disposition"] == "archived" else "completed")
        meta = _read_article(root, slug, archived=status == "archived")
        if meta["status"] != status:
            raise Problem(9, f"{slug} 的 ARTICLE.md 为 {meta['status']}，{STATE} 为 {status}，请核对两处记录。")
        check_source(meta)
        if status in ACTIVE:
            articles[slug] = meta
    # 转文时须覆盖已退出最近完成表的旧稿，只打开元数据头部。
    for folder in (("articles", "articles/archived") if unused_source is not None else ("articles",)):
        directory = safe_path(root, folder)
        if not directory.is_dir():
            continue
        archived = folder == "articles/archived"
        for child in directory.iterdir():
            slug = child.name
            if not _slug(slug) or (not archived and slug in active.entries):
                continue
            if slug in done.entries and archived == (done.entries[slug]["disposition"] == "archived"):
                continue
            if not safe_path(root, f"{folder}/{slug}").is_dir():
                continue
            if safe_path(root, f"{folder}/{slug}/ARTICLE.md").exists():
                meta = _read_article(root, slug, archived=archived)
                if meta["status"] != ("archived" if archived else "completed"):
                    raise Problem(9, f"{slug} 有 ARTICLE.md 却未登记，请核对 {STATE}。")
                check_source(meta)
    return active.entries, list(done.entries.values()), articles, _read_pause(root, articles)


def read_index(root: Path, *, invalid_code: int = 3) -> dict[str, dict]:
    """按原表顺序返回活动行。建文预检将 invalid_code 指定为 8。"""
    return read_column(root, invalid_code=invalid_code)[0]


def read_completed(root: Path) -> list[dict]:
    return read_column(root)[1]


def next_action(status: str, slug: str, section: str | None = None) -> str:
    """给当前文章的下一步。未交付能力不生成命令。"""
    if not _slug(slug) or (section is not None and not re.fullmatch(r"S[1-9][0-9]*", section)):
        raise Problem(9, "文章或章节标识无效，请核对 slug 和章节编号。")
    target = f" {section}" if section else ""
    if status in STEPS:
        # 只有写作中的稿件指明待写的节，其他阶段都面向整篇。
        return f"/szw-{STEPS[status]} {slug}{target if status == 'drafting' else ''}"
    if status == "review_failed":
        return f"/szw-write {slug}{target} --mode polish"
    notes = {"paused": "请先恢复暂停稿（恢复入口计划中）",
             "review_passed": "待作者确认终稿（交付入口计划中）",
             "published": "等待完结（完结入口计划中）",
             "completed": "已完结", "archived": "已归档"}
    if status not in notes:
        raise Problem(9, f"{slug} 状态未知，请核对索引和文章记录。")
    return f"{slug} {notes[status]}"


def directory_slug(root: Path, cwd: Path) -> str | None:
    """取 articles/ 下当前目录对应的标识，其他位置返回 None。标识是否有效和登记由 resolve_article 核对。"""
    try:
        relative = cwd.absolute().relative_to(root.absolute())
    except ValueError as exc:
        raise Problem(9, f"{cwd} 不在当前专栏内，请重新定位。") from exc
    if relative.parts and not safe_path(root, relative.as_posix()).is_dir():
        raise Problem(9, f"{cwd} 不是可用目录，请核对当前位置。")
    return relative.parts[1] if len(relative.parts) >= 2 and relative.parts[0] == "articles" else None


def resolve_article(root: Path, cwd: Path, slug: str | None = None) -> tuple[str, dict, dict]:
    """按显式、当前目录、暂停记录和唯一候选定位。明确目标无效立即停止。"""
    current = directory_slug(root, cwd)
    if slug is None:
        slug = current
    if slug is not None and not _slug(slug):
        raise Problem(9, "文章 slug 无效，请从 /szw-progress 指定活动文章。")
    active, done, articles, pause = read_column(root)
    if slug is None and pause:
        slug = pause["slug"]
    if slug is not None:
        if slug in active:
            return slug, active[slug], articles[slug]
        reason = "已结束" if any(row["slug"] == slug for row in done) else "未登记"
        raise Problem(9, f"{slug} {reason}，请从 /szw-progress 指定活动文章。")
    if len(active) == 1:
        slug = next(iter(active))
        return slug, active[slug], articles[slug]
    if not active:
        raise Problem(9, "专栏没有活动文章，请先用 /szw-new-article 建文。")
    choices = []
    for key, meta in articles.items():
        status = meta["status"]
        # 没有明确目标时不为推算章节而打开其他稿件的正文。
        note = {"review_failed": "核对返修章节", "drafting": "核对待写章节"}.get(status)
        action = f"/szw-progress {key}（{note}）" if note else next_action(status, key)
        choices.append(f"{meta['title']} ({status}) {action}")
    raise Problem(9, "专栏有多篇活动文章，请明确指定 slug。\n" + "\n".join(choices))


def resolve_slug(root: Path, cwd: Path, slug: str | None = None) -> str:
    """只取目标标识。需要元数据时直接使用 resolve_article 以免重复打开索引。"""
    return resolve_article(root, cwd, slug)[0]


def _counts(lines: list[str], count: int, status: str) -> None:
    """仅修改 Column Status 下已有的标准计数行。"""
    section = False
    for i, line in enumerate(_visible(lines)):
        if line.startswith("## "):
            section = line.rstrip() == "## Column Status"
        if not section:
            continue
        match = re.fullmatch(r"- Articles (in progress|published|archived): ([0-9]+)", line.rstrip("\r\n"))
        if match and match[1] in ("in progress", DISPOSITIONS.get(status)):
            number = count if match[1] == "in progress" else int(match[2]) + 1
            lines[i] = f"- Articles {match[1]}: {number}" + _eol(lines[i])


def update_index(data: bytes, slug: str, status: str, today: str, *,
                 section: str | None = None, create: bool = False,
                 platforms: list[str] | None = None, recommendation: str | None = None) -> bytes:
    """基于最新索引生成目标变更。创建须显式授权，状态推进条件由调用者检查。"""
    lines, active, done = _tables(data, 8 if create else 3)
    if not _slug(slug) or not _day(today):
        raise Problem(9, "索引更新参数无效，请核对 slug 和日期。")
    if create and (slug in active.entries or slug in done.entries):
        raise Problem(2, f"{slug} 已登记，请另选文章名称。")
    if (create and status != "created") or (not create and slug not in active.entries):
        raise Problem(9, f"无法更新 {slug}，请核对活动记录和建文状态。")
    terminal = status in DISPOSITIONS
    if create or terminal:
        _counts(lines, len(active.entries) + (1 if create else -1), status)
    if terminal:
        if status == "completed" and not valid_platforms(platforms):
            raise Problem(9, f"{slug} 缺少有效平台，请核对完结记录。")
        labels = ", ".join(platforms) if status == "completed" else "-"
        row = f"| {slug} | {today} | {DISPOSITIONS[status]} | {labels} |"
        lines[active.numbers[slug]] = ""
        for i in list(done.numbers.values())[9:]:
            lines[i] = ""
    else:
        suggestion = next_action(status, slug, section)
        if recommendation is not None:
            suggestion = recommendation
        if (not isinstance(suggestion, str) or not suggestion.isprintable()
                or "|" in suggestion or slug not in suggestion.split()):
            raise Problem(9, f"{slug} 索引下一步无效，请提供包含当前 slug 的单行建议。")
        row = f"| {slug} | {status} | {today} | {suggestion} |"
    if create or terminal:
        at = done.start if terminal else active.start
        newline = _eol(lines[at - 1])
        if not newline:
            lines[at - 1] += _eol(lines[at - 2])
        lines.insert(at, row + newline)
    else:
        number = active.numbers[slug]
        lines[number] = row + _eol(lines[number])
    result = "".join(lines).encode()
    if result == data:
        return data
    _, body = read_markdown(BytesIO(result), STATE)
    return markdown_output(STATE, body)
