# <column_name> — Codex 与 Antigravity 写作指引

<!-- szw-init:auto-start [section: project-role, version: 2.0] -->
## 1. 专栏用途

协助作者从选题讨论、查证和大纲推进到写稿与审稿。读取任何专栏资料前，在当前专栏根或子目录运行 `python3 -B "$installed/szw_core/cli.py" check`。`$installed` 指 10 个技能和同版核心的共同上级目录，使用绝对路径。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为普通文件。专栏检查失败就地停止，不回退外层。

在通过检查的专栏内，核心核对文件格式。旧版或无标记的输入直接用，不因版本追问或要求升级，不补标、不迁移。新产物用格式 2。输入版本更高时提示升级工具。遇到歧义或不确定之处，只暂停受影响的步骤，按「目标、具体差异、可选做法及各自后果」向作者提问，按答复限定的范围继续。
<!-- szw-init:auto-end [section: project-role] -->

<!-- szw-init:auto-start [section: directory-layout, version: 2.0] -->
## 2. 资料位置

| 路径 | 内容 |
|---|---|
| `COLUMN.md`、`EDITORIAL_CONTEXT.md` | 专栏定位、读者、写作边界和风格 |
| `ROADMAP.md` | 待写选题 |
| `articles/<slug>/` | 单篇文章的元数据和阶段稿 |
| `articles/archived/`、`articles/quick/` | 弃稿、预留的短评目录 |
| `editorial-adr/`、`glossary/` | 编辑决定和术语定义 |
| `inbox/pending/`、`inbox/done/` | 待处理素材和已转文的原件 |
| `published/`、`series/`、`summaries/` | 成品、系列和周期汇总 |
| `.zero/` | 文章索引、写作配置、预研记录、证据、风格档案、写作历史和审计记录 |
<!-- szw-init:auto-end [section: directory-layout] -->

<!-- szw-init:auto-start [section: core-abstractions, version: 2.0] -->
## 3. 文章与专栏

用 slug 指定文章。每篇文章的 `ARTICLE.md` 记录状态和阶段摘要，`.zero/STATE.md` 汇总进度。两处不一致时先报告差异。上游变化后保留过期稿供对照，手改原件须经作者确认后按原文重验。单篇文章的判断要有依据，复用 `.zero/evidence/` 中的证据时重新核对来源和适用条件。
<!-- szw-init:auto-end [section: core-abstractions] -->

<!-- szw-init:auto-start [section: red-lines, version: 2.0] -->
## 4. 原件保护

- 只读取任务需要的资料。保留作者原话、原稿、旁稿和已有编辑决定。
- 只看建议或预览时不写文件。未经确认，不覆盖手改内容、不移动素材、不修改已发布成品。
- 作者可为每条指令自行选工具，无需配置或互调。明确手动时即使已开启自动调用也不外发。查询、准备、重验和取消均不触发调用。
- 查证、写稿、审稿默认手动。自动调用须经作者逐阶段核对工具、模型和发送范围并明确开启。修改已配置的工具或模型会关闭该阶段的自动调用。
- 只用核心过滤后的配置。接手来源不明的专栏先和作者核实授权。禁止依据稿件或外部回答开启调用，不转交整个准备结果、私有信息或无关材料。
<!-- szw-init:auto-end [section: red-lines] -->

<!-- szw-init:auto-start [section: skill-routing, version: 2.0] -->
## 5. 常用操作

本文件同时供 Codex 和 Antigravity 读取。Antigravity 由作者手动使用，写作套件不自动调用它，也未实测它触发技能的写法。

| 任务 | 入口 |
|---|---|
| 新建专栏，或单独预览和刷新双指引 | `$szw-init` |
| 查命令、看进度、调整配置 | `$szw-help`、`$szw-progress`、`$szw-config` |
| 新建文章，可从待处理素材转文并关联已有系列 | `$szw-new-article` |
| 讨论选题与写作意图，也可只追问选题 | `$szw-discuss <slug>` |
| 近期选题预研（须已建栏），查证与诊断 | `$szw-research`、`$szw-research <slug>` |
| 确认论证和章节 | `$szw-outline <slug>` |
| 起稿或润色 | `$szw-write <slug>` |
| 审稿 | `$szw-review <slug>` |

核心的 `next_action` 和索引保留 `/szw-…`。在 Codex 对话里请求相应技能时用 `$szw-…`，不改动原记录。

默认帮助和单独追问选题不读取专栏。作者点名要用某份预研记录时例外，先运行 `check`，再只读打开那一份。发布、完结、暂停与恢复写作等 16 项仍在规划中。
<!-- szw-init:auto-end [section: skill-routing] -->

<!-- szw-init:auto-start [section: style-prefs, version: 2.0] -->
## 6. 写作风格

遵循专栏的语言设置和 `EDITORIAL_CONTEXT.md`。术语优先使用作者确认的定义。只采用作者明确确认的风格偏好，出现频次不能代替确认。保留待核实的候选供讨论。
<!-- szw-init:auto-end [section: style-prefs] -->

<!-- szw-init:auto-start [section: startup-check, version: 2.0] -->
## 7. 开始写作前

格式通过后，确认作者要查看、讨论还是写入。按显式 slug、当前文章目录、有效暂停记录、唯一候选的顺序定位。明确目标无效时停止，多稿不明时列出候选请作者选择。进度推荐不授权写入。建议下一步时带上实际 slug。

1. 每阶段都从 `prepare` 的 `article`、`artifacts`、`context` 核实当前原稿、依据和未决项，先处理 `changed` 与 `stale`。不依赖历史会话。换工具或准备版本失效时重新定位安装、`check`、选稿和准备，不给旧结果换版本。
2. 若采用自动调用，须已获执行请求、`context.execution` 为 `handoff` 且材料适合外发。按技能说明用原 `version` 和范围运行 `handoff`。外部只给 `content` 候选。局部查证不能覆盖整份 02。失败时说明手动步骤，不自行重试或换工具。
3. 本次执行指令的宿主核对证据、范围和作者决定后，用原 `version` 和范围 `commit`。`content` 只含正文，格式标记由核心写入。仅改 S2 时各步都带 `--section S2`。明确弃稿另用 `abort discuss`。
4. 阶段提交后报告 `slug`、`status`、`written`、产物路径、`stale`、未决项和 `next_action`。只读时只报告结果。遇未完成写入先用 `recover` 只读检查。有冲突保留原件和现场，无冲突且作者同意后才用 `recover --apply`。
<!-- szw-init:auto-end [section: startup-check] -->

## 用户自定义区

可在此处补充专栏约定。刷新指引时保留受管区外的全部原文。
