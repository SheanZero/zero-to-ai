"""配置、建文和讨论弃稿。写操作由 storage 持锁生成候选，在建立日志前核对原件。"""

from __future__ import annotations

from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from artifacts import draft_titles, markdown_lines
import column
from column import CONFIG, STATE
from common import (FORMAT_PREFIX, FORMAT_TAG, FORMAT_VERSION, LEGACY_KEYS, ORIGINAL, Problem,
                    check_tag, clean_config, identifier, read_external, read_markdown, safe_path,
                    visible_line)
import initialize
import rules
import storage
import versions

INSTALL = Path(__file__).resolve().parents[1]
IMPORT_NOTE = f"> 导入的原稿按原字节保存在同目录的 `{ORIGINAL}`，请勿改动该文件。".encode()
MISSING = object()


def _unchanged(root: Path, originals: dict[str, bytes | None], code: int = 11) -> None:
    """存储层已有自己的快照，还需确认候选确实由该快照生成，避免覆盖锁外编辑。"""
    for name, original in originals.items():
        path = safe_path(root, name)
        if original is None:
            same = not path.exists()
        else:
            same = path.is_file() and path.read_bytes() == original
        if not same:
            raise Problem(code, f"{name} 已变化，请核对原件并重新准备。")


def _lookup(data: dict, path: str) -> object:
    current = data
    for key in path.split("."):
        if not isinstance(current, dict) or key not in current:
            return MISSING
        current = current[key]
    return current


def _fields(data: dict, prefix: str = "") -> list[str]:
    paths = []
    for key, value in data.items():
        if isinstance(value, dict):
            paths.extend(_fields(value, f"{prefix}{key}."))
        else:
            paths.append(prefix + key)
    return paths


def _coerce(path: str, raw: str, default: object) -> object:
    """已知类型按字段转换。自定义项可用 JSON，普通文字直接保存。"""
    try:
        if default is MISSING:
            try:
                return column.parse_json(raw)
            except json.JSONDecodeError:
                return raw
        if isinstance(default, list):
            return [platform.strip() for platform in raw.split(",")]
        if isinstance(default, bool):
            if raw.lower() in ("1", "true", "yes", "on"):
                return True
            if raw.lower() in ("0", "false", "no", "off"):
                return False
            raise ValueError
        if isinstance(default, int):
            return int(raw)
        return raw
    except (ValueError, RecursionError) as exc:
        raise Problem(3, f"{CONFIG} 的 {path} 无效，请核对字段类型和取值。") from exc


def _set_stage(fields: dict, stage: str, key: str, value: object,
               expected: tuple[str | None, str | None]) -> None:
    """在配置锁内核对作者已确认的目标，换目标和撤销授权同一次写入。"""
    if key == "auto" and value is True:
        path = f"stages.{stage}"
        if not all(expected):
            raise Problem(2, f"开启 {path}.auto 前请核对 {path}，并提供 --expect-tool 和 --expect-model。")
        target = {**column.STAGE_DEFAULTS, **fields}
        if expected != (target["tool"], target["model"]):
            raise Problem(10, f"{path} 的目标已变化，请用 config get {path} 重新核对工具和模型。")
        if target["tool"] not in ("claude", "codex"):
            raise Problem(3, f"{path}.auto 仅支持 claude 和 codex，请保留手动处理。")
        # 缺模型时，只有明确核对了 default 才能补成完整授权。
        fields.setdefault("model", target["model"])
    elif key == "model" and fields.get("tool", "current") == "current" and value != "default":
        raise Problem(3, f"stages.{stage}.model 无效，请先选择其他工具或保留 default。")
    elif key in ("tool", "model") and fields.get(key) != value:
        fields["auto"] = False
        if key == "tool" and value == "current":
            fields["model"] = "default"
    fields[key] = value


def _types(raw: str) -> list[dict]:
    """题材清单整体替换，JSON 与逐项校验都在写入前完成。"""
    try:
        value = column.parse_json(raw)
    except (ValueError, RecursionError) as exc:
        raise Problem(3, "article_types 不是有效的 JSON 数组，请核对引号、括号和重复键。") from exc
    column.require_types({"article_types": value})
    return value


def _protect_types(root: Path, types: list[dict]) -> None:
    """只核对索引活动表。归档稿的题材可以从清单移除。"""
    known = {item["key"] for item in types}
    articles = column.read_column(root)[2]
    missing = [f"{slug}（{meta['type']}）" for slug, meta in articles.items() if meta["type"] not in known]
    if missing:
        raise Problem(9, f"article_types 须包含活动文章使用的题材，请核对 {'、'.join(missing)}。")


def config(root: Path, operation: str, path: str | None, raw: str | None, *,
           expected: tuple[str | None, str | None] = (None, None)) -> dict:
    """查看、取值与校验全程只读。按叶字段修改，保留停用及未知数据。"""
    error = Problem(2, "配置字段不可用，请用 config show 核对字段名，子字段用点分隔。")
    if expected != (None, None) and (operation != "set" or path not in
                                    (f"stages.{stage}.auto" for stage in column.HANDOFF_STAGES)):
        raise error
    if operation in ("show", "validate"):
        if path is not None or raw is not None:
            raise error
        data = column.read_config(root)
        if operation == "show":
            return data
        missing = [name for name in _fields(initialize.config_defaults())
                   if name != "format_version" and _lookup(data, name) is MISSING]
        return {"valid": True, "missing": missing}
    if (path is None or not path.isprintable() or path.partition(".")[0] in LEGACY_KEYS
            or any(mark in path for mark in ("/", "\\", ":"))
            or not all(key.strip() == key and key for key in path.split("."))):
        raise error
    if (operation == "set") != (raw is not None):
        raise Problem(2, "配置参数不匹配，请用 config set 字段 值，get 和 reset 只需字段名。")
    if operation == "get":
        value = _lookup(column.read_config(root), path)
        if value is MISSING:
            raise error
        return {"path": path, "value": value}

    typed = path == "article_types"
    if typed and operation == "reset":
        raise Problem(2, "article_types 没有内置默认值，请用 config set article_types 提交完整清单。")
    if path.startswith("article_types."):
        raise Problem(2, "article_types 只能整体替换，请用 config set article_types 提交完整清单。")
    if path.partition(".")[0] == "format_version":
        raise Problem(2, f"{CONFIG} 的 format_version 为只读字段，请仅修改写作设置。")

    def build() -> tuple:
        original = safe_path(root, CONFIG).read_bytes()
        data = column.parse_config(original)
        defaults = initialize.config_defaults()
        default = _lookup(defaults, path)
        keys = path.split(".")
        if isinstance(default, dict) or (default is MISSING and (operation == "reset" or keys[0] == "stages")):
            raise error
        value = default if raw is None else _types(raw) if typed else _coerce(path, raw, default)
        parent = data
        for i, key in enumerate(keys[:-1], 1):
            field = _lookup(defaults, ".".join(keys[:i]))
            if field is not MISSING and not isinstance(field, dict):
                raise error
            parent = parent.setdefault(key, {})
            if not isinstance(parent, dict):
                raise error
        previous = json.dumps(parent)
        if keys[0] == "stages":
            _set_stage(parent, keys[1], keys[2], value, expected)
        else:
            parent[keys[-1]] = value
        column.validate_config(clean_config(data))
        if typed:
            _protect_types(root, value)
        changed = previous != json.dumps(parent)
        updates = {}
        if changed:
            data["format_version"] = FORMAT_VERSION
            updates[CONFIG] = (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()

        def check() -> None:
            _unchanged(root, {CONFIG: original}, code=10)
            if typed:
                _protect_types(root, value)

        result = {"path": path, "value": value, "changed": changed,
                  "custom": default is MISSING and not typed}
        return updates, (), None, check, result

    return storage.transaction(root, build)


def _article(meta: dict, material: bytes | None) -> bytes:
    """以共享元数据渲染器处理引号，正文从建文模板取，作者文字不参与再次替换。"""
    template = safe_path(INSTALL, "szw-new-article/templates/ARTICLE.md")
    try:
        _, separator, body = template.read_bytes().decode().partition("\n---\n")
    except (UnicodeError, OSError) as exc:
        raise Problem(9, "无法读取建文模板 ARTICLE.md，请检查同版安装。") from exc
    if not separator or "<SOURCE_MATERIAL>" not in body:
        raise Problem(9, "建文模板 ARTICLE.md 缺少正文或素材位置，请检查同版安装。")
    values = {
        "TITLE": meta["title"], "SLUG": meta["slug"], "CREATED_AT": meta["created_at"],
        "SOURCE_MATERIAL": material.decode() if material is not None else "> 起稿前的散乱材料 / 链接 / 引用粘贴在这里。",
    }
    text = re.sub(r"<(TITLE|SLUG|CREATED_AT|SOURCE_MATERIAL)>", lambda m: values[m[1]], body)
    return column.render_article(meta, text.encode())


def _name(value: str) -> str:
    if not value.strip() or not value.isprintable():
        raise Problem(9, "素材或系列标识无效，请使用单个可打印的名称。")
    return identifier(value)


def _markdown(root: Path, path: str, code: int) -> bytes:
    target = safe_path(root, path)
    if not target.is_file():
        raise Problem(code, f"{path} 不存在或不是文件，请核对名称和位置。")
    try:
        if path == STATE:
            with target.open("rb") as stream:
                header, body = read_markdown(stream, path)
                return header + body
        data = target.read_bytes()
        data.decode()
    except OSError as exc:
        raise Problem(code, f"{path} 不可读，请核对文件和访问权限。") from exc
    except UnicodeError as exc:
        raise Problem(9, f"{path} 无法解码，请核对原件的 UTF-8 编码。") from exc
    return data


def _associate(original: bytes, name: str, meta: dict) -> bytes:
    """已有计划行可以沿用，不能重复登记或重排系列索引。"""
    slug = meta["slug"]
    pattern = re.compile(r"^ {0,3}[-*+] +(?:\[[ xX]\] +)?(?:\d{4}-\d\d-\d\d +— +)?`" +
                         re.escape(slug) + r"`(?:\s|$)")
    matches = 0
    for _, _, line in markdown_lines(original.decode()):
        raw = line.encode()
        marker = FORMAT_PREFIX.search(raw)
        if marker:
            check_tag(name, raw[marker.start():])
        if pattern.match(line):
            matches += 1
    if matches > 1:
        raise Problem(9, f"{name} 中的 {slug} 重复，请先核对系列索引。")
    if matches:
        return original
    entry = f"\n- [ ] {meta['created_at']} — `{slug}` — {meta['title']}".encode()
    if FORMAT_PREFIX.search(entry):
        raise Problem(9, f"{name} 新登记行含额外版本注释，请与作者确认文章标题。")
    return original + entry + b" " + FORMAT_TAG + b"\n"


def _choose_type(slug: str, requested: str | None, types: list[dict]) -> str:
    """只有一个题材时可省略。多题材或未登记时列出本专栏的键，不替作者选择。"""
    keys = [item["key"] for item in types]
    if requested is None and len(keys) == 1:
        return keys[0]
    if requested not in keys:
        reason = "未指定题材" if requested is None else "题材未登记"
        raise Problem(4, f"{slug} {reason}，请用 --type 选择 {', '.join(keys)}。")
    return requested


def _import_scope(slug: str, draft: str | None, source: str | None, approach: str | None,
                  scope: list[str], whole: bool) -> list[str] | str | None:
    """先核对参数组合，再碰任何来源。返回要写入的修改范围，无范围时为 None。"""
    given = [name for name, used in (("--approach", approach is not None), ("--scope", bool(scope)),
                                     ("--scope-whole", whole)) if used]
    if draft is None:
        if given:
            raise Problem(9, f"{slug} 的 {'、'.join(given)} 只用于导入初稿，请同时用 --from-file 点名初稿。")
        return None
    if source is not None:
        raise Problem(9, f"{slug} 不能同时用 --from-file 和 --from-inbox，请只选一个来源。")
    if approach not in column.APPROACHES:
        reason = "用 --from-file 导入时缺少 --approach" if approach is None else "的 --approach 无效"
        raise Problem(9, f"{slug} {reason}，请由作者选择 {'、'.join(column.APPROACHES)} 之一。")
    ranges = given[1:]
    if approach != column.SCOPED:
        if ranges:
            raise Problem(9, f"{slug} 的 {'、'.join(ranges)} 只用于 {column.SCOPED}，请核对起草方式。")
        return None
    if len(ranges) != 1:
        raise Problem(9, f"{slug} 选择 {column.SCOPED} 时，请用 --scope 点名原稿标题，"
                         "或在原稿没有标题时只用 --scope-whole。")
    if whole:
        return column.WHOLE
    error = scope_error(scope, "--scope")
    if error:
        raise Problem(9, f"{slug} 的{error}")
    return list(scope)


def scope_error(scope: list, field: str) -> str | None:
    """导入和讨论提交共用的标题写法检查，返回首个无效项的说明，退出码由调用者决定。"""
    for number, value in enumerate(scope, 1):
        if not visible_line(value) or FORMAT_PREFIX.search(value.encode()):
            return f"第 {number} 个 {field} 无效，请提供非空的单行标题，不含换行、控制或隐藏字符。"
        if value in scope[:number - 1]:
            return f"第 {number} 个 {field} 与前面重复，请去掉重复项。"
    return None


def check_scope(name: str, data: bytes, scope: list[str] | str | None, *, field: str = "--scope",
                whole: str = "--scope-whole") -> None:
    """范围必须落在原稿的标题上，整篇只留给没有标题的原稿。导入和讨论提交共用，只有字段叫法不同。"""
    if scope is None:
        return
    titles = draft_titles(data.decode())
    if scope == column.WHOLE:
        if titles:
            raise Problem(9, f"{name} 有标题，请用 {field} 点名要改的标题，或改选 keep_stance。")
        return
    for number, value in enumerate(scope, 1):
        count = titles.count(value)
        if count == 1:
            continue
        reason = "命中多个同名标题" if count else "在原稿中没有对应的标题"
        hint = "请核对标题文字，或改选 keep_stance" if titles else f"原稿没有标题，请改用 {whole} 或 keep_stance"
        raise Problem(9, f"{name} 的第 {number} 个 {field}「{value}」{reason}，{hint}。")


def _check_duplicate(articles: dict[str, dict], name: str, data: bytes) -> str:
    """同一份原稿不能同时属于两篇进行中的文章，导入和素材转文用同一检查。"""
    digest = sha256(data).hexdigest()
    for slug, meta in articles.items():
        if meta.get("original_sha256") == digest:
            raise Problem(9, f"{name} 与进行中的 {slug} 的原稿相同，请继续那篇，或先弃稿再导入。")
    return digest


def new(root: Path, slug: str, article_type: str | None = None, *, title: str | None = None,
        platforms: str | None = None, source: str | None = None, series: str | None = None,
        draft: str | None = None, approach: str | None = None, scope: list[str] | None = None,
        whole: bool = False, cwd: Path | None = None) -> dict:
    """先登记文章、活动行及系列，再由同一事务将指定素材原件移入 done。初稿原件存入文章目录。"""
    if not column.SLUG.fullmatch(slug) or slug in ("archived", "quick"):
        raise Problem(3, "文章 slug 无效，请以小写字母或数字开头，只用小写字母、数字和连字符，避开保留名。")
    if title is None:
        topic = re.sub(r"^\d{4}-\d\d-", "", slug)
        title = " ".join(word.capitalize() for word in topic.split("-") if word) or slug
    if not title.strip() or not title.isprintable():
        raise Problem(9, f"{slug} 标题无效，请提供非空的单行文字。")
    edit_scope = _import_scope(slug, draft, source, approach, scope or [], whole)
    folder = f"articles/{slug}"
    archive = f"articles/archived/{slug}"
    article = f"{folder}/ARTICLE.md"

    def build() -> tuple:
        originals = {folder: None, archive: None, CONFIG: safe_path(root, CONFIG).read_bytes()}
        config = clean_config(column.parse_config(originals[CONFIG]))
        kind = _choose_type(slug, article_type, column.require_types(config))
        if safe_path(root, folder).exists() or safe_path(root, archive).exists():
            raise Problem(2, f"{slug} 已存在，请核对文章目录或换用其他 slug。")
        if platforms is None:
            targets = config.get("default_platforms", initialize.config_defaults()["default_platforms"])
        else:
            targets = [p.strip() for p in platforms.split(",")]
        if not column.valid_platforms(targets):
            raise Problem(5, f"{slug} 平台无效，请从 {', '.join(column.PLATFORMS)} 中选择且不要重复。")
        column.validate_config(config)
        move = material = None
        if source is not None:
            pending = f"inbox/pending/{_name(source)}.md"
            done = f"inbox/done/{source}.md"
            if safe_path(root, done).exists():
                raise Problem(9, f"{done} 已存在，请核对来源，不能重复转文或覆盖原件。")
            if not safe_path(root, "inbox/done").is_dir():
                raise Problem(9, "缺少 inbox/done，请核对专栏目录。")
            material = _markdown(root, pending, 6)
            originals.update({pending: material, done: None})
            move = (pending, done)
        if draft is not None:
            name, imported = read_external(root, cwd or root, draft)
            check_scope(name, imported, edit_scope)
        if series is not None:
            index = f"series/{_name(series)}/INDEX.md"
            originals[index] = _markdown(root, index, 7)
        today = date.today().isoformat()
        originals[STATE] = _markdown(root, STATE, 8)
        state = column.update_index(originals[STATE], slug, "created", today, create=True)
        articles = column.read_column(root, invalid_code=8, unused_source=source)[2]
        if source is not None:
            _check_duplicate(articles, pending, material)

        meta = {"slug": slug, "title": title, "type": kind, "target_platforms": targets,
                "status": "created", "created_at": today, "linked_series": series, "linked_inbox": source}
        result = {**meta, "article": article, "next_action": column.next_action("created", slug)}
        updates = {}
        if draft is not None:
            digest = _check_duplicate(articles, name, imported)
            chosen = {"approach": approach, **({"edit_scope": edit_scope} if edit_scope else {})}
            meta = {**meta, **chosen, "original_source": name, "original_sha256": digest}
            original = f"{folder}/{ORIGINAL}"
            result.update(chosen, original={"path": original, "source": name, "sha256": digest})
            updates[original] = imported
            material = IMPORT_NOTE
        updates.update({article: _article(meta, material), STATE: state})
        if series is not None:
            linked = _associate(originals[index], index, meta)
            if linked != originals[index]:
                updates[index] = linked

        def check() -> None:
            _unchanged(root, originals)
            column.read_column(root, invalid_code=8, unused_source=source)

        return updates, (folder,), move, check, result

    return storage.transaction(root, build)


def abort(root: Path, cwd: Path, slug: str | None, request: dict) -> dict:
    """只接受作者明确确认的弃稿，版本按实际归档操作复算，不允许借用讨论提交版本。"""
    reason = request.get("reason")
    if not isinstance(reason, str) or not reason.strip() or not reason.isprintable():
        raise Problem(4, "讨论归档缺少有效 reason，请提供非空的单行弃稿理由。")
    if request.get("confirmed") is not True:
        raise Problem(9, "讨论归档需要明确确认，请先征得作者同意再提交 confirmed。")
    version = request.get("version")

    def build() -> tuple:
        target = slug if slug is not None else column.resolve_slug(root, cwd)
        versions.verify(root, target, "discuss", version, action="abort")
        _, _, meta = column.resolve_article(root, cwd, target)
        changes = rules.transition(meta, {}, "archived")
        folder = f"articles/{target}"
        destination = f"articles/archived/{target}"
        if safe_path(root, destination).exists():
            raise Problem(6, f"{destination} 已存在，请核对归档目录，不能覆盖原稿。")
        article = f"{folder}/ARTICLE.md"
        old = safe_path(root, article).read_bytes()
        state = safe_path(root, STATE).read_bytes()
        today = date.today().isoformat()
        updated = column.update_article(old, changes)
        newline = b"\r\n" if updated.startswith(b"---\r\n") else b"\n"
        if not updated.endswith((b"\r", b"\n")):
            updated += newline
        updated += f"- {today}: archived via /szw-discuss — {reason}".encode() + newline
        updates = {article: updated, STATE: column.update_index(state, target, "archived", today)}

        def check() -> None:
            versions.verify(root, target, "discuss", version, action="abort")
            _unchanged(root, {article: old, STATE: state}, 10)

        result = {"slug": target, "status": "archived", "article": f"{destination}/ARTICLE.md",
                  "next_action": column.next_action("archived", target)}
        return updates, (), (folder, destination), check, result

    return storage.transaction(root, build)
