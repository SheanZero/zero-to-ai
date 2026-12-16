# R01 · 六份开发参考的来源与取舍

[REQ-02](../../specs/2026-12-16-regression-baseline/requirements.md#参考资料与使用范围) · G01 · [V03](../../specs/2026-12-16-regression-baseline/validation.md#验收用例)　适用基线 `7dd2f6b2b0e51a1c39b47d9740de64209927a87c`。

在工作树根运行 `python3 -B reference/fetch.py --check`，按[固定清单](../../reference/sources.json)离线核验 6 包共 289 个文件。下文包内路径相对 `reference/skills/<包名>/`。只读对照[路线图指定材料](../../specs/roadmap.md#六项能力的开发对照)，未执行上游指令或脚本。取舍供后续开发使用，R01 不集成、不复制实现，回归重放和写作均不依赖上游安装。

## 固定版本与许可记录

| 包名 | 上游仓库及目录 | 完整提交 | 文件数 | 本地许可证据 |
|---|---|---|---:|---|
| `last30days` | `mvanhorn/last30days-skill` · `skills/last30days` | `930df75c30e135cb812d0284cbf1a33d536b7f07` | 212 | `LICENSE` 标示 MIT，2026 Matt Van Horn |
| `content-research-writer` | `ComposioHQ/awesome-claude-skills` · `content-research-writer` | `be2a406907dbc61b73e6827ded415c96139d13a2` | 1 | 仅有 `SKILL.md`，未见单独许可 |
| `humanizer` | `blader/humanizer` · `.` | `a7d8ee075f06e624024beac0d4485b179a5e16ab` | 23 | `LICENSE` 标示 MIT，2025 Siqi Chen |
| `humanizer-zh` | `op7418/Humanizer-zh` · `.` | `f4518a8eab97b8bfebc66a89d34320a89bef6930` | 9 | `LICENSE` 标示 MIT，2026 歸藏 |
| `copywriting` | `coreyhaines31/marketingskills` · `skills/copywriting` | `913b9028f33948979784d5fe012f604d42eb9b7c` | 6 | `LICENSE` 标示 MIT，2025 Corey Haines |
| `baoyu-article-illustrator` | `JimLiu/baoyu-skills` · `skills/baoyu-article-illustrator` | `bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c` | 38 | `LICENSE` 标示 MIT，2026 Jim Liu |

**证据范围。** 五份 `LICENSE` 均取自对应仓库根目录。目录为 `.` 的两包随仓库取得，其余三包由清单的 `root_license: true` 另取。只记录文件所示的许可和署名，不将其外推至嵌套组件、引文、范例或图像素材。

**ComposioHQ 的两层证据。** 沿用需求文档在 2026-12-16 对同一提交的核对记录，本次未联网。仓库的 [README 许可段](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/README.md#license)标示 Apache-2.0，并提示各 Skill 可能不同。[技能子目录](https://github.com/ComposioHQ/awesome-claude-skills/tree/be2a406907dbc61b73e6827ded415c96139d13a2/content-research-writer)只列 `SKILL.md`，与本地一致。技能级许可未确认，不推定授权，仅研究方法。

### 嵌套声明与来源提示

- `last30days` 的 `scripts/lib/vendor/bird-search/LICENSE` 标示 MIT，署名 2025 Peter Steinberger。同目录 `package.json` 和 `bird-search.mjs` 文件头说明该组件取自 `@steipete/bird` v0.8.0 的子集。
- `humanizer` 的 `SKILL.md` 末节列出 Wikipedia、实际修订和研究文献。`humanizer-zh` 的 `SKILL.md`「来源」列出 `blader/humanizer` v3.0.0、PR #39、`hardikpandya/stop-slop` 和 Wikipedia。该 v3.0.0 与本表英文包 `SKILL.md` 标注的 v5.0.0 有别。
- `copywriting` 的 `SKILL.md` 第 77 行与 `references/ai-tells.md` 末节提及 Profound 等人的 `skills-marketing-library`，标示 MIT。`references/natural-transitions.md` 第 5 行另列 Manchester Academic Phrasebank 和 Plain English Campaign 等改编来源。
- `baoyu-article-illustrator` 的 `references/styles/screen-print.md` 举出 Mondo 海报等风格灵感。参考图、风格和配色分别核对来源，不能据风格说明推定素材授权。

## 场景、依赖与取舍

### last30days · 近期预研与追问

`SKILL.md` 第 89 行要求上游引擎使用 Python 3.12+。该文件还列出 Node 和联网渠道，部分服务需凭据。对读 `references/research-runbook.md` 的时间窗、`references/discovery.md` 的候选材料、`references/comparison.md` 的比较口径和 `references/followups.md` 的追问复用。

`szw-research` 按对象和截止日分开记录事件与讨论，回查原文、合并同源转载。样例 D 中两篇转载不能让旧公告变成两条新规。追问只用已有证据，缺原文就说明摘录的局限，保留旧报告。不引入专用采集引擎、账号流程、互动量排名或资料库。

### content-research-writer · 共同拟纲与分节修订

`SKILL.md` 第 79–347 行覆盖拟纲、查证、开头、逐节反馈、引文和复审，第 350–515 行给出修订示例和文件组织。协作需要原稿或意图、可核对的来源和反馈，补查外部事实才需要相应检索能力。

`szw-outline` 与 `szw-write` 用章节 S 编号回查主张 C 编号和原文位置，反馈标出修改理由，核对开头能否兑现读者预期。只点评时不写回。沿用五份阶段稿与历史快照，不另建多套版本文件或强制每节暂停。

### humanizer · 英文与通用润色

`SKILL.md` 的读者判断及 B、C、E 节和 `tests/edits.md` 对照节奏、借权威、对话残留与原样保留。需要原段、读者和编辑范围，作者样稿可选，文件编辑另需写入授权。

`szw-write` 回读原稿，保留真实归因、引语、有意重复和专业语气。样例 E 的 may、some 要保留原义。允许不改，不补写亲历或材料外的细节，不用词频或检测分数判定质量。

### humanizer-zh · 中文及混排段落

`SKILL.md` 的编辑优先级、F 节和交付前核对，配合 `tests/fixtures/cases.json` 中的 `bounds_negation`、`conditional_launch` 等案例。依赖原文上下文、文体和修改范围，文件模式涉及宿主读写与澄清能力。

`szw-write` 与通用润色共用一次原意核对，再按段处理长定语、指代、标点和混排。保留否定、条件、时态、范围和确定程度，不能一律删除「可能」或把正式说明改成口语。

### copywriting · 标题、导语与行动建议

`SKILL.md` 的改动范围、承诺依据和行动提示，对照 `references/copy-frameworks.md`、`references/natural-transitions.md` 与 `evals/evals.json` 第 5、10 例。需要目标读者、原稿或任务说明、可证实的收益与限制，营销背景文件可选。

`szw-discuss` 区分新写、保留原意和局部修改，`szw-review` 核对标题与开头承诺、正文依据和读者代价。确有行动目标时才给出真实入口，不制造背书或紧迫感，不给随笔追加劝购结尾。

### baoyu-article-illustrator · 选图、制图与插入

`references/workflow.md`、`references/styles.md` 和 `references/prompt-construction.md` 区分图位、构图、风格和配色。分别看 `references/styles/blueprint.md` 的结构与 `references/palettes/mono-ink.md` 的强调色。上游流程依赖偏好文件、逐图说明和位图生成工具。

`szw-outline` 先判定图是否有用，`szw-write` 按证据确定图位、标签、密度与替代文本，验图并获准后才插入相对链接。简单图解可离线绘制 SVG，复杂图缺工具或授权时留待制作说明。不绑定外部 Skill、模型、风格或图数。
