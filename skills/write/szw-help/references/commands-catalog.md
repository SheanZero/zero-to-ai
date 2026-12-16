# 写作能力目录

[静态帮助](../SKILL.md)以 `szw_core/cli.py help` 的 `commands` 和 `planned` 为准。下表的斜线名称用于对话。CLI 每次调用使用 `python3 -B "$installed/szw_core/cli.py"` 前缀，读取专栏前先运行 `check`。路径均相对于同版安装包。

## 当前可用的 10 个入口

| 对话入口 | 可以做什么 | 核心操作 |
|---|---|---|
| [`/szw-init`](../../szw-init/SKILL.md) | 在明确指定的独立目录建栏。已有专栏可单独预览和刷新双指引，覆盖手改块或删除废弃块须逐项确认。 | `init`、`guides` |
| [`/szw-config`](../../szw-config/SKILL.md) | 查看、取值、校验、设置或重置配置。 | `config` |
| [`/szw-new-article`](../../szw-new-article/SKILL.md) | 建文，按需关联已有系列，登记成功后将指定素材从 `inbox/pending/` 移到 `inbox/done/`。 | `new` |
| [`/szw-progress`](../../szw-progress/SKILL.md) | 查看活动稿、最近完成、单篇详情或验证索引。 | `progress` |
| [`/szw-help`](../SKILL.md) | 离线查用法。明确请求后再给出专栏建议。 | `help`、`help --next` |
| [`/szw-discuss`](../../szw-discuss/SKILL.md) | 讨论并确认写作意图，保存 01，或确认弃稿。也可仅凭对话独立追问选题，不读写专栏。 | `prepare discuss`、`commit discuss`、`abort discuss` |
| [`/szw-research`](../../szw-research/SKILL.md) | 在当前宿主核对论点和证据，保存 02。 | `prepare research`、`commit research` |
| [`/szw-outline`](../../szw-outline/SKILL.md) | 安排论证和章节，确认后保存 03。 | `prepare outline`、`commit outline` |
| [`/szw-write`](../../szw-write/SKILL.md) | 按有效的 01–03 写稿或润色 04，可指定已有节号。 | `prepare write`、`commit write` |
| [`/szw-review`](../../szw-review/SKILL.md) | 在当前宿主审稿，保存 05，整理待确认的风格候选。 | `prepare review`、`commit review` |

五阶段准备均只读。提交、保留手改的重验和讨论弃稿须分别准备并回传对应的 `version`。检查中断写入用 `recover`，它处理文件恢复。暂停文章的恢复写作入口仍在规划中。

## 规划中的 16 项

| 类别 | 规划能力 |
|---|---|
| 专栏 | 专栏统计、专栏总结 |
| 系列 | 系列创建、系列管理 |
| 交付 | 平台交付、完结 |
| 轻量写作 | 灵感收集、短文 |
| 长期资料 | 编辑规则维护、编辑决定管理、术语管理、证据库管理 |
| 进度 | 暂停、恢复写作 |
| 复盘 | 复盘、一致性审计 |

已有系列关联、素材转文、证据追加和讨论弃稿均可在上表指定的入口完成。不要把这些局部操作表述成规划中的完整能力。

## 推荐示例

有效的 `brief_done` 稿件下一步是 `/szw-research 2026-12-sample`。若 05 定位到第二节且建议返修，保留 `/szw-write 2026-12-sample S2 --mode polish` 这条对话建议。对应 CLI 以 `--section S2` 限定范围，写稿提交的 JSON 用 `mode` 指定润色。未经请求不执行。
