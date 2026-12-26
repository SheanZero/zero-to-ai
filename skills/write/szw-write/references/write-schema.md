# 04-draft.md、写稿请求与历史快照

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 交接与本地复核

手动执行时跳过本节。仅在作者另行授权自动调用时遵守[交接前检查](../../szw-config/references/config-schema.md#交接前检查)。不能确定目标、材料公开性或隔离条件时留在本地。

[按请求执行写稿](../SKILL.md#执行写稿)时，`handoff write --slug <slug>` 的标准输入为 `{"version":"<version>"}`，可另加 `mode`，写作 `{"version":"<version>","mode":"polish"}`，取 `draft`、`polish` 或 `both`。省略 `mode` 时，所选范围的正文齐全且有效为 `polish`，否则为 `draft`。单节只看该节，全文要 03 的每一节都有，过期稿不算。正文不齐全却指定 `polish` 时退出 9。查证和审稿的交接不接受 `mode`。若准备指定了 `--section S2` 或 `--rerun`，交接和提交都带相同参数。还没有 04，或 04 还没写到 S2 时，也可以只交接 S2。外部只返回 `{"content":"…"}`。全文须符合 03 的全部节号，单节只能是[指定节的完整标题与正文](section-naming.md#全文与单节)。

写稿交接发送题材说明、主旨、01 的承诺和读者收获、本次写稿方式、所选节的提纲、对应的主张、证据和诊断、已确认风格、必要的现稿和返修意见。导入原稿、衔接改动、保留的节和快照不发送。

以前已开启写稿自动调用的专栏，升级后第一次交接前先告诉作者，新增的内容有承诺、读者收获和写稿方式，作者不同意就手动写稿。

局部修改的导入稿有节没有发送时，结果另带 `local_sections`，全文候选只含所发的节。在本地写好列出的节，补齐后才能提交全文。还没有 04 而 03 缺必填字段时，准备、交接和提交都退出 9，先用 `/szw-outline <slug>` 补齐。

原宿主复核后确定修改范围、`mode` 和 `diff_summary`，按[先展示，同意后保存](drafting.md#先展示同意后保存)请作者看过再提交。这些字段、`sections_changed`、状态、确认以及历史快照都不能由外部回答指定。重验只检查整篇原件，全程不交接。

## 标准输入

`commit write` 接收一个 JSON 对象。用对应 `prepare write` 返回的 `version` 替换占位。根目录、稿件、阶段、动作、范围或实际依赖变动时，重新准备并核对原文。用全文版本提交单节或跨节使用版本都会失败。

**全文**的两次命令都省去 `--section`。以下示例假设 03 恰好包含 S1 和 S2。

```json
{
  "version": "<version>",
  "mode": "both",
  "content": "# 两次构建\n\n## §1. 计时\n首次构建用了九秒。\n\n## §2. 对照\n第二次用了五秒。\n",
  "diff_summary": "比较两次构建记录",
  "sections_changed": ["S1", "S2"]
}
```

**还没写齐的全文**同样省去 `--section`，加 `partial: true`。`content` 含标题、引子和已写好的节，至少一节。保存后状态为 `drafting`。

```json
{
  "version": "<version>",
  "mode": "both",
  "content": "# 两次构建\n\n两次构建的用时不同，先看记录。\n\n## §1. 计时\n首次构建用了九秒。\n",
  "diff_summary": "写好第一节",
  "partial": true
}
```

**单节**的两次命令都加 `--section S2`。只传[完整的这一节](section-naming.md)。04 已有 S2 时原位替换，还没有时按 03 的先后插入。保留原文件版本行及目标节外的字节，未标记的稿件也不补标。写齐最后一节后自动进入 `draft_done`。

```json
{
  "version": "<version>",
  "mode": "draft",
  "content": "## §2. 对照\n第二次构建命中了缓存，用时五秒。仅凭两次记录还无法确定原因。\n",
  "diff_summary": "写好第二节，说明缓存状态",
  "sections_changed": ["S2"]
}
```

**局部修改的导入稿**照抄保留的段落。作者确认过[衔接改动](drafting.md#衔接改动)后，正文写成新句，同时用 `bridges` 声明。下例的原稿见[标题下移](section-naming.md#局部修改稿的标题)。

```json
{
  "version": "<version>",
  "mode": "both",
  "content": "上周重跑了两次构建。\n\n## §1. 计时\n### 构建记录\n#### 计时\n首次用了九秒。\n\n## §2. 对照\n#### 对照\n先清空缓存，再固定并行数，最后计时。\n\n## §3. 复测\n#### 复测\n照上面的三步再跑一次。\n",
  "diff_summary": "改写对照一节，调整一处衔接",
  "bridges": [{"before": "照上面的两步再跑一次。", "after": "照上面的三步再跑一次。"}],
  "confirmed": true
}
```

- 普通提交必填 `version`、`mode`、非空 Markdown `content` 和非空单行 `diff_summary`。`mode` 只取 `draft`、`both`、`polish`。未解决的 `SOURCE_NEEDED` 会阻止保存。
- `sections_changed` 可省略。提供时填不重复的有效节号数组。单节建议只写目标节号。范围由实际命令决定。全文输出 `section=null`，单节返回对应 S 编号。
- 通常省略 `advance_status_to`，核心自行处理状态。若显式指定，只允许在 `outline_done` 时指定 `draft_done`。非法值退出 4，其他状态显式推进退出 6。普通返修不传这个字段。
- `partial` 只接受 `true`，只用于普通的全文提交，与 `--section` 或 `advance_status_to` 同用时退出 4。不带它的全文缺节时退出 9。状态为 `outline_done` 或 `drafting` 时才能保存缺节的稿件，写齐过的稿件退出 9。
- `bridges` 是数组，每项只含 `before` 和 `after`，两者都是单行文字，类型、键或换行不符时退出 4。提交时整份替换旧记录，空数组撤回全部，都须带 `confirmed: true`，缺确认退出 9。省略时沿用 `ARTICLE.md` 的记录。原句找不到或出现多次、两条原句重叠、新句改变标题或围栏、正文与声明不符时退出 9。只用于以标题为范围的局部修改稿。

**重验**只处理整篇磁盘原文。两端均用 `--action revalidate`，作者确认保留后只交下列字段。不能回传替代正文，也不接受 `partial`。手改含衔接改动时可以加上 `bridges`。

```json
{"version":"<version>","confirmed":true}
```

**润色**的请求字段与普通提交相同，`mode` 写 `polish`。写法要求见[润色规则](polish.md)。下例只润色 S2。

```json
{
  "version": "<version>",
  "mode": "polish",
  "content": "## §2. 对照\n第二次构建命中缓存，用时 5 秒。仅凭两次记录还无法确定原因。\n",
  "diff_summary": "删去一处多余的助词",
  "sections_changed": ["S2"]
}
```

## 润色的返回

`mode` 为 `polish` 的普通提交在结果里多一个 `check`。它含 `baseline`（`draft` 或 `original`）和 `numbers`、`links`、`quotes`、`code` 四组，每组有 `removed` 和 `added` 两个数组。有增减仍然保存，退出 0。没有可对照的旧文字、正文没有变化或其他方式时 `check` 为空值。比对口径和向作者说明的方式见[保存之后](polish.md#保存之后)。

## 写入与历史

有实质变化时，普通提交同时保存 `articles/<slug>/04-draft.md`、更新 `ARTICLE.md` 和 `.zero/STATE.md` 的目标行，并在 `.zero/writing-history/<slug>/` 下生成快照和更新 `INDEX.md`。同文重放不产生新快照。

另有两种快照由核心补存。`manual` 是作者手改经重验后的全文，只因上游变化而重验、正文没变时不存。`kept` 是整篇替换之前的旧稿，已有相同的全文快照时不存，所以一次整篇提交可能生成两份快照。单节提交不补存。

快照名示例为 `02-polish-S2-2026-12-16T14-20.md`。从现有最大序号继续，范围是 `full` 或 S 编号。元信息注释后保存提交完成时的全文或目标节，正文中不写运行日志。

```md
<!-- szw-format: 2 -->
<!--
mode: polish
target: S2
timestamp: 2026-12-16T14-20
sections_changed: S2
diff_summary: 补充缓存状态并限制因果推断
-->

## §2. 对照
第二次构建命中了缓存，用时五秒。仅凭两次记录还无法确定原因。
```

`context.history` 返回 `count`、序号最大的 `latest` 文件名和 `index` 原文。历史索引记录时间、模式、范围、修改节号和摘要，较新的记录排在前面。审稿按最近一次写稿提交的快照比较手改，跳过 `manual` 和 `kept`。查看和取回用 `progress history`，见[恢复旧稿](drafting.md#恢复旧稿)。序号重复、索引冲突时保留现场，核对后再操作。
