---
name: szw-init
description: Initialize a writing column or independently preview and refresh its CLAUDE.md and AGENTS.md. Use when starting a column or updating writing instructions while preserving author edits.
---

# szw-init

## 何时使用（When to use）

- 新建专栏时使用作者明确指定的已有独立目录，允许其中有个人笔记。
- 已有专栏可单独预览或刷新 `CLAUDE.md` 和 `AGENTS.md`，包括只改部分区块。直接进入下方「独立刷新双指引」，跳过建栏访谈和 `init`。

## 何时不用（When not to use）

- 已有专栏查看进度用 `/szw-progress`，创建文章用 `/szw-new-article`，修改配置用 `/szw-config`。
- 旧版、未知格式或嵌套专栏不得就地重建。另选独立目录。不要自行补写标志、配置或覆盖原件。

## 开始前

从宿主本次加载的 `SKILL.md` 绝对路径去掉末尾 `/szw-init/SKILL.md`，得到 `$installed`。保持调用者工作目录，每次调用都代入该路径。缺少同级 `szw_core/` 或所需模板时停止，不借用其他安装。

用作者本次指定的目录、定位和编辑要求建栏，不依赖历史会话。建栏前不读取专栏资料，不扫描、自动收录、移动或重写作者原稿。已有笔记可由作者直接提供节选。

对已有专栏的任何读取，先在专栏中运行 `python3 -B "$installed/szw_core/cli.py" check`。它检查最近的 `.zero/FORMAT` 是否为 `2` 加 LF，并检查配置文件类型。失败就地停止，不回退外层，不读取配置、暂停记录、索引、指引或原稿。新建由 `init` 直接检查指定目标及祖先，不能把 `check` 未通过当作允许重建的依据。

核心按需核对文件格式。旧版或无标记的输入直接使用，不因版本追问、补标或迁移。高于 2 时提示升级工具。有歧义或不确定时只暂停相关步骤，结构化列出目标、分歧、选项和后果，等作者答复后继续。新输出遵循[受管文件版本](./templates/README.md#受管文件版本)约定。

## 新建专栏

按需逐项向作者确认，已说明的内容直接复用。

1. 专栏要回答什么问题？读者能带走什么？
2. 主要读者和次要读者是谁？
3. 行业分析、程序员建议、产品分析和技术文章各占多少？
4. 用中文、英文还是中英混排？哪些术语需要固定写法？
5. 哪些主题不写？论点需要什么证据？希望保留哪些表达习惯？

按[模板说明](./templates/README.md)展示[专栏定位](./templates/COLUMN.md)、[写作规则](./templates/EDITORIAL_CONTEXT.md)和[选题计划](./templates/ROADMAP.md)，未定内容向作者说明默认值。[示例编辑决定](./templates/adrs/)须逐条确认。取消或定位未定时不落盘。

说明查证、写稿、审稿均为 `current/default/false`，默认手动。作者可为每条指令自选工具，无需互调或更改配置。建栏不收集凭据，`--profile` 不接受阶段授权。需要自动调用时，在建栏完成并通过 `check` 后，另按 [模板说明](./templates/README.md#定位字段)用 `szw-config` 逐阶段确认目标和范围。

### 确认后一次建栏

`$target` 是作者指定的目录，不能省略。将确认后的字段通过标准输入传入。示例中的文字和决定编号均须按本次确认替换。

```sh
python3 -B "$installed/szw_core/cli.py" init "$target" --name "工程记录" --profile <<'JSON'
{
  "vision": "让读者能复现一次工程决策。",
  "positioning": "围绕一次真实取舍，说明约束、证据与适用范围。",
  "primary": "一线开发者",
  "writing_lang": "zh",
  "decisions": ["0002"]
}
JSON
```

接受全部默认值时可省略 `--profile` 及输入，省略 `--name` 时用目录名。成功后按 JSON 报告 `root`、`format`、`created` 和 `decisions`。两份指引、[索引](./templates/STATE.md)、[配置](./templates/szw-config.json)、[忽略规则](./templates/.gitignore)和全部资料同次写入。已有未标记指引和忽略文件只在原文末尾追加。已有受管标记、同名专栏资料、链接或文件类型冲突则整次停止。

成功报告 `## COLUMN INIT COMPLETE`、专栏位置、定位、采纳的编辑决定和保留原件，建议用 `/szw-new-article` 创建第一篇文章。失败报告 `## COLUMN INIT BLOCKED`、目标、原因及处理方式，不提交 Git 变更。

## 独立刷新双指引

先在原工作目录运行 `python3 -B "$installed/szw_core/cli.py" check`。通过后仅检查指引和摘要，不扫描原稿或其他设置。

Claude Code 对话用 `/szw-help`，Codex 用 `$szw-help`。刷新只影响选中的指引块及其摘要，不改索引里的 `next_action`、工具偏好或授权，也不外发稿件。

```sh
python3 -B "$installed/szw_core/cli.py" guides
```

按[模板规则](./templates/guides.md)，分文件列出 `changes`。逐块展示选中项的 `diff`，说明哪些区块保持原样。手改块、缺可信摘要的差异块和待删除的废弃块须逐块确认。区外内容及未选块保留位置与原始字节。任一文件标记损坏、重复、错配或嵌套都会阻止整次更新。只预览或取消时不运行写入命令，报告 `预览完成，未写入`。

默认选中全部区块。要保留部分手改或废弃块，用 `--only` 选定要更新的区块，重新预览。每个区块单独给出 `文件名:区块名`，选项可重复。

```sh
python3 -B "$installed/szw_core/cli.py" guides --only CLAUDE.md:red-lines --only AGENTS.md:red-lines
```

### 确认后应用

请作者核对本次差异。`required` 中的每个标识都要单独取得明确同意，不能直接把列表当作授权。任一项不接受时停止或调整选区重新预览。即使 `--force` 也不跳过确认。未获同意不得覆盖手改内容或删除废弃块。

仅在同意后，原样传回该次 `version`、相同选区及已确认的 `confirm` 数组。无须单独确认的区块用空数组。下面示例假设上述选区只有第一项需要逐块确认，实际版本与列表按本次授权填写。

```sh
python3 -B "$installed/szw_core/cli.py" guides --only CLAUDE.md:red-lines --only AGENTS.md:red-lines --apply <<'JSON'
{"version":"替换为预览返回的版本","confirm":["CLAUDE.md:red-lines"]}
JSON
```

两份指引和相应摘要作为一次写入处理。成功时从 stdout 的 JSON 核对 `updated` 和 `changes`，其中 `selected` 为 `false` 的区块原样保留。报告 `双指引刷新完成` 及各文件的实际更新。

## 失败和中断

退出 0 在 stdout 返回 JSON，失败仅在 stderr 提示。先核对根与未恢复记录，再看输入和目标。1 表示未建栏、缺专栏标志或目录不可用，2 表示已有新版专栏，9 表示格式、输入、目标、标记、选区或逐块确认冲突。刷新先检查可用选区和标记，再核对版本和确认。10 表示建栏内容变化或刷新版本缺失、过期。两份文件、摘要、模板、选区或候选有变均须重新预览确认，不得补签。11 表示写入、锁或恢复异常。

普通失败会尝试回滚。中断或回滚受阻时保留现场，停止业务读写。先用实际专栏根 `$target` 只读检查，建栏中断且格式标志缺失时也可核验本工具的建栏记录。只有确认记录匹配该目录、了解 `action` 且 `conflicts` 为空，才按作者要求显式恢复。

```sh
python3 -B "$installed/szw_core/cli.py" recover "$target"
python3 -B "$installed/szw_core/cli.py" recover "$target" --apply
```

`rollback` 撤销未提交的写入，`cleanup` 只清理已提交操作的记录。`pending` 为 `false` 时无需继续恢复。凭据缺失、损坏或有冲突时保留现场和新改动，核对报告指明的路径，不能直接删除恢复记录。恢复后从头检查，刷新须重新预览。
