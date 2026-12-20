"""建栏只渲染安装包内固定模板，不扫描、移动或覆盖原稿。"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re

import column
from common import (DECISIONS, DOCUMENTS, FORMAT_VERSION, Problem, clean_config,
                    find_root, markdown_output, nearest_root, safe_path)
import guides
import storage

TEMPLATES = Path(__file__).resolve().parents[1] / "szw-init/templates"
DIRS = (
    "published", "articles", "articles/quick", "articles/archived",
    "editorial-adr", "glossary", "inbox", "inbox/pending", "inbox/done",
    "series", "summaries", ".zero", ".zero/evidence", ".zero/audits", ".zero/writing-history",
)
FILES = (
    *DOCUMENTS, ".gitignore", ".zero/FORMAT", ".zero/szw-config.json",
    *guides.GUIDES, guides.RECORD, *(f"editorial-adr/{item}" for item in DECISIONS.values()),
)
DEFAULTS = {
    "vision": "围绕实际问题，解释技术选择及其依据。",
    "positioning": "从具体场景切入，说明变化、原因和可执行的下一步。",
    "payoff": "读完后能判断建议是否适合自己的工作。",
    "primary": "技术实践者", "secondary": "对主题感兴趣的读者",
    "avoid": "待定", "mix": "根据选题，在行业分析、程序员建议、产品分析和技术文章间安排篇幅。",
    "questions": "按读者反馈调整选题范围。", "terms": "术语首次出现时给出定义，已有定义见 glossary/。",
    "in_scope": "与专栏定位相关的实践和判断", "out_of_scope": "与读者问题无关的内容",
    "principles": "区分事实、解释与建议，明确指出不确定之处。",
    "evidence": "给出可核对的证据、适用范围和反例，写明读者可以采取的行动。",
    "style": "用具体例子解释判断，保留作者确认的表达习惯。",
    "active": "暂无已排期选题。", "backlog": "暂无备选题。", "writing_lang": "zh",
}


def validate_target(root: Path) -> None:
    """先拒绝已有标志或现场，不读取该目录的任何业务文件。"""
    if nearest_root(root) is not None:
        existing = find_root(root)
        raise Problem(2, f"{existing} 已初始化，请在专栏以外的独立目录建栏。")
    for directory in DIRS:
        path = safe_path(root, directory)
        if path.exists() and not path.is_dir():
            raise Problem(9, f"{directory} 目录与文件冲突，请改用独立目录。")


def read_template(name: str) -> str:
    try:
        return safe_path(TEMPLATES, name).read_bytes().decode("utf-8")
    except (UnicodeError, OSError) as exc:
        raise Problem(9, f"无法读取建栏模板 {name}，请检查同版安装。") from exc


def config_defaults() -> dict:
    """建栏和重置共用同版模板，不能通过模板预先授予自动调用权限。"""
    settings = clean_config(column.parse_config(read_template("szw-config.json").encode()))
    column.validate_config(settings)
    if settings.get("stages") != dict.fromkeys(column.HANDOFF_STAGES, column.STAGE_DEFAULTS):
        raise Problem(9, "建栏模板 szw-config.json 缺少安全的阶段默认值，请核对同版安装。")
    return settings


def fields(title: str, profile: dict) -> tuple[dict, list[str]]:
    """展示字段只允许单行文字，文件名始终来自固定表。"""
    choices = profile.pop("decisions", [])
    if (not isinstance(choices, list)
            or any(not isinstance(n, str) or n not in DECISIONS for n in choices)
            or len(set(choices)) != len(choices)):
        raise Problem(9, "建栏 decisions 仅接受不重复的 0001、0002、0003 字符串列表，请核对编号。")
    if set(profile) - DEFAULTS.keys():
        raise Problem(9, "建栏字段无效，请核对模板说明中的可选字段。")
    values = {**DEFAULTS, **profile, "column_name": title}
    for key, value in values.items():
        if (not isinstance(value, str) or not value.strip() or not value.isprintable()
                or "<" in value or ">" in value or guides.RESERVED.search(value.encode())):
            raise Problem(9, f"建栏字段 {key} 无效，请提供不含标记或控制字符的单行文字。")
    if values["writing_lang"] not in ("zh", "en", "mixed"):
        raise Problem(9, "建栏 writing_lang 无效，请选择 zh、en 或 mixed。")
    return values, choices


def render(root: Path, values: dict, choices: list[str]) -> dict[str, bytes]:
    """保护现有作者文件。格式标记最后发布，任何一步失败均交统一恢复机制。"""
    validate_target(root)
    originals = [*DOCUMENTS, *(f"editorial-adr/{DECISIONS[n]}" for n in choices)]
    for name in originals:
        if safe_path(root, name).exists():
            raise Problem(9, f"{name} 已有原件，请另选独立目录建栏。")

    ignore = guides.optional_file(root, ".gitignore") or b""
    ignore_rules = f"# szw-format: {FORMAT_VERSION}\n" + read_template(".gitignore")
    updates = {".gitignore": guides.append(ignore, ignore_rules.encode())}
    decisions = []
    for n in choices:
        name = DECISIONS[n]
        text = read_template("adrs/" + name).replace("<YYYY-MM-DD>", values["date"])
        relative = f"editorial-adr/{name}"
        updates[relative] = markdown_output(relative, text.encode())
        decisions.append("- " + text.splitlines()[0].removeprefix("# "))
    context = {**values, "decisions": "\n".join(decisions) or "暂无已采纳的编辑决定。"}
    for name in DOCUMENTS:
        text = read_template(Path(name).name)
        rendered = re.sub(r"<([a-z_]+)>", lambda m: context[m[1]], text)
        updates[name] = markdown_output(name, rendered.encode())

    config = config_defaults()
    config["format_version"] = FORMAT_VERSION
    config["writing_lang"] = values["writing_lang"]
    updates[".zero/szw-config.json"] = guides.encode(config)
    updates.update(guides.initial(root, values["column_name"]))
    updates[".zero/FORMAT"] = b"2\n"
    return updates


def create(root: Path, name: str | None, profile: dict) -> dict:
    """所有目录、专栏资料与双指引通过同一次提交创建。"""
    values, choices = fields(root.name if name is None else name, clean_config(profile))
    values["date"] = date.today().isoformat()
    updates = render(root, values, choices)

    def check() -> None:
        if render(root, values, choices) != updates:
            raise Problem(10, f"{root} 的作者文件或模板已变化，请核对后重新建栏。")

    storage.apply(root, updates, dirs=DIRS, initial=True, check=check)
    return {"root": str(root), "format": 2, "created": list(updates), "decisions": choices}
