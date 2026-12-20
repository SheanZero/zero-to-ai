---
name: szw-help
description: List writing skills offline and recommend a next step on request. Use when exploring available writing commands, checking planned capabilities, or deciding what to do next.
---

# szw-help

## 何时使用（When to use）

作者询问可用入口、某一步的用法，或希望结合当前专栏推荐下一步。默认只展示静态目录。所有帮助均只读。

## 何时不用（When not to use）

查看全部活动稿、最近完成表或单篇细节用 `/szw-progress`。要执行推荐的操作时，先核实作者意图和目标，再进入对应技能。

## 静态帮助

从宿主本次加载的 `SKILL.md` 绝对路径去掉末尾 `/szw-help/SKILL.md`，得到 `$installed`。保持调用者工作目录，每次调用都代入该路径。缺少同级 `szw_core/` 或所需模板时停止，不借用其他安装。

对话示例中 Claude Code 用 `/szw-help`，Codex 用 `$szw-help`，其他入口同样替换前缀。仅查用法时不定位专栏，不读取配置、暂停记录、索引、指引或稿件。

```sh
python3 -B "$installed/szw_core/cli.py" help
```

按 `commands` 和 `planned` 分开介绍 [10 个可用入口及 16 项规划](references/commands-catalog.md)。作者只问某一项时，查安装副本中相应的 `SKILL.md`，说明适用时机、必要输入和后续步骤。规划项只说明用途，不生成调用命令。可单独请求 `/szw-init` 预览或刷新双指引，也可请 `/szw-discuss` 只追问选题。

作者询问工具切换时，说明可以为每条指令自选工具，按[接续规则](references/commands-catalog.md#跨工具接续)重新取上下文，无需历史会话、开启 `auto` 或工具互调。查证、写稿和审稿可另选自动调用，明确手动时跳过 `handoff`。查看帮助或推荐下一步都不发送材料。要查实际目标和自动开关，走 `szw-config` 的只读流程。

## 按需推荐下一步

仅当作者明确要求结合专栏给出建议时才查询。已有专栏先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败就地停止，不读专栏资料，不回退外层。

核心按需核对文件格式。旧版或无标记的输入直接使用，不因版本追问、补标或迁移。高于 2 时提示升级工具。有歧义或不确定时只暂停相关步骤，结构化列出目标、分歧、选项和后果，等作者答复后继续。

只在返回的 `root` 内查询。选下列一种用法，仅报告结果，不生成交接文件。

```sh
python3 -B "$installed/szw_core/cli.py" help --next
python3 -B "$installed/szw_core/cli.py" help --next --slug 2026-12-sample
```

1. 未指定稿件时，按 `progress active` 的全局排序推荐，即使当前在文章子目录中。返修优先，其次暂停，同级按 `last_touched` 从最早到最近，再按 `slug` 排序。没有活动稿时返回 `slug: null`，建议 `/szw-new-article`。
2. 明确指定时只查该活动稿。保留返回的 `slug`、`title`、`status`、`last_touched`、`changed`、`stale` 和 `next_action`。直接解释核心给出的建议，保留真实节号和重验意图，不按表内旧提示自行推断。
3. 手改或材料过期时先说明原因。已审稿件改变后须重新核对，不能凭旧审核建议交付。暂停稿只提示等待恢复入口。推荐不授权写入或交接，多稿不能据排序猜选。

退出 0 时 stdout 为 JSON。失败只报告 stderr 的原因、目标和处理方式。推荐先检查最近的根和中断现场，再核对选项、索引、元数据与阶段材料。1 表示未建栏或缺专栏标志，3 表示索引缺失或损坏，9 表示参数、安装、格式、定位或内容冲突。11 时停止业务操作，用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查，保留原件和记录。
