# 写作 Skills 套件 · 技术栈

当前写作套件有 [10 个主入口](../skills/write/szw-help/references/commands-catalog.md)和同级 [`szw_core/`](../skills/write/szw_core/)。[离线包](../README.md#quick-start)提供同一版本的十包、模板、核心及安装器。安装与发现、工具交接分别见 [R04](roadmap.md#r04)、[R05](roadmap.md#r05)。验收进度以[路线图](roadmap.md)和[待办清单](../TODO.md)为准。

## 架构决策

| 层次 | 选型 | 责任 |
|---|---|---|
| 作者入口 | `skills/write/szw-*/SKILL.md`，中文说明、英文命令与字段 | 理解请求、解释下一步、收集决策。按[范围决定](adr/ADR-20261216-scope.md)追踪 26 项能力，16 项仍在规划 |
| 宿主与模型 | 本批按[宿主决定](adr/README.md#hosts)实测 Claude Code、Codex 的项目安装 | 对话、证据判断、内容生成和审稿。工具偏好不授予转交权限。专栏的 `AGENTS.md` 兼供 Antigravity，由作者手动使用，未实测 |
| 共享核心 | Python 3.9+ 标准库、[单一 CLI](../skills/write/szw_core/cli.py) | 定位专栏和稿件、校验输入和版本、读写文件、推进状态、处理失败 |
| 阶段接口 | `prepare <阶段>` 与 `commit <阶段>`，讨论另有 `abort discuss` | 准备只读，可选交接只返回候选。提交从标准输入接收带版本的 JSON。旧脚本路径、参数和别名已停用，自动化须按新接口改接 |
| 存储 | UTF-8 Markdown、受约束的 frontmatter、JSON | 正文和审稿意见可编辑，配置可校验，各阶段以本地文件接续 |
| 辅助与测试 | Shell、`unittest`、`tempfile`、仓库校验脚本 | 业务规则由 Python 实现，测试使用临时专栏 |

## 代码如何组织

```text
skills/
  basic/                         Skill 维护工具
  workflow/roadmap-dev/          路线图开发管理
  write/
    szw_core/                    共享 Python 包，无 SKILL.md
      cli.py                     从安装位置加载模块
    szw-<verb>/
      SKILL.md                   触发、适用边界、对话与停止条件
      templates/                 建栏及建文模板
      references/                字段规范、题材示例和格式要求
distribution/                    构建器、安装器与包内用法
reference/
  fetch.py、sources.json         受版本管理的获取脚本与固定来源清单
  skills/                        各开发工作树本地持有，Git 忽略
specs/adr/                       项目决策索引、有效决定及归档
tests/
  baseline/                      R01 历史基线，冻结
  writing/                       新版跨阶段回归与合成专栏样例
```

[路线图开发流程](../skills/workflow/roadmap-dev/SKILL.md)使用 Git 工作树、结构化访谈与独立子代理，在 `specs/YYYY-MM-DD-feature-name/` 中保留计划、需求和验收记录。项目级的选择进入[决策索引](adr/README.md)。这些开发工具、记录及参考源码都不进入写作套件，作者无需安装它们。

## 统一命令行入口

[核心](adr/ADR-20261216-core.md)从入口文件定位同版模块和相邻模板。保持调用者工作目录，从本次加载的 `SKILL.md` 绝对路径去掉文件名和技能目录，得到 `$installed`。以下操作均使用前缀 `python3 -B "$installed/szw_core/cli.py"`。缺少核心或模板时补齐同版安装，不能转调环境里的另一份。

| 操作 | 用途与依据 |
|---|---|
| `init` | [只在当前目录建栏](adr/ADR-20261226-current-directory.md)，没有目录参数。检查当前目录和祖先，按[建栏模板](../skills/write/szw-init/templates/README.md)创建，保留作者笔记。`--profile` 经标准输入传 JSON，题材 `article_types` 必填，另可给定位、平台、编辑规则和样稿习惯。`--name` 省略时用目录名 |
| `inspect "/其他专栏"` | 建栏前经作者同意，只读返回[另一个专栏的设置](adr/ADR-20261226-other-columns.md)，不含文章、选题计划、索引和授权 |
| `check`、`guides` | 先检查专栏格式。可单独请求 `szw-init` 预览与刷新[双指引](../skills/write/szw-init/templates/guides.md) |
| `config` | 按[配置说明](../skills/write/szw-config/references/config-schema.md)执行 `show`、`get`、`validate`、`set`、`reset`。题材清单只能用 `set article_types` 整体替换 |
| `new --slug … [--type …]` | `--type` 为本专栏登记的题材键，单题材专栏可省略。按[建文说明](../skills/write/szw-new-article/SKILL.md)从[文章模板](../skills/write/szw-new-article/templates/ARTICLE.md)登记文章，可接收 `--from-inbox` 和 `--series`。用 `--from-file` 导入一份点名的初稿时须选 `--approach`，局部修改另用 `--scope` 或 `--scope-whole` |
| `progress`、`help` | [进度](../skills/write/szw-progress/references/state-schema.md)有 `active`、`article`、`completed`、`validate` 四个视图。默认帮助只查静态目录并返回[意图表](adr/ADR-20261222-intents.md) `intents`。`help --next` 才读取专栏，在文章目录内先推荐该稿并以 `selected_by` [说明依据](adr/ADR-20261222-next-scope.md) |
| `prepare`、`commit` | 依次处理 [discuss](../skills/write/szw-discuss/references/brief-schema.md)、[research](../skills/write/szw-research/references/research-schema.md)、[outline](../skills/write/szw-outline/references/outline-schema.md)、[write](../skills/write/szw-write/references/write-schema.md)、[review](../skills/write/szw-review/references/review-schema.md)。各阶段链接给出 Markdown 与 JSON 输入 |
| `handoff <阶段> --slug <标识>` | [查证、写稿、审稿](#handoff)可在普通准备后请求已授权的 CLI 返回候选，不写专栏 |
| `abort discuss` | 用 `prepare discuss --action abort` 单独准备，附确认与理由，移动原稿到 `articles/archived/<slug>/` 并更新两表 |
| `recover "$target"` | [检查中断写入](../skills/write/szw-init/SKILL.md)，显式指定实际根目录，默认只读 |

单独请 `szw-discuss` [追问选题](../skills/write/szw-discuss/references/topic-grill.md)时，只需本轮对话，不调用 CLI，不读写专栏。作者明确要求参考当前稿件时才检查格式并执行只读准备。

## 安装、发现与协作

从仓库根用 [`distribution/build.py`](../distribution/build.py) 构建离线 ZIP。只分发 [`install.py`](../distribution/install.py) 所列运行文件、安装器、许可、[用法](../distribution/README.md)和 `manifest.json`。清单逐项记录 SHA-256，须从可信来源取包。只运行解压目录里的安装器。用 `--project "$target"` 选已有项目根或用 `--user` 选个人目录，至少指定一个宿主。

| 宿主 | `--host` | 相对项目根或个人目录 | 静态帮助 |
|---|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `claude` | `.claude/skills/` | `/szw-help` |
| [Codex](https://learn.chatgpt.com/docs/build-skills) | `codex` | `.agents/skills/` | `$szw-help` |

按[安装决定](adr/README.md#install)先检查包及目标，已有专栏须通过包内核心的格式检查。`install` 在各目录安装完整十包、核心和 `.szw-manifest.json`。原包 `verify` 核对安装清单、文件集和字节。结束在途写作后用更高版本 `upgrade`，不接管手动副本。按实际目录独立加锁、发布和报告，普通失败尝试回滚。冲突为 9，写入失败为 11，混合失败优先 11。若保留 `.szw-install/`，停用该处并按诊断保护原件、核对现场。只重试失败处。

[宿主验收](../tests/writing/README.md#r04)在项目中核实实际来源、根目录调用和升级后从文章目录重新调用。个人安装仅在临时 HOME 离线验证。`--host gemini` 只选择共享目录，同选 Codex 时仅处理一次。`.gemini/skills/` 同名项会阻止共享目录安装。Gemini 客户端由作者手动使用，不作调用或实测。

**可离线工作。** 有本地资料时，记录出处和核验范围。没有依据的外部事实标记为未核验，不生成虚构的检索记录。联网、子代理和特定宿主的钩子均不承担唯一的发布检查。

<a id="handoff"></a>

## 阶段授权与交接

**每条指令独立选工具。** 在同一专栏换工具时，重新 `check`、按同一 `slug` 选稿并准备，核对 `article`、`artifacts`、`context`、`changed` 和 `stale`。阶段提交返回 `slug`、`stage`、`status`、`written`、`stale` 和 `next_action`。入口说明实际产物与未决项。查询沿用各自的只读返回。见[跨工具接续](../skills/write/szw-help/references/commands-catalog.md#跨工具接续)。手动选择不受下列适配器限制，也不修改持久配置。

**可选自动调用。** 通过 [`szw-config`](../skills/write/szw-config/SKILL.md) 可分别设置 `stages.research`、`stages.write`、`stages.review` 的 `tool`、`model` 和 `auto`。默认 `current/default/false`。只有 `claude` 和 `codex` 能自动调用。`current` 沿用现有模型，`gemini` 仅供手动接续。缺项不继承残缺授权，非法配置拒绝读取。只用过滤后的配置。能修改专栏 `.zero/szw-config.json` 的人也能改变授权，接手不熟悉的专栏先与作者核对。

**开启单项。** 选择工具和模型后，用 `config get stages.research` 读回。向作者说明后续发送范围与额度消耗。若作者确认查证使用 `codex/default`，执行 `config set stages.research.auto true --expect-tool codex --expect-model default`。锁内核对目标，缺参退出 2，非法组合 3，目标变动 10。授权持续到关闭或改变目标。改动工具或模型时同步关闭该阶段，同值保留。关闭用 `config set stages.research.auto false`。

**执行条件。** 作者指定本次手动、只问、仅准备、取消、手改重验及缺前置时均不发送。普通准备的 `context.execution` 为 `handoff` 时从 `context.settings` 核对目标，还须作者明确要求执行。原宿主用 `handoff research --slug 2026-12-sample` 等命令，stdin JSON 带原 `version`。若有 `--rerun` 或 `--section S2`，准备、交接与提交须一致。[交接核心](../skills/write/szw_core/handoff.py)按普通提交要求验证当前状态和版本，外部调用期间不持写锁。

| 阶段 | [筛选出的材料](../skills/write/szw_core/materials.py) |
|---|---|
| `research` | 当前题材的名称和说明，01 的主张与编号，按文章及编号同时匹配的公开出处和摘录。可在 stdin JSON 增加 `"claims":["C1"]`，省略取全部，空集、重复或未知编号拒绝。局部结果仅供参考。重排主张后重新核实旧证据 |
| `write` | 当前题材的名称和说明，意图、01 的承诺、读者收获和本次方式、对应提纲（含读者问题、出处和图位）、主张、02 里对应的整段证据和诊断（主张原文、每条出处的位置、日期与核验状态、反证、冲突状态和作者的决定）、已确认风格（建栏样稿习惯带来源名和日期）及必要的现稿、返修意见。局部修改的导入稿[不发保留的节](adr/ADR-20261223-handoff-sections.md)。分节按 `Core claim` 筛选，合并证据卡无法拆分时转手动 |
| `review` | 当前题材的名称和说明，当前正文、意图、结构（含读者问题、出处和图位）、相关主张和 02 里对应的整段证据和诊断，附审稿标准。局部修改的导入稿不发保留的节 |

**写稿方式。** 标准输入可带 `mode`，省略时所选范围的正文齐全且有效为 `polish`，否则为 `draft`，见[交接决定](adr/ADR-20261226-handoff-intent.md)。升级后第一次交接前先告诉作者，写稿新增了承诺、读者收获和方式。

**隔离条件。** 作者须确认所选文本可公开。核心检查私有路径、敏感参数和凭据等迹象，仅选简单公开 HTTP(S) 出处。发送材料、任务和语言走标准输入，不传整个准备结果、版本、当前题材说明以外的配置、编辑规则、旁稿、历史（含旧 02 快照）、预研记录、导入原件、衔接改动或风格候选。证据库条目的位置和核验日也不发送。题材说明同样经过外发检查。[传输模块](../skills/write/szw_core/transport.py)从可信 PATH 定位 CLI，在专栏外的临时空目录用固定受限参数和精简环境启动，由 CLI 自行使用本机登录。空输入预检限 10 秒，只接受 Claude Code 2.1.332 或 Codex CLI 0.162.1。Codex 检出个人全局指引、版本不符或隔离无法确认时不发。正式请求限 120 秒，只取一次候选。此限制仅针对接收端的自动交接。

**本地复核。** 接收端只能返回 `{"content":"阶段 Markdown"}`。核心检查结构、范围和返回字段，发送前、返回后及原宿主提交时分别复核原版本。原宿主核对内容和作者决定，组装已有提交请求。未获作者接受的 H 风险或仍含 HIGH 的通过结论不能放行。失败保留原件，说明需要人工核对的编号、章节和应带回的结果，不自动重试、换工具或换模型。

## 专栏文件与状态

新建由 `init` 自行检查目标，不能把格式检查失败当成重建许可。已有专栏在读取任何业务资料前先运行 `check`。对话和 CLI 都遵守[格式决定](adr/ADR-20261216-format.md)，从调用者目录向上遇到最近的 `.zero` 或中断现场就地判断。`.zero/FORMAT` 和 `.zero/szw-config.json` 必须是独立普通文件，标志严格为 `2` 加一个 LF。缺失、未知格式、异常链接或有中断记录均停止，不回溯外层。旧项目不读业务资料、不查询、不刷新、不写入或迁移，另选独立目录建栏。新版只用过滤后的配置，不读本机设置，不回显旧字段或私有路径，修改无关项时保留原数据。

**文件格式。** 通过根检查后，核心在解释每份受管输入前核对其[格式号](adr/README.md#output-format)。新文件沿用数字 2。普通 Markdown 以 `<!-- szw-format: 2 -->` 和换行开头，`ARTICLE.md` 在 frontmatter 记录 `format_version: 2`，受管 JSON 在顶层记录同名整数。双指引和忽略规则保留原文，只标记套件生成的部分。作者原始素材逐字保留。阶段提交的 `content`、准备返回的正文与阶段依赖摘要都不含格式行，准备版本仍绑定磁盘原字节。

旧版或无标记的文件按原语义直接使用，不批量升级、不因版本单独追问。文件版本超前时提示升级工具。出现矛盾或不能确定含义时，指出受影响的文件、选项和影响，等作者选择后再继续。格式错误为 9，过期的提交版本仍为 10。配置中的 `version` 和发行包版本分别描述配置和软件，均不决定手动选择哪个工具。

| 位置（相对专栏根目录） | 约定 |
|---|---|
| `COLUMN.md`、`EDITORIAL_CONTEXT.md`、`ROADMAP.md` | 专栏定位（含建栏时的题材和平台）、按 `§N.M` 编号的编辑规则、作者选题计划 |
| `.zero/szw-config.json` | 题材清单 `article_types`、默认平台、写作语言和分阶段授权 |
| `CLAUDE.md`、`AGENTS.md`、`.zero/guides.json` | 双指引与受管块生成摘要。区外原文、未选区和换行原位保留 |
| `articles/<slug>/ARTICLE.md` | [单篇元数据](../skills/write/szw-new-article/references/article-md-schema.md)、主旨、素材与变更日志。局部修改稿确认过的衔接改动记在 `bridges`。阶段原文的 SHA-256 与依赖摘要写在 `stages`，过期阶段列入 `stale`。导入稿另有 `approach`、`edit_scope`、`original_source`、`original_sha256`，前两项[只在讨论提交时可改](adr/ADR-20261223-approach-change.md)，后两项始终不变 |
| `articles/<slug>/00-original.md` | 仅导入稿。[作者原稿的原字节](adr/ADR-20261222-original.md)，不加格式行，建文后套件不再写。五阶段准备核对校验值并返回全文，不进入交接材料 |
| `articles/<slug>/01-brief.md` 至 `05-review.md` | 依次保存选题、查证、大纲、草稿和审稿。01 列表顺序定义 C1…Cn，02、03 可引用子集或组合。03 的 `### §n.` 和 04 的 `## §n.` 定义节号，05 按 S 编号定位。01 [另须有四节](adr/ADR-20261223-brief-sections.md)，02 按[诊断字段](adr/ADR-20261223-diagnosis.md)检查，03 按[节字段](adr/ADR-20261223-outline-fields.md)检查，出处逐条对照 02 |
| `.zero/STATE.md` | 活动稿与最近完成分表。下一步包含目标 `slug`。提交时只更新最新表中的目标行，不覆盖旁稿 |
| `.zero/.continue-here`、`.zero/writing-history/<slug>/` | 可识别唯一有效的暂停记录。写稿保存全文或单节快照，手改重验补存 `manual`，整篇覆盖前补存 `kept`，`progress history` 只读取回。更新 02 时旧报告存为 `research-NN-<时间>.md`，不参与写稿快照的编号、索引和审稿对比。暂停、恢复写作入口仍在规划 |
| `.zero/scouting/<name>.md` | [近期选题预研记录](../skills/write/szw-research/references/scouting.md)，不属于任何文章。作者确认后由 `scout save` 写入，同名不覆盖，首次保存时才建目录 |
| `.zero/style-profile.md`、`.zero/evidence/`、`glossary/`、`editorial-adr/` | [风格档案](../skills/write/szw-review/references/style-profile-schema.md)、[可复核证据](../skills/write/szw-research/references/evidence-bank.md)、术语和编辑决定。写稿只用已确认的风格规则，候选频次不产生授权 |
| `inbox/pending/`、`inbox/done/`、`series/<name>/INDEX.md` | [登记文章、索引与所需系列关联后再移件](adr/ADR-20261216-inbox.md)。原件逐字保留，目标重名不覆盖，重复来源不重建，已有系列行不重复追加 |
| `published/<slug>/`、`published/quick/<slug>/` | 规划中的长文和短评本地交付位置，按选择生成 `blog.md`、`wechat.md`、`x.md`、`xhs.md` |
| `articles/<slug>/RETRO.md`、`.zero/audits/`、`summaries/` | 规划中的复盘、审计和周期汇总 |

核心采用[蓝图](../study/fan.md)的 12 种状态。新建、五阶段、返修与讨论弃稿有实际入口。

```text
created → brief_done → research_done → outline_done → draft_done
outline_done → drafting → draft_done（正文缺节时）
draft_done → review_failed → draft_done → 复审
draft_done → review_passed → 改稿后回到 draft_done
进行中的稿件 → 确认弃稿 → archived
```

- 进入 `brief_done` 和 `outline_done` 分别要求作者确认表达意图和大纲。查证缺证不得通过，残余高风险须作者明确接受。未解决弱节不能提交大纲。每节须有读者问题、出处、反例和读者收获，没有正文的旧大纲补齐后才能起稿。缺有效 01–03 不得起稿或润色。存在 HIGH 问题不能通过审稿。
- 起稿可以只存部分章节。全文提交带 `partial: true`，或用 `--section S2` 写 04 还没有的节，状态为 `drafting`，写齐后进入 `draft_done`。`drafting` 不能审稿，下一步指向第一个待写的节。仍有效的完整正文不能被缺节的稿件替换。
- 局部修改的导入稿以标题为范围时，原标题下移到节标题之下，范围外的文字与原稿逐字相同，例外只有经作者确认、记入 `ARTICLE.md` 的 `bridges` 衔接改动。
- 润色提交返回 `check`，列出数字、链接、引语和代码的增减，中文数字不比，只提示不拦截。快照不自动清理。
- 另有三种状态仅实现核心规则。进行中可暂停到 `paused`，恢复时须核对原状态和前置。只有同版审核、终稿确认和所选平台本地成品齐备后才可进入 `published`，再正常完结到 `completed`。两个终态 `completed`、`archived` 在最近完成表分别记为 `published`、`archived`。
- R07 交付建文时的原件保存、来源与方式记录、讨论承接和前置门禁，R10 交付讨论提交时改方式和范围，R11 的代码已让查证按方式使用原稿，R12 的代码已让大纲按方式使用原稿，并把修改范围映射到 S 编号，R13、R14 的代码已让写稿和润色按方式使用原稿、范围外逐字保留。仍留给后续单元的有审稿按方式和范围使用原件、核对标题承诺和终稿确认（R17），配图（R15），暂停和恢复（R16），还原原标题级别（R19），原件进入交接材料（须另行决定）。
- R09、R11 的验收状态以[路线图](roadmap.md)为准。`scout` 命令组只算时间窗、归并链接和存取预研记录。核心不联网，查找由宿主完成，[请求预研或查证即同意联网](adr/ADR-20261223-network.md)。
- R08 按意图表区分问进度、继续写、找选题、润色、配图和审稿，两个导航入口停在建议。「找选题」指向 `/szw-research`。配图（R15）和恢复暂停稿（R16）仍在规划。
- 各阶段按题材细化尺度、暂停续写、终稿审批、配图校验、交付与正常完结均留待后续验收。素材转文和既有系列关联也不代表 [R21 灵感收集](roadmap.md#r21)或 [R23 系列创建与管理](roadmap.md#r23)完成。短评有独立规划，仍须建栏和核对事实。

## 读写与失败处理

1. **定位。** [选稿](adr/ADR-20261216-routing.md)依次看显式 `--slug`、当前文章目录、唯一有效暂停记录、唯一活动稿。明确目标无效或索引冲突即停。多稿有歧义时列出标题、状态、标识和下一步，由作者选择。进度优先推荐返修、暂停，同级按最久未触碰排序。不带 `--slug` 的 `help --next` 在文章目录内先推荐该稿。推荐不授权写入。
2. **准备。** [准备版本](adr/ADR-20261216-version.md)绑定规范化根路径摘要、格式、文章、阶段、动作、范围、目标索引行、实际依赖和可能写入的文件，区分缺失和空文件。`prepare` 始终只读。重做的 `--rerun` 或单节的 `--section S2` 须在两端一致。只改 S2 时保留其他字节。写稿的 `mode` 是 JSON 字段。
3. **提交与重验。** 先展示 `changed` 中的文件和新旧摘要，按[依赖规则](adr/ADR-20261216-freshness.md)识别 `stale`。保留手改时，在该阶段的准备和提交两端都用 `--action revalidate`，去掉 `--section` 和 `--rerun`。04 的手改经重验后另存 `manual` 快照。按原文重新核验，附明确确认及阶段所需字段，不传替代正文。普通提交、重验和讨论归档均须在 stdin JSON 中原样回传对应的 `version`。重验更新元数据和索引，保留原文。上游实质变化时回到该阶段，保留下游并标为过期，改稿须复审。相同有效内容不重复记账。更新已有的 02 须带 `updated_claims`，没有声明的主张段落逐字相同才放行，见[更新决定](adr/ADR-20261223-report-update.md)。
4. **双指引。** 按[预览规则](adr/ADR-20261216-guides.md)逐块核对差异。替换手改块、缺可信摘要的差异块或删除废弃块须逐项同意。`--force` 不豁免。仅对原选区用 `guides --apply` 回传本次 `version` 和 `confirm` 列表。文件、摘要、模板、选区或候选变化时重新预览。任一目标标记损坏，两份都停写。
5. **写入与恢复。** [短锁、恢复记录和逆序撤销](adr/ADR-20261216-recovery.md)覆盖建栏、配置、指引、阶段稿、索引、证据、预研记录、风格、历史、归档和素材移动。发布前记录原件与变更，每次替换、创建、移动和撤销均复核，拒绝覆盖外部新内容。普通失败尝试整体回滚。中断或无法安全还原时保留现场，阻止后续业务操作。

`recover "$target"` 报告 `pending`，有记录时核对 `action`、`paths` 和 `conflicts`。确认归属、没有冲突且作者同意后才加 `--apply`。未提交执行 `rollback`，已提交仅 `cleanup`。即使建栏中断缺标志，也只处理与本目录匹配的合法建栏记录。外部修改或凭据冲突时，保留原件和记录，不自行删除。恢复后重新检查、准备并确认。

写入需要 POSIX 目录锁与同文件系统硬链接。素材和归档移动还需排他改名，见[系统分支](../skills/write/szw_core/moves.py)。不支持时停止并尝试回滚。锁只协调套件内的写入，外部编辑仍可能在检查之间发生。禁止把写入现场和备份纳入 Git 或安装包。

**退出码。** 业务动作成功退出 0，stdout 是 JSON。失败时 stdout 为空，stderr 给出原因、目标和处理提示。阶段提交先检查根和中断现场，再查参数、输入、版本、当前状态和写入条件。按[错误决定](adr/ADR-20261216-exit.md)保留同义码，各操作细分见对应 `SKILL.md`。

| 退出码 | 典型情形与处理 |
|---|---|
| 1、2、8 | 建文遇未建栏或旧版、重名、索引损坏。分别核对目标、已有登记、索引 |
| 4、5、6 | 如写稿推进值非法或 02 诊断字段有误，审稿通过与 HIGH 冲突、缺证或来源冲突未解决，现状态不允许显式推进。核对输入与当前稿件 |
| 9 | 定位、格式、结构、确认或状态冲突。交接未获授权、工具不可用、材料或候选不合规时按提示转手动 |
| 10 | 版本缺失、过期或错用。重新准备或预览，重新核对并确认，禁止给旧结果补签 |
| 11 | 锁、写入或恢复异常。停止操作，先只读检查现场 |

字段变化须同步核心读写方、模板、各包 `references/*-schema.md`、帮助、蓝图及回归样例。更改模板时逐项复核样例差异。

## 验证约定

每个改动的 Skill 都要运行仓库校验。以 `szw-outline` 为例，若存在触发样例则一并检查。

```bash
skill_dir=skills/write/szw-outline
python3 -B skills/basic/update-skills/scripts/quick_validate_skill.py "$skill_dir"
if test -f "$skill_dir/evals/trigger-evals.json"
then
    python3 -B skills/basic/update-skills/scripts/validate_trigger_evals.py "$skill_dir/evals/trigger-evals.json"
fi
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
python3 -B tests/writing/replay_r01.py
```

从仓库根运行[写作回归](../tests/writing/README.md)。先用最终入口复验 R02，再跑完整套件，核对发现数量、跳过和预期失败。R01 的 32 步用本地固定提交 `e0de1d1` 隔离重放。旧指引与链接仅按该提交解释，冻结样本不随新版更新。

- 脚本测试由 `tempfile` 在 `/tmp` 下创建一次性专栏。断言退出码、约定的标准输出、生成的 Markdown、状态变化及失败时应保持不变的文件。禁止在本仓库或作者真实专栏运行写作流程。
- 对话测试记录作者原话、已知资料、应追问内容和必须停下的位置。对照分析文章与个人随笔，避免把所有题材套进同一份问题清单。
- 宿主安装与发现按 R04 记录。[R05](../tests/writing/README.md#r05) 依靠例行回归核对阶段输入、输出、可选授权和失败处理。不要求另做真实 CLI 互调或固定顺序切换。
