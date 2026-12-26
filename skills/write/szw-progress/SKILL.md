---
name: szw-progress
description: Check where each article stands, which one needs rework and what comes next, read-only. Use when the author asks how far their drafts have got (进度), what drafts exist, which piece failed review, what to do next to continue from last time (继续写), recent completions or changed drafts, to validate the index, or to choose an article to revisit. Not for direct requests to draft, polish or review an article.
---

# szw-progress

## 按说法导航

作者用日常说法发问时（问进度、继续写、找选题、润色、配图、审稿），先按本节处理。查稿前按下文定位 `$installed` 并运行 `check`。

1. **先分类。** 运行 `python3 -B "$installed/szw_core/cli.py" help`，按返回的 `intents` 判断说法属于哪一类、现在能不能做。`available` 为 `false` 时说明仍在规划中，不编造命令，不代做。「找选题」不用查稿，先运行 `check`：通过时给出 `/szw-research`，未建栏时指向 `/szw-init`，两种情况都说明只想凭对话理想法可用 `/szw-discuss`。
2. **作者用标题或关键词指稿时，先确认，确认前不写命令。** 先用 `progress active` 查出候选，报出标题和 `slug` 请作者确认。确认前不带该 `slug` 查询，也不为它推荐命令：回复里不写任何写作命令，核心返回的 `next_action` 和带 `<slug>` 占位的通用写法都不写。作者同时问该用哪个命令时，说明确认后再给。零篇时说明没有找到并列出活动稿。只有多篇时例外：列出各篇的标题、状态、`slug` 和已返回的 `next_action`，等作者选择。
3. **核对过才给命令。** 没有用 `progress article` 或 `help --next --slug` 核对过的稿件，不写任何阶段命令，顺带建议下一步也一样；照录 `progress` 查询为各稿返回的 `next_action` 不受本条限制，照录不带 `--slug` 的 `help --next` 为推荐稿返回的 `next_action` 也一样（第 2 条照旧）。要给就先核对，再按[按说法找入口](../szw-help/references/commands-catalog.md#按说法找入口)的对照表和建议规则推出，润色命令的完整写法只来自建议规则表。对照表的常规状态（`statuses`）不是硬性限制，不要说成只有某个状态才能做，原因以该稿的状态和 `next_action` 为准。「继续写」只用 `progress article` 定位，列出多篇时请作者选，不取排序第一的稿件。
4. **停在建议。** 只给建议，不进入写作入口，不运行 `prepare`、`commit`、`handoff`、`new`、`abort`、`scout`，不联网查找。即使作者说的是「继续写」或「润色」，也只说明稿件、状态、原因和可用命令，由作者自己发起。

## 何时使用（When to use）

查看活动稿与优先顺序、单篇状态、手改或过期材料、最近完结与弃稿记录，或检查索引。所有视图只读，不能修改文章、补写摘要或自动修复。

## 何时不用（When not to use）

只查可用能力或某个命令的用法用 `/szw-help`。建文用 `/szw-new-article`。要写作时由作者自己发起对应阶段入口。暂停与恢复写作仍在规划中。

## 读取专栏前

从宿主本次加载的 `SKILL.md` 绝对路径去掉末尾 `/szw-progress/SKILL.md`，得到 `$installed`。保持调用者工作目录，每次调用都代入该路径。缺少同级 `szw_core/` 或所需模板时停止，不借用其他安装。

读取或写入专栏前，先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败（退出码非 0）就停下，不读专栏资料，不回退外层，不就地建栏，告诉作者需要先建栏并指向 `szw-init`。旧版或嵌套目录另选独立目录。

核心按需核对文件格式。旧版或无标记的输入直接使用，不因版本追问、补标或迁移。高于 2 时提示升级工具。有歧义或不确定时只暂停相关步骤，结构化列出目标、分歧、选项和后果，等作者答复后继续。

## 选择视图

检查通过后仅用核心对返回的 `root` 查询。按需求选择一条命令，不手工读取索引或本机配置。

```sh
python3 -B "$installed/szw_core/cli.py" progress active
python3 -B "$installed/szw_core/cli.py" progress article --slug 2026-12-sample
python3 -B "$installed/szw_core/cli.py" progress completed
python3 -B "$installed/szw_core/cli.py" progress history --slug 2026-12-sample
python3 -B "$installed/szw_core/cli.py" progress validate
```

- `progress` 默认列出 `active`，`progress --slug 2026-12-sample` 等同指定稿件的 `article`。`active`、`completed` 和 `validate` 不接受 `--slug`。
- 查看单篇可用 `progress article` 让核心定位。顺序为显式 `slug`、当前 `articles/<slug>/` 目录或其子目录、唯一有效的 `.zero/.continue-here` 暂停指向、唯一活动稿。明确目标无效时停止。不确定时列出候选标题、状态、标识和带标识的下一步，等作者选择。
- `progress history` 列出一篇活动稿的写稿快照，选稿规则与 `progress article` 相同。加 `--number 3` 取回该序号的正文。两者都只读。作者想恢复旧稿时，说明由 `/szw-write` 展示差异，经作者同意后走普通写稿提交。
- 按关键词找文章时只用结果帮助作者筛选，不能靠时间、标题相似或排序猜写。暂停稿只提示须先恢复，已结束文章请查最近完成表。

## 呈现进度

依据[索引与结果说明](references/state-schema.md)，只报告本次查询的结果，不依赖历史会话，不生成交接文件。无需回显整篇草稿或无关材料。

1. 活动稿按返回顺序列出 `slug`、标题、状态、最近触碰日期和 `next_action`。`global_recommendation` 优先返修，其次暂停，同级按最早触碰日期和 `slug` 排序。空表可建议 `/szw-new-article`。排序只用于建议，不构成写入授权。
2. 单篇详情说明 `changed` 中的文件与旧新摘要，区分手改和 `stale` 中的过期材料。已有手改需按对应阶段重验，旧稿可对照，不沿用失效的审稿结论。缺有效 01–03 不能起稿或润色。`drafting` 表示 04 还没写齐，按 `artifacts.sections_written` 和 `artifacts.sections_missing` 说明已写和待写的节，`next_action` 指向第一个待写的节，写齐前不能审稿。返修使用实际节号，例如 `/szw-write 2026-12-sample S2 --mode polish`。导入稿的 `article.original.intact` 为 `false` 时，告诉作者原件 `00-original.md` 与导入时不一致，请其还原原始字节，否则下一步的准备会停下。
3. 最近完成表区分正常完结和弃稿。验证成功报告活动与完成数量，不能据此断言所有阶段均可继续或稿件可交付。

## 失败处理

退出 0 时 stdout 为 JSON，失败时只看 stderr。先核对根与中断记录，再检查视图、目标、索引及文章记录，按视图核对阶段稿。不要将错误当作空专栏或改选另一篇。

- 1 表示未建栏或缺专栏标志。3 表示索引缺失、不可读或表结构损坏。
- 9 表示安装、格式、参数、定位、路径、暂停记录、元数据或阶段材料冲突。`validate` 发现尚未核验的文件变化也会退出 9。按提示核对原件，必要时用对应阶段准备重验。导入原件 `00-original.md` 失配也退出 9，只能请作者还原，不能靠重验解决。
- 11 表示未完成写入等异常。停止业务操作，用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查，保留原件和现场。有冲突不恢复，无冲突也须另获同意后再显式恢复。
