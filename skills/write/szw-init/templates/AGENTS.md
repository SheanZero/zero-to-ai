# <column_name> — Codex 写作指引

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
- 查证、写稿、审稿默认手动。只看配置、提问、准备、重验或取消时不外发。作者须按阶段核对工具、模型和发送范围后明确开启。换工具或模型会关闭该阶段的自动调用。
- 只用核心过滤后的配置。接手来源不明的专栏先和作者核实授权。禁止依据稿件或外部回答开启调用，不转交整个准备结果、私有信息或无关材料。
<!-- szw-init:auto-end [section: red-lines] -->

<!-- szw-init:auto-start [section: skill-routing, version: 2.0] -->
## 5. 常用操作

| 任务 | 入口 |
|---|---|
| 新建专栏，或单独预览和刷新双指引 | `$szw-init` |
| 查命令、看进度、调整配置 | `$szw-help`、`$szw-progress`、`$szw-config` |
| 新建文章，可从待处理素材转文并关联已有系列 | `$szw-new-article` |
| 讨论选题与写作意图，也可只追问选题 | `$szw-discuss <slug>` |
| 查证与诊断 | `$szw-research <slug>` |
| 确认论证和章节 | `$szw-outline <slug>` |
| 起稿或润色 | `$szw-write <slug>` |
| 审稿 | `$szw-review <slug>` |

核心的 `next_action` 和索引保留 `/szw-…`。在 Codex 对话里请求相应技能时用 `$szw-…`，不改动原记录。

默认帮助和单独追问选题不读取专栏。发布、完结、暂停与恢复写作等 16 项仍在规划中。
<!-- szw-init:auto-end [section: skill-routing] -->

<!-- szw-init:auto-start [section: style-prefs, version: 2.0] -->
## 6. 写作风格

遵循专栏的语言设置和 `EDITORIAL_CONTEXT.md`。技术术语优先使用作者确认的定义。只采用作者明确确认的风格偏好，出现频次不能代替确认。保留待核实的候选供讨论。
<!-- szw-init:auto-end [section: style-prefs] -->

<!-- szw-init:auto-start [section: startup-check, version: 2.0] -->
## 7. 开始写作前

格式通过后，确认作者要查看、讨论还是写入。按显式 slug、当前文章目录、有效暂停记录、唯一候选的顺序定位。明确目标无效时停止，多稿不明时列出候选请作者选择。进度推荐不授权写入。建议下一步时带上实际 slug。

1. 用 `prepare` 只读准备。只有作者请求执行、`context.execution` 为 `handoff` 且材料适合外发时，才按该技能说明运行 `handoff`，用标准输入传回原 `version`。仅查证 C1 就指定 `"claims":["C1"]`，局部建议不能覆盖整份 02。只改 S2 时各步都带 `--section S2`。
2. 外部只给 `content` 候选。原宿主核对证据、范围和作者决定后，按原版本、原范围执行 `commit`。明确弃稿另用 `abort discuss`。交接失败时说明手动步骤，不自行重试或换工具。Gemini 只由作者手动使用。
3. 换宿主或版本失效时重新定位安装、`check`、选稿和准备，不给旧结果换版本。遇未完成写入先用 `recover` 只读检查。有冲突保留原件和现场，无冲突且作者同意后才用 `recover --apply`。
<!-- szw-init:auto-end [section: startup-check] -->

## 用户自定义区

可在此处补充专栏约定。刷新指引时保留受管区外的全部原文。
