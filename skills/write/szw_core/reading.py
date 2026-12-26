"""面向对话的只读目录、进度与阶段材料。调用者须先通过 find_root。"""

from __future__ import annotations

import difflib
from hashlib import sha256
from html import unescape
from pathlib import Path
import re

from artifacts import FILES, headings, read_artifacts, rule_index
from column import (APPROACHES, HANDOFF_STAGES, PAUSABLE, article_body, article_type, directory_slug, next_action,
                    read_column, read_config, require_types, resolve_article, stage_settings)
from common import (ORIGINAL, Problem, checked_directory, find_root, managed_document, nearest_root,
                    read_markdown, safe_path)
import drafting
import outline
from rules import inspect_stages, require_stage
import scouting
from versions import issue, validate_scope, verify

STAGES = tuple(FILES)
CONFIRMED_STYLE = "Stable Patterns（作者已确认）"
# 补存的快照不是写稿提交的结果，审稿对比作者手改时跳过。
SAVED = ("manual", "kept")
SNAPSHOT_HEAD = re.compile(r"\A<!--[ \t]*\r?\n(.*?)-->\r?\n(?:\r?\n)?", re.S)


def _intent(key: str, label: str, entry: str | None, note: str, *, available: bool = True,
            needs_article: bool = False, statuses: list[str] | None = None) -> dict:
    """statuses 只说明材料有效时常规可用的状态，不用来否决稿件的 next_action。"""
    return {"key": key, "label": label, "available": available, "entry": entry,
            "needs_article": needs_article, "statuses": statuses, "note": note}


def catalog() -> dict:
    """静态帮助不查找专栏，也不猜测作者下一步的目标。"""
    return {
        "commands": {
            "/szw-init": "建栏，或单独预览和刷新专栏指引",
            "/szw-config": "查看、校验、修改或重置配置",
            "/szw-new-article": "新建文章，可导入已有初稿、关联已有系列",
            "/szw-progress": "查看进度与下一步建议",
            "/szw-help": "查看入口和规划",
            "/szw-discuss": "讨论选题、确认意图或弃稿，也可单独追问选题",
            "/szw-research": "找近期选题角度，核对论点和证据",
            "/szw-outline": "编排论证顺序并确认大纲",
            "/szw-write": "全文或分节起稿、润色",
            "/szw-review": "审稿并整理待确认的风格候选",
        },
        "planned": [
            "专栏统计", "专栏总结", "系列创建", "系列管理", "平台交付", "完结",
            "灵感收集", "短文", "编辑规则维护", "编辑决定管理", "术语管理",
            "证据库管理", "暂停", "恢复写作", "复盘", "一致性审计",
        ],
        "intents": [
            _intent("progress", "问进度", "/szw-progress", "只读查看各稿的状态和下一步，不改动文件。"),
            _intent("continue", "继续写", None, "以该稿的 next_action 为准。恢复暂停稿仍在规划中。",
                    needs_article=True),
            _intent("topic", "找选题", "/szw-research",
                    "从近期公开材料里找角度，须已建栏，不需要文章。没建栏或只想凭对话理想法时用 /szw-discuss。"),
            _intent("polish", "润色", "/szw-write",
                    "须有有效的正文，drafting 时只针对已写的节。材料缺失、过期或有手改时，先按该稿的 next_action 处理。",
                    needs_article=True, statuses=["drafting", "draft_done", "review_failed", "review_passed"]),
            _intent("illustrate", "配图", None, "配图仍在规划中，目前没有可用命令。", available=False),
            _intent("review", "审稿", "/szw-review", "须有有效的正文。待返修的稿件先按该稿的 next_action 返修。",
                    needs_article=True, statuses=["draft_done"]),
        ],
    }


def _inspect(root: Path, row: dict, article: dict, *, revalidate: str | None = None) -> tuple[dict, dict]:
    """过期稿可能仍引用旧编号。保留其原文和诊断，只对有效链路严格检查引用。"""
    slug = row["slug"]
    materials = read_artifacts(root, slug, tolerant=True)
    state = inspect_stages(article, materials["files"], parsed=materials)
    for stage, error in materials["errors"].items():
        if stage not in state["stale"] and stage != revalidate:
            raise Problem(9, f"{slug} 的 {error}")
    materials["sections_written"], materials["sections_missing"] = drafting.coverage(materials, state)
    summary = {
        "slug": slug, "title": article["title"], "status": row["status"],
        "last_touched": row["last_touched"], **state,
    }
    return summary, materials


def _original(root: Path, article: dict) -> tuple[dict, bytes | None, str]:
    """核对导入原件与建文时的记录。返回来源说明、原字节和供诊断使用的实际情况。"""
    name = f"articles/{article['slug']}/{ORIGINAL}"
    recorded = article["original_sha256"]
    data = None
    try:
        path = safe_path(root, name)
        if path.is_file():
            data = path.read_bytes()
            found = f"校验值为 {sha256(data).hexdigest()}"
        else:
            found = "是目录" if path.exists() else "缺失"
    except (Problem, OSError):
        found = "是链接、特殊文件或不可读"
    intact = data is not None and sha256(data).hexdigest() == recorded
    return {"path": name, "source": article["original_source"], "sha256": recorded, "intact": intact}, data, found


def _require_original(root: Path, article: dict) -> dict | None:
    """准备和校验共用。没有导入记录的文章返回 None，失配时停下请作者还原。"""
    if "original_sha256" not in article:
        return None
    original, data, found = _original(root, article)
    if not original["intact"]:
        raise Problem(9, f"{original['path']} 与导入时不一致：记录的校验值为 {original['sha256']}，实际{found}。"
                         "请还原该文件的原始字节后重试，重验不能代替还原。")
    return {**original, "content": data.decode()}


def _detail(root: Path, cwd: Path, slug: str | None, *, stage: str | None = None,
            action: str = "commit", section: str | None = None) -> dict:
    """只有明确线索或唯一候选能选出一篇稿件，不使用进度排序消除歧义。"""
    slug, row, article = resolve_article(root, cwd, slug)
    summary, materials = _inspect(root, row, article,
                                  revalidate=stage if action == "revalidate" else None)
    if stage is not None:
        require_stage(article, materials["files"], stage, action=action, section=section,
                      preparing=True, partial=True)
    if stage != "review":
        # 过期或手改的 05 不得提供返修指令。完整报告含未确认的风格候选。
        invalid = "review" in summary["stale"] or "review" in summary["changed"]
        if invalid:
            materials["issues"] = []
            materials["repair_section"] = None
        if invalid or stage != "write":
            materials["files"].pop("review", None)
    # 不把未知扩展或旧的可选字段透传给对话。
    keys = ("slug", "title", "status", "type", "target_platforms", "created_at",
            "linked_series", "linked_inbox", "paused_from", "edit_scope")
    metadata = {key: article[key] for key in keys if key in article}
    metadata["approach"] = article.get("approach", APPROACHES[0])
    if "original_sha256" in article:
        metadata["original"] = _original(root, article)[0]
    if outline.scoped(article):
        metadata["bridges"] = article.get("bridges", [])
    return {**summary, "article": metadata, "artifacts": materials}


def progress(root: Path, cwd: Path, view: str | None, slug: str | None, numbers: list[str] | None = None) -> dict:
    """核对两张表和元数据，活动稿按返修、暂停、上次触碰时间排序。numbers 是命令行里给出的全部 --number。"""
    if view == "history":
        return history(root, resolve_article(root, cwd, slug)[0], numbers)
    if numbers:
        raise Problem(9, "--number 只用于 progress history，请核对视图。")
    view = view or ("article" if slug is not None else "active")
    if view == "article":
        return _detail(root, cwd, slug)
    if slug is not None:
        raise Problem(9, f"progress {view} 面向整张表，请用 progress article --slug 查看单篇。")
    active, completed, articles, _ = read_column(root)
    if view == "completed":
        return {"completed_count": len(completed), "articles": completed}
    rows = [_inspect(root, row, articles[key])[0] for key, row in active.items()]
    if view == "validate":
        for row in rows:
            if row["changed"]:
                names = "、".join(FILES[stage] for stage in row["changed"])
                raise Problem(9, f"{row['slug']} 的 {names} 有未核验的手改。{row['next_action']}")
        for article in articles.values():
            _require_original(root, article)
        return {"valid": True, "active_count": len(rows), "completed_count": len(completed)}
    priority = {"review_failed": 0, "paused": 1}
    rows.sort(key=lambda r: (priority.get(r["status"], 2), r["last_touched"], r["slug"]))
    return {"active_count": len(rows), "articles": rows,
            "global_recommendation": rows[0] if rows else None}


def recommend(root: Path, cwd: Path, slug: str | None) -> dict:
    """依次看显式标识和文章目录，都没有时才按进度排序。selected_by 说明依据，不返回稿件正文。"""
    selected_by = "directory" if slug is None else "slug"
    if slug is None:
        slug = directory_slug(root, cwd)
    if slug is None:
        row = progress(root, cwd, "active", None)["global_recommendation"]
        return {**(row or {"slug": None, "next_action": "/szw-new-article"}), "selected_by": "ranking"}
    row = progress(root, cwd, "article", slug)
    result = {key: row[key] for key in ("slug", "title", "status", "last_touched", "next_action",
                                        "changed", "stale")}
    # 导入稿另报原件是否完好，不带正文。
    original = row["article"].get("original")
    return {**result, **({"article": {"original": original}} if original else {}), "selected_by": selected_by}


def _text(root: Path, relative: str) -> str | None:
    """只读专栏内独立文件，缺失的可选材料与空文件分开表示。"""
    path = safe_path(root, relative)
    if not path.exists():
        return None
    if not path.is_file():
        raise Problem(9, f"{relative} 应为普通文件，请检查专栏目录。")
    try:
        with path.open("rb") as stream:
            if managed_document(relative):
                _, data = read_markdown(stream, relative)
            else:
                data = stream.read()
        return data.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise Problem(9, f"{relative} 无法读取，请检查访问权限及 UTF-8 编码。") from exc


def _documents(root: Path, folder: str) -> dict[str, str]:
    """只列单层 Markdown 资料，不按正文里的链接或路径继续读取。"""
    directory = checked_directory(root, folder)
    documents = {}
    if directory.exists():
        for path in sorted(directory.glob("*.md")):
            relative = path.relative_to(root).as_posix()
            content = _text(root, relative)
            if content is None:
                raise Problem(9, f"{relative} 已变化，请重新准备。")
            documents[relative] = content
    return documents


def _confirmed_style(root: Path) -> str:
    """只取蓝图约定的作者确认区。旧版频次合并区和待确认记录均不参与写稿。"""
    profile = _text(root, ".zero/style-profile.md") or ""
    confirmed = [profile[h.body:h.end].strip() for h in headings(profile)
                 if h.title == CONFIRMED_STYLE]
    if len(confirmed) > 1:
        raise Problem(9, ".zero/style-profile.md 确认区重复，请合并为一个作者已确认区。")
    return confirmed[0] if confirmed else ""


def _source(root: Path, slug: str) -> str:
    """保留作者在素材内使用的其他 H2 和路径，跳过文末的状态日志。"""
    path = safe_path(root, f"articles/{slug}/ARTICLE.md")
    text = article_body(path.read_bytes()).decode("utf-8")
    start = re.search(r"^## Source Material[ \t]*\r?$", text, re.M)
    if not start:
        return ""
    content = text[start.end():]
    logs = list(re.finditer(r"^## Status Log[ \t]*\r?$", content, re.M))
    return content[:logs[-1].start() if logs else None].strip()


def _snapshots(root: Path, slug: str) -> dict[int, str]:
    """写稿快照的序号和文件名，按序号排列，不含 research- 快照。文件系统改动时间不决定版本。"""
    relative = f".zero/writing-history/{slug}"
    directory = checked_directory(root, relative)
    snapshots = {}
    if directory.exists():
        for path in sorted(directory.glob("*.md")):
            match = re.match(r"^([0-9]+)-", path.name)
            if match:
                number = int(match[1])
                if number in snapshots:
                    raise Problem(9, f"{relative} 快照序号 {number} 重复，请核对历史。")
                snapshots[number] = path.name
    return dict(sorted(snapshots.items()))


def _history(root: Path, slug: str) -> dict:
    snapshots = _snapshots(root, slug)
    return {
        "index": _text(root, f".zero/writing-history/{slug}/INDEX.md"),
        "latest": snapshots[max(snapshots)] if snapshots else None,
        "count": len(snapshots),
    }


def _snapshot(root: Path, slug: str, name: str) -> dict:
    """读出一份快照的说明和正文。说明与文件名互相核对，对不上就是损坏。"""
    relative = f".zero/writing-history/{slug}/{name}"
    found = re.fullmatch(r"([0-9]+)-(draft|polish|both|manual|kept)-(full|S[1-9][0-9]*)-"
                         r"([0-9]{4}-[0-9]{2}-[0-9]{2})T([0-9]{2})-([0-9]{2})\.md", name)
    text = _text(root, relative) or ""
    head = SNAPSHOT_HEAD.match(text)
    notes = dict(re.findall(r"(?m)^([a-z_]+): (.*?)\r?$", head[1])) if head else {}
    if (not found or not notes.get("diff_summary")
            or [notes.get(key) for key in ("mode", "target", "timestamp")]
            != [found[2], found[3], f"{found[4]}T{found[5]}-{found[6]}"]):
        raise Problem(9, f"{relative} 的文件名或开头说明已损坏，请还原该快照后重试。")
    return {"number": int(found[1]), "mode": found[2], "target": found[3],
            "when": f"{found[4]} {found[5]}:{found[6]}", "summary": unescape(notes["diff_summary"]),
            "content": text[head.end():]}


def history(root: Path, slug: str, numbers: list[str] | None) -> dict:
    """列出写稿快照，给出序号时返回该份正文。只读，恢复由作者确认后走普通写稿提交。"""
    if numbers and (len(numbers) > 1 or not re.fullmatch(r"0*[1-9][0-9]*", numbers[0])):
        raise Problem(9, "--number 只接受一个正整数，请用 progress history 列出的序号。")
    snapshots = _snapshots(root, slug)
    if numbers:
        number = int(numbers[0])
        if number not in snapshots:
            raise Problem(9, f"{slug} 的快照 {numbers[0]} 不存在，请核对 --number，不带它可列出全部序号。")
        return {"slug": slug, "snapshot": _snapshot(root, slug, snapshots[number])}
    rows = [_snapshot(root, slug, name) for name in snapshots.values()]
    # 换机器时后来的快照可能没有带过来，索引里有记录而文件不在的序号要报告。
    index = _text(root, f".zero/writing-history/{slug}/INDEX.md") or ""
    listed = {int(number) for number in re.findall(r"(?m)^\| ([0-9]+) \|", index)}
    return {"slug": slug, "count": len(rows), "missing": sorted(listed - snapshots.keys()),
            "snapshots": [{key: value for key, value in row.items() if key != "content"} for row in rows]}


def _comparison(root: Path, slug: str, materials: dict, config: dict) -> dict:
    """将当前 04 和最近一次写稿提交在同一范围内对比，供作者核对手动修改。"""
    options = config.get("style_capture", {})
    enabled, threshold = options.get("enabled", True), options.get("diff_threshold_pct", 5)
    written = [name for name in _snapshots(root, slug).values() if name.split("-")[1] not in SAVED]
    latest = written[-1] if written else None
    if not enabled or not latest:
        return {"skip_reason": "已关闭风格采集" if not enabled else "尚无写稿快照"}
    relative = f".zero/writing-history/{slug}/{latest}"
    snapshot = _text(root, relative)
    if snapshot is None:
        raise Problem(9, f"{relative} 已变化，请重新准备审稿。")
    previous = SNAPSHOT_HEAD.sub("", snapshot, count=1)
    current = materials["files"]["write"]
    section = re.match(r"^[0-9]+-[a-z]+-(S[1-9][0-9]*)-", latest)
    if section:
        if section[1] not in materials["draft"]:
            return {"skip_reason": f"无法定位快照对应的 {section[1]}，请核对章节"}
        current = materials["draft"][section[1]]["content"]
    percent = round((1 - difflib.SequenceMatcher(None, previous, current).ratio()) * 100, 2)
    return {
        "target": section[1] if section else "full",
        "diff_pct": percent,
        "diff": "".join(difflib.unified_diff(previous.splitlines(True), current.splitlines(True),
                                               fromfile=latest, tofile=FILES["write"])),
        "skip_reason": "没有明显手改" if percent == 0 or percent < threshold else None,
    }


def _rules(text: str | None) -> list[dict[str, str]]:
    """作者可直接改规则文件。编号有歧义时停止，不猜测引用指向哪一条。"""
    try:
        return rule_index(text or "")
    except Problem as exc:
        raise Problem(exc.code, f"EDITORIAL_CONTEXT.md {exc}") from exc


def other_column(root: Path, cwd: Path) -> dict:
    """建栏前参考另一个专栏。只返回设置，不读选题计划、索引、文章、素材和授权。"""
    if any(one.samefile(other) for one, other in
           (*((folder, root) for folder in (cwd, *cwd.parents)), *((folder, cwd) for folder in root.parents))):
        raise Problem(9, f"{root} 与当前目录相同或互相包含，一个目录只能有一个专栏，请换到其他目录建栏。")
    found = nearest_root(root)
    if found is None:
        raise Problem(1, f"{root} 不是专栏，请核对目录，或跳过这个目录。")
    if found != root:
        raise Problem(9, f"{root} 位于专栏 {found} 内，请改用专栏根目录。")
    find_root(root)
    config = read_config(root)
    editorial = _text(root, "EDITORIAL_CONTEXT.md")
    return {
        "root": str(root),
        "column": _text(root, "COLUMN.md"),
        "editorial_context": editorial,
        "rules": _rules(editorial),
        "article_types": require_types(config),
        "platforms": config.get("default_platforms", []),
        "writing_lang": config.get("writing_lang", "zh"),
        "confirmed_style": _confirmed_style(root),
    }


def _context(root: Path, stage: str, article: dict, materials: dict, *, action: str, can_handoff: bool,
             written: bool) -> dict:
    """按阶段挑选操作所需的材料。未授权的外部调用偏好不进入准备结果。written 表示所选范围的正文齐全。"""
    slug = article["slug"]
    config = read_config(root)
    editorial = _text(root, "EDITORIAL_CONTEXT.md")
    context = {
        "article_type": article_type(config, article),
        "writing_lang": config.get("writing_lang", "zh"),
        "column": _text(root, "COLUMN.md"),
        "editorial_context": editorial,
        "rules": _rules(editorial),
        "decisions": _documents(root, "editorial-adr"),
    }
    if stage == "discuss" and action == "commit":
        # 只列元数据供作者点名。清单不绑定版本，讨论期间新增记录不使准备过期。
        context["scouting"] = scouting.records(root)
    if stage in ("research", "review"):
        context["execution"] = "current_host"
        context["evidence"] = _documents(root, ".zero/evidence")
    if can_handoff and stage in HANDOFF_STAGES:
        settings = stage_settings(config, stage)
        if settings["auto"]:
            context.update(execution="handoff", settings=settings)
    if stage in ("write", "review"):
        context["glossary"] = _documents(root, "glossary")
        history = _history(root, slug)
        context["history"] = history
        if stage == "write":
            context["confirmed_style"] = _confirmed_style(root)
            context["mode_recommendation"] = "polish" if written else "both"
        else:
            context["comparison"] = _comparison(root, slug, materials, config)
    return context


def _original_draft(article: dict, materials: dict) -> None:
    """给出可照抄的原文：标题已下移，保留段已套用记录的衔接改动。

    03 没有 Original，或手工改过标记而对不上原稿时不返回。后一种由提交拒绝，准备仍可查看材料。
    """
    try:
        parts = drafting.original_parts(article["original"]["content"], materials["outline"])
    except Problem:
        return
    if parts is not None:
        materials["original_draft"] = drafting.original_draft(drafting.bridged(parts, article["bridges"]))


def prepare(root: Path, cwd: Path, stage: str, slug: str | None, *, action: str = "commit",
            section: str | None = None, rerun: bool = False) -> dict:
    """只读展示现有材料和请求范围。禁止用推荐稿件代替选稿或在重做前清除旧稿。"""
    validate_scope(stage, action, section, rerun)
    # 暂停或已发布时只引导下一步，不打开阶段稿。签发后重读索引和元数据。
    slug, row, article = resolve_article(root, cwd, slug)
    if row["status"] not in PAUSABLE:
        raise Problem(9, f"{slug} 当前为 {row['status']}。{next_action(row['status'], slug)}")
    if action != "abort":
        _require_original(root, article)
    elif "original_sha256" in article and safe_path(root, f"articles/{slug}/{ORIGINAL}").is_dir():
        # 内容失配不拦弃稿，但不把顶替原件的目录一起归档。
        raise Problem(9, f"articles/{slug}/{ORIGINAL} 是目录而不是原件，请先移走再弃稿。")
    scope = {"action": action, "section": section, "rerun": rerun}
    version = issue(root, slug, stage, **scope)
    detail = _detail(root, cwd, slug, stage=stage, action=action, section=section)
    materials = detail["artifacts"]
    files = materials["files"]
    detail.update(stage=stage, version=version, **scope)
    detail["article"]["source_material"] = _source(root, slug)
    if action != "abort" and "original" in detail["article"]:
        # 签发版本后重读，正文与版本绑定的字节由末尾的 verify 保证一致。
        detail["article"]["original"] = _require_original(root, article)
        if stage == "write" and outline.scoped(article):
            _original_draft(detail["article"], materials)
    if stage == "discuss":
        repeat = rerun or detail["status"] != "created" or "write" in files
        detail["mode"] = "multi_round" if repeat else "first_round"
    can_handoff = action == "commit" and stage not in detail["changed"]
    written = drafting.complete(materials["outline"], materials["draft"], detail["stale"], section)
    detail["context"] = (_context(root, stage, detail["article"], materials, action=action,
                                  can_handoff=can_handoff, written=written) if action != "abort" else {})
    if stage == "write" and "review" in files:
        # 返修仅带回第一部分审稿意见及解析出的结构化定位。
        report = files.pop("review")
        detail["context"]["feedback"] = [
            report[h.body:h.end].strip() for h in headings(report)
            if h.title.startswith("§1 Phase 1")
        ]
    verify(root, slug, stage, version, **scope)
    return detail
