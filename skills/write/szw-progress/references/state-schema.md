# 进度表和只读结果

读取前按[进度入口](../SKILL.md)执行 `check`。`.zero/STATE.md` 采用 UTF-8。新生成的索引首行为 `<!-- szw-format: 2 -->`，旧版和无标记索引可直接使用。表结构以[建栏模板](../../szw-init/templates/STATE.md)为准。每个 `slug` 对应一篇 [ARTICLE.md](../../szw-new-article/references/article-md-schema.md)。以下示例展示结构，日期与稿件仅供说明。

## 两张必需表

```markdown
## Active Articles

| Slug | Status | Last touched | Next action |
|---|---|---|---|
| 2026-12-sample | brief_done | 2026-12-16 | /szw-research 2026-12-sample |

## Recently Completed

| Slug | Completed at | Disposition | Platforms |
|---|---|---|---|
| 2026-12-other | 2026-12-15 | archived | - |
```

- 两个二级标题各有且只有一个，表头名称及列顺序固定。每行有首尾竖线、四列。分隔行每格至少三条短横线，可带对齐冒号。行必须连续，表尾说明用空行隔开。空表保留表头和分隔行，无占位行。代码围栏、引用和缩进示例不算正式记录。
- 两表内和跨表均不得重复 `slug`。日期是有效的 `YYYY-MM-DD`。`Next action` 是写入时的提示，核心写入含实际 `slug` 的单行文本，查询按当前状态和内容重新判断。
- 建文把新活动行插在表首。阶段提交只在最新索引中替换目标行，保留旁稿。终态转移移除活动行、在最近完成表首插入记录并保留最近 10 条。`Column Status` 中已有的标准计数行随建文或终态转移更新，其他说明文字不作选稿依据。

## 10 个活动态与 2 个终态

| 活动态 | 当前材料有效时的下一步 |
|---|---|
| `created` | `/szw-discuss <slug>` |
| `brief_done` | `/szw-research <slug>` |
| `research_done` | `/szw-outline <slug>` |
| `outline_done` | `/szw-write <slug>`。还没有 04、03 又缺[必填字段](../../szw-outline/references/outline-schema.md)的旧稿为 `/szw-outline <slug>`，先补齐再起稿。 |
| `drafting` | 04 还缺节，`/szw-write <slug> S2`，节号是按 03 的先后第一个待写的节。写齐后自动进入 `draft_done`。 |
| `draft_done` | `/szw-review <slug>` |
| `review_failed` | 返修。若有效报告中首个能定位到节的 HIGH 指向 S2，用 `/szw-write <slug> S2 --mode polish`。没有具体节号时不猜节。 |
| `review_passed` | 待作者确认终稿，交付入口在规划中。 |
| `published` | 已准备本地平台稿，完结入口在规划中。 |
| `paused` | 先恢复暂停稿，恢复写作入口在规划中。 |

- 正常完结为 `completed`，文章留在原目录，`Disposition` 记录 `published`，`Platforms` 为用英文逗号分隔的目标平台。此处的 `published` 与活动稿状态同名，含义由列名区分。
- 讨论确认弃稿后为 `archived`，文章移到 `articles/archived/<slug>/`，`Disposition` 为 `archived`，`Platforms` 为 `-`。两种终态均不可继续写作。
- 暂停记录 `.zero/.continue-here` 可为 JSON 对象或逐行的 `key: value`。须唯一确定 `slug` 与 `paused_from`，原状态限 `created` 至两种审稿态这八种。索引及文章状态均须为 `paused`，元数据中如有 `paused_from` 必须相符。记录损坏或冲突即停止，不能跳过或改选。
- 文章目录、元数据和索引须一致，包括最近完成表对应的终态。未登记的活动稿会被报告。查询不会修复、移动或删除任何稿件。

## 进度 JSON

`progress active` 返回 `active_count`、`articles` 和 `global_recommendation`。全局推荐等于排序后的首条摘要，空表时为 `null`，不带 `selected_by`。

`help --next` 带 `--slug` 时查指定稿件。不带时，调用者在 `articles/<slug>/` 或其子目录就选该稿，目录对应的稿件未登记、已结束或标识无效时退出 9，不改推其他稿件，否则复用全局推荐。结果始终带 `selected_by`，取值为 `slug`、`directory` 或 `ranking`，含义见[按说法找入口](../../szw-help/references/commands-catalog.md#按说法找入口)。空表返回 `{"slug":null,"next_action":"/szw-new-article","selected_by":"ranking"}`。

```json
{
  "slug": "2026-12-sample",
  "title": "缓存复测",
  "status": "brief_done",
  "last_touched": "2026-12-16",
  "changed": {},
  "stale": [],
  "next_action": "/szw-research 2026-12-sample"
}
```

- `changed` 按阶段名列出 `file`、`old` 和 `new`，分别为文件名、记录摘要和当前摘要。缺失的摘要为 `null`。`stale` 是动态核对所得的过期阶段名数组。上游手改可能使下游过期，即使索引状态尚未改变。优先解释 `next_action` 提示的重验或补做操作。
- `progress article` 直接返回单篇摘要和 `article`、`artifacts`。`article` 含基本元数据，不含全部内部记录。`artifacts` 的 `files` 只含阶段正文，省去版本行。其他字段为 `claims`、`research_claims`、`research_sources`、`outline`、`draft`、`sections_written`、`sections_missing`、`issues`、`repair_section`、`errors`。`research_sources` 按 C 编号列出 02 的出处。`outline` 按 S 编号给出标题、主张、读者问题、出处、反例、读者收获、图位和原稿标题对应，缺的字段为空值，见[大纲格式](../../szw-outline/references/outline-schema.md)。`sections_written` 和 `sections_missing` 按 03 的先后列出已写和待写的节号，没有有效的 03 或 04 已过期时都为空值。详情不返回 05 报告全文，手改或过期的 05 不提供返修指令。旧材料的解析诊断仅供核对。`article.approach` 为起草方式。导入稿另有 `article.original`，含 `path`、`source`、`sha256` 和 `intact`，不含正文。以标题为范围的局部修改稿还有 `article.bridges`，列出作者确认过的衔接改动，没有时为空数组。`article.original.intact` 为 `false` 表示原件与导入时不一致，须请作者还原。由 `--slug` 或目录选出的 `help --next` 对导入稿也返回这一项，按排序选出的结果和列表视图不核对。
- `progress completed` 返回 `completed_count` 和 `articles`。各记录使用 `slug`、`completed_at`、`disposition`、`platforms`，其中 `platforms` 是表格字符串。保持表内顺序。
- `progress history` 列出一篇活动稿的写稿快照，选稿规则与单篇详情相同。返回 `slug`、`count`、`missing` 和 `snapshots`，每份含序号 `number`、方式 `mode`、范围 `target`、时间 `when` 和摘要 `summary`。`mode` 除 `draft`、`polish`、`both` 外，`manual` 是作者手改经重验后留存的全文，`kept` 是整篇替换前留存的旧稿。查证留下的 `research-` 快照不列入。`missing` 是索引里有记录而文件已不在的序号，常见于换机器后没有带上历史。
- `progress history --number 3` 只返回 `slug` 和 `snapshot`，后者另有正文 `content`，不含格式行和说明注释。序号只接受一个正整数。序号无效或不存在、快照损坏、序号重复，以及用于其他视图时退出 9。查询不改动文件，取回的正文要经普通写稿提交才会成为 04。
- `progress validate` 成功返回 `valid: true`、`active_count` 和 `completed_count`。表结构损坏用退出码 3。跨文件冲突、未核验的文件变化、导入原件失配或有效材料解析错误用 9。原件失配不能靠重验解决。仅有已登记的下游过期时验证可成功，须另看活动稿建议。
