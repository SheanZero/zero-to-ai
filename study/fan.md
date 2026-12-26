# 写作工作流 Skills 蓝图

> 初稿于 2026-05-06，现行说明更新于 2026-12-26。§2–5 列出 26 项能力和 12 种文章状态，§9 定义目录布局。v1.0、v2.0、v3.0 只表示初稿分组。安装和调用请看[使用说明](../README.md)与[帮助目录](../skills/write/szw-help/references/commands-catalog.md)，验收状态见[交接记录](../work/HANDOFF.md)和[路线图](../specs/roadmap.md)。

## 写作入口与安装

用[离线包](../distribution/README.md)安装 **10 个 Skill 包和同版 `szw_core/`**。可选项目级 `--project "$target"` 或个人级 `--user`。Claude Code 用 `.claude/skills/`，Codex 用 `.agents/skills/`，两处独立核验和升级。共享核心没有 `SKILL.md`。技能负责对话、判断和确认，专栏读写统一走[核心 CLI](../skills/write/szw_core/cli.py)。使用移动后的安装位置也须保持这个布局。旧自动化须按[差异表](../tests/writing/differences.md)改接新版。

| 作者要做什么 | 对话入口 | CLI 操作 |
|---|---|---|
| 建栏，或仅预览、刷新双指引 | [szw-init](../skills/write/szw-init/SKILL.md) | `init`、`guides` |
| 查看、调整专栏配置 | [szw-config](../skills/write/szw-config/SKILL.md) | `config` |
| 建文前找近期选题角度，存取预研记录 | [szw-research](../skills/write/szw-research/SKILL.md) | `scout window`、`scout save`、`scout list`、`scout show` |
| 建文，可用现有素材或关联已有系列 | [szw-new-article](../skills/write/szw-new-article/SKILL.md) | `new` |
| 查看进度、核对文章 | [szw-progress](../skills/write/szw-progress/SKILL.md) | `progress` |
| 查用法，按需推荐下一步 | [szw-help](../skills/write/szw-help/SKILL.md) | `help`、`help --next` |
| 独立追问、确认意图或明确弃稿 | [szw-discuss](../skills/write/szw-discuss/SKILL.md) | 口头追问无需 CLI。已建文用 `prepare discuss`、`commit discuss` 或 `abort discuss` |
| 查证、编排大纲 | [szw-research](../skills/write/szw-research/SKILL.md)、[szw-outline](../skills/write/szw-outline/SKILL.md) | 分别对 `research`、`outline` 执行 `prepare` 和 `commit` |
| 写稿、反方审稿、按节返修并复审 | [szw-write](../skills/write/szw-write/SKILL.md)、[szw-review](../skills/write/szw-review/SKILL.md) | 分别对 `write`、`review` 执行 `prepare` 和 `commit` |

查证、写稿和审稿可在普通准备后请求 `handoff` 返回候选。它不新增对话入口或文章状态，授权与执行见 §10–11。

## 1. 命名规范与使用边界

### 1.1 命名规则

| 项 | 规则 | 示例 |
|---|---|---|
| 对话请求 | Claude Code 用 `/szw-help`，Codex 用 `$szw-help`。选稿时附实际标识 | `/szw-discuss 2026-12-sample` 或 `$szw-discuss 2026-12-sample` |
| 核心操作 | 命令统一加前缀 `python3 -B "$installed/szw_core/cli.py"` | `prepare discuss --slug 2026-12-sample` |
| 专栏根 | `Column/` 代表建栏时所在的目录 | `Column/.zero/FORMAT` |
| 阶段产物 | `articles/<slug>/NN-name.md` | `01-brief.md`、`02-research.md` |
| 编辑决定 | `editorial-adr/NNNN-slug.md` | `0001-no-data-dumping.md` |

将本次实际加载的 `SKILL.md` 绝对路径去掉文件名和技能目录即得 `$installed`。在专栏根和文章子目录都保留调用者工作目录。开发和验证只使用 `/tmp` 的隔离安装及合成专栏，不在仓库、安装目录或真实专栏运行写作流程。

### 1.2 首次读取前检查格式

已有专栏先在根或子目录运行 `python3 -B "$installed/szw_core/cli.py" check`。对话和脚本均在通过检查后才可用返回的 `root` 内经核心核验的配置、暂停记录、索引、指引或稿件。默认静态帮助和只凭对话的选题追问无需访问专栏。

- 遇到最近的 `.zero` 或未恢复的写入现场就地判定。`.zero/FORMAT` 严格为 UTF-8 数字 `2` 加一个 LF。格式标志和 `.zero/szw-config.json` 均须为独立普通文件。配置中的版本不能代替格式标志。
- 旧版、缺文件、未知格式、异常链接或未恢复现场均停止，不回退外层专栏。旧版保留原件，另选独立目录建栏。不查询、刷新、补标志、扫描迁移或就地升级。新建和中断检查分别见 §3.1 和 §8。
- 建栏、刷新、首次或再次讨论均不访问、推荐或更新外部知识库。只使用过滤后的配置，忽略新版混入的旧专属字段和可选输入，不回显旧键或本机路径。保留编辑规则、证据、术语、风格、作者原话和原稿。

## 2. 能力总览（9 类，26 项）

**粗体**为当前 10 个主入口。其余 16 项为规划，名称用于定位初稿，不能据此调用。系列创建与管理是两项能力，规划共用一个入口。双指引刷新、独立追问分别由建栏、讨论承接，不单计包数。

| 类别 | 数量 | v1.0 | v2.0 | v3.0 |
|---|---|---|---|---|
| 专栏生命周期 | 3 | **szw-init** | — | szw-stats / szw-summary |
| 创建入口 | 2 | **szw-new-article** | 创建系列（原名 szw-new-series） | — |
| 文章主流水线 | 7 | **szw-discuss** / **szw-write** / szw-publish / szw-complete | **szw-research** / **szw-outline** / **szw-review** | — |
| 轻量出口 | 2 | — | szw-capture / szw-quick | — |
| 长期资产 | 4 | szw-context / szw-adr | — | szw-glossary / szw-evidence-bank |
| 进度路由 | 3 | **szw-progress** / szw-resume | — | szw-pause |
| 复盘 | 2 | — | — | szw-retro / szw-audit |
| 系列管理 | 1 | — | — | szw-series |
| 配置 | 2 | **szw-help** / **szw-config** | — | — |
| **合计** | **26** | **12** | **6** | **8** |

## 3. v1.0 基础设计（12 项）

### 3.0 Article 状态机

每篇由 [ARTICLE.md](../skills/write/szw-new-article/references/article-md-schema.md) 记录 `status`。专栏的 [STATE.md](../skills/write/szw-progress/references/state-schema.md) 用 `Active Articles` 记录 10 个活动态，用 `Recently Completed` 记录最近 10 条终态。每次写入都要保持两处一致。首次写作依次讨论、查证、确认大纲、起稿、审稿。核心还会校验尚无对话入口的状态转换。

| 状态 | 进入条件 | 下一步 |
|---|---|---|
| `created` | `new` 已登记 | 讨论 |
| `brief_done` | 已确认意图并提交 01 | 查证 |
| `research_done` | 02 有证据且风险已处理 | 大纲 |
| `outline_done` | 03 已确认且无未决弱节 | 起稿 |
| `drafting` | 04 只含 03 的部分章节且当前有效 | 写第一个待写的节 |
| `draft_done` | 提交 04，含审后实质改稿 | 审稿 |
| `review_failed` | 05 退回 | 按实际问题返修 |
| `review_passed` | 05 通过且对应同版正文 | 待作者确认终稿，交付在规划中 |
| `paused` | 从上述八态之一暂停并保存原状态（规划） | 仅按原状态恢复，先核对前置 |
| `published` | 同版审核、作者确认、全部本地平台稿就绪（规划） | 仅正常完结 |
| `completed` | 已发布后正常完结（规划） | 终态，`Disposition` 记 `published` |
| `archived` | 进行中经作者明确确认弃稿，暂停稿须先恢复 | 终态，`Disposition` 记 `archived` |

已发布和两种终态不能再改稿。手改、过期、退回与重验见 §7。多稿按 §6 定位，推荐顺序不赋予写入权限。

### 3.1 `szw-init` 建栏与独立刷新

专栏建在当前目录，不询问其他位置。先问作者有没有其他专栏，取得同意后用 `inspect` 只读查看其设置，文章只读作者点名的，用来查重叠和挑选可沿用的内容。确认定位、读者、题材、平台、语言、选题和编辑规则。题材由作者自定义，[跨领域示例](../skills/write/szw-init/references/article-types.md)只供参考。作者可提供节选，原稿和笔记保留原位，不自动扫描或收录。示例编辑决定逐条确认，默认不选。作者也可点名样稿，按[样稿方法](../skills/write/szw-init/references/sample-style.md)逐条确认表达习惯，接受的写入风格档案。取消不写入。

- **建栏**用 `init`，只写当前目录，没有目录参数。`--profile` 由标准输入传入[定位字段](../skills/write/szw-init/templates/README.md)，其中 `article_types` 必填。`--name` 可省略。编辑规则按 `## N.` 章节和顶层条目编号，引用写作 `§N.M`。核心检查当前目录和祖先，拒绝既有或嵌套专栏、同名资料、受管标记和异常链接。一次生成 §9 初始布局，只生成 `CLAUDE.md` 和 `AGENTS.md` 两份指引，`AGENTS.md` 兼供 Codex 与 Antigravity（后者手动使用，未实测）。已有未标记的指引和忽略文件仅在末尾追加。核对 `root`、`format`、`created` 和 `decisions`。
- **独立刷新**通过 §1.2 后直接用 `guides` 只读预览。按[双指引规则](../skills/write/szw-init/templates/guides.md)展示差异。可重复 `--only 文件名:区块名` 缩小范围。手改块、缺可信摘要的差异块以及待删除块须逐项征得同意。`--force` 也不能跳过。异常标记阻断整次更新。
- **应用**在原命令加 `--apply`，通过标准输入回传原 `version` 和明确同意的 `confirm` 数组。两份指引和摘要共同提交，区外和未选内容逐字原位保留。拒绝时取消或重选后再预览。目标、摘要、选区、模板或候选变化均须重新核对。

### 3.2 `szw-new-article` 建文

确认标识、题目、题材和平台。`slug` 只含小写英文字母、数字和连字符，首字符不能为连字符，排除 `quick` 和 `archived`。题材须是本专栏配置 `article_types` 中登记的键，只有一个题材时 `--type` 可省略，没有内置类型。平台取 `blog`、`wechat`、`x`、`xhs` 的非空无重复子集，缺省取过滤后的 `default_platforms`。

`new --slug 2026-12-sample --type essay --title "雨后的河堤"` 在 `articles/2026-12-sample/` 建立 `ARTICLE.md` 并登记活动行。下一步是 `/szw-discuss 2026-12-sample`。

可选 `--series engineering` 关联已有 `series/engineering/INDEX.md`，`--from-inbox idea` 转入 `inbox/pending/idea.md`。**先登记文章、活动行和所需系列关联，再按原字节移动到 `inbox/done/idea.md`**。同一来源即使换标识也不得重复建文。重名不覆盖，失败和中断按 §8 处理。详见[素材决定](../specs/adr/ADR-20261216-inbox.md)。

**导入已有初稿**用 `--from-file` 点名一份专栏外的文件，与 `--from-inbox` 二选一。作者须用 `--approach` 选定起草方式，没有默认值。

| `approach` | 含义 | 修改范围 |
|---|---|---|
| `from_scratch` | 从零起草，原稿当素材。想法建文固定为这一种 | 不带 |
| `keep_stance` | 保留原有立场，调整结构和表达 | 不带 |
| `partial_edit` | 局部修改 | `--scope` 点名原稿标题，可重复。原稿没有标题时用 `--scope-whole` |

核心先核对参数组合，再读来源。路径跟随链接，须为非空的 UTF-8 普通文件，不能位于任何 `.zero/` 或本专栏的 `articles/`、`inbox/done/`、`published/`。作者的文件只读不动，诊断只用文件名。原件按原字节存为 `00-original.md`，`ARTICLE.md` 追加 `approach`、`edit_scope`、`original_source`、`original_sha256`。前两项只在讨论的普通提交里可以改，后两项始终不变。同一份原件不能同时属于两篇进行中的文章，`--from-inbox` 也按原字节核对。

五个阶段的 `prepare` 返回方式、范围和原件全文，各入口只当材料读。原件被改动或缺失时准备和 `progress validate` 以 9 停下，请作者还原，准备后才变化的以 10 拒绝。弃稿不因原件内容受阻。导入稿仍从 `created` 开始，缺有效 01–03 不能起稿、润色或审稿。讨论提交时可以换起草方式和修改范围，01 正文不变也可以，已有 02–05 随之过期。查证按方式使用原稿：从零起草只当线索，保留立场时查事实、列反证，局部修改只查 01 的主张，原稿都不能当外部事实的证据。大纲同样按方式使用原稿，局部修改把每个原稿标题对应到 S 编号，见[标题对应](../specs/adr/ADR-20261223-outline-original.md)。R13、R14 的代码已让写稿按方式使用原稿，局部修改的导入稿把原标题下移到节标题之下，范围外的文字与原稿逐字相同，例外只有作者确认过、记入 `ARTICLE.md` 的 `bridges` 衔接改动。仍留给后续单元的有审稿按方式和范围使用原件、核对标题承诺和终稿确认（R17），还原原标题级别（R19），原件进入交接材料（须另行决定）。详见[导入](../specs/adr/ADR-20261222-draft-import.md)、[原件](../specs/adr/ADR-20261222-original.md)、[方式](../specs/adr/ADR-20261222-approach.md)和[方式变更](../specs/adr/ADR-20261223-approach-change.md)四项决定。

### 3.3 `szw-discuss` 选题追问、简报与弃稿

独立追问只用本轮材料和[选题九问](../skills/write/szw-discuss/references/topic-grill.md)，无需建文，不运行命令。只有作者点名要用某份预研记录时例外，先 `check` 再只读打开那一份。已建文章用 `prepare discuss`。首次先从作者的话、素材、原件和点名的预研里取已有答案，列出已知与缺口，只追问影响判断的缺口。`context.scouting` 列出预研清单，作者点名后才读全文，没有预研也照常讨论。再讨论先[对照 01–04](../skills/write/szw-discuss/references/multi-round.md)，围绕差异或作者选定方向追问。保留作者原话，不打开材料中的路径或链接。

展示[选题稿](../skills/write/szw-discuss/references/brief-schema.md)及问答。01 除主旨和主张外，须各有一节非空的 `Reader Payoff`、`Promise`、`Evidence Needed` 和 `Out of Scope`，没有内容时写明原因，提交和重验都检查。冲突未解决时不提交。仅在作者明确认可表达意图和保存内容后用 `commit discuss`，`confirmed` 为 `true`。正式提交写 01、回填命题、按需同步平台，接着查证。

停止讨论或取消保存不会弃稿。作者明确要求弃稿时另走 `prepare discuss --action abort`，说明移动范围，核实稿件及理由。`abort discuss` 接收此次版本、`confirmed: true` 及单行 `reason`。文章连同附件移到 `articles/archived/<slug>/`，活动行转入最近完成表。

### 3.4 `szw-write` 起稿、润色与分节返修

缺有效的 01–03 不得起稿或润色。用 `prepare write` 核对论点、证据、章节、术语、编辑规则和已确认风格。`commit write` 的 JSON 用 `mode` 选择 `draft`、`polish` 或 `both`，另带正文和修改摘要。每节核对读者收益，润色要保留原意、引文和事实边界。正文和润色结果先展示，作者同意后才提交，作者当轮要求直接保存时除外。做法见[起草与逐节协作](../skills/write/szw-write/references/drafting.md)和[润色规则](../skills/write/szw-write/references/polish.md)。

默认一次写完全部章节，作者要求时逐节写、逐节存。缺节的全文提交带 `partial: true`，`--section S2` 可以写 04 还没有的节，由核心按 03 的先后插入，状态为 `drafting`，写齐后进入 `draft_done`。仍有效的完整正文不能被缺节的稿件替换。对现稿只改一节时，准备和提交两端都加 `--section S2`，只替换[有标题的整节](../skills/write/szw-write/references/section-naming.md)，其余字节保持不变。`/szw-write 2026-12-sample S2 --mode polish` 是对话建议，CLI 用 `--section S2` 和 JSON 的 `mode`。`mode` 为 `polish` 的提交返回 `check`，列出数字、链接、引语和代码的增减，只提示不拦截。内容改变后按[写稿约定](../skills/write/szw-write/references/write-schema.md)保存历史，原审核过期，须复审。旧稿用 `progress history` 只读取回，确认后按普通写稿提交恢复。见[状态](../specs/adr/ADR-20261226-drafting.md)、[正文写法](../specs/adr/ADR-20261226-partial-body.md)和[快照](../specs/adr/ADR-20261226-draft-history.md)三项决定。

### 3.5 平台交付（规划）

R19 仅打包同版已审且作者确认的终稿。检查每个平台的引注和图片，全部本地稿就绪才登记，作者自行上线。

### 3.6 完结与归档（规划）

R20 处理正常完结与通用弃稿归档，分别维护两种终态和计数。当前只有 §3.3 的讨论弃稿入口。

### 3.7 编辑规则（规划）

R24 维护 `EDITORIAL_CONTEXT.md` 中的定位、术语、禁写范围及风格。与已有决定冲突时先由作者裁决。

### 3.8 编辑决定（规划）

R24 用[编辑决定模板](../skills/write/szw-init/templates/ADR.md)记录反复影响写作的选择、背景与取舍，在编辑规则中保留对应条款及引用。

### 3.9 `szw-progress` 只读进度

`progress active` 列活动稿和全局建议，`progress article --slug 2026-12-sample` 提供单篇状态、材料和手改摘要。`progress completed` 列最近完成，`progress history` 列写作快照、按序号取回正文，`progress validate` 核对两表、元数据和阶段材料。坏表不能当作空表，验证成功仍要检查各篇 `stale`。查询不会修复或推进文章。

### 3.10 恢复写作（规划）

R16 恢复暂停前的原阶段，需核实阶段材料和未决事项。现有 `recover` 只处置中断写入。

### 3.11 `szw-help` 帮助与推荐

`help` 离线返回 `commands`、`planned` 和 `intents`。`intents` 列问进度、继续写、找选题、润色、配图、审稿六类说法的入口、能否使用、是否需指明稿件和常规状态，是说法去向的唯一来源，见[意图决定](../specs/adr/ADR-20261222-intents.md)。`szw-help` 和 `szw-progress` 按[按说法找入口](../skills/write/szw-help/references/commands-catalog.md#按说法找入口)处理日常说法：用标题或关键词指稿时先请作者确认，只给建议，不进入写作入口。

仅在作者要求专栏建议或按说法需要查稿时，按 §1.2 检查后用 `help --next` 或加 `--slug`。不带 `--slug` 时，调用者在文章目录内先推荐该稿，否则按排序取首条，`selected_by` 取 `slug`、`directory` 或 `ranking` 说明依据，见[推荐决定](../specs/adr/ADR-20261222-next-scope.md)。保留实际节号和重验意图。「找选题」指向 `/szw-research` 的近期选题预研，没建栏或只想凭对话理想法时用 `/szw-discuss`。未交付的下一步只说明计划。配图（R15）和恢复暂停稿（R16）仍在规划。

### 3.12 `szw-config` 配置

`config show` 查看过滤后的配置，`config get default_platforms` 取单项，`config validate` 检查已知值并列缺项。按作者要求用 `config set` 设置或 `config reset` 恢复单项默认值。仅值改变时写入，保留其他字段，不用过滤后的结果覆盖配置。见 §10。

## 4. v2.0 增强（6 项）

### 4.1 系列创建（规划）

R23 以 §5.7 的同一入口策划主题、读者、篇目、次序及排期。逐篇确认后同步系列索引与选题计划。当前仅支持建文时关联既有系列。

### 4.2 `szw-research` 近期预研、查证与风险判断

**建文前**按对象、地区和时段找近期角度。对象不清楚时只追问对象，时段默认近 30 天。请求即同意联网，搜索词只写公开事实。`scout window` 只读计算含两端的时间窗，给每条材料的发文日和事件日归类，并归并只差跟踪参数的链接。各角度用同一套口径比较，写出依据、反例和访问限制。作者确认后才用 `scout save` 存进 `.zero/scouting/`，同名不覆盖。预研不建文，不改索引。见[预研做法](../skills/write/szw-research/references/scouting.md)和[预研决定](../specs/adr/ADR-20261223-scouting.md)。

**建文后**用 `prepare research` 从有效 01 取得主张。按 C 编号核对来源、日期、适用范围、反证和安全表述，区分事实与推论。每个诊断写主张原文、逐条出处（来源、位置、事件日、发文日、核验日、核验状态）、反证、可信度、冲突状态和风险，提交、重验和交接候选都[检查](../specs/adr/ADR-20261223-diagnosis.md)。没有核对原文时可信度不能为 high，风险不能为 L，并须给出更稳妥的说法。来源冲突影响结论时列出双方口径请作者决定，未解决不能提交。作者只追问或只问一条材料时就地答复，不提交。明确执行局部查证时按 §11 缩小范围。显式重做准备仍保留原报告和证据。

**更新已有的 02** 仍交完整报告，用 `updated_claims` 列出改动的编号，核心逐段比对，没有声明的段落须逐字相同。旧 02 的正文另存为 `research-NN-<时间>.md`，见[更新决定](../specs/adr/ADR-20261223-report-update.md)。

`commit research` 提交[查证报告](../skills/write/szw-research/references/research-schema.md)，可同时[追加证据](../skills/write/szw-research/references/evidence-bank.md)。高风险清单要与诊断中 H 编号一致。有证据且仍有高风险时，逐项说明局限，只有作者明确接受才传 `passed_with_high_risk` 和 `user_decision=accept`。缺证不能用风险接受代替。调整主张时先回讨论。

### 4.3 `szw-outline` 论证和章节

用 `prepare outline` 对照 01 和有效 02，先理清主张、反方与回应，再设计[章节](../skills/write/szw-outline/references/section-slice-pattern.md)。每节须写读者问题、主张、出处、反例和读者收获，出处照抄 02 里该主张的来源和位置，核心逐条[核对](../specs/adr/ADR-20261223-outline-fields.md)。需要图的节另写[图位](../specs/adr/ADR-20261223-outline-visual.md)，只定图形结构和用途。缺关键证据时停下，由作者选回查证、缩小结论或删节，不能靠改标题放过弱节。调序时编号跟着节走，重做前先列新旧对照。局部修改的导入稿整篇建节，[逐个对应原稿标题](../specs/adr/ADR-20261223-outline-original.md)。作者确认结构后用 `commit outline` 提交[大纲](../skills/write/szw-outline/references/outline-schema.md)，须有 `confirmed: true` 与 `verdict=passed`。

### 4.4 `szw-review` 反方审稿与风格候选

用 `prepare review` 核实有效 01–04，逐项检查事实、反驳、边界与读者承诺。`commit review` 提交[审稿报告](../skills/write/szw-review/references/review-schema.md)。HIGH 与 `review_passed` 并存退出 5。合规的退回报告可以成功提交，状态为 `review_failed`。首个能定位的 HIGH 指向 S2 时建议只返修 S2，无法定位时不猜节号。

按[风格档案](../skills/write/szw-review/references/style-profile-schema.md)比较最近一次写稿快照对应的全文或单节，跳过手改重验补存的 `manual` 和整篇覆盖前补存的 `kept`。先看 `context.comparison.skip_reason`，排除事实纠正等无关修改。词汇、句式、节奏、标点和反复删除的表达只作为待确认观察。`style_candidates` 与审稿意见分开保存，频次和阈值均不能代替确认。写稿只采用 `context.confirmed_style`。

### 4.5 灵感收集（规划）

R21 收集待处理素材，不改变当前文章，并复验 §3.2 的转文与失败恢复。

### 4.6 短文（规划）

R22 在已建专栏内保留作者表达，确认后生成本地短文。超限保留材料，不能用短文绕过长文审稿。

## 5. v3.0 完整（8 项，均为规划）

| 节 | 能力 | 后续验收 |
|---|---|---|
| 5.1 | 发布后复盘 | R26 将反馈定位到标题、主张及具体章节，提出修改建议 |
| 5.2 | 一致性审计 | R26 比较跨篇术语、边界与编辑决定，未经确认不改原件 |
| 5.3 | 术语 | R25 维护定义、别名、正反例和引用文章 |
| 5.4 | 证据库 | R25 管理出处、有效期和失效材料，保留历史引用。条目现已可带原文位置和核验日 |
| 5.5 | 数据统计 | R27 统计进度与平台覆盖，一稿多版只计一篇 |
| 5.6 | 周期汇总 | R27 按选定时段整理主题、反馈与未决问题 |
| 5.7 | 系列管理 | R23 同一入口策划、关联、调序和完结系列 |
| 5.8 | 暂停写作 | R16 保存原状态、当前节、出处及未决事项，与 §3.10 配对 |

## 6. 文章定位与推荐

[定位](../specs/adr/ADR-20261216-routing.md)按显式 `slug`、当前文章目录、唯一有效的 `.zero/.continue-here` 暂停指向、唯一活动稿依次选择。暂停记录须有唯一标识和原状态，与索引及文章相符。明确目标无效就停止。多稿不确定时列标题、状态、标识及带标识的下一步，等待选择。暂停稿只提示先恢复。

全局推荐优先返修，其次暂停，同级按最久未触碰、再按 `slug` 排序。不带 `--slug` 的 `help --next` 在文章目录内先推荐该稿，见 §3.11。空表可建议建文。只看建议不写入。

## 7. 阶段准备、提交与重验

1. **准备**用 `prepare <阶段>`，读出 `slug`、`status`、`artifacts`、`context`、`changed`、`stale` 和 `version`。显式重做时准备与提交都加 `--rerun`。准备和取消始终只读。
2. **核对引用**。01 的 `## Supporting Claims` 按条目顺序分配 C1…Cn。02、03 可引用子集及组合。03 的 `### §n.` 和 04 的 `## §n.` 定义 S 编号，05 回查实际节号。调序保留编号。论点图、普通标题和围栏示例不定义章节。未知、重复或歧义先解决。
3. **提交**用 `commit <阶段> --slug <标识>`，由标准输入传一个 JSON 对象。普通提交传完整 Markdown `content`、原 `version` 和对应阶段要求的字段。[准备版本](../specs/adr/ADR-20261216-version.md)绑定规范根路径摘要、目标文章、阶段、操作、范围、实际读写材料的字节或缺失状态和目标索引行。换根、换节、换动作或原件变化须重新准备、核对和确认，不能给旧请求补版本。
4. **失效**按[内容摘要](../specs/adr/ADR-20261216-freshness.md)判断。`ARTICLE.md` 中 `stages` 记录阶段原文和前置依赖的 SHA-256，日志日期不参与。上游实质改变时退回对应状态，同步索引并标记下游 `stale`，保留原文件。相同且有效的重复结果不会增加历史、证据或候选记录。
5. **保留手改**先展示 `changed` 的路径、新旧摘要和结构错误。04 的手改经重验后另存 `manual` 快照。准备与提交都用 `--action revalidate`，不加 `--rerun` 或 `--section`。按磁盘原文复核结构、引用、风险和作者确认。只传原版本、`confirmed: true` 和该阶段必要的核对字段，不传替代正文。成功更新元数据与索引，保留原文字节。01 变化后从查证继续，04 变化后复审，未修改的过期 05 不可重验放行。

## 8. 写入与恢复

成功退出 0，stdout 是 JSON。失败只在 stderr 提示目标、原因和下一步。先检查专栏和中断现场，再核对输入、版本及状态条件。具体退出码按各 Skill 说明和[错误分类](../specs/adr/ADR-20261216-exit.md)处理。冲突通常为 9，版本缺失、错用或过期为 10，锁、写入或恢复失败为 11。

建栏、配置、双指引、建文、归档、阶段稿及其附属文件使用[同一恢复机制](../specs/adr/ADR-20261216-recovery.md)。短锁内重读，按最新索引只改目标行，逐次复核待写原件，新建目标排他写入。普通失败逆序撤销。外部编辑器不遵守套件锁，遇冲突保留第三方内容和现场。

中断后先用 `recover "$target"` 只读检查。遇 `pending` 为真时核对操作、路径和 `conflicts`。只有记录匹配、无冲突并获作者同意才用 `recover "$target" --apply`。未提交则撤销，已提交仅清理。建栏中断即使缺标志，也只能凭本次建栏的合法记录恢复。恢复后重新检查目标再继续。

## 9. 专栏目录布局

项目安装的技能目录独立于建栏内容。空目标采用默认值时[建栏模板](../skills/write/szw-init/templates/README.md)生成 15 个目录和 10 个文件，包含 `.zero/` 本身。采纳示例编辑决定才会多出相应文件，接受样稿习惯时另有 `.zero/style-profile.md`。

| 层级 | 初始内容 |
|---|---|
| 根文件 | `COLUMN.md`、`EDITORIAL_CONTEXT.md`、`ROADMAP.md`、`CLAUDE.md`、`AGENTS.md`、`.gitignore` |
| 显性目录 | `articles/` 及 `quick/`、`archived/` 子目录，`inbox/` 及 `pending/`、`done/` 子目录，`published/`、`editorial-adr/`、`glossary/`、`series/`、`summaries/` |
| `.zero/` 文件 | `FORMAT`、`szw-config.json`、`STATE.md`、`guides.json` |
| `.zero/` 子目录 | `evidence/`、`audits/`、`writing-history/`。`scouting/` 在首次保存预研时才建立 |

写作中按需产生或使用下列内容。可直接阅读和编辑的稿件、决定和术语放在显性层，状态、摘要和写作历史留在 `.zero/`。预留目录不代表已提供相应入口。

```text
Column/
├── articles/
│   ├── 2026-12-sample/
│   │   ├── ARTICLE.md
│   │   ├── 00-original.md          仅导入稿，作者原稿的原字节
│   │   ├── 01-brief.md
│   │   ├── 02-research.md
│   │   ├── 03-outline.md
│   │   ├── 04-draft.md
│   │   └── 05-review.md
│   └── archived/<slug>/            经确认的弃稿
├── editorial-adr/0001-no-data-dumping.md
├── glossary/<term>.md
├── inbox/
│   ├── pending/                    转文前指定的素材
│   └── done/idea.md                转文后的同一原件
├── series/engineering/INDEX.md      关联前须已存在
└── .zero/
    ├── evidence/<topic>.md
    ├── scouting/<name>.md            作者确认保存的近期选题预研
    ├── style-profile.md
    └── writing-history/2026-12-sample/
        ├── INDEX.md
        ├── 01-draft-full-2026-12-16T09-13.md
        ├── 02-draft-S2-2026-12-16T09-15.md
        ├── 03-manual-full-2026-12-16T09-30.md   手改重验后补存，整篇覆盖前补存的为 kept
        └── research-01-2026-12-17T10-20.md   更新前的 02，不进 INDEX.md
```

专栏可独立纳入版本管理。保留格式标志、配置、索引和受管区摘要。[忽略模板](../skills/write/szw-init/templates/.gitignore)排除 `.szw-*` 写入现场、本机配置、暂停临时记录及部分增量快照。不要将真实稿件、密钥和恢复备份放入技能仓库。

## 10. 配置与授权

[默认配置](../skills/write/szw-init/templates/szw-config.json)与[字段说明](../skills/write/szw-config/references/config-schema.md)共同定义取值。`version` 默认 `1.1`，`writing_lang` 默认 `zh`，`default_platforms` 默认博客与公众号。`article_types` 没有默认值，建栏时给定，之后只能用 `config set article_types` 整体替换，不能移除活动文章在用的键。配置版本、专栏格式号、阶段准备版本各有用途。钩子配置不安装钩子。

查证、写稿、审稿分别使用 `stages.research`、`stages.write`、`stages.review`。每组有 `tool`、`model`、`auto`，初始为 `current/default/false`。仅选择工具或模型不授权。当前宿主沿用原模型，Gemini 仅供手动接续。缺项按手动处理，`validate` 列出缺项，`get` 不补写，非法组合先修正。能改专栏配置的人也能更改授权，接手来历不明的专栏须先与作者核对过滤结果。

例如作者想请 Codex 查证，先用 `config set stages.research.tool codex` 并用 `config get stages.research` 读回。说明材料范围、后续调用和可能的额度消耗。作者确认查证使用 `codex/default` 后才用 `config set stages.research.auto true --expect-tool codex --expect-model default`。核对值缺失为 2，非法组合为 3，目标已经变化为 10，均不写。授权对本专栏该阶段持续有效。改换工具、模型或重置为不同目标时同步关闭该阶段，同值保留。改回 `current` 同步恢复 `default`。也可直接用 `config set stages.research.auto false` 关闭。

## 11. 与其他工具协作

**按指令选工具。** 在相同专栏重新 `check`、选稿、准备。按[入口说明](../skills/write/szw-help/references/commands-catalog.md#跨工具接续)读取当前目标、有效原件和未决事项。保存后给出标识、状态、产物、未决项和下一步。明确手动时跳过外发，不修改长期设置。

**文件版本。** 新输出标明格式 2。普通 Markdown 首行写 `<!-- szw-format: 2 -->`，文章元数据和 JSON 写 `format_version`。旧版或无标记输入直接用，不补标迁移。高于支持范围的格式提示升级工具。只在实际歧义处列出目标、差异、选项和后果，按作者答复继续。专栏根仍按 §1.2 检查。

**执行已授权阶段。** 作者明确要求执行时，核对普通准备的 `context.execution` 为 `handoff` 和 `context.settings` 的工具、模型。按[交接约定](../specs/tech-stack.md#handoff)用 `handoff <阶段> --slug <标识>`，标准输入 JSON 带原 `version`，`--rerun`、`--section S2` 与准备和提交保持一致。只允许受限的 Claude Code 或 Codex CLI。除任务和语言外，三个阶段都附当前文章题材的名称和说明，其余材料范围如下。

- **查证**默认取本稿全部主张，单核时增加 `"claims":["C1"]`。空集、重复或未知编号不发送。只取文章和编号均匹配的公开出处和摘录，编号重排后重新核对。局部建议不替换 02。
- **写稿**给意图、01 的承诺、读者收获和本次方式（`draft`、`polish` 或 `both`，见[交接决定](../specs/adr/ADR-20261226-handoff-intent.md)）、相应提纲（含读者问题、出处和图位）、相关主张、02 里对应的整段证据和诊断（含出处位置、核验日和作者对冲突的决定）、已确认风格（建栏样稿习惯带来源名和日期）及所需现稿和返修意见。局部修改的导入稿[只发全部要改的节](../specs/adr/ADR-20261223-handoff-sections.md)，其余由 `local_sections` 列出。仅改 S2 时按该节 `Core claim` 筛选。跨范围的合并卡无法可靠拆分时转手动。导入原稿、`bridges` 和快照不发送。
- **审稿**给当前正文及对应意图、结构（含读者问题、出处和图位）、主张、整段证据和诊断与审稿标准。写稿和审稿以前已开启的，升级后第一次交接前先告诉作者新增的内容，写稿这次新增承诺、读者收获和方式。

**原宿主核对。** 不转发准备结果、当前题材说明以外的配置、编辑规则、版本、路径、凭据、整库、旁稿、历史或候选风格。所选材料含私有信息或不能确认隔离条件时停发。接收端只给 `content` 候选，不能替作者确认或写盘。原宿主核对引用、风险、范围和作者决定后按 §7 提交。交接失败（9）给出待核主张或章节、手动步骤和需带回的结果，不自动重试或改目标。版本失效（10）重新准备，不能给旧结果补签。

## 12. 实施与复验

按[写作核心计划](../specs/2026-12-16-writing-core/plan.md)独立验收 R02，再以最终 10 包及同级核心重测全部保护并验收 R03。依[测试说明](../tests/writing/README.md)分别重放固定历史和现行完整样例。[R04](../specs/2026-12-20-install-handoff/validation.md#r04) 仅在项目级实测 Claude Code 和 Codex 的发现与调用，个人安装只离线核验。`--host gemini` 仅选择共享目录，Gemini 客户端由作者手动使用。[R05](../tests/writing/README.md#r05) 通过受控进程检查授权与交接。R05 和 M1 使用阶段文件接续，不要求单独互调实测。R06 以两份指引覆盖 Claude Code、Codex 和 Antigravity 并交付题材自定义建栏，Antigravity 未实测。[R07](../specs/2026-12-22-article-import/validation.md#r07) 交付原件保存、来源与方式记录、讨论承接和前置门禁。[R09–R11](../tests/writing/README.md#r09) 覆盖近期选题预研、讨论必填小节与方式变更、按主张查证与受保护的更新，验收状态以路线图为准。[R13、R14](../tests/writing/README.md#r13) 覆盖逐节起稿、局部修改的逐字保留、旧稿取回和润色比对，验收状态以路线图为准。审稿按方式处理导入稿、暂停续写、终稿确认、配图与交付各自按路线图验收。

## 历史资料

初稿中的命名空间、子代理注册表、钩子和旧命令示例保留在 `git show e0de1d1:study/fan.md`，只供研究。设计背景另见 [GSD 调研](gsd-research.md)、[工作流指南](gsd-workflow-guide.md)、[写作建议](writing-workflow-proposal.md)、[流程草稿](../write-progress/flow.md)、[编辑规则草稿](../write-progress/EDITORIAL_CONTEXT.md)与[决定草稿](../write-progress/ADR.md)。现行约定以[写作核心需求](../specs/2026-12-16-writing-core/requirements.md)、[发行需求](../specs/2026-12-20-install-handoff/requirements.md)和[项目决定](../specs/adr/README.md)为准。
