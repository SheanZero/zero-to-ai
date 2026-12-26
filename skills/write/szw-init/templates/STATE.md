# Column STATE

> 专栏文章索引。使用 `/szw-progress` 查看进度。

## Active Articles

> 进行中的文章列表。表为空时可用 `/szw-new-article` 创建第一篇文章。

| Slug | Status | Last touched | Next action |
|---|---|---|---|

## Recently Completed

> 最近完成的文章，新增记录排在表首，保留最近 10 条。正常完结填 `published`，弃稿填 `archived`。

| Slug | Completed at | Disposition | Platforms |
|---|---|---|---|

## Column Status

- Initialized: <date>
- Articles in progress: 0
- Articles published: 0
- Articles archived: 0

## Pending Decisions

- [ ] 用 /szw-progress 看下一步建议

## Recent Decisions

<decisions>

> 编辑决定见 `editorial-adr/`。

## Backlog

> 待写选题见 `ROADMAP.md`，未处理的素材放在 `inbox/pending/`。

---

## Article Status 枚举

| Status | 由哪个命令进入 | 是否 active |
|---|---|---|
| `created` | `/szw-new-article` | ✅ |
| `brief_done` | `/szw-discuss` | ✅ |
| `research_done` | `/szw-research` | ✅ |
| `outline_done` | `/szw-outline` | ✅ |
| `drafting` | `/szw-write` 保存了部分章节 | ✅ |
| `draft_done` | `/szw-write` | ✅ |
| `review_failed` | `/szw-review` | ✅（最优先级） |
| `review_passed` | `/szw-review` | ✅ |
| `published` | 发布（计划中） | ✅ |
| `paused` | 暂停（计划中） | ✅ |
| `completed` | 完结（计划中） | ❌（终态） |
| `archived` | `/szw-discuss` 确认弃稿 | ❌（终态） |
