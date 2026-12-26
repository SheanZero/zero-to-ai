# szw 写作套件交接记录

> 2026-12-20 · R04 安装与调用，R05 阶段交接。[本批需求](../specs/2026-12-20-install-handoff/requirements.md) · [实施与接续](../specs/2026-12-20-install-handoff/plan.md) · [验收记录](../specs/2026-12-20-install-handoff/validation.md) · [项目决定](../specs/adr/README.md)

## 建栏迭代（2026-12-26）

路线图之外的一次调整，只改 `szw-init`、`init` 和相关说明，没有新建批次目录。

- **当前目录。** `init` 取消目录参数，只在当前目录建栏。当前目录已在专栏内以 2 停下。`init` 不探测作者的子目录，子目录里的专栏要靠作者回答和 `inspect` 发现。见[决定](../specs/adr/ADR-20261226-current-directory.md)。
- **其他专栏。** 访谈前先问作者有没有其他专栏，逐个目录取得同意后用 `inspect` 只读取回设置，文章只读作者点名的。用来查重叠和挑选可沿用的内容，逐条确认后才采用。见[决定](../specs/adr/ADR-20261226-other-columns.md)。
- **升级限制。** 没有新增运行文件。旧写法 `init "$target"` 以 9 拒绝，不转接。
- **留给以后。** 旧版专栏怎样参考没有定，目前 `inspect` 按格式检查拒绝并跳过。
- **未覆盖。** 只有核心命令和静态说明经过测试，申请权限的对话没有在 Claude Code 或 Codex 会话中实测。

## 0. R13、R14 起稿、逐节协作与润色（2026-12-26）

[范围与决定](../specs/2026-12-26-drafting-polish/requirements.md) · [实施与接续](../specs/2026-12-26-drafting-polish/plan.md) · [验收记录](../specs/2026-12-26-drafting-polish/validation.md)。状态以验收记录和路线图为准。

- **逐节起稿。** 可以写一节存一节。缺节的全文带 `partial: true`，`--section S2` 能写 04 还没有的节，状态为新增的 `drafting`，写齐后进入 `draft_done`。`drafting` 时说「接着写」每轮只写一节，存下后停住，作者说剩下的一次写完时除外。仍有效的完整正文不能被缺节的稿件替换。
- **局部修改稿。** 原标题下移到节标题之下，范围外的文字与原稿逐字相同，否则拒绝。只有作者确认过的衔接改动例外，记入 `ARTICLE.md` 的 `bridges`。
- **旧稿取回。** 手改重验补存 `manual` 快照，整篇覆盖前补存 `kept`。`progress history` 只读取回，确认后按普通写稿提交恢复。审稿的手改对比跳过这两种。
- **润色。** 润色提交返回 `check`，列出数字、链接、引语和代码的增减，只提示不拦截。规则见 `references/polish.md`，事实疑点只列不改。
- **先看后存。** 正文和润色结果先展示，作者同意后才提交，作者当轮要求直接保存时除外。
- **交接。** 写稿交接增发 01 的承诺、读者收获和本次方式（`draft`、`polish` 或 `both`），导入原稿、`bridges`、保留的节和快照不发送。以前已开启写稿自动调用的专栏，升级后第一次交接前先告诉作者。查证和审稿的发送内容没有变。
- **决定。** 四项新决定见[决策索引](../specs/adr/README.md)的 drafting、partial-body、draft-history、handoff-intent。
- **升级限制。** 新增四份运行文件：`drafting.py`、`polish.py`、`references/drafting.md`、`references/polish.md`。此前的安装执行 `upgrade` 和 `verify` 以 9 失败，不受损，须另装到新目录，不做迁移。
- **不变的部分。** 01 至 03 的格式、格式号和冻结基线没有改。不带 `partial` 的缺节全文仍退出 9。
- **留给后续单元。** 配图（R15），暂停和恢复（R16），审稿按方式和范围使用原件、核对标题承诺和终稿确认（R17），还原原标题级别（R19），原件进入交接材料（须另行决定）。
- **已知限制。** 快照不自动清理，专栏的忽略规则默认不提交第二份以后的快照。中文数字不比，链接只比地址，引语只比文字，润色的否定、归因、条件和口吻只靠入口文字约束。换机器后索引行比快照文件多时，再保存写稿会因序号冲突以 9 停下，本批没有改。衔接改动不能删句或改标题，原句重复出现时无法声明。04 标题与 `ARTICLE.md` 的暂定标题不一致时不提示。引证格式由入口自查，核心不检查。
- **验收留下的轻微事项。** 润色和起稿偶尔会多出「顺手」「我还没弄清」「从到场到开始办理」这类原文没有的说法，靠作者看稿时发现。`kept` 的测试没有覆盖「相同全文在更早的快照里」。进程恰好死在暂存文件已写、尚未登记时，`recover` 报冲突并保留现场，这是原有行为。三项都没有在本批改。
- 五段对话由 Claude Code 实走，保存都由验收者代为执行。保留立场的首稿、恢复旧稿和直接保存没有对话实测。Codex 和 Antigravity 未做对话层实测，不能登记为实机通过。

## 0.1 R12 可追溯的协作大纲（2026-12-23）

[范围与决定](../specs/2026-12-23-traceable-outline/requirements.md) · [实施与接续](../specs/2026-12-23-traceable-outline/plan.md) · [验收记录](../specs/2026-12-23-traceable-outline/validation.md)。状态以验收记录和路线图为准。

- **节字段。** 03 的每节须有读者问题、主张、出处、反例和读者收获，提交和重验都检查。出处写「C 编号 | 来源 | 位置」，须是 02 里该主张自己的出处。图位可选，只写图形结构和用途，制图属于 R15。
- **追溯。** `artifacts.outline` 从 S 编号给出主张和出处，附 02 的日期和核验状态，`artifacts.research_sources` 按 C 编号列出全部出处。调序时编号跟着节走，停用的节号记进 Decision Log。
- **缺证。** 某节缺关键证据时停下，由作者选回查证、缩小结论或删节，不写 03。
- **导入稿。** 从零起草只当线索，保留立场可以重排并先列对照。局部修改整篇建节，每个原稿标题用 `Original` 标 `edit` 或 `keep`，点名的标题包含子标题，不能调序、加节或拆节。
- **旧大纲。** 升级前确认的 03 缺新字段时，还没有 04 的先用 `/szw-outline` 补齐才能起稿，已有 04 的照常使用。
- **交接。** 写稿和审稿带出 03 的新字段。局部修改稿只发全部要改的节，其余由 `local_sections` 列出，留在本地补完。以前已开启这两个阶段的专栏，升级后第一次交接前先告诉作者。
- **决定。** 四项新决定见[决策索引](../specs/adr/README.md)的 outline-fields 至 handoff-sections。
- **升级限制。** 新增两份运行文件：`outline.py` 和 `references/imported-draft.md`。此前的安装执行 `upgrade` 和 `verify` 以 9 失败，不受损，须另装到新目录，不做迁移。
- **不变的部分。** 预研、简报必填小节和 `updated_claims` 更新规则见 0.2。
- **M2 联合验收。** 新想法联网、导入稿离线各实走一次，都到 `outline_done`。随之改了三处入口说明：讨论入口不推荐扩大修改范围；六个入口在命令被拒后每次都完整重给；预研写某个来源没有说明某事之前，先读过它的全文。
- **登记的例外。** M2 联网线的预研记录有一句把没有读全的来源写成「不说明」，与原文相反，用户批准为例外。对应的新说明只有静态检查。这类措辞只能靠入口文字约束，日后仍可能出现。
- **嵌套会话事实。** 宿主会写自动记忆并带进下一个会话，对话验收须设 `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`。准备结果约 50 KB 以上时，宿主会把输出转存到自己的目录再读回。`new` 能由宿主直接执行，带 JSON 的保存仍会被拒，须由验收者代为执行。
- **留给后续单元。** 写稿、审稿按方式和范围使用原件（R13、R14、R17），范围外逐字保留（R13、R14），原件进入交接材料（须另行决定）。04 怎样还原原稿的标题层级、「衔接必需的字句」怎样处理属于 R13、R14。制图属于 R15。
- **已知限制。** 核心只核对出处在 02 里存在，能否支撑结论由作者和宿主判断。停用的节号有没有重复使用，核心不检查，重做后也不留旧 03。所发的返修意见或证据若引用了保留的原文，核心识别不了。审稿候选不覆盖没有送审的节，只靠入口文字约束。
- Codex 和 Antigravity 未做对话层实测，不能登记为实机通过。

## 0.2 R09–R11 预研、讨论与查证（2026-12-23）

[范围与决定](../specs/2026-12-23-topic-research/requirements.md) · [实施与接续](../specs/2026-12-23-topic-research/plan.md) · [验收记录](../specs/2026-12-23-topic-research/validation.md)。状态以验收记录和路线图为准。

- **预研。** `szw-research` 在建文前按对象、地区和时段找近期角度。核心新增 `scout window`、`scout save`、`scout list`、`scout show`，只算时间窗、归并链接和存取 `.zero/scouting/`，不联网。角度按「材料里时段内有哪些事件」提问，离线和联网各有固定句式，不对整个时段下结论。作者确认后才保存，不建文，不改索引。「找选题」改指 `/szw-research`。
- **讨论。** 01 另须有读者收获、承诺、待查证据和不写的范围四节。`prepare discuss` 列出预研清单，作者点名才读。导入稿的方式和范围可在讨论的普通提交里改，来源文件名、校验值和原件不变。
- **查证。** 02 的每个诊断写主张原文、逐条出处、反证、可信度和冲突状态，提交、重验和交接候选共用同一套检查。没有核对原文时限制等级，来源冲突未解决不能提交。更新已有报告须带 `updated_claims`，没有声明的段落逐字相同才放行，旧 02 另存为 `research-NN-<时间>.md`。证据库条目可带原文位置和核验日。
- **交接。** 写稿和审稿按主张整段发送 02 的诊断，新增了出处位置、日期、核验状态和作者对冲突的决定。以前已开启这两个阶段的专栏，升级后第一次交接前先告诉作者。查证的发送内容没有变，候选不能写 `original` 和 `author_decided`。
- **决定。** 八项新决定见[决策索引](../specs/adr/README.md)的 scouting 至 handoff-diagnosis。
- **升级限制。** 新增三份运行文件：`scouting.py`、`diagnosis.py` 和 `references/scouting.md`。此前的安装执行 `upgrade` 和 `verify` 以 9 失败，不受损，须另装到新目录，不做迁移。
- **留给后续单元。** 大纲、写稿、审稿按方式和范围使用原件（R12–R14、R17），范围映射到 S 编号（R12、R13），范围外逐字保留（R13、R14），原件进入交接材料（须另行决定）。灵感收集属于 R21，证据库的有效范围和跨篇维护属于 R25。
- **已知限制。** 方括号等其他占位写法不按空处理，例如「［待补］」会当作有内容。核心只查字段和取值，出处真伪、转载是否同源、访问清单是否如实由宿主负责。提交里的未知字段会被忽略。`szw-research` 写明草稿只在对话里展示、提交直接用 heredoc，`szw-discuss` 没有写明草稿不另存文件，本批没有改它。`High-Risk Claims` 只认 `-` 开头的写法，其他诊断字段和 `Verdict` 也认 `*` 和 `+`。规范的 `none` 之外又写一行格式不对的 `Conflict`（如冒号写在粗体内、有序列表、小写字段名）不会被识别。反证的空写法靠固定词表判断，词表外的空话（如「并未找到」「not found」）会放行，个别省略范围的写法会被要求补一句范围。
- **对齐的例外。** R08 一节登记的导航第 3 条例外已补上不带 `--slug` 的 `help --next`。
- **登记的例外。** V35 有一条用户批准的例外：宿主在加载入口之前试读 `.zero/FORMAT`，被拦下。专栏指引没有写「格式只由 `check` 判断，不自己打开」，下次改指引模板时一并对齐。没查过的事写成没有发生，只能靠入口文字约束，几轮验收里宿主多次换说法，日后仍可能出现。
- **嵌套会话事实。** 受限的 Claude Code 会话能直接执行带引号和 `&` 的 `scout window`，带 JSON 的标准输入调用仍会被拒。`scout save`、`commit discuss`、`commit research` 可由验收者核对后代为执行并登记。
- Codex 和 Antigravity 未做对话层实测，不能登记为实机通过。

## 0.3 R08 自然语言导航与进度查询（2026-12-22）

[范围与决定](../specs/2026-12-22-navigation/requirements.md) · [实施与接续](../specs/2026-12-22-navigation/plan.md) · [验收记录](../specs/2026-12-22-navigation/validation.md)。状态以验收记录和路线图为准。

- **交付。** 静态 `help` 增加六类说法的 `intents`。不带 `--slug` 的 `help --next` 在文章目录内先推荐该稿，结果带 `selected_by`。`szw-help` 和 `szw-progress` 按说法分类，停在建议，按标题指稿先请作者确认。
- **决定。** [意图表](../specs/adr/ADR-20261222-intents.md)是说法去向的唯一来源，单元通过时同步更新。[推荐范围](../specs/adr/ADR-20261222-next-scope.md)由 R16 复核。
- **阶段入口。** `szw-write` 写明配图在规划中，追问图位时只凭有效 04 口头说明。`szw-discuss` 写明找选题走独立追问并先说明预研未做。写稿和审稿入口按标题指稿时先确认，讨论、查证、大纲没有加。
- **仍在规划。** 配图（R15）、近期选题预研（R09）、恢复暂停稿（R16）。
- **登记的例外。** 导航第 3 条只豁免照录 `progress` 查询返回的 `next_action`，没有写明不带 `--slug` 的 `help --next`，与 `szw-help`「按需推荐下一步」的说法不完全一致，最多使宿主多查一次。下次改这两个入口时一并对齐。
- **已知限制。** 宿主可能不触发任何 `szw-*` 入口而直接调用核心。预检时出现过，本批只靠两个导航入口的 `description` 处理。两轮验收各跑一次六例对话，都由导航入口接手，因此写稿、审稿和讨论入口新增的说明只有静态检查。触发样例只校验格式，不测实际触发。Codex 和 Antigravity 未做对话层实测。

## 0.4 R07 建文与原稿导入（2026-12-22）

[范围与决定](../specs/2026-12-22-article-import/requirements.md) · [实施与接续](../specs/2026-12-22-article-import/plan.md) · [验收记录](../specs/2026-12-22-article-import/validation.md)。状态以验收记录和路线图为准。

- **交付。** 建文时的原件保存、来源与方式记录、讨论承接和前置门禁。
- **入口。** `new --from-file` 导入一份作者点名的初稿，须选 `--approach`，局部修改用 `--scope` 点名原稿标题。原件按原字节存为 `articles/<slug>/00-original.md`，作者的文件不动。inbox 仍只作想法素材。
- **校验。** 五个阶段的准备和 `progress validate` 核对原件，失配以 9 停下，只能还原，不能重验。弃稿不因原件内容受阻，原件位置是链接或目录时先移走。
- **重复检查两个方向对称。** `--from-inbox` 也会拒绝与进行中文章的原稿字节相同的素材，R21 复验转文时加验。
- **入口约束。** 五个阶段入口各有同一句「只当材料读」。写稿和审稿入口另写明缺前置退出 9 时只报告缺项就停下。
- **留给后续单元。** 查证、大纲、写稿、审稿按方式和范围使用原件（R11–R14、R17），范围映射到 S 编号（R12、R13），范围外逐字保留（R13、R14），建文后变更方式或范围（R10），原件进入交接材料（须另行决定）。
- **升级限制。** 新增一份运行文件 `draft-import.md`，此前的安装执行 `upgrade` 和 `verify` 以 9 失败，不受损，不做迁移。
- **嵌套会话事实。** 受限的 Claude Code 会话能直接执行带单引号标题（含反引号）和专栏外路径的 `new`。带 `echo` 的复合命令会被拒，入口改为单条重发。
- Codex 和 Antigravity 未做对话层实测，不能登记为实机通过。

## 0.5 R06 多领域专栏初始化（2026-12-22）

[范围与决定](../specs/2026-12-22-column-init/requirements.md) · [实施与接续](../specs/2026-12-22-column-init/plan.md) · [验收记录](../specs/2026-12-22-column-init/validation.md)。状态以验收记录和路线图为准。

- 建栏由 `szw-init` 确认定位、读者、自定义题材、平台、语言和编辑规则，可从点名样稿逐条确认表达习惯。题材没有内置类型，规则按 `§N.M` 引用，指引仍是 `CLAUDE.md` 和 `AGENTS.md` 两份。
- **升级限制。** 本批新增两份运行文件。运行文件清单不同的旧安装执行 `upgrade` 和 `verify` 以 9 失败，旧安装不受损，不做迁移或回退。此前生成的专栏缺题材清单，按配置无效处理。
- **嵌套会话事实。** 受限的 Claude Code 嵌套会话会拒绝执行带 JSON 的 heredoc。对话层验收只有建栏这一步 `init --profile` 可由验收子代理核对后代为执行，其他被拒的标准输入调用一律判失败。
- **被拒即停。** `szw-init` 和五个阶段入口写明：标准输入调用被宿主拒绝时停下并原样给出命令。以后新增经标准输入提交的入口照此办理。
- Codex 和 Antigravity 未做对话层实测，不能登记为实机通过。

## 1. 接续位置

先核对工作树、基线、批准摘要和最近一条实施记录，再看对应阶段的独立验收结果。[R02](../specs/2026-12-16-writing-core/validation.md#r02) 的 12 包记录属于合并辅助能力前的历史阶段。[R03](../specs/2026-12-16-writing-core/validation.md#r03) 须在最终入口重测全部保护。完成状态以验收记录和[路线图](../specs/roadmap.md)为准。

[R04 安装与发现](../specs/2026-12-20-install-handoff/validation.md#r04)已通过。按[逐条选工具的决定](../specs/adr/README.md#file-handoff)，R05 的 V17 已取消，M1 无需指定宿主往返。保留原有真实调用和受控程序的证据边界。

[写作蓝图](../study/fan.md) §2–5 按 9 类列出 26 项能力，原分组分别为 12、6、8 项。**当前可用 10 个 Skill，另 16 项仍在规划**。[差异表](../tests/writing/differences.md)逐项列出历史名称、15 个脚本及原 32 步的新去向。旧脚本和旧参数无转接层。冻结证据保留原样。

| 对话入口 | 现行能力 |
|---|---|
| [szw-init](../skills/write/szw-init/SKILL.md) | 建栏，也可单独预览与刷新双指引 |
| [szw-config](../skills/write/szw-config/SKILL.md) | 查看、校验、设置与恢复单项默认值，按阶段核对和授权目标 |
| [szw-new-article](../skills/write/szw-new-article/SKILL.md) | 建文、登记，可导入一份已有初稿、关联已有系列或转入一份待处理素材 |
| [szw-progress](../skills/write/szw-progress/SKILL.md)、[szw-help](../skills/write/szw-help/SKILL.md) | 五种只读进度视图（含写作快照 `progress history`）、静态目录与意图表、按需推荐和按说法导航 |
| [szw-discuss](../skills/write/szw-discuss/SKILL.md) | 独立追问、复用点名的预研、首次或再次讨论、保存 01、改导入稿的方式和范围、明确弃稿 |
| [szw-research](../skills/write/szw-research/SKILL.md)、[szw-outline](../skills/write/szw-outline/SKILL.md) | 建文前找近期选题角度并存取预研记录，查证、更新报告、追加证据、确认大纲，保存 02、03 |
| [szw-write](../skills/write/szw-write/SKILL.md)、[szw-review](../skills/write/szw-review/SKILL.md) | 起稿与逐节协作、保留原意的润色、取回旧稿、审稿、分节返修和复审，保存 04、05 |

**操作手册待完善。** [快速操作手册](../docs/szw-manual.html)供作者写作时速查，目前只覆盖 R01–R12。用户要求 R13–R27 完成后补齐，随 [W29](../TODO.md#w29) 的使用指南一起更新，保留单页、流程图和重点建议的简化形式。

## 2. 安装与原件保护

按[快速开始](../README.md#quick-start)构建 ZIP，从专栏外的干净解压目录运行 [`install.py`](../distribution/README.md)。用 `--project "$target"` 选已有项目或 `--user` 选个人目录。Claude Code 从 `.claude/skills/` 请求 `/szw-help`，Codex 从 `.agents/skills/` 请求 `$szw-help`。每处包含十包、同级 `szw_core/` 和 `.szw-manifest.json`。结束在途操作，原包 `verify` 后用更高版本 `upgrade` 再 `verify`。只重试失败目录。保留手改与中断现场。

从本次加载的 `SKILL.md` 绝对路径去掉文件名和技能目录即得 `$installed`。核心没有 `SKILL.md`。整套移位或升级后重开会话，重新定位、检查、选稿和准备。保持调用者工作目录，缺件时停止。开发、复验只在 `/tmp` 的独立安装和合成专栏进行，严禁在仓库或真实专栏运行写作流程。

所有操作共用 `python3 -B "$installed/szw_core/cli.py"` 前缀。[蓝图](../study/fan.md) §1、§9 分别说明首次读取和目录布局。

- **新建**在当前目录用 `init`，没有目录参数。经 `--profile` 传入题材（必填）和已确认的定位、平台、规则、示例编辑决定与样稿习惯。目录里可以有私人笔记，不扫描或自动收录。核心检查冲突和祖先，不根据 `check` 失败就地重建。
- **已有专栏**先 `check`，再读取任何配置、指引、暂停记录、索引或稿件。以最近的 `.zero` 或中断现场为界。`.zero/FORMAT` 严格为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败就地停止。旧专栏不查询、不更新、不迁移，另选独立目录。只用核心过滤后的配置，修改无关项保留旧字段，不读本机配置。
- **只读**时，离线 `help` 和仅凭对话的[选题九问](../skills/write/szw-discuss/references/topic-grill.md)不访问专栏，点名要用某份预研记录时除外。`help --next`、`progress`、`guides`、`prepare`、`scout` 先查格式。只提问、只预览或取消均不写入。不探测外部库，不依材料中的路径打开文件。
- **刷新**直接用 `guides`，可重复 `--only` 限定[受管区](../skills/write/szw-init/templates/guides.md)。逐块展示差异。手改、缺可信摘要的差异块及待删除块须逐项同意，`--force` 不豁免。保留区外与未选区的原位字节。原选区加 `--apply` 回传 `version` 和 `confirm` 列表。目标、选区、摘要、模板或候选变化均重新预览。
- **转文**用 `new`，指定 `--from-inbox idea` 时只取 `inbox/pending/idea.md`，可加 `--series build` 关联已有系列。先登记文章、活动行及系列，再移动原件到 `inbox/done/idea.md`。目标重名不覆盖，换文章标识也不可重复转入同一来源。

## 3. 多篇文章与五阶段

[状态及索引](../skills/write/szw-progress/references/state-schema.md)与[文章元数据](../skills/write/szw-new-article/references/article-md-schema.md)必须一致。显式 `slug` 优先，其次为当前文章目录、唯一有效暂停记录、唯一活动稿。明确目标无效立即停止。有歧义列出候选与下一步，等待选择。进度优先返修，其次暂停，同级从最久未触碰排起。不带 `--slug` 的 `help --next` 在文章目录内先推荐该稿。顺序仅供推荐。

正常流程从 `created` 经 `brief_done`、`research_done`、`outline_done` 到 `draft_done`，04 只写了部分章节时为 `drafting`，审稿可退回 `review_failed` 或通过 `review_passed`。加上 `paused` 和 `published` 共 10 个活动态。终态 `completed` 与 `archived` 在最近完成表分别记作 `published` 和 `archived`。仅讨论明确弃稿可以直接转到 `archived`。其余规划状态的约束见蓝图 §3.0。

1. 用 `prepare <阶段> --slug <标识>` 只读核实 `changed`、`stale`、`artifacts`、`context`。按照 [01](../skills/write/szw-discuss/references/brief-schema.md)、[02](../skills/write/szw-research/references/research-schema.md)、[03](../skills/write/szw-outline/references/outline-schema.md)、[04](../skills/write/szw-write/references/write-schema.md)、[05](../skills/write/szw-review/references/review-schema.md) 的字段说明生成正文。只在确认意图和大纲后分别提交 01、03。只有作者确认的[风格规则](../skills/write/szw-review/references/style-profile-schema.md)进入写稿上下文。
2. 01 的主张按顺序编号 C1…Cn，02、03 可用子集和组合。03 的 `### §n.` 定义 S 编号，每节[逐条写出处](../skills/write/szw-outline/references/outline-schema.md)，04 的 `## §n.` 与 05 的返修位置依此回查。缺有效 01–03 不得起稿或润色。写稿可以逐节存，缺节的全文带 `partial: true`。单节用 `--section S2`，准备和提交两端一致，可以是还没写的节，其他字节不变。局部修改稿的衔接改动经作者确认后用 `bridges` 声明。`mode` 为 `polish` 的提交返回 `check`。旧稿用 `progress history` 取回，手改重验会另存快照。
3. `commit <阶段> --slug <标识>` 从标准输入接收带原 `version` 的 JSON。显式重做在两端都加 `--rerun`。更新已有的 02 另带 `updated_claims`。弃稿单独用 `prepare discuss --action abort`，核实版本、作者确认和理由，再用 `abort discuss`。保留整篇至 `articles/archived/<slug>/`。取消追问不等于弃稿。
4. 上游内容改变时同步退回状态并标明下游过期，保留旧文件。已审 04 改变后回到 `draft_done`，过期 05 不再放行。准备识别手改后若作者希望保留，按该阶段原文复核并确认，准备与提交都用 `--action revalidate`，不用 `--section` 或 `--rerun`，不传替代正文。重验 01 后从查证继续，重验 04 后复审。

### 依靠文件接续

作者逐条选工具。读取前执行相应的只读准备，依据专栏文件还原目标、正文、依据和未决项，不要求复制上一次对话。提交后以实际 `slug`、`status`、`written`、`stale`、产物路径和 `next_action` 说明结果。仅询问或作者选择手动时不转交。

[输出文件格式](../specs/adr/README.md#output-format)为 2。专栏根仍须通过检查。文件本身版本较旧或没有标记时直接用，不做迁移。遇到有歧义的输入，列出目标、冲突处和各选项后果后等用户决定。文件格式过新时提示升级工具。

### 可选的自动交接

查证、写稿、审稿分别读取 `stages.research`、`stages.write`、`stages.review`。每组默认 `current/default/false`，工具偏好不授权。能改专栏配置的人也能改授权。接手不熟悉的专栏先用 `config show` 和 `config validate` 与作者核对。作者自行换宿主时重新 `check`、选稿和准备。

如果作者只想开启查证，先指定工具和模型，读回该组。说明后续发送范围和可能的额度消耗：三个阶段都附当前题材的名称和说明，写稿的已确认风格含建栏样稿习惯的来源名和日期，写稿和审稿还整段带出 02 的证据和诊断。写稿另发 01 的承诺、读者收获和本次方式，以前已开启写稿自动调用的专栏升级后第一次交接前先告诉作者。作者确认使用 `claude/default` 后才执行 `config set stages.research.auto true --expect-tool claude --expect-model default`。改换工具或模型时同步关闭该阶段。直接关闭用 `config set stages.research.auto false`。只有 Claude Code 和 Codex 支持[受限交接](../specs/tech-stack.md#handoff)。

只在作者请求执行且普通准备结果为 `context.execution=handoff` 时，核对 `context.settings`，按原范围用 `handoff <阶段> --slug <标识>` 回传原 `version`。查询、仅准备、取消、手改重验和缺前置时均不发送。查证可用 `"claims":["C1"]` 单核，局部建议不替换 02。仅改 S2 时按本节主张筛选。审稿使用当版正文和依据。三个阶段都随材料发出当前题材的名称和说明，写稿材料含带来源名的已确认风格。不外发整个准备结果、当前题材说明以外的配置、版本或私有材料。

候选只含 `content`。原宿主核对证据、作者决定及范围后用原版本提交。H 风险须作者接受，HIGH 未解不能通过。交接失败时保留原件，给出待核内容及应带回的结果，不自动重试或切换目标。

## 4. 出错与恢复

成功退出 0，stdout 为 JSON。失败时 stdout 为空，stderr 指明目标、原因和处理办法。先检查专栏与中断现场，再检查请求、版本和状态。建文 1、2、8 分别对应未建栏或旧版、重名、坏索引。非法推进值为 4，HIGH 与审稿通过并存为 5，已审稿显式非法回退为 6。其他同义码见各入口和[错误分类](../specs/adr/ADR-20261216-exit.md)。

- 9 常见于定位、格式、状态或确认冲突。交接未授权、材料不安全、工具或候选不合规时按提示转手动。
- 10 表示缺失、过期或错用版本。重新准备并核对差异。换工具、目录根、动作或范围时重新检查。不能为旧结果补签。
- 11 表示锁、写入或恢复失败。先停止写入，用 `recover "$target"` 只读检查。普通失败自动尝试逆序还原。中断或冲突会保留现场。核实记录和路径、无冲突且作者同意后才用 `recover "$target" --apply`。未提交撤销，已提交只清理。即使建栏时尚无 FORMAT，也须有与目标相符的合法记录。外部改动受保护。

[技术要求](../specs/tech-stack.md)包括 POSIX 目录锁、同一文件系统的硬链接和排他改名。套件锁只能协调参与的写入者，其他编辑器在检查间隔内仍可能写入。保留原件与现场，禁止手工删锁、删记录或用备份覆盖新稿。专栏使用[忽略模板](../skills/write/szw-init/templates/.gitignore)排除现场和本机资料。

## 5. 复验与后续边界

从工作树根按[隔离验证](../tests/writing/README.md)执行。核对实际发现数、原始输出、退出码及文件变化，检查跳过和漏例。历史重放只从本地固定提交导出，禁止修改冻结的 R01 样本或直接在新树上调用旧脚本。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
python3 -B tests/writing/replay_r01.py
```

按[安装验收](../tests/writing/README.md#r04)分开记录离线核验、实际技能发现与调用。V08 仅限 Claude Code 和 Codex 项目安装。个人安装仅在临时 HOME 离线验证。`--host gemini` 只处理共享目录，Gemini 客户端由作者手动使用。[交接验收](../tests/writing/README.md#r05)仅记录实际执行的用例，无需另做跨宿主实测。R06 只以两份指引覆盖三宿主，Codex 与 Antigravity 未做对话层实测。M4 的三宿主实测仍按路线图留待后续。

R02、R03 的 V01–V31 不覆盖模型交接、原稿导入（见 R07）、逐节起稿与保留原意的润色（见 R13、R14）、近期预研与受保护的更新（见 R09–R11）、暂停续写、终稿确认、配图、交付、完结、灵感收集或系列管理。R21 仍须重验已实现的转文，R23 仍须验收系列创建与管理。

后续修改时先对照蓝图、[核心需求](../specs/2026-12-16-writing-core/requirements.md)、[发行需求](../specs/2026-12-20-install-handoff/requirements.md)和 ADR。保持 `SKILL.md` 负责流程，`templates/` 管理模板，`references/` 管理字段说明，确定性操作集中在 `szw_core/`。同步变更读取方、写入方、模板、帮助和测试。模板变化逐项复核[新版快照](../tests/writing/fixtures/r03.json)，禁止自动接受差异。只提交合成样例，不提交作者原件、恢复记录或密钥。

[旧审计](REVIEW-2026-05-06.md)、[发布草案](PLAN-szw-publish.md)、早期研究和 `write-progress/` 只供追溯。原交接可通过 `git show e0de1d1:work/HANDOFF.md` 查阅。
