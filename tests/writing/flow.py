"""G07 与 G08 共用的合成专栏、五阶段命令和固定稿件。仅通过临时安装版 CLI 写入。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

from output_fixture import PROFILE, TYPE
from test_r02_scope import S, STATE, T, WRITE, snapshot

STAGES = ("discuss", "research", "outline", "write", "review")
FILES = dict(zip(STAGES, ("01-brief.md", "02-research.md", "03-outline.md",
                          "04-draft.md", "05-review.md")))
BRIEF = """## Thesis
把构建耗时拆开看，才能解释两次运行的差异。

## Reader Payoff
读者下次看到构建变快时，会先核对缓存状态。

## Promise
开头说明两次运行差在哪里，读完能照着记录自己的构建。

## Evidence Needed
两次构建的原始记录，含用时和缓存状态。

## Out of Scope
不比较不同构建工具的速度。

## Supporting Claims
- 第二次构建快了四秒。
- 两次运行的缓存状态不同。
"""
RESEARCH = """## §1 Evidence Cards
### C1 — 耗时
- **Claim C1**: 第二次构建快了四秒。
- **Evidence Available**: 首次九秒，第二次五秒。
- **Source**: 作者的构建记录 | 用时两行 | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 只有两次记录，差值也可能来自并行任务。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C2 — 缓存
- **Claim C2**: 两次运行的缓存状态不同。
- **Evidence Available**: 构建记录先显示未命中，后显示命中。
- **Source**: 作者的构建记录 | 缓存两行 | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 未找到。看过两次运行的全部记录。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
"""
OUTLINE = """## §1 Thesis Map
### Supporting
#### S1 · C1
#### S2 · C2
## §2 Section Slices
### §1. 计时
- **Reader question**：两次构建差了多少？
- **Core claim**：C1
- **Source**：C1 | 作者的构建记录 | 用时两行
- **Counterargument**：只有两次记录，差值会波动。
- **Reader payoff**：知道差值从哪两行来。
### §2. 对照
- **Reader question**：两次运行的条件一样吗？
- **Core claim**：C1 + C2
- **Source**：C1 | 作者的构建记录 | 用时两行
- **Source**：C2 | 作者的构建记录 | 缓存两行
- **Counterargument**：并行任务也可能影响用时。
- **Reader payoff**：先核对缓存状态，再比较用时。
### §3. 复测
- **Reader question**：怎样再测一次才可比？
- **Core claim**：C2
- **Source**：C2 | 作者的构建记录 | 缓存两行
- **Counterargument**：缓存之外的条件也要固定。
- **Reader payoff**：照着固定条件重测。
"""


def titled_outline(*sections: tuple[str, ...]) -> str:
    """局部修改稿用的默认大纲。依次给 S1 至 S3 写上原稿标题和标记，全是保留的节去掉其他字段。"""
    text = OUTLINE
    for number, titles in enumerate(sections, 1):
        before, title, rest = re.split(rf"(?m)^(### §{number}\. .+\n)", text)
        body, mark, after = rest.partition("### §")
        if all(name.endswith(" | keep") for name in titles):
            body = ""
        text = before + title + "".join(f"- **Original**：{name}\n" for name in titles) + body + mark + after
    return text


SECTIONS = {
    "S1": "## §1. 计时\r\n同一个项目，第一次构建花了九秒。  \r\n\r\n",
    "S2": "## §2. 对照\n第二次只用了五秒。\n\n",
    "S3": "## §3. 复测\n复测要记下缓存是否命中。\n",
}
DRAFT = "# 两次构建\n\n" + "".join(SECTIONS.values()) + "\n## 附录\n计时单位为秒。\n"
REDRAFT = "## §2. 对照\n第二次只用了五秒。缓存命中省了四秒。\n\n"
REPAIR = "## §2. 对照\n第二次构建命中了缓存，用时五秒。单凭这两次记录还无法确定原因。\n\n"
FAILED = """## §1 Phase 1 — Skeptical Review
### HIGH issues
#### I1 · HIGH · `fact` · `S2`
两次观测无法证明四秒差距全来自缓存，请去掉因果推断。
"""
REVIEW = "## §1 Phase 1 — Skeptical Review\n没有待解决的问题。\n"
POLISHED = DRAFT.replace(SECTIONS["S2"], REPAIR).replace("要记下", "请记录")
CANDIDATE = "或许 → 删除"
EVIDENCE = ".zero/evidence/facts.md"
STYLE = ".zero/style-profile.md"
HISTORY = f".zero/writing-history/{S}"


def new(slug: str = S) -> tuple[str, ...]:
    """建文参数。旁稿与主稿的标题不同。"""
    title = "两次构建" if slug == S else "旁稿"
    return ("new", "--slug", slug, "--type", TYPE, "--title", title)


def arguments(stage: str, *, slug: str = S, section: str | None = None,
              action: str = "commit", rerun: bool = False, prepare: bool = False) -> tuple[str, ...]:
    """同一范围的准备与提交命令，弃稿单独走 abort。"""
    command = "prepare" if prepare else "abort" if action == "abort" else "commit"
    args = [command, stage, "--slug", slug]
    if command != "abort":
        args += ["--action", action]
    if section is not None:
        args += ["--section", section]
    if rerun:
        args.append("--rerun")
    return tuple(args)


def payload(stage: str, version: str, *, section: str | None = None,
            action: str = "commit", **changes) -> dict:
    """生成独立请求。重验仅确认磁盘原文，绝不附带候选正文或附属写入。"""
    fields = {
        "discuss": {"content": BRIEF, "confirmed": True},
        "research": {
            "content": RESEARCH, "verdict": "passed", "high_risk_claims": [],
            "evidence_bank_writes": [{"topic": "facts", "sources": [{
                "title": "材料", "url": "https://example.org/", "quote": "摘录",
                "confidence": "high", "from_claim": "C1", "date": "2026-12-16",
            }]}],
        },
        "outline": {"content": OUTLINE, "confirmed": True, "verdict": "passed"},
        "write": {"content": DRAFT, "mode": "draft", "diff_summary": "比较两次构建记录"},
        "review": {
            "content": REVIEW, "verdict": "review_passed",
            "style_candidates": [{"category": "vocab", "detail": CANDIDATE, "frequency": 2}],
        },
    }[stage]
    if action == "abort":
        fields = {"reason": "与另一篇选题重复", "confirmed": True}
    elif action == "revalidate":
        fields = {k: v for k, v in fields.items() if k in ("verdict", "high_risk_claims")}
        fields["confirmed"] = True
    elif section:
        fields.update(content=REPAIR if section == "S2" else SECTIONS[section],
                      mode="polish", diff_summary=f"校正 {section} 的表述")
    return {"version": version, **fields, **changes}


class PipelineCase(unittest.TestCase):
    """独立安装、建栏并建文，提供真实进程调用和拒绝时的全树检查。"""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "N"
        self.root.mkdir()
        install = self.base / "installed"
        shutil.copytree(WRITE, install, ignore=shutil.ignore_patterns("__pycache__"))
        self.cli = install / "szw_core/cli.py"
        self.state = self.root / STATE
        self.article = self.root / "articles" / S
        self.env = dict(os.environ)
        self.command("init", "--profile", data=PROFILE, readonly=False)
        self.assertEqual(self.command("check")["root"], str(self.root))
        self.command(*new(), readonly=False)

    def check(self, result: subprocess.CompletedProcess, code: int) -> dict:
        """拒绝不得混入成功 JSON，过期必须提示重新准备。"""
        self.assertEqual(result.returncode, code, result)
        if code == 0:
            self.assertEqual(result.stderr, b"")
            return json.loads(result.stdout)
        self.assertEqual(result.stdout, b"")
        if code == -signal.SIGKILL:
            self.assertEqual(result.stderr, b"")
        else:
            self.assertIn("请", result.stderr.decode())
            self.assertNotIn(b"Traceback", result.stderr)
            if code == 10:
                self.assertIn("重新准备", result.stderr.decode())
        return {}

    @staticmethod
    def _saved(changed: set[Path], history: Path, mode: str) -> list[Path]:
        """补存的整篇快照至多一份，多出来的一份都不放行。"""
        found = [path for path in changed if path.parent == history and re.fullmatch(
            rf"\d+-{mode}-full-\d{{4}}-\d\d-\d\dT\d\d-\d\d\.md", path.name)]
        return found if len(found) == 1 else []

    def _check_paths(self, args: tuple[str, ...], data: dict, changed: set[Path]) -> None:
        """成功提交的目标范围。防止遗漏隐藏残件、旁稿变化或重验重写正文。"""
        stage = args[1]
        slug = args[args.index("--slug") + 1] if "--slug" in args else S
        article = self.root / "articles" / slug
        allowed = {self.state, article / "ARTICLE.md"}
        if "--action" not in args or args[args.index("--action") + 1] == "commit":
            allowed.add(article / FILES[stage])
            if stage == "research":
                for entry in data.get("evidence_bank_writes", []):
                    allowed.add(self.root / ".zero/evidence" / f"{entry['topic']}.md")
                # 每次更新至多留一份旧 02 快照。
                history = self.root / ".zero/writing-history" / slug
                kept = [path for path in changed if path.parent == history and re.fullmatch(
                    r"research-\d+-\d{4}-\d\d-\d\dT\d\d-\d\d\.md", path.name)]
                allowed.update((history, *kept) if len(kept) == 1 else ())
            if stage == "review":
                allowed.add(self.root / STYLE)
            if stage == "write":
                history = self.root / ".zero/writing-history" / slug
                allowed.update((history, history / "INDEX.md"))
                for path in changed:
                    if path.parent == history and re.fullmatch(
                            r"\d+-(draft|polish|both)-(full|S\d+)-\d{4}-\d\d-\d\dT\d\d-\d\d\.md", path.name):
                        allowed.add(path)
                if "--section" not in args:
                    allowed.update(self._saved(changed, history, "kept"))
        elif stage == "write":
            history = self.root / ".zero/writing-history" / slug
            if saved := self._saved(changed, history, "manual"):
                allowed.update((history, history / "INDEX.md", *saved))
        self.assertFalse(changed - allowed, (args, changed - allowed))

    def command(self, *args: str, data: dict | None = None, code: int = 0,
                readonly: bool = True, cwd: Path | None = None) -> dict:
        """读操作和预期拒绝均比较目录、文件类型与字节，包括本例的克隆专栏。"""
        here = cwd or self.root
        self.assertTrue(here.resolve().is_relative_to(self.base))
        target = self.base / here.relative_to(self.base).parts[0]
        roots = {self.root, target}
        before = {p: snapshot(p) for p in roots}
        result = subprocess.run([sys.executable, "-B", self.cli, *args], cwd=here, env=self.env,
                                input=json.dumps(data or {}).encode(), capture_output=True, timeout=10)
        output = self.check(result, code)
        for root, expected in before.items():
            actual = snapshot(root)
            if readonly or code or root != target:
                self.assertEqual(actual, expected, (result, data))
            elif args[0] == "commit" and root == self.root:
                changed = {p for p in expected.keys() | actual.keys() if expected.get(p) != actual.get(p)}
                self._check_paths(args, data or {}, changed)
        return output

    def prepare(self, stage: str, *, cwd: Path | None = None, **scope) -> dict:
        """只读取准备结果，不自动提交。"""
        return self.command(*arguments(stage, prepare=True, **scope), cwd=cwd)

    def request(self, stage: str, *, slug: str = S, section: str | None = None,
                action: str = "commit", rerun: bool = False, cwd: Path | None = None,
                **changes) -> tuple[tuple[str, ...], dict]:
        """把准备时生成的版本放进请求，供竞争、外改和故障测试分开执行。"""
        scope = dict(slug=slug, section=section, action=action, rerun=rerun)
        prepared = self.prepare(stage, cwd=cwd, **scope)
        data = payload(stage, prepared["version"], section=section, action=action, **changes)
        return arguments(stage, **scope), data

    def submit(self, stage: str, *, code: int = 0, cwd: Path | None = None, **options) -> dict:
        """请求和提交使用相同的工作目录与范围。"""
        args, data = self.request(stage, cwd=cwd, **options)
        return self.command(*args, data=data, code=code, readonly=False, cwd=cwd)

    def through(self, stage: str, slug: str = S) -> dict:
        """从已建文的 created 开始，依序运行至指定阶段。"""
        for current in STAGES[:STAGES.index(stage) + 1]:
            result = self.submit(current, slug=slug)
        return result
