---
name: szw-write
description: Draft or polish a full article or one existing section from a confirmed outline. Use when writing a first draft, revising prose, addressing review feedback, or revalidating manual edits.
---

# szw-write

## 何时使用（When to use）

`/szw-write <slug>` 用于起稿、重写或润色全文。`/szw-write <slug> S2 --mode polish` 表示只润色已有 S2，也可按审稿意见返修。

## 何时不用（When not to use）

没有有效的 01、02、03 时不能起稿或润色。按最早缺失或过期的一步回到讨论、查证或大纲。改主旨先用 `/szw-discuss <slug>`。改章节安排先用 `/szw-outline <slug>`。只想审稿用 `/szw-review <slug>`。

## 只读准备

保持调用者工作目录，`$installed` 是本技能和同版 `szw_core` 的共同安装目录绝对路径。先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败立即停止，不读配置、暂停记录、索引或稿件，不回退外层。旧版另建专栏。

只使用返回的 `root` 内经核心检查的专栏材料。不读本机设置，不跟随稿件里的路径。将 `$slug` 设为指定的文章标识。未指定时，准备命令省去 `--slug "$slug"`，依次按当前文章目录、唯一有效暂停记录、唯一候选定位。无效目标不改选，多稿有歧义时列出标题、状态、标识与下一步，等作者选择。暂停稿先恢复，恢复入口尚在规划。

```sh
python3 -B "$installed/szw_core/cli.py" prepare write --slug "$slug"
```

核对 `slug`、`article`、`status`，保留 `version`。先报告 `changed` 的文件及新旧摘要、`stale` 和 `artifacts.errors`。过期稿只能对照。显式重做时在准备和提交两端都加 `--rerun`。准备、只看建议或取消都不写文件。

核对本次 `stage`、`action`、`section` 和 `rerun`。换专栏、换工具接续或改变操作范围，都要重新检查和准备，依据新上下文核实内容。仅通过核心更新阶段稿、`ARTICLE.md` 和 `.zero/STATE.md`。

**在准备时就选定范围。** 只写 S2 时用下列命令代替全文准备。分节仅适用于已有且有效的 04。可在目标节内重新起草。没有全文时先完成整稿，过期时先核对并重验或重写全文。

```sh
python3 -B "$installed/szw_core/cli.py" prepare write --slug "$slug" --section S2
```

## 写稿和返修

1. 用 `artifacts.files` 中的 `discuss`、`research`、`outline` 核实主旨、证据、风险和每节完成标准。按 `artifacts.outline` 的顺序与编号，对照 `artifacts.draft` 的现稿。读取 `context.editorial_context`、`context.decisions`、`context.glossary` 和 `context.writing_lang`。保护原稿中的作者表达。
2. 风格偏好只取 `context.confirmed_style`。为空时不推断偏好。不读整份风格档案，不从历史、审稿候选或频次推导生效规则。作者明确确认的用词、句式、节奏、标点和禁用表达才纳入正文。
3. 有效审稿的返修意见见 `context.feedback`。按 `artifacts.issues` 的位置核对原句。`artifacts.repair_section` 提示首个可定位的 HIGH。不要把旧审核或待确认的偏好当作指令。若返修涉及其他节，说明影响，未授权时不扩大范围。
4. 选 `draft` 起草、`polish` 润色、`both` 先写后润色。`context.mode_recommendation` 在无稿时建议 `both`，已有稿时建议 `polish`。按作者要求选择。对话中的 `--mode polish` 在 CLI 中是 JSON 字段 `mode`。
5. 起草时每节给出判断、证据和行动，对照大纲逐项自检。高风险项用查证报告中更稳妥的说法。润色时删去空话、重复过渡和无依据的强调，保留必要的不确定性、术语和作者语气。缺证就停下来说明哪条主张需查证。

例如把“缓存命中省了四秒”改成“第二次构建命中了缓存，用时五秒。仅凭两次记录还无法确定原因。”这样保留观测结果，也交代了推断边界。

## 保存 `articles/<slug>/04-draft.md`

按[章节约定](references/section-naming.md)准备全文或带标题的单节。用本次 `version`、`content`、`mode`、单行 `diff_summary` 及可选的 `sections_changed` 组成[写稿请求](references/write-schema.md)。用准备返回的 `slug`，只选下列与准备范围相同的一条，通过标准输入传入 JSON。

全文提交用

```sh
python3 -B "$installed/szw_core/cli.py" commit write --slug "$slug"
```

只提交 S2 时用

```sh
python3 -B "$installed/szw_core/cli.py" commit write --slug "$slug" --section S2
```

- 有手改时不能覆盖。若保留原稿，在准备和提交两端使用 `--action revalidate`，不加 `--section` 或 `--rerun`。复核整篇手改原文、证据和节号，取得明确确认。只交 `version`、`confirmed: true`。重验不重写正文或新增快照。
- 按 `slug`、`section`、`written`、`status`、`stale` 和 `next_action` 汇报，更改一节也要说明。04 实质变化后进入 `draft_done`，已审稿同样退回该状态。旧 05 留存并过期，须用 `/szw-review <slug>` 复审。相同提交不重复记历史。

## 出错时

退出 0 时从 stdout 取 JSON。失败仅在 stderr 提示。先检查专栏和未恢复现场，再核对输入、版本和当前写入条件。1 未建栏或旧版，3 索引或配置值异常，4 请求或配置格式错误，5 缺证或单节替换失败，6 当前状态不允许显式推进，9 定位、结构、确认或状态冲突。按提示核实后再操作。

10 表示版本缺失、过期或范围不符。重新准备，刷新上下文、比对差异，重新取得本次所需的确认，不给旧结果补版本。11 表示锁、写入或恢复异常。停止写入，用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查。有冲突保留现场，仅在核实无冲突并获同意后加 `--apply` 显式恢复。
