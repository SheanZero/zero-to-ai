# 写作能力目录

[静态帮助](../SKILL.md)以 `szw_core/cli.py help` 的 `commands` 和 `planned` 为准。Claude Code 用表中的 `/szw-help` 等名称，Codex 对话换成 `$szw-help` 等。保留核心返回的 `next_action` 原值。CLI 每次调用使用 `python3 -B "$installed/szw_core/cli.py"` 前缀，读取专栏前先运行 `check`。路径均相对于同版安装包。

项目安装在 Claude Code 的 `.claude/skills/` 和 Codex 的 `.agents/skills/`。个人级安装只做离线核验。`--host gemini` 仅选择共享安装目录，Gemini 客户端由作者手动使用。

## 当前可用的 10 个入口

| 对话入口 | 可以做什么 | 核心操作 |
|---|---|---|
| [`/szw-init`](../../szw-init/SKILL.md) | 在明确指定的独立目录建栏。已有专栏可单独预览和刷新双指引，覆盖手改块或删除废弃块须逐项确认。 | `init`、`guides` |
| [`/szw-config`](../../szw-config/SKILL.md) | 查看、校验、设置或重置配置，按阶段核对工具、模型和自动授权。 | `config` |
| [`/szw-new-article`](../../szw-new-article/SKILL.md) | 建文，按需关联已有系列，登记成功后将指定素材从 `inbox/pending/` 移到 `inbox/done/`。 | `new` |
| [`/szw-progress`](../../szw-progress/SKILL.md) | 查看活动稿、最近完成、单篇详情或验证索引。 | `progress` |
| [`/szw-help`](../SKILL.md) | 离线查用法。明确请求后再给出专栏建议。 | `help`、`help --next` |
| [`/szw-discuss`](../../szw-discuss/SKILL.md) | 讨论并确认写作意图，保存 01，或确认弃稿。也可仅凭对话独立追问选题，不读写专栏。 | `prepare discuss`、`commit discuss`、`abort discuss` |
| [`/szw-research`](../../szw-research/SKILL.md) | 查证主张、核实证据和风险，保存 02。 | `prepare research`、可选 `handoff research`、`commit research` |
| [`/szw-outline`](../../szw-outline/SKILL.md) | 安排论证和章节，确认后保存 03。 | `prepare outline`、`commit outline` |
| [`/szw-write`](../../szw-write/SKILL.md) | 按有效的 01–03 写稿或润色 04，可指定已有节号。 | `prepare write`、可选 `handoff write`、`commit write` |
| [`/szw-review`](../../szw-review/SKILL.md) | 复核正文，保存 05，在本地整理待确认的风格候选。 | `prepare review`、可选 `handoff review`、`commit review` |

五阶段准备均只读。提交、保留手改的重验和讨论弃稿须分别准备并回传对应的 `version`。检查中断写入用 `recover`，它处理文件恢复。暂停文章的恢复写作入口仍在规划中。

## 常见请求

查证、写稿、审稿默认都手动。按[交接前检查](../../szw-config/references/config-schema.md#交接前检查)，只有作者明确请求执行、对应阶段已开启且材料能安全分离时，才用 `handoff` 取得候选。原宿主核对后按准备时的版本和范围提交。询问用法时仅解释下表，不运行示例。

| 作者请求 | 执行该请求时的步骤与停止点 |
|---|---|
| 只看配置 | `check` 后用 `config show` 或 `config get stages.research`。不修改、不外发。 |
| 只核对 C1 | 先 `prepare research`。若按授权交接，只选 `"claims":["C1"]`。给出建议，不覆盖整份 02。 |
| 开启查证 | 通过 `szw-config` 核对阶段、目标和范围，经作者明确授权再开启。只改配置，不执行查证。 |
| 换模型 | 按请求修改对应阶段的 `model`，目标变化后该阶段自动调用关闭。读回并说明，重新授权前手动处理。 |
| 换宿主继续这篇 | 重新定位安装，`check`，按同一 `slug` 查稿，核对配置来源和状态，重新准备。不把旧结果配上新版本。 |
| 仅改 S2 | 核对 01–04 有效，准备、可选交接和提交都用 `--section S2`。只替换完整 S2，改后复审。 |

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
