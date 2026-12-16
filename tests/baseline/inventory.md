# R01 · 写作入口与脚本基线

[需求 REQ-01、REQ-02](../../specs/2026-12-16-regression-baseline/requirements.md) · [验收 V01、V02 与重放用例](../../specs/2026-12-16-regression-baseline/validation.md)

基线 `7dd2f6b2b0e51a1c39b47d9740de64209927a87c`。下文路径相对仓库根，行号、文档和文件有无均以此提交为准。在后续移除 Wiki 或迁移脚本后，仍可用 Git 查原版。将 `file` 换成要核查的路径。

```bash
base=7dd2f6b2b0e51a1c39b47d9740de64209927a87c
file=study/fan.md
git show "$base:$file" | nl -ba
git ls-tree -r --name-only "$base" skills/write
```

## V01 · 26 项能力与 17 个包

按 `study/fan.md` 第 2 节第 56–64 行的名字逐项查树。**已有**表示找到 `skills/write/<命令名>/SKILL.md`，第 2–3 行可核对名称与用途。**待补**表示没有同名包。命令推荐、帮助条目和局部实现都不能证明已有独立入口。[路线图](../../specs/roadmap.md)编号只说明后续去向。

| 蓝图命令名 | 第 2 节行号 | 基线 | 用途与后续单元 |
|---|---|---|---|
| `szw-init` | 56 | 已有 | 建立专栏，R06 |
| `szw-stats` | 56 | 待补 | 专栏统计，R27 |
| `szw-summary` | 56 | 待补 | 周期汇总，R27 |
| `szw-new-article` | 57 | 已有 | 建文与关联素材，R07 |
| `szw-new-series` | 57 | 待补 | 策划系列，R23 拟合并到 `szw-series` 并兼容旧名 |
| `szw-discuss` | 58 | 已有 | 讨论选题并整理选题稿，R10 |
| `szw-write` | 58 | 已有 | 起稿与润色，R13–R15 含计划中的配图 |
| `szw-publish` | 58 | 待补 | 打包平台稿，R19 |
| `szw-complete` | 58 | 待补 | 完结与弃稿归档，R20 |
| `szw-research` | 58 | 已有 | 按主张查证，R09、R11 含计划中的建文前预研 |
| `szw-outline` | 58 | 已有 | 设计论证与章节，R12 |
| `szw-review` | 58 | 已有 | 审稿与风格学习，R17、R18 |
| `szw-capture` | 59 | 待补 | 收集灵感，R21 |
| `szw-quick` | 59 | 待补 | 专栏短评，R22 |
| `szw-context` | 60 | 待补 | 维护编辑规则，R24 |
| `szw-adr` | 60 | 待补 | 维护编辑决策，R24 |
| `szw-glossary` | 60 | 待补 | 维护术语，R25 |
| `szw-evidence-bank` | 60 | 待补 | 管理跨篇证据，R25 |
| `szw-progress` | 61 | 已有 | 查询进度和推荐下一步，R08 |
| `szw-resume` | 61 | 待补 | 恢复写作上下文，R16 |
| `szw-pause` | 61 | 待补 | 保存暂停记录，R16 |
| `szw-retro` | 62 | 待补 | 复盘读者反馈，R26 |
| `szw-audit` | 62 | 待补 | 审计跨篇一致性，R26 |
| `szw-series` | 63 | 待补 | 管理系列，R23 拟合并策划与管理，兼容 `szw-new-series` |
| `szw-help` | 64 | 已有 | 命令导航，R08 |
| `szw-config` | 64 | 已有 | 配置管理，R05 |

蓝图内已有 10 项，待补 16 项。其余 7 个包同样按 `skills/write/<包名>/SKILL.md` 第 2–3 行核对。去向见 [W02、W03](../../TODO.md#w02)、[W08](../../TODO.md#w08) 与 [W12](../../TODO.md#w12)。R02 的移除范围仅限本仓库，外部专栏和作者资料保留。

| 蓝图外包名 | 用途 | 去向 |
|---|---|---|
| `szw-claude-init` | 生成或刷新 CLAUDE.md、AGENTS.md | 辅助入口保留，R02 解除知识库依赖，R06 复用建栏逻辑 |
| `szw-topic-grill` | 独立拷问选题，也供讨论阶段调用 | 辅助入口保留，R10 与讨论复用 |
| `szw-wiki-init` | 初始化知识库目录和约定 | Wiki，R02 待移除 |
| `szw-wiki-import` | 从 Vault 导入或更新知识库 | Wiki，R02 待移除 |
| `szw-wiki-ingest` | 整理来源、更新页面及索引 | Wiki，R02 待移除 |
| `szw-wiki-suggest` | 为选题推荐页面和资源 | Wiki，R02 待移除 |
| `szw-wiki-assets` | 查找孤立附件、将远程素材保存到本地 | Wiki，R02 待移除 |

### 数量与用法差异

| 历史记录 | 基线核对 |
|---|---|
| `study/fan.md` 第 18–19 行称 27 项、8 类，分版 12/8/7。第 65 行写 26 项、12/7/7。`work/HANDOFF.md` 第 97 行也写 12/7/7、8 类。 | 蓝图第 56–64 行实际有 9 类，按版本逐名数为 12/6/8，共 26 项。`work/REVIEW-2026-05-06.md` 第 52 行的分母与此相符。 |
| `skills/write/szw-help/SKILL.md` 第 111–113 行按版本列 11/6/8。其 `references/commands-catalog.md` 第 3 行称 8 类。 | 版本筛选漏了 `szw-complete`。目录第 6–75 行实列 9 类，包含尚无包的发布、完结等命令。 |
| `work/HANDOFF.md` 第 6 行还把知识摄取列为下一步。 | 基线已含 5 个 Wiki 包。连同上述 2 个辅助包、10 个蓝图入口，共 17 包。 |

## V02 · 15 个非 Wiki 脚本

取上述 12 个非 Wiki 包中 `scripts/` 直接子级的 `.py` 和 `.sh`。帮助和选题拷问两个包没有脚本，其余 10 包共 15 个。下文登记源码中显式处理的退出和可见副作用。脚本标题后的行号定位实现，文档差异另列。未捕获的类型错误、文件系统异常和外部命令错误可能提前终止，不能据此推断所有失败都能回滚。

**证据范围**　清单来自静态核对。下表仅列本批安排实跑的分支，按 V 编号在 `tests/baseline/expected.json` 查比对样本，在[独立验收记录](../../specs/2026-12-16-regression-baseline/validation.md#r01)查实际运行结论。其余非 Wiki 分支仅静态核对，包括建文 3–7 和参数解析错误。Wiki 只登记包的用途和去向。V14、V15 为人工判读。

| 脚本 | 用例与受测退出码 |
|---|---|
| `new-article.py` | V04 建文 0、重名 2。V05 缺配置 1、缺索引或标题 8。V09 素材已删后索引失败 8。其他场景的建文 0 仅用来准备夹具。 |
| `parse-state.py` | V05 无标题仍有效 0。V06 两个目录各查四种子命令 0。V07 缺索引 1、找不到文章 2、日期非法 3。V13 改稿后查推荐 0。 |
| `finalize-write.py` | V08 非法推进字段 4。V10 已审稿显式回退 6。V11 只有选题稿也能起草 0。V13 已审稿润色 0。 |
| `prepare-research.py` | V12 保留旧报告和 `--rerun` 删除旧报告均为 0。只测准备阶段，不执行查证提交。 |

### 通用读法

- 目录骨架和指引分析使用指定目录。进度查询从当前目录向上找 `.zero/STATE.md`。其他脚本从当前目录向上找 `.zero/szw-config.json`。下文分别简称索引、配置。
- 文章文件指 `articles/<slug>/ARTICLE.md`。01、02、03、04、05 依次指同目录的 `01-brief.md`、`02-research.md`、`03-outline.md`、`04-draft.md`、`05-review.md`。
- 除单列例外，成功结果走 stdout，报错文本走 stderr。使用 `argparse` 的 12 个 Python 入口另有 `-h` 或 `--help` 退出 0、用法错误退出 2 的分支，分别向 stdout、stderr 打印帮助或错误。`edit-config.py` 和 `parse-state.py` 自行解析参数。

### 建栏、配置与文章管理

#### `skills/write/szw-init/scripts/create-skeleton.sh` · 25–120 行

- `[target_dir]` 默认当前目录。0 在目标下创建 9 个显性、3 个隐藏层子目录并逐个 `touch .gitkeep`，stdout 打印路径、目录树、合计和后续步骤。配置、索引、指引和 Wiki 均由其他步骤负责。
- 1 目标不存在或不是目录。2 目录可写但已有 `.zero/` 目录。3 目录不可写（先于 2 检查）。`set -e` 下路径解析或建目录等命令失败可直接退出，已建部分不回滚。

#### `skills/write/szw-claude-init/scripts/analyze-context.py` · 47–159、162–266 行

- `[--target DIR] [--include-existing-content]` 默认当前目录。只读扫描目录、主配置与本地配置、指引和标记块。0 向 stdout 输出 JSON，含项目类型、文件布局、配置摘要、Vault 路径、标记及警告。第二个开关追加标记内外正文。
- 1 目标不是目录，stderr 输出 JSON 错误。空目录、配置 JSON 解析错误或标记不匹配可随 0 返回类型或警告。脚本不生成指引。

#### `skills/write/szw-config/scripts/edit-config.py` · 36–96、101–200、206–338 行

- `show` 输出路径标题和配置 JSON。`get PATH` 输出标量文本或数组、对象 JSON。`validate` 输出校验报告。这三项只读。`set PATH VALUE` 转换值并校验，`reset PATH` 取已知默认值，二者重写配置并输出新旧值。PATH 支持点分层级。0 成功，包括仅缺字段的校验和写入未知字段，后者另向 stderr 警告。
- 1 缺配置、缺子命令或用法错误。缺子命令只向 stdout 打印说明，已找到配置但用法错误时还有 stderr 报错。2 读取路径不存在或重置时没有默认定义。3 转换、类型、枚举或范围错误，`validate` 的问题清单走 stdout。4 配置 JSON 解析失败。

#### `skills/write/szw-new-article/scripts/new-article.py` · 46–131、168–253、259–398 行

- `--slug S --type TYPE [--platforms P1,P2] [--title TITLE] [--from-inbox IDEA] [--series NAME]`。标题默认由 slug 推导，平台默认取配置 `default_platforms`，缺字段用 `blog,wechat`。0 用包内 `templates/ARTICLE.md` 建文，清索引活动表占位行并在顶部插入 `created` 行，可选追加 `series/<name>/INDEX.md`。stdout 输出路径、元数据及带 slug 的讨论建议，索引只写 `/szw-discuss`。
- 1 缺配置，或读取默认平台时 JSON 非法、字段不是列表。2 文章路径已存在。3 slug 不匹配 `^[a-z0-9][a-z0-9-]*$`。4 类型不在 `industry-analysis`、`programmer-advice`、`product-analysis`、`tech-blog` 中。5 平台含 `blog`、`wechat`、`x`、`xhs` 之外的项。6 指定的 `inbox/<idea>.md` 不存在。7 指定系列无索引。
- 8 索引不存在，或活动表缺标题、表头或分隔行等。缺文件在读取素材前返回。索引存在且指定了 `--from-inbox` 时先读并删除素材，再建文、更新索引。更新抛出 `ValueError` 时仅删除新文章目录，素材不恢复（V09）。

#### `skills/write/szw-progress/scripts/parse-state.py` · 40–104、109–198、220–307、313–462 行

- `active` 列活动稿和推荐，优先 `review_failed`、`paused`，同级先列更久没动的稿件。`completed` 列最近完成项。`article S` 查活动稿与产物是否存在。`validate` 报告计数及问题。全部只读，0 向 stdout 输出 JSON。`state_md_hint` 保留索引原文，`next_command_full` 可按状态重新拼接带 slug 的命令。
- 1 缺索引或用法错误，说明及报错渠道同配置工具。2 `article` 找不到活动稿，stdout JSON 含 `error` 和 `found_in`，仅在完成表时为 `completed`，两表皆无时为 `null`。3 `validate` 读索引发生 `OSError`，或已解析的活动行缺 slug、状态未知、日期非法，stdout JSON 含 `valid=false` 与 `issues`。缺标题可能得到空表和 0（V05）。

### 五个准备脚本

都接受 `[--slug S]`。省略时读索引活动表，按各自状态优先级选取 `Last touched` 日期格式匹配且最近的文章，优先状态无候选时也查其他活动行。指定 slug 时直接查文章目录。共同退出码为 0 成功（stdout JSON，含 `warnings`）、1 缺配置、2 缺文章文件、3 默认路由时缺索引、解析失败或无可选稿件、4 文章 frontmatter 解析失败。各入口的附加条件如下。

#### `skills/write/szw-discuss/scripts/prepare-discuss.py` · 128–136、205–278、282–348、381–498 行

- `[--slug S] [--rerun]`。不按状态排序。只读，返回命题、素材、编辑规则路径、决策清单、01–04 产物信息和模式。`--rerun` 强制 `multi_round`，不删稿。启用 Wiki 且未关闭讨论推荐时，可调用相邻推荐脚本，调用失败写入 JSON 警告。
- 退出 0–4 按共同条件。

#### `skills/write/szw-research/scripts/prepare-research.py` · 118–131、198–254、257–398 行

- `[--slug S] [--rerun]`。优先 `brief_done`。输出选题稿、C 编号、证据库主题和模式。默认 `first_round` 只读。`--rerun` 进入 `rerun`，在准备阶段就删除已有 02 并在 JSON 中列明路径，保留跨篇证据（V12）。
- 退出 0–4 按共同条件，2 也含缺 01，4 也含删除 02 失败。5 选题稿缺有效 Thesis 或 Supporting Claims。

#### `skills/write/szw-outline/scripts/prepare-outline.py` · 118–138、204–230、232–376 行

- `[--slug S] [--rerun]`。优先 `research_done`，其次 `brief_done`。输出选题稿、C 编号、可选的 02 元数据和 `is_rerun`。有 02 时模式为 `brief_plus_research`，否则为 `brief_only`。默认只读，`--rerun` 删除已有 03，保留 02。
- 退出 0–4 按共同条件，2 也含缺 01，4 也含删除 03 失败。5 选题稿缺有效 Thesis 或 Supporting Claims。

#### `skills/write/szw-write/scripts/prepare-write.py` · 60–67、129–142、311–373、421–610 行

- `[--slug S] [--section S<n>]`。依次优先 `outline_done`、`research_done`、`brief_done`、`draft_done`、`review_failed`、`review_passed`。只读，输出 01、章节列表、可选的目标节上下文、已有稿路径、模式建议、长期资料与快照清单。无 03 时按 01 的支撑论点派生章节。
- 退出 0–4 按共同条件，2 也含缺 01。5 节号格式错误或找不到该节。

#### `skills/write/szw-review/scripts/prepare-review.py` · 59–66、128–139、180–226、270–424 行

- `[--slug S]`。依次优先 `draft_done`、`review_failed`、`review_passed`。只读，输出稿件和长期资料路径、`style_capture` 设置及 `phase2_context`。启用且有快照时比较序号最大快照的正文与 04。停用、无快照或差异低于阈值时建议跳过风格捕获。
- 退出 0–4 按共同条件，2 也含缺 04。5 配置 JSON 解析失败。

### 五个提交脚本

都接受 `commit --slug S`，从 stdin 读取 JSON 对象。各条列出必需的顶层键，嵌套格式可按同包 `references/` 的 schema 查阅。共同退出码为 0 成功、1 缺配置、2 缺文章文件、3 索引缺失或更新失败（如活动表缺分隔行、目标行不存在）、4 输入错误（stdin 为空、JSON 解码失败、缺必需键或下列字段检查失败）。讨论另有 `abort`，不读 stdin，不走 4、5。

成功时 stdout 输出文本摘要，包括产物路径、状态和下一步建议。`commit` 依次写阶段稿、文章文件（含日志）、索引活动行，再处理证据、快照或风格等额外写入。**缺索引在落盘前返回 3，更新索引时才返回 3 则前面的写入不会撤销。** 01–03 重做时会在 stdout 提醒已有下游稿件可能过时，保留这些稿件。

#### `skills/write/szw-discuss/scripts/finalize-discuss.py` · 67–76、98–152、213–291、411–608 行

- `commit --slug S` 读 `thesis`、`reader_payoff`、`supporting_claims`、`counterargument`、`evidence_needed`、`out_of_scope`、`grill_qa`、`alignment_check`。写 01，更新命题和可选的 `target_platforms`，进入 `brief_done`。已有 02 时建议查证重跑，否则已有 03 时建议大纲重跑，两者皆无则建议写稿。
- `abort --slug S --reason TEXT` 写 `archived` 和原因，将整篇移至 `articles/archived/<slug>/`，再把活动行转到 Recently Completed。stdout 输出移动位置和原因。索引更新失败时文章可能已移走。
- 退出 0–4 按共同条件，4 也含 `grill_qa` 不是非空列表。5 提交时 `alignment_check.conflicts` 非空。6 归档目标已存在。

#### `skills/write/szw-research/scripts/finalize-research.py` · 80–105、206–353、481–533、541–660 行

- `commit --slug S` 读 `evidence_cards`、`claim_diagnosis`、`overall_credibility`、`high_risk_claims`、`loop_rounds`、`verdict`。写 02，进入 `research_done`，建议大纲步骤。按可选 `evidence_bank_writes` 创建或追加 `.zero/evidence/<topic>.md`。
- 退出 0–4 按共同条件，2 也含缺 01。4 包括卡片、来源、非空诊断、可信度、非负轮次、结论枚举或证据写入格式检查失败，以及高风险集合与诊断中 H 集合不等。
- 5 为 `needs_rework`、`passed` 却有高风险、`passed_with_high_risk` 却无高风险或 `user_decision` 未给 `accept`（含 `downgrade`）。只有确有高风险且用户接受时，才能以 `passed_with_high_risk` 提交，stdout 列出对应编号。

#### `skills/write/szw-outline/scripts/finalize-outline.py` · 69–86、301–456 行

- `commit --slug S` 读 `thesis_map`、`section_slices`、`decision_log`、`loop_rounds`、`verdict`。按 02 是否存在推断模式，写 03，进入 `outline_done`，建议写稿。
- 退出 0–4 按共同条件。4 包括论证地图或切片缺字段、`supporting`、`section_slices` 或某节 `acceptance_criteria` 不是非空列表、`counter` 不是列表。非空章节数低于 3 或超过 8 仅向 stderr 警告。5 结论不等于 `passed`。

#### `skills/write/szw-write/scripts/finalize-write.py` · 56–63、141–199、205–294、300–539 行

- `commit --slug S` 读 `mode`（`draft`、`polish`、`both`）、`target`（`full` 或 `S<n>`）、`content`、`diff_summary` 和 `sections_changed`。允许可选 `advance_status_to` 为 `draft_done` 或 `null`。全文直接写 04，分节替换含标题的整节。不检查 01–03 是否齐备（V11）。
- 源状态为 `brief_done`、`research_done`、`outline_done` 之一时，全文 `draft` 或 `both` 自动推进至 `draft_done`，任意模式和范围也允许显式推进。推进时索引写 `/szw-review`。未推进时保留状态和索引原建议（V13），仍追加文章日志、刷新活动日期。成功后在 `.zero/writing-history/<slug>/` 保存带头注的输入内容及 `INDEX.md` 记录，stdout 含快照路径与序号。
- 退出 0–4 按共同条件，4 包括模式、目标、推进字段值非法（V08），正文或摘要不是非空字符串、变更节不是列表。5 分节替换缺 04、缺对应标题或找不到旧节。6 显式要求 `draft_done` 但源状态不允许，**此时已写 04**，未更新文章、索引或快照（V10）。

#### `skills/write/szw-review/scripts/finalize-review.py` · 76–82、186–258、400–520、527–666 行

- `commit --slug S` 读 `phase1`（`loop_rounds`、`issues`）、`phase2`（`skipped`，未跳过时需 `features`）和 `verdict`。写 05，状态取 `review_passed` 或 `review_failed`。前者建议发布，后者按首个 HIGH 的位置建议分节或全文润色。未跳过且有特征行时创建或更新 `.zero/style-profile.md`。stdout 含问题计数和下一步。
- 退出 0–4 按共同条件，2 也含缺 04。4 包括结论枚举、非负轮次、问题字段、级别或类别、跳过标志及特征结构检查失败。5 有 HIGH 却判 `review_passed`。判 `review_failed` 可以提交成功并退出 0。

### 文档约定与源码分支对照

表内脚本名对应上方完整路径，包内文档路径相对 `skills/write/`。

| 文档说法与定位 | 基线实现与定位 |
|---|---|
| `work/HANDOFF.md` 第 125、217 行记 13 个带标记的目录及 pending 转 done。`study/fan.md` 第 105、119 行和骨架脚本打印的树也有这两层。 | `create-skeleton.sh` 第 60–87、100–110 行只给 12 个目录放标记，`inbox/` 平铺。`new-article.py` 第 238–246、337–381 行先删素材再登记，成功时仅在文章中保留副本。 |
| `szw-init/SKILL.md` 第 353–360 行有用户中止 4、子流程失败 5。`szw-claude-init/SKILL.md` 第 27–45、180–189 行有 `--force` 等参数及空目录 2、中止 3、解析失败 4、模板缺失 5。 | 前者是建栏流程，骨架脚本仅显式处理 0–3。后者是指引流程，`analyze-context.py` 第 162–175、222–266 行只负责扫描，参数错误的 2 来自 `argparse`。该包文档第 51 行写 `schema_version`，实际输出 `wiki_schema_version`。 |
| `study/fan.md` 第 268 行用 `--profile` 等选项。`szw-config/SKILL.md` 第 114–120 行列 1 为缺配置、2 为路径不存在。 | `edit-config.py` 第 227–290、307–334 行使用子命令。用法错误也返回 1，未知键可 `set`，无默认值不能 `reset`。 |
| `new-article.py` 第 10、18–31 行写日期前缀、缺配置返回 1 和失败回滚。 | 第 58、87–92、300–313、374–381 行不强制日期，默认平台读取失败也可返回 1。仅捕获索引更新的 `ValueError` 清理新目录。 |
| `szw-progress/SKILL.md` 第 32–34、103–114 行写 `--next`、`--do`、`--completed`、当前目录须有索引及表损坏返回 3。 | `parse-state.py` 第 109–121、137–198、398–458 行向上查找，只接收四个子命令。校验仅检查成功解析的活动行，标题缺失或残行可被忽略。 |
| `szw-discuss/SKILL.md` 第 278–279 行按版本推荐查证或直接写稿。`szw-progress/references/state-schema.md` 第 68 行把归档平台记作 `-`。 | `finalize-discuss.py` 第 476–496 行按已有文件选择下一步，`parse-state.py` 第 45–49 行对 `brief_done` 推荐查证。讨论中止时 `finalize-discuss.py` 第 544–569 行取原平台，缺失或空才用 `-`。 |
| `prepare-research.py` 第 9、25–30 行写无 `brief_done` 返回 3、准备只读。`prepare-outline.py` 第 9 行限定两种状态。 | 两者第 118 行起都有其他活动行兜底。查证第 333–352 行、大纲第 315–334 行在 `--rerun` 时删除旧稿，失败均返回 4。查证第 354–374 行的普通状态提示与删除警告独立。 |
| `finalize-research.py` 第 35、53–56 行写高风险子集，未列高风险判定却无高风险主张的拒绝分支。`szw-research/SKILL.md` 第 40 行称已有 03 或 04 会推荐大纲重跑。 | `finalize-research.py` 第 277–283 行要求集合相等，否则 4。第 333–338 行对高风险判定配空集合返回 5。第 593–598 行只有已有 03 才推荐 `--rerun`。 |
| `szw-outline/SKILL.md` 第 8、121 行要求 01，缺失返回 2。`prepare-write.py` 第 15、23 行称无大纲不能分节、分节只给该节。 | `prepare-outline.py` 第 270–282 行要求 01，`finalize-outline.py` 第 301–315、389–397 行只检查文章、索引并按 02 判模式。`prepare-write.py` 第 493–535、586–589 行允许派生节，仍返回全部节，派生时不给当前稿节正文。 |
| `szw-write/references/write-schema.md` 第 133–144、162–163 行将目标格式非法列为 5，并列出可直接起草、保留旧审核及拒绝回退的规则。 | `finalize-write.py` 第 300–320、394–469 行对格式非法的字符串先返回 4。合法节号替换失败才走 5。6 发生在覆盖后。V10、V11、V13 分别检查先改后拒、跳过查证和沿用旧审核。 |
| `prepare-review.py` 第 26–27 行称行级比较，字段为 `phase2_should_skip`。`finalize-review.py` 第 231 行注释称至少一类特征非空。 | 前者第 223–226、413–419 行直接比较字符串，按字符计算，输出 `phase2_context.should_skip`。后者第 225–243、436–438 行允许空特征，不写风格档案。 |
