"""五阶段正式提交。核对原件、范围及业务条件，再在同一事务内发布所有文件。"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re

import actions
import artifacts
from artifacts import FILES, headings
import column
from common import FORMAT_HEADER, ORIGINAL, Problem, markdown_output, safe_path
import diagnosis
import outline
import rules
import sidecars
import storage
import versions

VERDICTS = {
    "research": ("passed", "passed_with_high_risk", "needs_rework"),
    "outline": ("passed", "weak_section_unresolved"),
    "review": rules.REVIEW,
}


def _validate(stage: str, action: str, request: dict) -> None:
    """先拒绝原有输入错误，不用缺版本或状态冲突掩盖非法字段。"""
    rules.validate_advance(stage, request.get("advance_status_to"))
    framing = request.keys() & set(column.FRAMING)
    if framing and (stage != "discuss" or action != "commit"):
        raise Problem(9, f"{stage} {'重验' if action == 'revalidate' else '提交'}不能改起草方式和范围，"
                         f"请移除 {'、'.join(sorted(framing))}，改用 commit discuss 的普通提交。")
    if action == "revalidate":
        extra = request.keys() & {"content", "target_platforms", "evidence_bank_writes", "style_candidates",
                                  "updated_claims"}
        if extra:
            raise Problem(9, f"{stage} 重验只核对原件，请移除替代正文和附属写入字段（{'、'.join(sorted(extra))}）。")
    else:
        content = request.get("content")
        if not isinstance(content, str) or not content.strip():
            raise Problem(4, f"{stage} 请提供非空的 Markdown content。")
        sidecars.validate(stage, request)
    if stage in VERDICTS and request.get("verdict") not in VERDICTS[stage]:
        raise Problem(4, f"{stage} 请指定 verdict，可选 {', '.join(VERDICTS[stage])}。")
    if stage == "discuss":
        if "target_platforms" in request and not column.valid_platforms(request["target_platforms"]):
            raise Problem(4, "discuss 请核对 target_platforms，使用非空且无重复的平台列表。")
        alignment = request.get("alignment_check", {})
        if not isinstance(alignment, dict) or not isinstance(alignment.get("conflicts", []), list):
            raise Problem(4, "discuss 请将 alignment_check.conflicts 写成数组。")
        _validate_framing(request)
    if stage == "research":
        if not _claim_ids(request.get("high_risk_claims")):
            raise Problem(4, "research 请用 high_risk_claims 列出不重复的高风险主张编号，无则用空数组。")
        if "updated_claims" in request and not _claim_ids(request["updated_claims"]):
            raise Problem(4, "research 请用 updated_claims 列出不重复的主张编号，只改汇总文字时用空数组。")


def _claim_ids(value: object) -> bool:
    return (isinstance(value, list)
            and all(isinstance(cid, str) and re.fullmatch(r"C[1-9][0-9]*", cid) for cid in value)
            and len(set(value)) == len(value))


def _validate_framing(request: dict) -> None:
    """只看请求本身的类型、取值和组合。与现有方式和原件的核对在持锁后进行。"""
    if "approach" in request and request["approach"] not in column.APPROACHES:
        raise Problem(4, f"discuss 的 approach 无效，请由作者选择 {'、'.join(column.APPROACHES)} 之一。")
    if "edit_scope" not in request:
        return
    scope = request["edit_scope"]
    if scope != column.WHOLE:
        if not isinstance(scope, list) or not scope:
            raise Problem(4, f"discuss 的 edit_scope 无效，请提供原稿标题的非空数组，原稿没有标题时写 {column.WHOLE}。")
        error = actions.scope_error(scope, "edit_scope")
        if error:
            raise Problem(4, f"discuss 的{error}")
    if request.get("approach", column.SCOPED) != column.SCOPED:
        raise Problem(9, f"discuss 的 edit_scope 只用于 {column.SCOPED}，请核对起草方式。")


def _framing(root: Path, meta: dict, request: dict) -> dict:
    """算出方式和范围实际要改的字段，没有变化时为空。只给一项时另一项沿用现值，范围为 None 表示删去。"""
    if not request.keys() & set(column.FRAMING):
        return {}
    slug = meta["slug"]
    if "original_sha256" not in meta:
        raise Problem(9, f"{slug} 不是导入稿，没有起草方式可改，请移除 approach 和 edit_scope。")
    approach = request.get("approach", meta["approach"])
    scope = request.get("edit_scope", meta.get("edit_scope"))
    if approach != column.SCOPED:
        if "edit_scope" in request:
            raise Problem(9, f"{slug} 当前为 {approach}，edit_scope 只用于 {column.SCOPED}，请同时提交 approach。")
        scope = None
    elif scope is None:
        raise Problem(9, f"{slug} 改为 {column.SCOPED} 时，请用 edit_scope 点名原稿标题，"
                         f"原稿没有标题时写 {column.WHOLE}。")
    if "edit_scope" in request:
        name = f"articles/{slug}/{ORIGINAL}"
        actions.check_scope(name, safe_path(root, name).read_bytes(), scope, field="edit_scope", whole=column.WHOLE)
    values = {"approach": approach, "edit_scope": scope}
    return {key: value for key, value in values.items() if value != meta.get(key)}


def _framing_detail(original: bytes, changes: dict) -> str:
    """旧值只留在日志里，换方式后元数据不再保存原来的范围。"""
    meta = column.parse_article(original)

    def text(value: object) -> str:
        return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False) if value else "none"

    return "".join(f", {key} {text(meta.get(key))} -> {text(changes[key])}"
                   for key in column.FRAMING if key in changes)


def _research(slug: str, content: str, claims: dict[str, str], request: dict) -> None:
    """提交时再核对本地结论和作者决定。"""
    diagnoses, summary = diagnosis.check(slug, content, claims)
    high = {cid for cid, risk in diagnoses.items() if risk == "H"}
    if high != set(request["high_risk_claims"]) or (summary is not None and high != set(summary)):
        raise Problem(4, f"{slug} 请使 high_risk_claims、02 的高风险清单和 Risk 为 H 的编号一致。")
    verdict = request["verdict"]
    if verdict == "needs_rework":
        raise Problem(5, f"{slug} 查证未通过，请补充证据或重新讨论。")
    if high:
        if verdict != "passed_with_high_risk" or request.get("user_decision") != "accept":
            raise Problem(5, f"{slug} 的 {', '.join(sorted(high))} 风险高，请降级主张或取得作者明确接受，"
                             "再提交 passed_with_high_risk 和 user_decision=accept。")
    elif verdict != "passed":
        raise Problem(5, f"{slug} 无高风险主张，请核对结论后使用 passed。")


def _check_original(root: Path, meta: dict, files: dict[str, str]) -> None:
    """放在普通提交、重验和原样重交都会经过的位置，改过范围后不能沿用旧标记。"""
    parsed = artifacts.parse_artifacts({stage: files[stage] for stage in ("discuss", "research", "outline")})
    path = safe_path(root, f"articles/{meta['slug']}/{ORIGINAL}")
    try:
        outline.check_original(parsed["outline"], meta, path.read_bytes().decode() if outline.scoped(meta) else None)
    except Problem as exc:
        raise Problem(exc.code, f"{meta['slug']} 的 {FILES['outline']} {exc}") from exc


def _gates(stage: str, slug: str, files: dict[str, str], request: dict) -> None:
    """核对请求中的业务判断。原文、确认和 HIGH 问题由 rules.advance 校验。"""
    content = files[stage]
    if stage in VERDICTS:
        if any(value.strip("`") != request["verdict"] for value in artifacts.fields(content, "Verdict")):
            raise Problem(5, f"{slug} 的 {FILES[stage]} 与 verdict 不符，请核对后重新提交。")
    if stage == "discuss" and request.get("alignment_check", {}).get("conflicts"):
        raise Problem(5, f"{slug} 仍有编辑规则冲突，请先调整选题或确认弃稿。")
    if stage == "research":
        claims = artifacts.parse_artifacts({"discuss": files["discuss"]})["claims"]
        _research(slug, content, claims, request)
    if stage == "outline" and request["verdict"] != "passed":
        raise Problem(5, f"{slug} 大纲存在未解决的弱节，请补证或重新编排后再确认。")


def _thesis(article: bytes, brief: str) -> bytes:
    """只回填文章前部的 Thesis，保留 Source Material 里的同名标题和原始换行。"""
    thesis = artifacts.brief_thesis(brief)
    body = column.article_body(article).decode()
    source = re.search(r"^## Source Material[ \t]*\r?$", body, re.M)
    if not source:
        return article
    header = body[:source.start()]
    targets = [h for h in headings(header) if h.title == "Thesis"]
    if len(targets) != 1:
        return article
    h = targets[0]
    nl = "\r\n" if header[:h.body].endswith("\r\n") else "\n"
    prefix = len(article) - len(body.encode())
    return article[:prefix] + (body[:h.body] + nl + thesis + nl * 2 + body[h.end:]).encode()


def _article(original: bytes, changes: dict, stage: str, action: str, today: str,
             content: str, request: dict) -> bytes:
    """日志只写入元数据文件，不向阶段正文注入日期、模式等运行信息。"""
    discussing = stage == "discuss" and action == "commit"
    updated = column.update_article(original, changes, reframing=discussing)
    if discussing:
        updated = _thesis(updated, content)
    newline = b"\r\n" if original.startswith(b"---\r\n") else b"\n"
    if not updated.endswith((b"\r", b"\n")):
        updated += newline
    detail = action
    if stage == "write" and action == "commit":
        detail += f" {request['mode']} {request['section'] or 'full'}"
    if stage == "research" and request["high_risk_claims"]:
        detail += " accepted " + ", ".join(request["high_risk_claims"])
    detail += _framing_detail(original, changes)
    return updated + f"- {today}: {changes['status']} via /szw-{stage} ({detail})".encode() + newline


def submit(root: Path, cwd: Path, stage: str, slug: str | None, request: dict, *,
           action: str = "commit", section: str | None = None, rerun: bool = False) -> dict:
    """范围只取自命令行。持锁后复核准备版本，从最新索引生成单行修改并二次校验。"""
    versions.validate_scope(stage, action, section, rerun)
    scope = {"action": action, "section": section, "rerun": rerun}
    request = {**request, "section": section}
    _validate(stage, action, request)

    def build() -> tuple:
        target = slug if slug is not None else column.resolve_slug(root, cwd)
        version = request.get("version")
        versions.verify(root, target, stage, version, **scope)
        _, _, meta = column.resolve_article(root, cwd, target)
        headers = {}
        files = artifacts.read_files(root, target, headers=headers)
        content = request.get("content")
        if section is not None:
            if "write" not in files:
                raise Problem(5, f"{target} 尚无 04-draft.md，请先起草全文。")
            content = artifacts.replace_section(files["write"], section, content)
        framing = _framing(root, meta, request)
        changes = rules.advance(
            meta, files, stage, content, action=action, section=section,
            confirmed=request.get("confirmed"), passed=request.get("verdict") == "review_passed",
            advance_status_to=request.get("advance_status_to"), reframed=bool(framing),
        )
        changes = {**changes, **framing}
        if action == "revalidate":
            content = files[stage]
        elif stage == "research":
            diagnosis.check_update(target, files.get(stage), content, request.get("updated_claims"))
        final = {**files, stage: content}
        if stage == "outline":
            _check_original(root, meta, final)
        _gates(stage, target, final, request)
        if (stage == "discuss" and "target_platforms" in request
                and request["target_platforms"] != meta["target_platforms"]):
            changes.update(target_platforms=request["target_platforms"])
            changes.setdefault("status", meta["status"])
        updated = {**meta, **changes}
        result = {"slug": target, "stage": stage, "status": updated["status"], "written": bool(changes),
                  **scope, **rules.inspect_stages(updated, final)}
        if stage == "research":
            result["high_risk_claims"] = request["high_risk_claims"]

        # 版本只签目标行。持锁拿到整表后仍须保护整个快照，防止外部新改被写回旧表。
        state_path = safe_path(root, column.STATE)
        state = state_path.read_bytes()

        def check() -> None:
            versions.verify(root, target, stage, version, **scope)
            if state_path.read_bytes() != state:
                raise Problem(10, f"{target} 提交期间 {column.STATE} 已改变，请重新准备。")

        if not changes:
            return {}, (), None, check, result
        today = date.today().isoformat()
        folder = f"articles/{target}"
        article = f"{folder}/ARTICLE.md"
        original = safe_path(root, article).read_bytes()
        updates = {article: _article(original, changes, stage, action, today, content, request)}
        dirs = []
        if action == "commit" and files.get(stage) != content:
            path = f"{folder}/{FILES[stage]}"
            header = headers[stage] if section else FORMAT_HEADER
            updates[path] = markdown_output(path, content.encode(), header)
            old = meta.get("stages", {}).get(stage, {})
            if old.get("sha256") != updated["stages"][stage]["sha256"]:
                extra, dirs = sidecars.outputs(root, target, stage, content, request, files.get(stage))
                updates.update(extra)
        updates[column.STATE] = column.update_index(state, target, updated["status"], today,
                                                     recommendation=result["next_action"])
        return updates, tuple(dirs), None, check, result

    return storage.transaction(root, build)
