# 04-draft.md、写稿请求与历史快照

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 交接与本地复核

手动执行时跳过本节。仅在作者另行授权自动调用时遵守[交接前检查](../../szw-config/references/config-schema.md#交接前检查)。不能确定目标、材料公开性或隔离条件时留在本地。

[按请求执行写稿](../SKILL.md#执行写稿)时，`handoff write --slug <slug>` 的标准输入仅为 `{"version":"<version>"}`。若准备指定了 `--section S2` 或 `--rerun`，交接和提交都带相同参数。外部只返回 `{"content":"…"}`。全文须符合 03 的全部节号，单节只能是[指定节的完整标题与正文](section-naming.md#全文与单节)。

局部修改的导入稿有节没有发送时，结果另带 `local_sections`，全文候选只含所发的节。在本地写好列出的节，补齐后才能提交全文。还没有 04 而 03 缺必填字段时，准备、交接和提交都退出 9，先用 `/szw-outline <slug>` 补齐。

原宿主复核后确定修改范围、`mode` 和 `diff_summary`。这些字段、`sections_changed`、状态、确认以及历史快照都不能由外部回答指定。重验只检查整篇原件，全程不交接。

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

**单节**的两次命令都加 `--section S2`。只传[完整的这一节](section-naming.md)。保留原文件版本行及目标节外的字节，未标记的稿件也不补标。

```json
{
  "version": "<version>",
  "mode": "polish",
  "content": "## §2. 对照\n第二次构建命中了缓存，用时五秒。仅凭两次记录还无法确定原因。\n",
  "diff_summary": "补充缓存状态并限制因果推断",
  "sections_changed": ["S2"]
}
```

- 普通提交必填 `version`、`mode`、非空 Markdown `content` 和非空单行 `diff_summary`。`mode` 只取 `draft`、`both`、`polish`。未解决的 `SOURCE_NEEDED` 会阻止保存。
- `sections_changed` 可省略。提供时填不重复的有效节号数组。单节建议只写目标节号。范围由实际命令决定。全文输出 `section=null`，单节返回对应 S 编号。
- 通常省略 `advance_status_to`，核心自行处理状态。若显式指定，只允许在 `outline_done` 时指定 `draft_done`。非法值退出 4，其他状态显式推进退出 6。普通返修不传这个字段。

**重验**只处理整篇磁盘原文。两端均用 `--action revalidate`，作者确认保留后只交下列字段。不能回传替代正文。

```json
{"version":"<version>","confirmed":true}
```

## 写入与历史

有实质变化时，普通提交同时保存 `articles/<slug>/04-draft.md`、更新 `ARTICLE.md` 和 `.zero/STATE.md` 的目标行，并在 `.zero/writing-history/<slug>/` 下生成快照和更新 `INDEX.md`。同文重放、重验不产生新快照。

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

`context.history` 返回 `count`、序号最大的 `latest` 文件名和 `index` 原文。历史索引记录时间、模式、范围、修改节号和摘要，较新的记录排在前面。审稿按最近快照的实际范围比较手改。序号重复、索引冲突时保留现场，核对后再操作。
