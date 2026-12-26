# 写作能力目录

[静态帮助](../SKILL.md)以 `szw_core/cli.py help` 的 `commands` 和 `planned` 为准。Claude Code 用表中的 `/szw-help` 等名称，Codex 对话换成 `$szw-help` 等。保留核心返回的 `next_action` 原值。CLI 每次调用使用 `python3 -B "$installed/szw_core/cli.py"` 前缀，读取专栏前先运行 `check`。路径均相对于同版安装包。

项目安装在 Claude Code 的 `.claude/skills/` 和 Codex 的 `.agents/skills/`。个人级安装只做离线核验。`--host gemini` 仅选择共享安装目录，Gemini 客户端由作者手动使用。

## 当前可用的 10 个入口

| 对话入口 | 可以做什么 | 核心操作 |
|---|---|---|
| [`/szw-init`](../../szw-init/SKILL.md) | 在当前目录建栏，一个目录只能有一个专栏：确认定位、读者、题材、平台、语言和编辑规则，可从指定样稿提取习惯，经作者同意可只读参考其他专栏。已有专栏可单独预览和刷新双指引，覆盖手改块或删除废弃块须逐项确认。 | `init`、`inspect`、`guides` |
| [`/szw-config`](../../szw-config/SKILL.md) | 查看、校验、设置或重置配置，整体替换题材清单，按阶段核对工具、模型和自动授权。 | `config` |
| [`/szw-new-article`](../../szw-new-article/SKILL.md) | 按本专栏题材建文，按需关联已有系列，登记成功后将指定素材从 `inbox/pending/` 移到 `inbox/done/`。也可导入一份点名的 Markdown 初稿，保留原件并记录来源、起草方式和修改范围。 | `new` |
| [`/szw-progress`](../../szw-progress/SKILL.md) | 查看活动稿、最近完成、单篇详情、写稿快照，或验证索引。 | `progress` |
| [`/szw-help`](../SKILL.md) | 离线查用法。明确请求后再给出专栏建议。 | `help`、`help --next` |
| [`/szw-discuss`](../../szw-discuss/SKILL.md) | 讨论并确认写作意图，保存 01，或确认弃稿。也可仅凭对话独立追问选题，不读写专栏。 | `prepare discuss`、`commit discuss`、`abort discuss` |
| [`/szw-research`](../../szw-research/SKILL.md) | 建文前按对象、地区和时段找近期选题角度，作者确认后存成预研记录。建文后查证主张、核实证据和风险，保存 02。 | `scout window`、`scout save`、`scout list`、`scout show`，`prepare research`、可选 `handoff research`、`commit research` |
| [`/szw-outline`](../../szw-outline/SKILL.md) | 安排论证和章节，确认后保存 03。 | `prepare outline`、`commit outline` |
| [`/szw-write`](../../szw-write/SKILL.md) | 按有效的 01–03 写稿或润色 04。可以一次写完，也可以用节号逐节写、逐节存。 | `prepare write`、可选 `handoff write`、`commit write` |
| [`/szw-review`](../../szw-review/SKILL.md) | 复核正文，保存 05，在本地整理待确认的风格候选。 | `prepare review`、可选 `handoff review`、`commit review` |

五阶段准备均只读。提交、保留手改的重验和讨论弃稿须分别准备并回传对应的 `version`。检查中断写入用 `recover`，它处理文件恢复。暂停文章的恢复写作入口仍在规划中。

## 按说法找入口

作者用日常说法发问时先查下表。表与静态 `help` 的 `intents` 一致，以核心返回为准。「现在可用」为否的说法只说明在规划中。

| `key` | 说法 | 现在可用 | 入口 | 需指明稿件 | 常规状态 | 说明 |
|---|---|---|---|---|---|---|
| `progress` | 问进度 | 是 | `/szw-progress` | 否 | — | 只读查看各稿的状态和下一步，不改动文件。 |
| `continue` | 继续写 | 是 | 无 | 是 | — | 以该稿的 next_action 为准。恢复暂停稿仍在规划中。 |
| `topic` | 找选题 | 是 | `/szw-research` | 否 | — | 从近期公开材料里找角度，须已建栏，不需要文章。没建栏或只想凭对话理想法时用 /szw-discuss。 |
| `polish` | 润色 | 是 | `/szw-write` | 是 | `drafting`、`draft_done`、`review_failed`、`review_passed` | 须有有效的正文，drafting 时只针对已写的节。材料缺失、过期或有手改时，先按该稿的 next_action 处理。 |
| `illustrate` | 配图 | 否 | 无 | 否 | — | 配图仍在规划中，目前没有可用命令。 |
| `review` | 审稿 | 是 | `/szw-review` | 是 | `draft_done` | 须有有效的正文。待返修的稿件先按该稿的 next_action 返修。 |

「常规状态」即 `statuses`，只说明材料有效时通常可用的状态，不是硬性限制，也不用来否决核心给出的 `next_action`。说明能不能做的原因时，以该稿的状态和 `next_action` 为准。例如已审稿件的 05 丢失时，`/szw-review <slug>` 就是正确建议。

推润色、审稿和继续写的建议时，要用 `progress article` 或 `help --next --slug` 的结果，因为按排序选出的结果不报告导入原件是否完好。按下表从上到下取第一条适用的规则。

| 原件 | `status` | `changed` | `stale` | 建议 |
|---|---|---|---|---|
| `intact=false` | 任意 | 任意 | 任意 | 请先还原导入原件 |
| 完好或无原件 | `draft_done`、`review_passed` | 空 | 空或只含 `review` | 润色时用 `/szw-write <slug> --mode polish` |
| 完好或无原件 | `drafting` | 空 | 空或只含 `review` | 点名润色已写的节时，用 `/szw-write <slug> S1 --mode polish` |
| 任意 | 任意 | 任意 | 任意 | 原样转述 `next_action` |

- 「原件」看返回的 `article.original`，非导入稿没有这一项。原件失配时只请作者还原，不给阶段命令。
- 第三条的 S1 换成作者点名的节。已写的节见 `progress article` 的 `artifacts.sections_written`，`help --next` 不返回这一项。没有点名，或点名的节还没写，照旧转述 `next_action`。
- 第二、三条只用于润色。除它们以外不自行拼命令。转述的内容与作者所求不同时说明原因，例如手改、材料过期或待返修。
- 核心的 `next_action` 会写「恢复入口计划中」这类说法，原样转述即可。
- 「继续写」只用 `progress article` 定位。退出 9 且列出多篇时，把候选转给作者选择。

`help --next` 结果中的 `selected_by` 说明这篇稿件是怎样选出的。

- `slug`：作者给了 `--slug`。
- `directory`：调用者在该稿的 `articles/<slug>/` 或其子目录。
- `ranking`：按全专栏排序取首条，空专栏也返回它。这样选出的稿件只是建议，不是「继续写」的目标。

## 跨工具接续

- 每条指令都可由作者选工具，无需设偏好、开启 `auto`、匹配上一工具的版本或让工具互调。作者明确手动时，已有授权也不触发 `handoff`。只用本次请求和当前资料，不依赖历史会话。
- 静态帮助、独立追问等不需要专栏的请求就地回答。已有专栏先 `check`。专栏根检查和[单个文件版本](../../szw-init/templates/README.md#受管文件版本)分开。旧版或无标记输入直接使用，不因版本追问、升级或迁移。文件格式高于 2 时停止相关操作，提示升级工具。
- 遇到歧义或不确定之处，只暂停受影响的步骤。结构化提问时列出目标、具体分歧、选项和各自后果，允许作者另给答案。例如「`2026-12-sample` 的 02 只支持相关性，S2 却写成因果。要把 S2 改为观测结果，还是先补查 C1 再决定？」按答复限定的范围继续。涉及原件或操作范围变化时重新准备，仍须满足阶段前置和作者确认。
- 换工具写作时重新定位安装、`check`、按 `slug` 选稿并 `prepare`。从 `article`、`artifacts` 和 `context` 还原依据，核对 `changed`、`stale` 和未决项。阶段正文不含文件版本行，保存时由核心生成。不得把旧结果配上新 `version`。
- 只读操作和未确认的建议只报告结果和缺项，不声称已保存。阶段提交后据实报告返回的 `slug`、`status`、`written`、`stale` 和 `next_action`，另附该阶段的实际文件路径和未决项，无则说明。建文和弃稿按返回的 `article` 指明位置。不要新增交接文件或自动执行下一步。

## 常见请求

查证、写稿、审稿默认手动。只有作者明确请求执行、对应阶段已开启且材料能安全分离时，才按[交接前检查](../../szw-config/references/config-schema.md#交接前检查)用 `handoff` 取得候选。原宿主核对后按准备时的版本和范围提交。询问用法时仅解释下表，不运行示例。

| 作者请求 | 执行该请求时的步骤与停止点 |
|---|---|
| 只看配置 | `check` 后用 `config show` 或 `config get stages.research`。不修改、不外发。 |
| 看看最近有什么可写 | `check` 后按[近期选题预研](../../szw-research/SKILL.md#近期选题预研)查找并展示。没说对象时只追问对象。作者确认后才用 `scout save` 保存，不建文。 |
| 只核对 C1 | 先 `prepare research`。若按授权交接，只选 `"claims":["C1"]`。给出建议，不覆盖整份 02。 |
| 开启查证 | 通过 `szw-config` 核对阶段、目标和范围，经作者明确授权再开启。只改配置，不执行查证。 |
| 修改阶段默认模型 | 按请求修改对应阶段的 `model`，目标变化后该阶段自动调用关闭。读回并说明，重新授权前手动处理。 |
| 这一步我自己选工具 | 按上方接续步骤处理，不更改阶段配置，不调用其他工具。 |
| 仅改 S2 | 核对 01–04 有效，准备、可选交接和提交都用 `--section S2`。只替换完整 S2，写齐的稿件改后复审。 |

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

已有系列关联、素材转文、初稿导入、证据追加和讨论弃稿均可在上表指定的入口完成。不要把这些局部操作表述成规划中的完整能力。

## 推荐示例

有效的 `brief_done` 稿件下一步是 `/szw-research 2026-12-sample`。若 05 定位到第二节且建议返修，保留 `/szw-write 2026-12-sample S2 --mode polish` 这条对话建议。对应 CLI 以 `--section S2` 限定范围，写稿提交的 JSON 用 `mode` 指定润色。这些命令由作者自己发起对应入口后执行。
