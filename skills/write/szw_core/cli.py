#!/usr/bin/env python3
"""专栏命令统一入口。保持调用者的工作目录，从本次安装加载共享代码。"""

from __future__ import annotations

import argparse
from importlib.util import find_spec
import json
from pathlib import Path
import sys

# 扁平导入只允许来自当前安装。缺包时不能让 PYTHONPATH 或旧进程缓存替补同名模块。
if __name__ == "__main__":
    core = Path(__file__).resolve().parent
    sys.path.insert(0, str(core))
    for module in ("common", "actions", "artifacts", "column", "commit", "diagnosis", "drafting",
                   "guides", "handoff", "initialize", "materials", "moves", "outline", "polish", "reading", "rules", "scouting",
                   "sidecars", "storage", "transport", "versions"):
        expected = core / f"{module}.py"
        try:
            spec = find_spec(module) if expected.is_file() and not expected.is_symlink() else None
            if spec and spec.origin and Path(spec.origin).resolve() == expected:
                continue
        except (OSError, ValueError, ImportError):
            pass
        print(f"szw_core/{module}.py 缺失或来源不符，请重新复制完整的同版核心。", file=sys.stderr)
        sys.exit(9)

from common import Problem, find_root, nearest_root
import actions
from column import HANDOFF_STAGES, parse_json
import commit
import guides
import handoff
import initialize
import reading
import scouting
import storage


class Parser(argparse.ArgumentParser):
    """即使调用语法有误，也先报告旧专栏或待恢复的写入，避免回显私有参数。"""

    def error(self, message: str) -> None:
        command = sys.argv[1] if len(sys.argv) > 1 else ""
        if command in ("check", "guides", "config", "new", "progress", "prepare", "abort", "commit",
                       "handoff", "scout"):
            find_root(Path.cwd())
        raise Problem(2 if command == "config" else 9,
                      f"{self.prog} 参数无效，请运行 {self.prog} --help 核对命令和必需字段。")


def arguments() -> argparse.Namespace:
    parser = Parser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="检查新版专栏格式并返回根目录")
    init = commands.add_parser("init", allow_abbrev=False, help="在当前目录建栏")
    init.add_argument("--name", help="专栏名，默认使用目录名")
    init.add_argument("--profile", action="store_true", help="从标准输入读取 JSON 字段，其中 article_types 必填")
    inspect = commands.add_parser("inspect", allow_abbrev=False, help="建栏前只读查看另一个专栏的设置")
    inspect.add_argument("directory", help="另一个专栏的根目录")
    refresh = commands.add_parser("guides", allow_abbrev=False, help="只读预览两份写作指引")
    refresh.add_argument("--only", action="append", help="只改指定文件和区块，可重复")
    refresh.add_argument("--apply", action="store_true", help="从标准输入读取预览版本和逐块确认")
    refresh.add_argument("--force", action="store_true", help="保留全部常规版本和确认检查")
    recover = commands.add_parser("recover", allow_abbrev=False, help="只读检查中断现场")
    recover.add_argument("directory", nargs="?")
    recover.add_argument("--apply", action="store_true", help="执行显式恢复")
    help_command = commands.add_parser("help", allow_abbrev=False, help="离线查看入口和规划")
    help_command.add_argument("--next", action="store_true", help="读取当前专栏进度，给出下一步建议")
    help_command.add_argument("--slug", help="用 --next 查询指定文章")
    progress = commands.add_parser("progress", allow_abbrev=False, help="查询或核对文章进度")
    progress.add_argument("view", nargs="?", choices=("active", "completed", "article", "history", "validate"))
    progress.add_argument("--slug", help="查看指定活动稿的详情，默认进入 article 视图")
    progress.add_argument("--number", action="append", help="只用于 history，取回该序号的写稿快照正文")
    config = commands.add_parser("config", allow_abbrev=False, help="查看、校验、设置或重置专栏配置")
    config.add_argument("operation", nargs="?", choices=("show", "get", "set", "validate", "reset"),
                        default="show")
    config.add_argument("path", nargs="?", help="字段名，子字段用点分隔")
    config.add_argument("value", nargs="?", help="仅 set 需要，平台用逗号分隔，article_types 用 JSON 数组")
    config.add_argument("--expect-tool", action="append", default=[], help="开启自动调用前核对的工具")
    config.add_argument("--expect-model", action="append", default=[], help="开启自动调用前核对的模型")
    new = commands.add_parser("new", allow_abbrev=False, help="新建并登记文章，可转入素材和关联已有系列")
    new.add_argument("--slug", required=True, help="文章标识，小写字母、数字和连字符")
    new.add_argument("--type", dest="article_type", help="本专栏已登记的题材键，只有一个题材时可省略")
    new.add_argument("--title", help="暂定标题，默认从 slug 推断")
    new.add_argument("--platforms", help="用逗号分隔，默认取专栏配置")
    new.add_argument("--from-inbox", help="inbox/pending/ 内的素材名，省略 .md")
    new.add_argument("--from-file", help="作者点名的初稿路径，原件只读，按原字节存入文章目录")
    new.add_argument("--approach", help="导入初稿时必选：from_scratch、keep_stance 或 partial_edit")
    new.add_argument("--scope", action="append", default=[],
                     help="partial_edit 要改的原稿标题，可重复，写作 --scope='标题'")
    new.add_argument("--scope-whole", action="store_true", help="原稿没有标题时，partial_edit 以整篇为范围")
    new.add_argument("--series", help="已有系列目录名")
    abort = commands.add_parser("abort", allow_abbrev=False, help="确认弃稿，从标准输入读取版本、理由和确认")
    abort.add_argument("stage", choices=("discuss",))
    abort.add_argument("--slug", help="与 prepare discuss --action abort 相同的目标稿")
    for command, description in (("prepare", "只读准备阶段材料和操作版本"),
                                 ("handoff", "按原版本调用已授权阶段，仅返回候选，不写入专栏"),
                                 ("commit", "从标准输入读取 JSON，提交阶段结果或重验现有原件")):
        phase = commands.add_parser(command, allow_abbrev=False, help=description)
        transfer = command == "handoff"
        phase.add_argument("stage", choices=HANDOFF_STAGES if transfer else reading.STAGES)
        phase.add_argument("--slug", required=transfer, help="指定活动稿，多篇候选时请明确选择")
        phase.add_argument("--section", help="只写或只改 03 里的一节，例如 S2")
        phase.add_argument("--rerun", action="store_true", help="显式重做，准备、交接与提交须一致")
        if transfer:
            continue
        choices = ("commit", "revalidate", "abort") if command == "prepare" else ("commit", "revalidate")
        phase.add_argument("--action", choices=choices, default="commit",
                           help="选择操作，版本不能互用。重验仅确认并核对磁盘原件")
    scout = commands.add_parser("scout", allow_abbrev=False, help="近期选题预研：计算时间窗，保存和读取记录")
    operations = scout.add_subparsers(dest="operation", required=True)
    span = operations.add_parser("window", allow_abbrev=False, help="只读计算时间窗，核对材料日期并归并同一链接")
    span.add_argument("--as-of", help="截止日，默认为本地今天")
    span.add_argument("--days", help=f"含截止日往前的天数，1 到 {scouting.MAX_DAYS}，默认 {scouting.DEFAULT_DAYS}")
    span.add_argument("--since", help="指定区间的首日，与 --until 成对使用")
    span.add_argument("--until", help="指定区间的末日，不晚于截止日")
    span.add_argument("--item", action="append", default=[],
                      help="一条材料，可重复，写作 --item='<发文日> <事件日> <链接>'，不知道的写 -")
    operations.add_parser("save", allow_abbrev=False, help="作者确认后，从标准输入读取 JSON 并保存一份新记录")
    operations.add_parser("list", allow_abbrev=False, help="只读列出已存的预研记录，不含正文")
    shown = operations.add_parser("show", allow_abbrev=False, help="只读打开一份预研记录")
    shown.add_argument("--name", required=True, help="scout list 列出的记录名")
    argv = sys.argv[1:]
    # 模型位置上的开关是非法值，不能被解析成帮助请求等 CLI 选项。
    if (len(argv) == 4 and argv[:2] == ["config", "set"]
            and argv[2] in (f"stages.{stage}.model" for stage in HANDOFF_STAGES)):
        argv.insert(3, "--")
    return parser.parse_args(argv)


def target(value: str) -> Path:
    """显式目录不得借助链接重定向。macOS 的系统临时目录使用对应物理路径。"""
    if not value.strip():
        raise Problem(1, "目标目录为空，请明确指定已有独立目录。")
    directory = Path(value)
    path = directory.absolute()
    if ".." in directory.parts:
        raise Problem(9, "目标目录含有上级路径，请直接指定实际目录。")
    if sys.platform == "darwin" and path.parts[1:2] in (("tmp",), ("var",)):
        path = Path("/private", *path.parts[1:])
    if any(part.is_symlink() for part in (*reversed(path.parents), path)):
        raise Problem(9, f"{directory} 含有链接，请使用实际目录。")
    if not path.is_dir() or path == path.parent:
        raise Problem(1, f"{directory} 不是可用目录，请指定已经存在的独立目录。")
    return path


def payload(operation: str) -> dict:
    code = 4 if operation.startswith(("abort ", "commit ", "scout ")) else 9
    try:
        data = sys.stdin.buffer.read()
        if not data.strip():
            if operation == "guides":
                raise Problem(10, "双指引缺少版本，请重新运行 guides 预览并确认。")
            if operation.startswith("handoff "):
                return {}
        result = parse_json(data.decode())
    except (ValueError, RecursionError) as exc:
        raise Problem(code, f"{operation} 输入无效，请通过标准输入提供有效 JSON 对象。") from exc
    if not isinstance(result, dict):
        raise Problem(code, f"{operation} 输入类型无效，请提供 JSON 对象。")
    return result


def scout(root: Path, args: argparse.Namespace) -> dict:
    """只有 save 写入。核心不联网，查找由宿主完成。"""
    if args.operation == "save":
        return scouting.save(root, payload("scout save"))
    if args.operation == "list":
        return {"records": scouting.records(root)}
    if args.operation == "show":
        return scouting.show(root, args.name)
    return scouting.window(as_of=args.as_of, days=args.days, since=args.since, until=args.until,
                           items=args.item)


def run(args: argparse.Namespace) -> dict:
    if args.command == "init":
        root = Path.cwd()
        if root == root.parent:
            raise Problem(1, "当前位于文件系统根目录，请先进入要建栏的目录。")
        initialize.validate_target(root)
        return initialize.create(root, args.name, payload("init") if args.profile else {})
    if args.command == "inspect":
        return reading.other_column(target(args.directory), Path.cwd())
    if args.command == "recover":
        root = (target(args.directory) if args.directory is not None
                else nearest_root(Path.cwd()) or Path.cwd())
        return storage.recover(root, apply=args.apply)
    if args.command == "help" and not args.next:
        if args.slug is not None:
            raise Problem(9, "静态帮助不选稿，请用 help --next --slug 指定文章。")
        return reading.catalog()
    cwd = Path.cwd()
    root = find_root(cwd)
    if args.command == "check":
        return {"root": str(root), "format": 2}
    if args.command == "guides":
        return guides.refresh(root, args.only, payload("guides") if args.apply else None)
    if args.command == "help":
        return reading.recommend(root, cwd, args.slug)
    if args.command == "progress":
        return reading.progress(root, cwd, args.view, args.slug, args.number)
    if args.command == "config":
        if len(args.expect_tool) > 1 or len(args.expect_model) > 1:
            raise Problem(2, "请重新核对阶段目标，--expect-tool 和 --expect-model 只能各给一次。")
        expected = (args.expect_tool[0] if args.expect_tool else None,
                    args.expect_model[0] if args.expect_model else None)
        return actions.config(root, args.operation, args.path, args.value, expected=expected)
    if args.command == "scout":
        return scout(root, args)
    if args.command == "new":
        return actions.new(root, args.slug, args.article_type, title=args.title,
                           platforms=args.platforms, source=args.from_inbox, series=args.series,
                           draft=args.from_file, approach=args.approach, scope=args.scope,
                           whole=args.scope_whole, cwd=cwd)
    if args.command == "abort":
        return actions.abort(root, cwd, args.slug, payload("abort discuss"))
    if args.command == "handoff":
        return handoff.execute(root, cwd, args.stage, args.slug, payload(f"handoff {args.stage}"),
                               section=args.section, rerun=args.rerun)
    if args.command == "commit":
        return commit.submit(root, cwd, args.stage, args.slug, payload(f"commit {args.stage}"),
                             action=args.action, section=args.section, rerun=args.rerun)
    if args.command == "prepare":
        return reading.prepare(root, cwd, args.stage, args.slug, action=args.action,
                               section=args.section, rerun=args.rerun)
    raise Problem(9, "未知命令，请运行 --help 检查入口。")


def main() -> int:
    try:
        args = arguments()
        print(json.dumps(run(args), ensure_ascii=False, indent=2))
        return 0
    except Problem as exc:
        print(str(exc), file=sys.stderr)
        return exc.code
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(f"专栏命令读取目标或模板失败（{type(exc).__name__}），请检查权限和安装。", file=sys.stderr)
        return 9


if __name__ == "__main__":
    sys.exit(main())
