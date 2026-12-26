"""建栏只渲染安装包内固定模板，不扫描、移动或覆盖原稿。"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re

from artifacts import rule_index
import column
from common import (DECISIONS, DOCUMENTS, FORMAT_VERSION, Problem, clean_config,
                    find_root, markdown_output, nearest_root, plain_line, safe_path)
import guides
import sidecars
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
SETTINGS = frozenset({"article_types", "platforms", "decisions", "decision_refs", "style_patterns"})
OPTIONAL = frozenset({sidecars.PROFILE})
DEFAULTS = {
    "vision": "围绕读者关心的真实问题，给出有依据的说明。",
    "positioning": "从具体情境切入，说明发生了什么、原因是什么，以及对读者意味着什么。",
    "payoff": "读完后能结合自己的情况作出判断。",
    "primary": "对专栏主题感兴趣的读者", "secondary": "刚接触这一主题的读者",
    "avoid": "待定", "mix": "根据选题，在已登记的题材间安排篇幅。",
    "questions": "按读者反馈调整选题范围。",
    "active": "暂无已排期选题。", "backlog": "暂无备选题。", "writing_lang": "zh",
}

RULES = {
    "principles": ("区分事实、解释与建议。", "明确指出不确定之处，不把推测写成结论。"),
    "terms": ("术语首次出现时给出定义，已有定义见 glossary/。",),
    "in_scope": ("与专栏定位相关的主题。",),
    "out_of_scope": ("与读者问题无关的内容。",),
    "evidence": ("给出可核对的依据，写明适用范围。", "有反例或例外时一并说明。"),
    "style": ("用具体例子解释判断。", "保留作者确认的表达习惯。"),
}
LANGUAGE = {
    "zh": ("正文使用中文，外文名称首次出现时附中文说明。", "使用中文标点，引语保留原文。"),
    "en": ("正文使用英文，其他语言的名称首次出现时附英文说明。", "使用英文标点，引语保留原文。"),
    "mixed": ("术语首次出现时写全称并附另一种语言的说法，之后保持同一写法。",
              "中文与英文、数字之间留一个空格。", "标点跟随所在句子的正文语言。",
              "引语保留原文，需要时另附译文。"),
}
REFERENCE = re.compile(r"§([1-9][0-9]*\.[1-9][0-9]*)")


def validate_target(root: Path) -> None:
    """先拒绝已有标志或现场，不读取该目录的任何业务文件。"""
    if nearest_root(root) is not None:
        existing = find_root(root)
        raise Problem(2, f"{existing} 已初始化，一个目录只能有一个专栏，请换到专栏以外的目录建栏。")
    for directory in DIRS:
        path = safe_path(root, directory)
        if path.exists() and not path.is_dir():
            raise Problem(9, f"{directory} 目录与文件冲突，请换到其他目录建栏。")


def read_template(name: str) -> str:
    try:
        return safe_path(TEMPLATES, name).read_bytes().decode("utf-8")
    except (UnicodeError, OSError) as exc:
        raise Problem(9, f"无法读取建栏模板 {name}，请检查同版安装。") from exc


def fill(template: str, values: dict) -> str:
    """只替换一遍，作者文字不会再次当作占位。"""
    return re.sub(r"<([a-z_]+)>", lambda m: values[m[1]], template)


def config_defaults() -> dict:
    """建栏和重置共用同版模板，不能通过模板预先授予自动调用权限。"""
    settings = clean_config(column.parse_config(read_template("szw-config.json").encode()))
    column.validate_config(settings, template=True)
    if settings.get("stages") != dict.fromkeys(column.HANDOFF_STAGES, column.STAGE_DEFAULTS):
        raise Problem(9, "建栏模板 szw-config.json 缺少安全的阶段默认值，请核对同版安装。")
    return settings


def column_settings(profile: dict) -> dict:
    """题材必填，平台可省略。两者写入配置，不与展示文字混用。"""
    error = column.types_error(profile.get("article_types"))
    if error:
        raise Problem(9, f"建栏字段 article_types {error}。请用 --profile 提供已确认的题材。")
    if "platforms" in profile and not column.valid_platforms(profile["platforms"]):
        raise Problem(9, f"建栏字段 platforms 无效，请从 {'、'.join(column.PLATFORMS)} 中选择，"
                         "至少一个且不要重复。")
    return {"article_types": profile["article_types"],
            "default_platforms": profile.get("platforms", config_defaults()["default_platforms"])}


def editorial_rules(profile: dict, lang: str) -> dict[str, list[str]]:
    """每条规则单独一行，编号由位置决定。语言章节的默认条目随写作语言变化。"""
    defaults = {**RULES, "language": LANGUAGE[lang]}
    rules = {}
    for key, default in defaults.items():
        items = profile.get(key, list(default))
        if not isinstance(items, list) or not items:
            raise Problem(9, f"建栏字段 {key} 须为非空数组，每项一条规则，请核对或省略以使用默认条目。")
        for number, item in enumerate(items, 1):
            if not plain_line(item):
                raise Problem(9, f"建栏字段 {key} 第 {number} 项无效，请提供不含标记或控制字符的单行文字。")
        rules[key] = [item.strip() for item in items]
    return rules


def decision_refs(profile: dict, choices: list[str]) -> dict[str, list[str]]:
    """只能覆盖本次已选决定的引用。引用是否存在留到规则渲染后核对。"""
    refs = profile.get("decision_refs", {})
    if not isinstance(refs, dict):
        raise Problem(9, "建栏字段 decision_refs 须为对象，请以决定编号为键，以 §N.M 列表为值。")
    for number, items in refs.items():
        if number not in choices:
            raise Problem(9, f"建栏字段 decision_refs 含未选择的决定 {ascii(number)}，请核对 decisions。")
        if (not isinstance(items, list) or not items
                or any(not isinstance(item, str) or not REFERENCE.fullmatch(item) for item in items)
                or len(set(items)) != len(items)):
            raise Problem(9, f"建栏字段 decision_refs 的 {number} 无效，请提供不重复的 §N.M 列表。")
    return refs


def render_decision(number: str, values: dict, refs: dict, known: set[str]) -> tuple[str, str]:
    """返回标题和正文。引用取模板末节或作者覆盖值，必须能在本次规则中找到。"""
    text = read_template("adrs/" + DECISIONS[number]).replace("<YYYY-MM-DD>", values["date"])
    if number in refs:
        head, title, _ = text.partition("## Linked Context\n")
        text = head + title + "\n" + "".join(f"- EDITORIAL_CONTEXT.md: {ref}\n" for ref in refs[number])
    missing = [f"§{ref}" for ref in REFERENCE.findall(text) if ref not in known]
    if missing:
        raise Problem(9, f"编辑决定 {number} 引用的 {'、'.join(missing)} 不在规则中，"
                         "请补充规则，或用 decision_refs 指定已有条目。")
    return text.splitlines()[0].removeprefix("# "), text


def fields(title: str, profile: dict) -> tuple[dict, list[str]]:
    """展示字段只允许单行文字，文件名始终来自固定表。"""
    choices = profile.get("decisions", [])
    if (not isinstance(choices, list)
            or any(not isinstance(n, str) or n not in DECISIONS for n in choices)
            or len(set(choices)) != len(choices)):
        raise Problem(9, "建栏 decisions 仅接受不重复的 0001、0002、0003 字符串列表，请核对编号。")
    unknown = profile.keys() - DEFAULTS.keys() - RULES.keys() - SETTINGS - {"language"}
    if unknown:
        raise Problem(9, f"建栏字段 {', '.join(map(ascii, sorted(unknown)))} 无法识别，请核对模板说明中的可选字段。")
    texts = {key: value for key, value in profile.items() if key in DEFAULTS}
    values = {**DEFAULTS, **texts, "column_name": title}
    for key, value in values.items():
        if not plain_line(value):
            raise Problem(9, f"建栏字段 {key} 无效，请提供不含标记或控制字符的单行文字。")
    if values["writing_lang"] not in ("zh", "en", "mixed"):
        raise Problem(9, "建栏 writing_lang 无效，请选择 zh、en 或 mixed。")
    return values, choices


def render(root: Path, values: dict, rules: dict, refs: dict, choices: list[str],
           options: dict, habits: list[dict]) -> dict[str, bytes]:
    """保护现有作者文件。格式标记最后发布，任何一步失败均交统一恢复机制。"""
    validate_target(root)
    originals = [*DOCUMENTS, *(f"editorial-adr/{DECISIONS[n]}" for n in choices)]
    for name in originals:
        if safe_path(root, name).exists():
            raise Problem(9, f"{name} 已有原件，请换到其他目录建栏。")

    ignore = guides.optional_file(root, ".gitignore") or b""
    ignore_rules = f"# szw-format: {FORMAT_VERSION}\n" + read_template(".gitignore")
    updates = {".gitignore": guides.append(ignore, ignore_rules.encode())}
    texts = {**values, **{key: "\n".join(f"{i}. {item}" for i, item in enumerate(items, 1))
                          for key, items in rules.items()}}
    editorial = fill(read_template("EDITORIAL_CONTEXT.md"), texts)
    known = {rule["id"] for rule in rule_index(editorial)}
    decisions = []
    for n in choices:
        title, text = render_decision(n, values, refs, known)
        relative = f"editorial-adr/{DECISIONS[n]}"
        updates[relative] = markdown_output(relative, text.encode())
        decisions.append("- " + title)
    context = {
        **texts, "decisions": "\n".join(decisions) or "暂无已采纳的编辑决定。",
        "article_types": "\n".join("- {label}（`{key}`）：{note}".format(**item)
                                   for item in options["article_types"]),
        "platforms": "\n".join(f"- `{name}`" for name in options["default_platforms"]),
    }
    for name in DOCUMENTS:
        updates[name] = markdown_output(name, fill(read_template(Path(name).name), context).encode())

    config = {**config_defaults(), **options, "format_version": FORMAT_VERSION,
              "writing_lang": values["writing_lang"]}
    column.validate_config(config)
    updates[".zero/szw-config.json"] = guides.encode(config)
    if habits:
        updates[sidecars.PROFILE] = sidecars.confirmed_profile(habits, values["date"])
    updates.update(guides.initial(root, values["column_name"]))
    updates[".zero/FORMAT"] = b"2\n"
    return updates


def create(root: Path, name: str | None, profile: dict) -> dict:
    """所有目录、专栏资料与双指引通过同一次提交创建。"""
    profile = clean_config(profile)
    options = column_settings(profile)
    texts, choices = fields(root.name if name is None else name, profile)
    values = {**texts, "date": date.today().isoformat()}
    rules = editorial_rules(profile, values["writing_lang"])
    refs = decision_refs(profile, choices)
    habits = profile.get("style_patterns", [])
    sidecars.check_habits(habits)
    content = (values, rules, refs, choices, options, habits)
    updates = render(root, *content)

    def check() -> None:
        if render(root, *content) != updates:
            raise Problem(10, f"{root} 的作者文件或模板已变化，请核对后重新建栏。")

    storage.apply(root, updates, dirs=DIRS, initial=True, check=check)
    return {"root": str(root), "format": 2, "created": list(updates), "decisions": choices}
