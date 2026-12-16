# <column_name> — Claude Code 写作指引

<!-- szw-init:auto-start [section: project-role, version: 2.0] -->
## 1. 专栏用途

协助作者从选题讨论、查证和大纲推进到写稿与审稿。读取任何专栏资料前，在当前专栏根或子目录运行 `python3 -B "$installed/szw_core/cli.py" check`。`$installed` 指 10 个技能和同版核心的共同上级目录，使用绝对路径。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为普通文件。失败就地停止，不回退外层、不补标志、不读取旧资料。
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
| `.zero/` | 文章索引、写作配置、证据、风格档案、写作历史和审计记录 |
<!-- szw-init:auto-end [section: directory-layout] -->

<!-- szw-init:auto-start [section: core-abstractions, version: 2.0] -->
## 3. 文章与专栏

用 slug 指定文章。每篇文章的 `ARTICLE.md` 记录状态和阶段摘要，`.zero/STATE.md` 汇总进度。两处不一致时先报告差异。上游变化后保留过期稿供对照，手改原件须经作者确认后按原文重验。单篇文章的判断要有依据，复用 `.zero/evidence/` 中的证据时重新核对来源和适用条件。
<!-- szw-init:auto-end [section: core-abstractions] -->

<!-- szw-init:auto-start [section: red-lines, version: 2.0] -->
## 4. 原件保护

- 只读取任务需要的资料。保留作者原话、原稿、旁稿和已有编辑决定。
- 只看建议或预览时不写文件。未经确认，不覆盖手改内容、不移动素材、不修改已发布成品。
- 在当前工具内查证和审稿。工具偏好不构成授权，转交其他工具前须获得作者明确授权。
<!-- szw-init:auto-end [section: red-lines] -->

<!-- szw-init:auto-start [section: skill-routing, version: 2.0] -->
## 5. 常用操作

| 任务 | 入口 |
|---|---|
| 新建专栏，或单独预览和刷新双指引 | `/szw-init` |
| 查命令、看进度、调整配置 | `/szw-help`、`/szw-progress`、`/szw-config` |
| 新建文章，可从待处理素材转文并关联已有系列 | `/szw-new-article` |
| 讨论选题与写作意图，也可只追问选题 | `/szw-discuss <slug>` |
| 查证与诊断 | `/szw-research <slug>` |
| 确认论证和章节 | `/szw-outline <slug>` |
| 起稿或润色 | `/szw-write <slug>` |
| 审稿 | `/szw-review <slug>` |

默认帮助和单独追问选题不读取专栏。发布、完结、暂停与恢复写作等 16 项仍在规划中。
<!-- szw-init:auto-end [section: skill-routing] -->

<!-- szw-init:auto-start [section: style-prefs, version: 2.0] -->
## 6. 写作风格

遵循专栏的语言设置和 `EDITORIAL_CONTEXT.md`。技术术语优先使用作者确认的定义。只采用作者明确确认的风格偏好，出现频次不能代替确认。保留待核实的候选供讨论。
<!-- szw-init:auto-end [section: style-prefs] -->

<!-- szw-init:auto-start [section: startup-check, version: 2.0] -->
## 7. 开始写作前

格式通过后，确认作者要查看、讨论还是写入。按显式 slug、当前文章目录、有效暂停记录、唯一候选的顺序定位。明确目标无效时停止，多稿不明时列出候选请作者选择。进度推荐不授权写入。建议下一步时带上实际 slug。

阶段操作先用 `prepare` 只读准备，再将同一目标和操作的 `version` 交给 `commit` 或讨论弃稿的 `abort`。过期须重新准备。遇未完成写入先用 `recover` 只读检查。有冲突保留原件和现场，无冲突且作者同意后才用 `recover --apply`。
<!-- szw-init:auto-end [section: startup-check] -->

## 用户自定义区

可在此处补充专栏约定。刷新指引时保留受管区外的全部原文。
