"""五阶段正式提交。核对原件、范围及业务条件，再在同一事务内发布所有文件。"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re

import artifacts
from artifacts import FILES, headings, markdown_lines
import column
from common import FORMAT_HEADER, Problem, markdown_output, safe_path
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
    if action == "revalidate":
        if request.keys() & {"content", "target_platforms", "evidence_bank_writes", "style_candidates"}:
            raise Problem(9, f"{stage} 重验只核对原件，请移除替代正文和附属写入字段。")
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
    if stage == "research":
        ids = request.get("high_risk_claims")
        if (not isinstance(ids, list)
                or any(not isinstance(cid, str) or not re.fullmatch(r"C[1-9][0-9]*", cid) for cid in ids)
                or len(set(ids)) != len(ids)):
            raise Problem(4, "research 请用 high_risk_claims 列出不重复的高风险主张编号，无则用空数组。")


def _fields(text: str, name: str) -> list[str]:
    """只取结构字段，忽略围栏代码及引用里的示例。"""
    pattern = re.compile(r" {0,3}(?:- )?\*\*" + re.escape(name) + r"\*\*[:：]\s*(.*)")
    return [match[1].strip() for _, _, line in markdown_lines(text) if (match := pattern.fullmatch(line))]


def research_risks(slug: str, content: str) -> tuple[dict[str, str], list[str] | None]:
    """候选与提交共用诊断检查。合并诊断对所列编号同时生效，不在这里代作者接受风险。"""
    claims, entries, summary = artifacts.research_report(content)
    diagnoses = {}
    for ids, body in entries:
        risks, evidence = _fields(body, "Risk"), _fields(body, "Evidence Available")
        if not risks and not evidence:
            continue
        group = " + ".join(ids)
        if len(evidence) != 1 or evidence[0].strip("_（）() `-") in ("", "无", "缺证", "无证据"):
            raise Problem(5, f"{slug} 的 {group} 缺证，请补齐唯一的 Evidence Available 后重新查证。")
        risk = re.fullmatch(r"(?:[🟢🟡🔴]\s*)?([LMH])", risks[0]) if len(risks) == 1 else None
        if not risk or diagnoses.keys() & set(ids):
            raise Problem(4, f"{slug} 的 {group} 请只诊断一次，Risk 须为 L、M 或 H。")
        diagnoses.update(dict.fromkeys(ids, risk[1]))
    missing = set(claims) - diagnoses.keys()
    if missing:
        raise Problem(5, f"{slug} 的 {', '.join(sorted(missing))} 缺少证据和诊断，请补充后重新查证。")
    return diagnoses, summary


def _research(slug: str, content: str, request: dict) -> None:
    """提交时再核对本地结论和作者决定。"""
    diagnoses, summary = research_risks(slug, content)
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


def _gates(stage: str, slug: str, content: str, request: dict) -> None:
    """核对请求中的业务判断。原文、确认和 HIGH 问题由 rules.advance 校验。"""
    if stage in VERDICTS:
        if any(value.strip("`") != request["verdict"] for value in _fields(content, "Verdict")):
            raise Problem(5, f"{slug} 的 {FILES[stage]} 与 verdict 不符，请核对后重新提交。")
    if stage == "discuss" and request.get("alignment_check", {}).get("conflicts"):
        raise Problem(5, f"{slug} 仍有编辑规则冲突，请先调整选题或确认弃稿。")
    if stage == "research":
        _research(slug, content, request)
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
    updated = column.update_article(original, changes)
    if stage == "discuss" and action == "commit":
        updated = _thesis(updated, content)
    newline = b"\r\n" if original.startswith(b"---\r\n") else b"\n"
    if not updated.endswith((b"\r", b"\n")):
        updated += newline
    detail = action
    if stage == "write" and action == "commit":
        detail += f" {request['mode']} {request['section'] or 'full'}"
    if stage == "research" and request["high_risk_claims"]:
        detail += " accepted " + ", ".join(request["high_risk_claims"])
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
        changes = rules.advance(
            meta, files, stage, content, action=action, section=section,
            confirmed=request.get("confirmed"), passed=request.get("verdict") == "review_passed",
            advance_status_to=request.get("advance_status_to"),
        )
        if action == "revalidate":
            content = files[stage]
        final = {**files, stage: content}
        _gates(stage, target, content, request)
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
                extra, dirs = sidecars.outputs(root, target, stage, content, request)
                updates.update(extra)
        updates[column.STATE] = column.update_index(state, target, updated["status"], today,
                                                     recommendation=result["next_action"])
        return updates, tuple(dirs), None, check, result

    return storage.transaction(root, build)
