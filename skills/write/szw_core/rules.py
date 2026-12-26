"""五阶段的依赖、失效和 12 态规则。仅生成 ARTICLE.md 字段候选，不读写文件。

files 是提交前的 01–05 全部原文。日期、状态日志和快照另存，不进入原文。
提交调用方负责复核准备版本及各阶段的业务字段（含查证风险和弱节）。
"""

from __future__ import annotations

import hashlib
import re

from artifacts import (FILES, _sections, brief_thesis, check_brief, markdown_lines, parse_artifacts,
                       thesis_map_claims)
from column import PAUSABLE, STEPS, next_action, valid_platforms
from common import Problem
import drafting
import outline

STAGES = tuple(FILES)
DONE = {"discuss": "brief_done", "research": "research_done", "outline": "outline_done",
        "write": "draft_done"}
REVIEW = ("review_failed", "review_passed")


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _required(status: str) -> tuple[str, ...]:
    """当前状态已经完成且仍须有效的阶段。"""
    if status == "drafting":
        return STAGES[:4]
    if status in STEPS:
        return STAGES[:STAGES.index(STEPS[status])]
    return STAGES if status in (*REVIEW, "published", "completed") else ()


def _records(meta: dict) -> dict:
    """无记录的稿件视为待核验。损坏的容器或摘要不能充当可信记录。"""
    records, stale = meta.get("stages", {}), meta.get("stale", [])
    error = Problem(9, f"{meta['slug']} 请核对 ARTICLE.md 的 stages 和 stale 字段。")
    if (not isinstance(records, dict) or records.keys() - FILES.keys()
            or not isinstance(stale, list) or any(s not in STAGES for s in stale)):
        raise error
    for record in records.values():
        if not isinstance(record, dict) or not isinstance(record.get("dependencies"), dict):
            raise error
        for value in (record.get("sha256"), *record["dependencies"].values()):
            if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
                raise error
    return records


def inspect_stages(meta: dict, files: dict[str, str], *, parsed: dict | None = None) -> dict:
    """报告尚未认领的差异和全部受影响阶段。过期稿可展示，不能作为下一步依据。"""
    status, slug = meta["status"], meta["slug"]
    original = meta.get("paused_from") if status == "paused" else status
    required = _required(original) if isinstance(original, str) else ()
    records = _records(meta)
    marked = meta.get("stale", [])
    changed, stale, dependencies = {}, [], {}
    expected_passed = original != "review_failed"
    # 每一阶段读取其前面全部有效阶段。第一处断链之后，已有的下游都失效。
    for stage in STAGES:
        record = records.get(stage, {})
        old = record.get("sha256")
        new = _digest(files[stage]) if stage in files else None
        if stage in required or stage in records or stage in marked:
            wrong_deps = stage in records and record["dependencies"] != dependencies
            wrong_verdict = stage == "review" and record.get("passed") is not expected_passed
            if (changed or stale or stage in marked or stage not in required
                    or (old is None and new is None) or wrong_deps or wrong_verdict):
                stale.append(stage)
        if old != new:
            changed[stage] = {"file": FILES[stage], "old": old, "new": new}
        dependencies[stage] = new

    section = None
    if status == "review_failed" and not (changed or stale):
        section = (parsed if parsed is not None else _parse(slug, files, STAGES))["repair_section"]
    if status == "drafting" and not any(stage in changed or stage in stale for stage in required):
        found = parsed if parsed is not None else _parse(slug, files, required, partial=True)
        section = next(iter(drafting.missing(found["outline"], found["draft"])), None)
    action = next_action(status, slug, section)
    if status in PAUSABLE:
        # 写作中的稿件还不能审，上一轮留下的 05 不参与下一步。
        for stage in required if status == "drafting" else STAGES:
            if stage in changed and stage in files:
                action = f"prepare {stage} --slug {slug} --action revalidate"
                break
            if stage in stale or stage not in required or stage not in files:
                action = f"/szw-{stage} {slug}"
                break
    if status == "outline_done" and "write" not in files and not (changed or stale) and _outline_gaps(
            meta, files, parsed):
        action = f"/szw-outline {slug}"
    return {"changed": changed, "stale": stale, "next_action": action}


def _outline_gaps(meta: dict, files: dict[str, str], parsed: dict | None = None) -> list[str]:
    """首次起稿前，03 须有全部必填字段。已有 04 的旧稿照常使用。"""
    parsed = parsed if parsed is not None else _parse(meta["slug"], files, STAGES[:3])
    return outline.missing(parsed["outline"], meta)


def _check_content(stage: str, parsed: dict) -> None:
    """普通提交与手改重验均检查本阶段完整原文，不把示例或下游旧稿当作本次内容。"""
    content = parsed["files"][stage]
    if stage == "discuss":
        brief_thesis(content)
        check_brief(content)
    if stage in ("research", "outline", "write"):
        if any("source_needed" in line.casefold() for _, _, line in markdown_lines(content)):
            raise Problem(5, f"{FILES[stage]} 仍有 SOURCE_NEEDED，请先补证或调整主张。")
    if stage == "outline":
        cited = thesis_map_claims(content, parsed["claims"])
        for section in parsed["outline"].values():
            cited.update(section["claims"])
        missing = cited.difference(parsed["research_claims"])
        if missing:
            raise Problem(5, f"03-outline.md 的 {', '.join(sorted(missing))} 缺证，请先查证大纲引用的主张。")
        outline.check(content, parsed)


def _parse(slug: str, files: dict[str, str], stages: tuple[str, ...], *, submitting: bool = False,
           scope: list[str] | None = None, partial: bool = False) -> dict:
    """只严格检查本次依赖和候选。保留的过期稿可能沿用已失效的编号。

    scope 只供外部候选使用，写明 04 应当恰好包含的节，不传时为 03 的全部章节。
    partial 允许 04 缺节，仍须至少有一节，写了的节都要有正文。
    """
    try:
        parsed = parse_artifacts({s: files[s] for s in stages})
        if submitting:
            _check_content(stages[-1], parsed)
    except Problem as exc:
        raise Problem(exc.code, f"{slug} 的 {exc}") from exc
    if "write" in stages:
        draft = parsed["draft"]
        wanted = parsed["outline"].keys() if scope is None else set(scope)
        if not draft and partial:
            raise Problem(9, f"{slug} 的 04-draft.md 没有正文，请至少写好 03 的一节。")
        if draft.keys() != wanted and not (partial and draft.keys() < wanted):
            raise Problem(9, f"{slug} 的 04-draft.md 请按 03 的节号补齐全部章节。")
        for sid, section in draft.items():
            if len(section["content"].strip().splitlines()) < 2:
                raise Problem(9, f"{slug} 的 04-draft.md 请补充 {sid} 正文。")
    return parsed


def _check_open(slug: str, status: str, waiting: list[str]) -> None:
    """写齐过的稿件不能退回缺节。"""
    if waiting and status not in drafting.OPEN:
        raise Problem(9, f"{slug} 当前为 {status}，04-draft.md 不能缺少 {'、'.join(waiting)}，请补齐后再提交，"
                         "只有还没写齐的稿件可以按节保存。")


def _require_section(meta: dict, files: dict[str, str], section: str | None, stale: list[str], partial: bool) -> None:
    """已有 04 时替换或插入一节，没有时直接写第一节。partial 为假时 04 须齐全并已有该节。"""
    slug = meta["slug"]
    if "write" in files and "write" in stale:
        raise Problem(9, f"{slug} 的 04 已过期，请先重验或重写全文。")
    parsed = _parse(slug, files, STAGES[:4 if "write" in files else 3], partial=partial)
    if section not in parsed["outline" if partial else "draft"]:
        raise Problem(9, f"{slug} 无法定位 {section}，请核对 03 和 04 的章节编号。")
    _check_open(slug, meta["status"], drafting.missing(parsed["outline"], (*parsed["draft"], section)))


def require_stage(meta: dict, files: dict[str, str], stage: str, action: str = "commit",
                  section: str | None = None, *, preparing: bool = False, partial: bool = False) -> None:
    """允许主链或重做，禁止越级。准备时可展示本阶段手改，正常提交不能覆盖它。

    partial 由准备和提交打开，放行 04 还没有的节。默认只能选择齐全的 04 里已有的节。
    """
    slug, status = meta["slug"], meta["status"]
    if status not in PAUSABLE:
        raise Problem(9, f"{slug} 当前为 {status}，{next_action(status, slug)}。")
    if action == "abort" and stage == "discuss" and section is None:
        return
    if stage not in STAGES or action not in ("commit", "revalidate"):
        raise Problem(9, f"{slug} 请核对阶段和操作，只有讨论可以归档。")
    before = STAGES[:STAGES.index(stage)]
    check = inspect_stages(meta, files)
    required = _required(status)
    for dep in before:
        if (dep not in required or dep in check["changed"] or dep in check["stale"]
                or dep not in files):
            raise Problem(9, f"{slug} 缺少有效 {FILES[dep]}，请先执行 {check['next_action']}。")
    if stage == "write" and stage not in files and (gaps := _outline_gaps(meta, files)):
        raise Problem(9, f"{slug} 的 {FILES['outline']} 缺少 {'；'.join(gaps)}，请先用 /szw-outline {slug} 补齐并确认。")
    if action == "revalidate" and stage not in files:
        raise Problem(9, f"{slug} 没有 {FILES[stage]} 可重验，请先用 /szw-{stage} {slug}。")
    if (action == "revalidate" and stage == "review"
            and stage in check["stale"] and stage not in check["changed"]):
        raise Problem(9, f"{slug} 的旧审核已过期，请先执行 /szw-review {slug} 复审。")
    if not preparing and action == "commit" and stage in files and stage in check["changed"]:
        raise Problem(9, f"{slug} 的 {FILES[stage]} 有手改，请先核对并执行 "
                         f"prepare {stage} --slug {slug} --action revalidate。")
    if section is not None:
        if stage != "write" or action != "commit" or not (partial or stage in files):
            raise Problem(9, f"{slug} 只能在写稿时选择章节，请先核对 04。")
        _require_section(meta, files, section, check["stale"], partial)
        return
    parsed = _parse(slug, files, before, partial=stage == "review")
    if stage == "review" and (waiting := drafting.missing(parsed["outline"], parsed["draft"])):
        raise Problem(9, f"{slug} 的 {FILES['write']} 还有待写的节 {'、'.join(waiting)}，写齐才能审稿，"
                         f"请先执行 {check['next_action']}。")


def _check_rest(slug: str, old: str, content: str, order: list[str], section: str) -> None:
    """按节提交的候选只能多出或改动这一节。"""
    block = _sections(content, 2).get(section)
    if not block or drafting.place(old, order, section, content[block.start:block.end]) != content:
        raise Problem(9, f"{slug} 请只修改 {section}，其他部分须逐字保留。")


def validate_advance(stage: str, advance_status_to: str | None) -> None:
    """只依赖请求的参数错误，应在提交版本检查前调用。"""
    if advance_status_to is not None and (stage != "write" or advance_status_to != "draft_done"):
        raise Problem(4, f"{stage} 仅写稿允许指定 advance_status_to 为 draft_done，请核对输入。")


def advance(meta: dict, files: dict[str, str], stage: str, content: str | None = None, *,
            action: str = "commit", section: str | None = None, confirmed: bool = False,
            passed: bool | None = None, advance_status_to: str | None = None,
            reframed: bool = False, partial: bool = False, lead: str = "") -> dict:
    """接收完整候选，重验时只取现有原文。返回 {} 表示无需写入或追加副作用。

    partial 表示作者要求保存缺节的全文。按节提交和重验本来就可以缺节，能否缺由状态决定。
    lead 是局部修改稿按节首次保存时由核心放在最前的文首。
    reframed 表示讨论提交改了起草方式或范围。01 正文即使不变，下游也要按新方式重做。
    """
    validate_advance(stage, advance_status_to)
    slug = meta["slug"]
    if action not in ("commit", "revalidate"):
        raise Problem(9, f"{slug} 请使用正式提交或重验。")
    if advance_status_to is not None and meta["status"] != "outline_done":
        raise Problem(6, f"{slug} 当前为 {meta['status']}，请去掉显式 advance_status_to。")
    require_stage(meta, files, stage, action, section, partial=True)
    if (action == "revalidate" or stage in ("discuss", "outline")) and confirmed is not True:
        raise Problem(9, f"{slug} 请先取得作者对 {FILES[stage]} 的明确确认。")
    if action == "revalidate":
        if content is not None:
            raise Problem(9, f"{slug} 重验应保留 {FILES[stage]}，请移除替代正文。")
        content = files[stage]
    if not isinstance(content, str) or not content.strip():
        raise Problem(9, f"{slug} 请提供完整的 {FILES[stage]}。")
    before = STAGES[:STAGES.index(stage)]
    parsed = _parse(slug, {**files, stage: content}, before + (stage,), submitting=True, partial=stage == "write")
    waiting = drafting.missing(parsed["outline"], parsed["draft"]) if stage == "write" else []
    _check_open(slug, meta["status"], waiting)
    if waiting and advance_status_to is not None:
        raise Problem(9, f"{slug} 还有待写的节 {'、'.join(waiting)}，请去掉 advance_status_to，写齐后自动完成。")
    if waiting and not (partial or section is not None or action == "revalidate"):
        raise Problem(9, f"{slug} 的 04-draft.md 请按 03 的节号补齐全部章节，待写的节为 {'、'.join(waiting)}。"
                         "只保存已写好的部分时，请带 partial: true。")
    if section is not None:
        _check_rest(slug, files.get("write", lead), content, list(parsed["outline"]), section)
    record = {"sha256": _digest(content), "dependencies": {s: _digest(files[s]) for s in before}}
    if stage == "review":
        if type(passed) is not bool:
            raise Problem(9, f"{slug} 请明确审稿结论。")
        if passed and any(issue["severity"] == "HIGH" for issue in parsed["issues"]):
            raise Problem(5, f"{slug} 仍有 HIGH 问题，请改为退回或解决后复审。")
        record["passed"] = passed
        target = "review_passed" if passed else "review_failed"
    else:
        target = "drafting" if waiting else DONE[stage]

    records = meta.get("stages", {})
    if not reframed and records.get(stage) == record and stage not in inspect_stages(meta, files)["stale"]:
        if stage in files:
            return {}
        # 重新补齐已删除的原件，不重置同版下游。调用方仍须创建缺失的文件。
        return {"status": meta["status"], "stages": records, "stale": meta.get("stale", [])}
    stale = [s for s in STAGES[len(before) + 1:] if s in records or s in files]
    return {"status": target, "stages": {**records, stage: record}, "stale": stale}


def transition(meta: dict, files: dict[str, str], target: str, *, confirmed: bool = False,
               ready_platforms: list[str] | None = None) -> dict:
    """非写稿转换。恢复只回原状态，发布要求确认当前稿并备齐每个目标平台。"""
    status, slug = meta["status"], meta["slug"]
    if target == "archived":
        require_stage(meta, files, "discuss", "abort")
        return {"status": target}
    if status in PAUSABLE and target == "paused":
        return {"status": target, "paused_from": status}
    if status == "published" and target == "completed":
        return {"status": target}

    resume = status == "paused" and target in PAUSABLE and target == meta.get("paused_from")
    publish = status == "review_passed" and target == "published"
    if not (resume or publish):
        raise Problem(9, f"{slug} 不能从 {status} 转为 {target}，请核对当前阶段与暂停记录。")
    check = inspect_stages(meta, files)
    required = _required(target if resume else status)
    if any(s in check["changed"] or s in check["stale"] for s in required):
        raise Problem(9, f"{slug} 前置已过期，请先核对并重验。")
    parsed = _parse(slug, files, required, partial=target == "drafting")
    if (not resume or target == "review_passed") and any(
            issue["severity"] == "HIGH" for issue in parsed["issues"]):
        raise Problem(9, f"{slug} 的审核结论与 HIGH 问题冲突，请先核对并复审。")
    if resume:
        return {"status": target, "paused_from": None}
    if (confirmed is not True or not valid_platforms(ready_platforms)
            or not valid_platforms(meta.get("target_platforms"))
            or set(ready_platforms) != set(meta["target_platforms"])):
        raise Problem(9, f"{slug} 请复核同版审核、作者确认及全部目标平台的本地成品。")
    return {"status": target}
