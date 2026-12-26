---
name: szw-help
description: Say which writing command fits a request and whether it can be done now, without changing the column. Use when the author asks which command to use (该用哪个命令), whether an article named by title or slug can be polished or reviewed yet (能否润色或审稿), whether a picture can be added (配图), which command finds a topic (找选题用哪个命令), or what is available or planned. Answer such questions through this skill before calling the core directly. Not for direct requests to draft, polish or review an article, or to look for recent topic angles.
---

# szw-help

## 按说法导航

作者用日常说法发问时（问进度、继续写、找选题、润色、配图、审稿），先按本节处理。查稿前按下文定位 `$installed` 并运行 `check`。

1. **先分类。** 运行 `python3 -B "$installed/szw_core/cli.py" help`，按返回的 `intents` 判断说法属于哪一类、现在能不能做。`available` 为 `false` 时说明仍在规划中，不编造命令，不代做。「找选题」不用查稿，先运行 `check`：通过时给出 `/szw-research`，未建栏时指向 `/szw-init`，两种情况都说明只想凭对话理想法可用 `/szw-discuss`。
2. **作者用标题或关键词指稿时，先确认，确认前不写命令。** 先用 `progress active` 查出候选，报出标题和 `slug` 请作者确认。确认前不带该 `slug` 查询，也不为它推荐命令：回复里不写任何写作命令，核心返回的 `next_action` 和带 `<slug>` 占位的通用写法都不写。作者同时问该用哪个命令时，说明确认后再给。零篇时说明没有找到并列出活动稿。只有多篇时例外：列出各篇的标题、状态、`slug` 和已返回的 `next_action`，等作者选择。
3. **核对过才给命令。** 没有用 `progress article` 或 `help --next --slug` 核对过的稿件，不写任何阶段命令，顺带建议下一步也一样；照录 `progress` 查询为各稿返回的 `next_action` 不受本条限制，照录不带 `--slug` 的 `help --next` 为推荐稿返回的 `next_action` 也一样（第 2 条照旧）。要给就先核对，再按[按说法找入口](../szw-help/references/commands-catalog.md#按说法找入口)的对照表和建议规则推出，润色命令的完整写法只来自建议规则表。对照表的常规状态（`statuses`）不是硬性限制，不要说成只有某个状态才能做，原因以该稿的状态和 `next_action` 为准。「继续写」只用 `progress article` 定位，列出多篇时请作者选，不取排序第一的稿件。
4. **停在建议。** 只给建议，不进入写作入口，不运行 `prepare`、`commit`、`handoff`、`new`、`abort`、`scout`，不联网查找。即使作者说的是「继续写」或「润色」，也只说明稿件、状态、原因和可用命令，由作者自己发起。

## 何时使用（When to use）

作者询问可用入口、某一步的用法，或希望结合当前专栏推荐下一步。默认只展示静态目录。所有帮助均只读。

## 何时不用（When not to use）

查看全部活动稿、最近完成表或单篇细节用 `/szw-progress`。要执行推荐的操作时，由作者自己发起对应入口。

## 静态帮助

从宿主本次加载的 `SKILL.md` 绝对路径去掉末尾 `/szw-help/SKILL.md`，得到 `$installed`。保持调用者工作目录，每次调用都代入该路径。缺少同级 `szw_core/` 或所需模板时停止，不借用其他安装。

对话示例中 Claude Code 用 `/szw-help`，Codex 用 `$szw-help`，其他入口同样替换前缀。仅查用法时不定位专栏，不读取配置、暂停记录、索引、指引或稿件。

```sh
python3 -B "$installed/szw_core/cli.py" help
```

按 `commands` 和 `planned` 分开介绍 [10 个可用入口及 16 项规划](references/commands-catalog.md)。作者只问某一项时，查安装副本中相应的 `SKILL.md`，说明适用时机、必要输入和后续步骤。规划项只说明用途，不生成调用命令。可单独请求 `/szw-init` 预览或刷新双指引，也可请 `/szw-discuss` 只追问选题。已建栏时可请 `/szw-research` 做近期选题预研。

作者询问工具切换时，说明可以为每条指令自选工具，按[接续规则](references/commands-catalog.md#跨工具接续)重新取上下文，无需历史会话、开启 `auto` 或工具互调。查证、写稿和审稿可另选自动调用，明确手动时跳过 `handoff`。查看帮助或推荐下一步都不发送材料。要查实际目标和自动开关，走 `szw-config` 的只读流程。

## 按需推荐下一步

仅当作者要求结合专栏给出建议，或按上面的导航规则需要查稿时才查询。已有专栏先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败就地停止，不读专栏资料，不回退外层。

核心按需核对文件格式。旧版或无标记的输入直接使用，不因版本追问、补标或迁移。高于 2 时提示升级工具。有歧义或不确定时只暂停相关步骤，结构化列出目标、分歧、选项和后果，等作者答复后继续。

只在返回的 `root` 内查询。选下列一种用法，仅报告结果，不生成交接文件。

```sh
python3 -B "$installed/szw_core/cli.py" help --next
python3 -B "$installed/szw_core/cli.py" help --next --slug 2026-12-sample
```

1. 未指定稿件时，调用者在 `articles/<slug>/` 或其子目录就推荐该稿，该目录的稿件未登记、已结束或标识无效时退出 9，不改推其他稿件。其他位置按 `progress active` 的全局排序推荐：返修优先，其次暂停，同级按 `last_touched` 从最早到最近，再按 `slug` 排序。没有活动稿时返回 `slug: null`，建议 `/szw-new-article`。结果的 `selected_by` 说明依据，取值见[按说法找入口](references/commands-catalog.md#按说法找入口)。
2. 明确指定时只查该活动稿。保留返回的 `slug`、`title`、`status`、`last_touched`、`changed`、`stale`、`next_action`、`selected_by`，以及导入稿的 `article.original`。直接解释核心给出的建议，保留真实节号和重验意图，不按表内旧提示自行推断。
3. 状态为 `drafting` 表示 04 还没写齐，`next_action` 带第一个待写的节号，写齐前不能审稿。手改或材料过期时先说明原因。已审稿件改变后须重新核对，不能凭旧审核建议交付。暂停稿只提示等待恢复入口。推荐不授权写入或交接，多稿不能据排序猜选。

退出 0 时 stdout 为 JSON。失败只报告 stderr 的原因、目标和处理方式。推荐先检查最近的根和中断现场，再核对选项、索引、元数据与阶段材料。1 表示未建栏或缺专栏标志，3 表示索引缺失或损坏，9 表示参数、安装、格式、定位或内容冲突。11 时停止业务操作，用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查，保留原件和记录。
