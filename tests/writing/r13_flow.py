"""R13 的逐节写稿用例和对话验收专栏。沿用 flow 的合成专栏和正文，只经安装副本的 CLI 写入，专栏只建在 /tmp。

对话验收用真实时钟。目标目录可以已有 .claude/skills，每例各用一个目录：
python3 -B tests/writing/r13_flow.py --case V20 --installed <.claude/skills 绝对路径> --target <空专栏目录>
按夹具写到 stages 里的最后一份，状态见 ready。输出 JSON 的 prompts 是依次发给宿主的原话，new_session_at 起另开会话。
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
import json
from pathlib import Path
import subprocess
import sys

from flow import DRAFT, FILES, HISTORY, OUTLINE, REPAIR, S, SECTIONS, PipelineCase, arguments
from output_fixture import stamped
from r08_flow import _runner
from r09_flow import COLUMNS

HEAD = "# 两次构建\n\n先说清楚两次运行差在哪里。\n\n"
S1, S2, S3 = SECTIONS["S1"], SECTIONS["S2"], SECTIONS["S3"]
ONE = HEAD + S1
FOURTH = """### §4. 记录
- **Reader question**：记录里要写哪几项？
- **Core claim**：C1
- **Source**：C1 | 作者的构建记录 | 用时两行
- **Counterargument**：项目不同，要记的条件也不同。
- **Reader payoff**：照着列出自己的记录表。
"""
S4 = "## §4. 记录\n写下用时和缓存状态。\n"


class DraftCase(PipelineCase):
    """已有有效的 01–03。拒绝和只读命令由 command 比较全树，诊断留在 self.message。"""

    message = ""

    def setUp(self) -> None:
        super().setUp()
        self.through("outline")

    def check(self, result: subprocess.CompletedProcess, code: int) -> dict:
        self.message = result.stderr.decode()
        return super().check(result, code)

    def save(self, content: str, *, code: int = 0, words: tuple[str, ...] = (), **options) -> dict:
        """准备并提交写稿，拒绝时核对诊断里的关键词。"""
        section = options.pop("section", None)
        version = self.prepare("write", section=section)["version"]
        result = self.command(*arguments("write", section=section), code=code, readonly=False, data={
            "version": version, "content": content, "mode": "draft", "diff_summary": "写一段", **options})
        self.expect(*words)
        return result

    def expect(self, *words: str) -> None:
        for word in words:
            self.assertIn(word, self.message)

    def refuse_prepare(self, *words: str, stage: str = "write", **scope) -> None:
        self.command(*arguments(stage, prepare=True, **scope), code=9)
        self.expect(*words)

    def recheck(self, content: str, *, code: int = 0, words: tuple[str, ...] = (), **changes) -> dict:
        """把正文当作手改写进 04 再重验，拒绝后还原。"""
        path = self.article / FILES["write"]
        saved = path.read_bytes()
        path.write_bytes(stamped(content).encode())
        result = self.submit("write", action="revalidate", code=code, **changes)
        self.expect(*words)
        if code:
            path.write_bytes(saved)
        return result

    def issue(self, stage: str) -> str:
        """准备被拒时拿不到版本，直接用核心算出有效版本，证明提交自己也拦。"""
        code = (f"import sys; sys.path.insert(0, {str(self.cli.parent)!r}); from pathlib import Path; import versions; "
                f"print(versions.issue(Path({str(self.root)!r}), {S!r}, {stage!r}))")
        return subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, check=True).stdout.strip()

    def draft(self) -> str:
        """磁盘上的 04 正文，去掉格式行。"""
        text = (self.article / FILES["write"]).read_bytes().decode()
        self.assertTrue(text.startswith(stamped("")))
        return text[len(stamped("")):]

    def detail(self) -> dict:
        return self.command("progress", "article", "--slug", S)

    def meta(self) -> dict:
        """直接解析磁盘元数据，不经过核心。"""
        fields = {}
        for line in (self.article / "ARTICLE.md").read_bytes().decode().split("---\n")[1].splitlines():
            key, _, value = line.partition(": ")
            fields[key] = json.loads(value) if value[:1] in ('"', "[", "{") or value == "null" else value
        return fields

    def snapshots(self) -> dict[str, str]:
        """写作历史里的快照正文，键为去掉时间的文件名。"""
        folder = self.root / HISTORY
        return {path.name[:-len("-2026-12-16T09-13.md")]: path.read_bytes().decode().split("-->\n\n", 1)[1]
                for path in sorted(folder.glob("[0-9]*.md"))} if folder.exists() else {}


# 局部修改用的原稿。有文首、空标题、围栏里的标题、行尾空格和两个同名的「示例」。
LEAD = "开头一句，还没有标题。\n出门前要想清楚带哪三样。\n"
ORIGINAL = LEAD + """
# 办证记
旧的开场。  

## 背景
旧的背景。
```md
## 围栏里的标题
```
##
空标题下面的一句。
## 带什么
先带材料。
### 材料
旧的申请表。

## 费用
都不清楚。
## 示例
甲。

## 感受
上面说的三样东西都带了。
## 示例
乙。
"""
SCOPE = ("材料", "费用")


def fields(number: int, title: str, *originals: str) -> str:
    """一节大纲。全是保留标题的节只写 Original。"""
    body = "" if all(name.endswith("| keep") for name in originals) else (
        "- **Reader question**：要带什么？\n- **Core claim**：C1\n- **Source**：C1 | 作者的构建记录 | 用时两行\n"
        "- **Counterargument**：只有一次记录。\n- **Reader payoff**：出门前备齐。\n")
    return f"### §{number}. {title}\n" + "".join(f"- **Original**：{name}\n" for name in originals) + body


MAPPED = "".join((fields(1, "开场", "办证记 | keep", "背景 | keep"), fields(2, "要带的材料", "带什么 | keep", "材料 | edit"),
                  fields(3, "要花多少", "费用 | edit"), fields(4, "其余", "示例 | keep", "感受 | keep", "示例 | keep")))
# 改写后的文字，键为节号。S2 里「材料」紧跟在保留的「带什么」之后。
EDITED = {"S2": "##### 只带两份\n申请表和确认单。\n\n", "S3": "不用花钱。\n"}


class PartialCase(DraftCase):
    """以标题为范围的局部修改稿，01–03 已确认，还没有 04。"""

    TEXT, SCOPE, MAPPED, APPROACH = ORIGINAL, SCOPE, MAPPED, "partial_edit"

    def options(self) -> tuple[str, ...]:
        return tuple(f"--scope={title}" for title in self.SCOPE)

    def command(self, *args: str, **options) -> dict:
        if args[0] == "new":
            source = self.base / "旧稿.md"
            source.write_bytes(self.TEXT.encode())
            args = (*args, "--from-file", str(source), "--approach", self.APPROACH, *self.options())
        return super().command(*args, **options)

    def setUp(self) -> None:
        PipelineCase.setUp(self)
        self.submit("discuss")
        self.submit("research")
        self.submit("outline", content=self.MAPPED)

    def tearDown(self) -> None:
        self.assertEqual((self.article / "00-original.md").read_bytes(), self.TEXT.encode())

    def given(self) -> dict:
        return self.prepare("write")["artifacts"]["original_draft"]

    def composed(self, edited: dict[str, str] = EDITED) -> dict[str, str]:
        """照作者的做法拼出 04：保留段照抄 original_draft，要改的换成新文字。文首的键为空串。"""
        given = self.given()
        outline = self.detail()["artifacts"]["outline"]
        result = {"": given["preface"]}
        for sid, parts in given["sections"].items():
            texts, replaced = [], False
            for part in parts:
                if part["mark"] == "keep":
                    texts.append(part["text"])
                elif not replaced:
                    texts.append(edited[sid])
                    replaced = True
            result[sid] = f"## §{sid[1:]}. {outline[sid]['title']}\n" + "".join(texts)
        return result

    def whole(self, **changes: str) -> str:
        return "".join({**self.composed(), **changes}.values())


FIXTURES = Path(__file__).with_name("fixtures") / "r13"
# 各阶段随正文提交的字段，对话专栏只用没有高风险主张的 02。
REQUESTS = {"discuss": {"confirmed": True}, "research": {"verdict": "passed", "high_risk_claims": []},
            "outline": {"confirmed": True, "verdict": "passed"}, "write": {"mode": "draft", "diff_summary": "首稿"}}


def text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def dialogue() -> dict:
    return json.loads(text("dialogue.json"))


def build(case: dict, run: Callable[..., dict], target: Path) -> dict:
    """想法稿的素材经 inbox 转文，导入稿直接点名初稿。stages 里的每一份都走正常的准备和提交。"""
    name, profile = COLUMNS[case["column"]]
    run("init", "--name", name, "--profile", data=profile)
    article = case["article"]
    slug, original = article["slug"], article["original"]
    if original:
        source = ("--from-file", str(FIXTURES / original["file"]), "--approach", original["approach"],
                  *(f"--scope={title}" for title in original["scope"]))
    else:
        (target / f"inbox/pending/{slug}.md").write_text(text(article["material"]), encoding="utf-8")
        source = ("--from-inbox", slug)
    run("new", "--slug", slug, "--title", article["title"], *source)
    for stage, file in case["stages"].items():
        version = run("prepare", stage, "--slug", slug)["version"]
        run("commit", stage, "--slug", slug, data={"version": version, "content": text(file), **REQUESTS[stage]})
    prompts = [f"{text(name)}\n{turn}" if name else turn for name, turn in zip(case["materials"], case["turns"])]
    return {**case, "prompts": prompts}


def main() -> int:
    cases = {case["id"]: case for case in dialogue()["cases"]}
    parser = argparse.ArgumentParser(description="在已有的空目录建立 R13 和 R14 对话验收用的合成专栏")
    parser.add_argument("--case", choices=tuple(cases), required=True)
    parser.add_argument("--installed", type=Path, required=True, help="已安装套件的 .claude/skills 绝对路径")
    parser.add_argument("--target", type=Path, required=True, help="/tmp 下已存在的空专栏目录")
    args = parser.parse_args()
    target = args.target.resolve()
    if not args.installed.is_absolute() or not (args.installed / "szw_core/cli.py").is_file():
        parser.error("--installed 须为含 szw_core/cli.py 的绝对路径")
    if not target.is_dir() or Path("/tmp").resolve() not in target.parents:
        parser.error("--target 须为 /tmp 下已存在的目录")
    try:
        result = build(cases[args.case], _runner(args.installed, target), target)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(json.dumps({"root": str(target), **result}, ensure_ascii=False, indent=2))
    return 0


__all__ = ["DRAFT", "DraftCase", "FILES", "FOURTH", "HEAD", "ONE", "OUTLINE", "REPAIR", "S", "S1", "S2", "S3", "S4",
           "SECTIONS", "arguments", "stamped", "EDITED", "LEAD", "MAPPED", "ORIGINAL", "PartialCase", "SCOPE", "fields"]


if __name__ == "__main__":
    sys.exit(main())
