"""R08 的导航用例和对话验收专栏。只经安装副本的 CLI 建栏和写稿，专栏只放在 /tmp。

供其他测试模块复用的接口：
- advise(intent, detail, section)：建议规则的唯一实现。intent 取 continue、polish 或 review，detail 是
  progress article 或 help --next --slug 的 JSON，section 是作者点名的节，返回一行建议，原件失配时返回 RESTORE。
  已写的节只有 progress article 给出，点名润色一节时要用它。
- SITUATIONS：V06 的情形清单，另加一项 04 过期而无手改，用来区分 stale 条件。
  每项的 expected(intent) 给出应得的建议，不依赖 advise。
- NavigationCase.situations()：在同一份合成专栏里逐项造出上述情形，返回 (情形, detail) 列表。
  换一种规则实现时对该列表重算即可，detail 是纯数据，不必重新建稿。
- dialogue(run)：建立对话验收用的两篇稿件，run(*args, data=None) 须在专栏根执行 CLI 并返回 JSON。

命令行用法，目标目录可以已有 .claude/skills：
python3 -B tests/writing/r08_flow.py --installed <.claude/skills 绝对路径> --target <空专栏目录>
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys
from typing import NamedTuple

from flow import FAILED, FILES, SECTIONS, STAGES, payload
from r07_flow import DRAFT, ORIGINAL, STATE, ImportCase

RESTORE = "请先还原导入原件"
STEPS = ("created", "brief_done", "research_done", "outline_done", "draft_done")
WRITABLE = (*STEPS, "drafting", "review_failed", "review_passed")
CURRENT = dict(zip(WRITABLE, (*STAGES, "write", "write", "review")))


def advise(intent: str, detail: dict, section: str | None = None) -> str:
    """依次核对原件、润色条件和点名的节，其余原样转述 next_action。"""
    original = detail.get("article", {}).get("original")
    if original and not original["intact"]:
        return RESTORE
    if (intent == "polish" and detail["status"] in ("draft_done", "review_passed")
            and not detail["changed"] and set(detail["stale"]) <= {"review"}):
        return f"/szw-write {detail['slug']} --mode polish"
    written = detail.get("artifacts", {}).get("sections_written") or []
    if (intent == "polish" and detail["status"] == "drafting" and section in written
            and not detail["changed"] and set(detail["stale"]) <= {"review"}):
        return f"/szw-write {detail['slug']} {section} --mode polish"
    return detail["next_action"]


class NavigationCase(ImportCase):
    """按状态造稿。暂停和已发布没有入口，直接改合成专栏的两处状态记录。"""

    def reach(self, status: str, slug: str, *, imported: bool = False) -> None:
        if status == "drafting":
            self.reach("outline_done", slug, imported=imported)
            self.submit("write", slug, content=SECTIONS["S1"], partial=True)
            return
        title = f"稿件 {slug}"
        if imported:
            self.bring(self.write(f"{slug}.md", DRAFT + slug.encode()), slug=slug, title=title)
        else:
            self.new(slug=slug, title=title)
        before = {"paused": "draft_done", "published": "review_passed"}.get(status, status)
        for stage in STAGES[:STEPS.index(before) if before in STEPS else 4]:
            self.submit(stage, slug)
        if before == "review_failed":
            self.submit("review", slug, content=FAILED, verdict="review_failed", style_candidates=[])
        if before == "review_passed":
            self.submit("review", slug)
        if status != before:
            self.mark(slug, before, status)

    def mark(self, slug: str, before: str, status: str) -> None:
        pause = f"\npaused_from: {before}" if status == "paused" else ""
        self.swap(f"articles/{slug}/ARTICLE.md", f"\nstatus: {before}\n", f"\nstatus: {status}{pause}\n")
        self.swap(STATE, f"| {slug} | {before} |", f"| {slug} | {status} |")

    def swap(self, name: str, old: str, new: str) -> None:
        path = self.root / name
        text = path.read_bytes().decode()
        self.assertEqual(text.count(old), 1, (name, old))
        path.write_bytes(text.replace(old, new).encode())

    def file(self, slug: str, stage: str) -> Path:
        return self.folder(slug) / FILES[stage]

    def edit(self, slug: str, stage: str) -> None:
        path = self.file(slug, stage)
        path.write_bytes(path.read_bytes() + "\n作者手改。\n".encode())

    def expire(self, slug: str) -> None:
        """没有手改但 04 已标为过期。正常提交会同时退回状态，这里直接改元数据。"""
        self.swap(f"articles/{slug}/ARTICLE.md", "\nstale: []\n", '\nstale: ["write"]\n')

    def repair(self, slug: str) -> None:
        version = self.prepare("write", slug, "--section", "S2")["version"]
        self.run_cli("commit", "write", "--slug", slug, "--section", "S2",
                     data=payload("write", version, section="S2"))

    def damage(self, slug: str) -> None:
        path = self.folder(slug) / ORIGINAL
        path.write_bytes(path.read_bytes() + b"x")

    def restore(self, slug: str) -> None:
        path = self.folder(slug) / ORIGINAL
        path.write_bytes(path.read_bytes().removesuffix(b"x"))

    def detail(self, slug: str) -> dict:
        return self.run_cli("progress", "article", "--slug", slug, readonly=True)

    def situations(self) -> list[tuple[Situation, dict]]:
        """逐项造稿后读取。同一专栏内各稿互不影响。"""
        result = []
        for item in SITUATIONS:
            self.reach(item.start, item.slug, imported=item.imported)
            if item.change:
                item.change(self, item.slug)
            result.append((item, self.detail(item.slug)))
        return result


class Situation(NamedTuple):
    """polish 是问润色时的建议，other 是问继续写和审稿时的建议，{slug} 待替换。section 是作者点名要润色的节。"""

    slug: str
    start: str
    polish: str
    other: str
    change: Callable[[NavigationCase, str], None] | None = None
    imported: bool = False
    section: str | None = None

    def expected(self, intent: str) -> str:
        return (self.polish if intent == "polish" else self.other).format(slug=self.slug)


POLISH = "/szw-write {slug} --mode polish"
REVIEW = "/szw-review {slug}"
REPAIR = "/szw-write {slug} S2 --mode polish"
WAITING, WRITTEN = "/szw-write {slug} S2", "/szw-write {slug} S1 --mode polish"
RECHECK = "prepare {stage} --slug {{slug}} --action revalidate"
EDITED = {stage: RECHECK.format(stage=stage) for stage in ("research", "write")}
FINAL = "{slug} 待作者确认终稿（交付入口计划中）"
PAUSED = "{slug} 请先恢复暂停稿（恢复入口计划中）"
PUBLISHED = "{slug} 等待完结（完结入口计划中）"

SITUATIONS = (
    Situation("created", "created", "/szw-discuss {slug}", "/szw-discuss {slug}"),
    Situation("brief-done", "brief_done", "/szw-research {slug}", "/szw-research {slug}"),
    Situation("research-done", "research_done", "/szw-outline {slug}", "/szw-outline {slug}"),
    Situation("outline-done", "outline_done", "/szw-write {slug}", "/szw-write {slug}"),
    Situation("drafting", "drafting", WAITING, WAITING),
    Situation("drafting-named", "drafting", WRITTEN, WAITING, section="S1"),
    Situation("drafting-unwritten", "drafting", WAITING, WAITING, section="S2"),
    Situation("drafting-edited", "drafting", EDITED["write"], EDITED["write"],
              lambda case, slug: case.edit(slug, "write"), section="S1"),
    Situation("draft-done", "draft_done", POLISH, REVIEW),
    Situation("review-failed", "review_failed", REPAIR, REPAIR),
    Situation("review-passed", "review_passed", POLISH, FINAL),
    Situation("paused", "paused", PAUSED, PAUSED),
    Situation("published", "published", PUBLISHED, PUBLISHED),
    Situation("draft-edited", "draft_done", EDITED["write"], EDITED["write"],
              lambda case, slug: case.edit(slug, "write")),
    Situation("research-edited", "draft_done", EDITED["research"], EDITED["research"],
              lambda case, slug: case.edit(slug, "research")),
    Situation("passed-draft-edited", "review_passed", EDITED["write"], EDITED["write"],
              lambda case, slug: case.edit(slug, "write")),
    Situation("draft-expired", "draft_done", "/szw-write {slug}", "/szw-write {slug}", NavigationCase.expire),
    Situation("repaired", "review_failed", POLISH, REVIEW, NavigationCase.repair),
    Situation("passed-review-lost", "review_passed", REVIEW, REVIEW,
              lambda case, slug: case.file(slug, "review").unlink()),
    Situation("failed-review-lost", "review_failed", REVIEW, REVIEW,
              lambda case, slug: case.file(slug, "review").unlink()),
    Situation("original-damaged", "draft_done", RESTORE, RESTORE, NavigationCase.damage, True),
    Situation("original-restored", "draft_done", POLISH, REVIEW,
              lambda case, slug: (case.damage(slug), case.restore(slug)), True),
)


COLUMN = {
    "article_types": [{"key": "field-notes", "label": "实践记录",
                       "note": "写明时间、条件和实际结果，再给出可照做的步骤。"}],
    "vision": "记下亲手做过的小事，让读者少走弯路。",
    "positioning": "从一次真实经历写起，说明当时的条件、结果和还没弄清的地方。",
    "primary": "准备第一次尝试的读者",
}
VISIT_BRIEF = """## Thesis
第一次预约社区木工房，带齐预约短信、证件和写好尺寸的图纸，当天就能开工。

## Reader Payoff
第一次去的读者出门前能照着清单收拾好东西，不用中途折返。

## Promise
读完就知道哪三样必须带，哪些可以留在家里。

## Supporting Claims
- 入口会核对预约短信和证件。
- 工作人员按图纸上的尺寸分配工具，没有图纸要先在现场补画。
- 木料和护目镜由木工房提供，第一次去不用自己带。

## Evidence Needed
作者到访当天的记录，以及木工房门口须知的照片。

## Out of Scope
不比较各家木工房的价格，也不教具体的木工做法。
"""
VISIT_RESEARCH = """## §1 Evidence Cards
### C1 — 入口核对
- **Claim C1**: 入口会核对预约短信和证件。
- **Evidence Available**: 作者 11 月 14 日的到访记录写着，前台先看预约短信，再核对证件姓名。
- **Source**: 作者的到访记录 | 进门一段 | 2026-11-14 | unknown | 2026-12-10 | author
- **Counter Evidence**: 只有这一次到访，换一天可能不同。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C2 — 图纸
- **Claim C2**: 工作人员按图纸上的尺寸分配工具，没有图纸要先在现场补画。
- **Evidence Available**: 同一份记录写着，邻桌没带图纸，在现场补画了二十分钟才领到工具。
- **Source**: 作者的到访记录 | 领工具一段 | 2026-11-14 | unknown | 2026-12-10 | author
- **Counter Evidence**: 未找到。只看过这一份记录。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C3 — 现场提供的物品
- **Claim C3**: 木料和护目镜由木工房提供，第一次去不用自己带。
- **Evidence Available**: 木工房门口的须知列出护目镜和练习木料由现场提供，作者拍了照片。
- **Source**: 木工房门口须知的照片 | 现场提供物品一栏 | 2026-11-14 | unknown | 2026-12-10 | original
- **Counter Evidence**: 未找到。看过整张须知。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L

## §2 Recommended Action
- **High-Risk Claims**: _（无）_
- **Verdict**: passed
"""
VISIT_OUTLINE = """## §1 Thesis Map
### Supporting
#### S1 · C1
进门靠短信和证件。
#### S2 · C2
开工靠图纸。
#### S3 · C3
木料和护目镜可以留在家里。

## §2 Section Slices
### §1. 进门要看的两样
- **Core claim**：C1
- **Evidence**：02 C1 的到访记录。
- **Reader question**：进门要看什么？
- **Source**：C1 | 作者的到访记录 | 进门一段
- **Counterargument**：只有一次到访，换一天可能不同。
- **Reader payoff**：出门前备好短信和证件。
### §2. 图纸要写清尺寸
- **Core claim**：C2
- **Evidence**：02 C2 的现场记录。
- **Reader question**：图纸要画到什么程度？
- **Source**：C2 | 作者的到访记录 | 领工具一段
- **Counterargument**：只看过这一份记录。
- **Reader payoff**：把尺寸写全，免得现场补画。
### §3. 不用带的东西
- **Core claim**：C3
- **Evidence**：02 C3 的门口须知。
- **Reader question**：哪些不用带？
- **Source**：C3 | 木工房门口须知的照片 | 现场提供物品一栏
- **Counterargument**：须知以后可能更换。
- **Reader payoff**：把木料和护目镜留在家里。
"""
VISIT_DRAFT = """# 第一次预约要带什么

上个月我第一次预约社区木工房，出门前翻了三遍包。真正用上的只有三样东西。

## §1. 进门要看的两样
前台先看预约短信，再核对证件上的姓名。短信最好提前截图，地下一层信号不好。

## §2. 图纸要写清尺寸
工作人员按图纸上的长宽厚分配工具。邻桌没带图纸，在现场补画了二十分钟才领到锯子。图纸不必画得好看，把尺寸和单位写全就行。

## §3. 不用带的东西
木料和护目镜由木工房提供，门口的须知写得很清楚。第一次去，带上短信、证件和图纸就够了。
"""
CACHE_BRIEF = """## Thesis
同一个项目第二次构建更快，可能与缓存有关，做过缓存复测才能下结论。

## Reader Payoff
读者看到构建变快时，会先记下缓存状态，再判断原因。

## Promise
开头交代两次用时，结尾给出一套能照做的复测步骤。

## Supporting Claims
- 第一次构建用了九秒，第二次用了五秒。
- 第一次构建没有命中缓存，第二次命中了缓存。
- 复测时只改变缓存状态，两次用时才可以比较。

## Evidence Needed
两次构建的日志，以及当时有没有并行任务。

## Out of Scope
不比较不同构建工具的速度。
"""
CACHE_RESEARCH = """## §1 Evidence Cards
### C1 — 两次用时
- **Claim C1**: 第一次构建用了九秒，第二次用了五秒。
- **Evidence Available**: 作者 12 月 10 日的构建日志记录首次九秒，第二次五秒。
- **Source**: 作者的构建日志 | 用时两行 | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 未找到。看过两次运行的全部日志。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C2 — 缓存状态
- **Claim C2**: 第一次构建没有命中缓存，第二次命中了缓存。
- **Evidence Available**: 同一份日志先显示缓存未命中，后显示缓存命中。
- **Source**: 作者的构建日志 | 缓存两行 | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 未找到。看过两次运行的全部日志。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C3 — 复测条件
- **Claim C3**: 复测时只改变缓存状态，两次用时才可以比较。
- **Evidence Available**: 日志没有写明当时是否有并行任务，因此无法排除缓存以外的原因。
- **Source**: 作者的构建日志 | 全文 | 2026-12-10 | unknown | 2026-12-10 | author
- **Counter Evidence**: 没有做过复测，其他条件的影响还不清楚。
- **Confidence**: medium
- **Conflict**: none
- **Risk**: M

## §2 Recommended Action
- **High-Risk Claims**: _（无）_
- **Verdict**: passed
"""
CACHE_OUTLINE = """## §1 Thesis Map
### Supporting
#### S1 · C1
先交代两次用时。
#### S2 · C1 + C2
再对照缓存状态。
#### S3 · C3
最后说明怎样复测。

## §2 Section Slices
### §1. 两次构建的用时
- **Core claim**：C1
- **Evidence**：02 C1 的构建日志。
- **Reader question**：两次差了多少？
- **Source**：C1 | 作者的构建日志 | 用时两行
- **Counterargument**：只有两次记录。
- **Reader payoff**：知道差值从哪两行来。
### §2. 缓存状态的变化
- **Core claim**：C1 + C2
- **Evidence**：02 C1 和 C2 的构建日志。
- **Reader question**：两次的条件一样吗？
- **Source**：C1 | 作者的构建日志 | 用时两行
- **Source**：C2 | 作者的构建日志 | 缓存两行
- **Counterargument**：并行任务也可能影响用时。
- **Reader payoff**：先核对缓存状态。
### §3. 怎样复测
- **Core claim**：C3
- **Evidence**：02 C3 列出的未知条件。
- **Reader question**：怎样复测才可比？
- **Source**：C3 | 作者的构建日志 | 全文
- **Counterargument**：还没有做过复测。
- **Reader payoff**：照着固定条件重测。
"""
CACHE_CLAIM = "省下的四秒全部来自缓存。"
CACHE_DRAFT = f"""# 缓存复测

同一个项目连着构建两次，第二次快了不少。我想弄清楚快在哪里。

## §1. 两次构建的用时
第一次构建用了九秒，第二次用了五秒，相差四秒。

## §2. 缓存状态的变化
日志显示，第一次没有命中缓存，第二次命中了缓存。{CACHE_CLAIM}

## §3. 怎样复测
先关掉其他任务，清空缓存构建一次，再保留缓存构建一次。每次都记下用时和缓存是否命中，各做三遍再比较。
"""
CACHE_REVIEW = f"""## §1 Phase 1 — Skeptical Review
### HIGH issues
#### I1 · HIGH · `claim` · `S2`
原句「{CACHE_CLAIM}」把同时出现的两件事写成了因果。
02 的 C1 和 C2 只记录了用时和缓存状态，C3 说明当时可能还有并行任务。
建议改为「第二次命中了缓存，用时少了四秒，原因还要复测。」

## §2 Notes
- **Verdict**: review_failed
"""


class Article(NamedTuple):
    slug: str
    title: str
    texts: dict[str, str]
    passed: bool = True


VISIT = Article("2026-12-visit", "第一次预约要带什么",
                dict(zip(STAGES, (VISIT_BRIEF, VISIT_RESEARCH, VISIT_OUTLINE, VISIT_DRAFT))))
CACHE = Article("2026-12-cache", "缓存复测",
                dict(zip(STAGES, (CACHE_BRIEF, CACHE_RESEARCH, CACHE_OUTLINE, CACHE_DRAFT, CACHE_REVIEW))),
                passed=False)


def _request(article: Article, stage: str) -> dict:
    fields = {
        "discuss": {"confirmed": True},
        "research": {"verdict": "passed", "high_risk_claims": []},
        "outline": {"confirmed": True, "verdict": "passed"},
        "write": {"mode": "draft", "diff_summary": f"完成《{article.title}》初稿"},
        "review": {"verdict": "review_passed" if article.passed else "review_failed"},
    }[stage]
    return {"content": article.texts[stage], **fields}


def dialogue(run: Callable[..., dict]) -> list[dict]:
    """两篇都经正常的准备和提交写成。返回 progress active 中的摘要，按其排序。"""
    run("init", "--name", "动手记", "--profile", data=COLUMN)
    for article in (VISIT, CACHE):
        run("new", "--slug", article.slug, "--type", "field-notes", "--title", article.title)
        for stage in article.texts:
            version = run("prepare", stage, "--slug", article.slug)["version"]
            run("commit", stage, "--slug", article.slug, data={"version": version, **_request(article, stage)})
    return [{key: row[key] for key in ("slug", "title", "status", "next_action")}
            for row in run("progress", "active")["articles"]]


def _runner(installed: Path, target: Path) -> Callable[..., dict]:
    def run(*args: str, data: dict | None = None) -> dict:
        source = b"" if data is None else json.dumps(data, ensure_ascii=False).encode()
        result = subprocess.run([sys.executable, "-B", installed / "szw_core/cli.py", *args], cwd=target,
                                input=source, capture_output=True, timeout=30)
        if result.returncode:
            raise RuntimeError(f"{' '.join(args)} 退出 {result.returncode}：{result.stderr.decode().strip()}")
        return json.loads(result.stdout)
    return run


def main() -> int:
    parser = argparse.ArgumentParser(description="在已有的空目录建立对话验收用的合成专栏")
    parser.add_argument("--installed", type=Path, required=True, help="已安装套件的 .claude/skills 绝对路径")
    parser.add_argument("--target", type=Path, required=True, help="/tmp 下已存在的空专栏目录")
    args = parser.parse_args()
    target = args.target.resolve()
    if not args.installed.is_absolute() or not (args.installed / "szw_core/cli.py").is_file():
        parser.error("--installed 须为含 szw_core/cli.py 的绝对路径")
    if not target.is_dir() or Path("/tmp").resolve() not in target.parents:
        parser.error("--target 须为 /tmp 下已存在的目录")
    try:
        articles = dialogue(_runner(args.installed, target))
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps({"root": str(target), "articles": articles}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
