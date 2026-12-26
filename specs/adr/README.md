# 项目决策索引

这里记录影响多个任务、共享接口、技术选型或项目规则的决定。每项经用户确认后按 [ADR 模板](../../skills/workflow/roadmap-dev/assets/adr.md)单独登记。局部取舍留在功能的 `requirements.md`，专栏编辑规则留在专栏内。

新任务先查有效摘要及相关原文。遇到冲突，列出遵守和修改的影响，等待用户裁决。每次里程碑按[决策规程](../../skills/workflow/roadmap-dev/references/decisions.md)合并相同结论并更新项目指引。

## 有效决定

| 编号与原文 | 适用范围 | 生效规则摘要 |
|---|---|---|
| <a id="scope"></a>[ADR-20261216-scope](ADR-20261216-scope.md) | R02、R03、R06、R10、R23、M4 及安装和帮助 | 保留 26 项能力，当前 10 个主入口承接两项辅助功能，取消旧别名。 |
| <a id="core"></a>[ADR-20261216-core](ADR-20261216-core.md) | R02、R03、R04 及全部后续写作入口 | 由同级 `szw_core` 提供单一 CLI，取消旧脚本转接。 |
| <a id="format"></a>[ADR-20261216-format](ADR-20261216-format.md) | R02 起的建栏、进度查询、配置、刷新及写作 | 以 `.zero/FORMAT` 识别新版。旧目录不迁移、不刷新、零写入。 |
| <a id="guides"></a>[ADR-20261216-guides](ADR-20261216-guides.md) | R02、R03、R06 的专栏指引 | 刷新仅动受管区，未确认手改、废弃块和损坏标记不得覆盖。 |
| <a id="routing"></a>[ADR-20261216-routing](ADR-20261216-routing.md) | R03、R08、R16 及使用文章的入口 | 依次使用显式 slug、当前文章目录、明确暂停记录、唯一候选。推荐不授权写入。 |
| <a id="version"></a>[ADR-20261216-version](ADR-20261216-version.md) | R03 起的讨论、查证、大纲、写稿、审稿和讨论归档 | 准备阶段发出内容版本，提交及归档缺失或过期一律拒写。 |
| <a id="freshness"></a>[ADR-20261216-freshness](ADR-20261216-freshness.md) | R03、R10–R13、R16–R19 | ARTICLE.md 记录阶段依赖，变更上游后保留旧稿并使过期结果失效。 |
| <a id="recovery"></a>[ADR-20261216-recovery](ADR-20261216-recovery.md) | R02 的成对指引及 R03 起所有专栏写入 | 短锁下暂存变更，失败逆序回滚，中断留证并显式恢复。 |
| <a id="exit"></a>[ADR-20261216-exit](ADR-20261216-exit.md) | R02、R03 及所有新版命令消费者 | 沿用同义错误码，增加 9 定位或状态、10 版本、11 写入或恢复。 |
| <a id="inbox"></a>[ADR-20261216-inbox](ADR-20261216-inbox.md) | R03、R21、R23 的素材转文和既有系列关联 | 建文登记成功后才从 pending 移至 done，失败保留原件，重试不重复。 |
| <a id="install"></a>[ADR-20261220-install](ADR-20261220-install.md) | R04、M1 及发行 | 首发离线包默认按项目安装，个人级显式选择，按目录独立升级和报告。 |
| <a id="stages"></a>[ADR-20261220-stages](ADR-20261220-stages.md) | R05、建栏及写作入口 | 三阶段独立选择工具、模型和开关。默认手动，换目标关闭自动调用。 |
| <a id="handoff"></a>[ADR-20261220-handoff](ADR-20261220-handoff.md) | 可选的自动交接 | 获准执行才调用指定 CLI，仅给必要材料。原宿主复核候选并用原版本提交。 |
| <a id="hosts"></a>[ADR-20261220-hosts](ADR-20261220-hosts.md) | 安装与发现 | 项目实测 Claude Code 和 Codex，个人安装只做离线验证。Gemini 仅共享路径与手动交接。 |
| <a id="file-handoff"></a>[ADR-20261220-file-handoff](ADR-20261220-file-handoff.md) | 所有写作入口、R05、M1 | 逐条选择工具，依据本地文件和固定输出接续。取消单独互调和指定工具往返验证。 |
| <a id="output-format"></a>[ADR-20261220-output-format](ADR-20261220-output-format.md) | 受管文件的读写 | 生成文件带版本，旧版或无标输入直接使用。有歧义结构化询问，不迁移。 |
| <a id="column-hosts"></a>[ADR-20261222-column-hosts](ADR-20261222-column-hosts.md) | R06 起的专栏指引 | 只生成 `CLAUDE.md` 和 `AGENTS.md`。`AGENTS.md` 兼供 Codex 与 Antigravity，后者手动使用且本批不实测。 |
| <a id="article-types"></a>[ADR-20261222-article-types](ADR-20261222-article-types.md) | R06 起的建栏、配置、建文和阶段上下文 | 题材由专栏在配置中声明，含键、名称和侧重说明。核心不含题材名，准备时给出当前题材说明。 |
| <a id="greenfield"></a>[ADR-20261222-greenfield](ADR-20261222-greenfield.md) | R06 及后续单元的不兼容修改 | 开发期不为此前专栏和安装保留回退、迁移或跨文件集升级。格式号保持 2，不动仓库外的目录。 |
| <a id="handoff-type"></a>[ADR-20261222-handoff-type](ADR-20261222-handoff-type.md) | 三个阶段的自动交接材料 | 材料增加当前题材的名称和说明，其他题材和编辑规则仍不发送。 |
| <a id="rule-refs"></a>[ADR-20261222-rule-refs](ADR-20261222-rule-refs.md) | 编辑规则、阶段上下文和示例决定 | 规则按条目编号，引用写作 `§N.M`。核心解析成索引随准备提供，建栏校验示例决定的引用。 |
| <a id="sample-style"></a>[ADR-20261222-sample-style](ADR-20261222-sample-style.md) | 建栏样稿与风格档案 | 只从指定样稿提取，至少两处原句支撑并逐条确认。接受的写入已确认区并在每条后标注来源名和日期，来源不是路径，拒绝的不落盘。 |
| <a id="draft-import"></a>[ADR-20261222-draft-import](ADR-20261222-draft-import.md) | R07 的建文及以后读取专栏外文件的入口 | `new --from-file` 只读作者点名的文件，跟随链接后须为 UTF-8 普通文件。只记文件名和校验值。`--from-inbox` 仍按想法素材转文，两个方向都不重复导入进行中的同稿。 |
| <a id="original"></a>[ADR-20261222-original](ADR-20261222-original.md) | R07 的建文、五阶段准备与提交、进度校验、弃稿及 R10–R14、R16、R17、R19、R20 | 原件按原字节存为文章目录的 `00-original.md`，不嵌入元数据。失配或缺失时准备以 9 停下，弃稿放行。不生成 04，不进交接材料，各入口只当材料读。 |
| <a id="approach"></a>[ADR-20261222-approach](ADR-20261222-approach.md) | R07 的元数据、五阶段准备结果及 R10–R14、R16、R17、R19、R20 | `approach` 三选一，导入时必选，建文后的变更见 [approach-change](#approach-change)。只有局部修改带 `edit_scope`，为原稿标题列表，无标题时为整篇。 |
| <a id="intents"></a>[ADR-20261222-intents](ADR-20261222-intents.md) | R08 的帮助与进度入口，以及 R09、R15–R17、R19、R20 | 静态 `help` 的 `intents` 是说法与入口对应关系的唯一来源。规划中的意图不带命令，单元通过时同步更新。 |
| <a id="next-scope"></a>[ADR-20261222-next-scope](ADR-20261222-next-scope.md) | 不带 `--slug` 的 `help --next`，R16 复核 | 在文章目录里推荐该稿，否则按进度排序，并以 `selected_by` 说明依据。目录对应的稿件无效时退出 9。 |
| <a id="scouting"></a>[ADR-20261223-scouting](ADR-20261223-scouting.md) | R09 的预研、R10 的讨论、R11 的查证 | `scout` 命令组计算含首尾的时间窗并管理 `.zero/scouting/`。确认后才保存，同名不覆盖，不自动过期，讨论先列清单再点名读取。 |
| <a id="network"></a>[ADR-20261223-network](ADR-20261223-network.md) | `szw-research` 的预研和正式查证 | 作者请求即同意宿主联网查找。搜索词只含公开事实，说离线就不查，没找到与打不开分开写。 |
| <a id="brief-sections"></a>[ADR-20261223-brief-sections](ADR-20261223-brief-sections.md) | R10 起 01 的提交和重验，R12、R13、R17 | 01 另须有非空的读者收获、承诺、待查证据和不写的范围四节，没有内容要写明原因。 |
| <a id="approach-change"></a>[ADR-20261223-approach-change](ADR-20261223-approach-change.md) | 导入稿的讨论提交，R11–R14、R16、R17、R19、R20 | 起草方式和范围可在讨论提交时改，01 正文不变也可以。改后 02–05 过期，原件和校验值不变。 |
| <a id="diagnosis"></a>[ADR-20261223-diagnosis](ADR-20261223-diagnosis.md) | R11 起 02 的提交、重验和交接候选，R12、R13、R17 | 诊断须写主张原文、逐条出处、反证、可信度和冲突状态。未核原文时限制等级，未解决的冲突拒写。 |
| <a id="report-update"></a>[ADR-20261223-report-update](ADR-20261223-report-update.md) | R11 起 02 的普通提交，R16、R17、R18 | 更新须声明主张编号，其余段落逐字相同。覆盖前留 `research-` 快照，不混入写稿快照。 |
| <a id="evidence-bank"></a>[ADR-20261223-evidence-bank](ADR-20261223-evidence-bank.md) | R11 起的证据库，R25 | 条目可带原文位置和核验日，省略时格式不变。两项不进查证交接材料，复用须重新核对。 |
| <a id="handoff-diagnosis"></a>[ADR-20261223-handoff-diagnosis](ADR-20261223-handoff-diagnosis.md) | 已授权的写稿和审稿交接 | 证据材料整段发送，含出处位置、日期、核验状态和作者对冲突的决定。升级后首次交接前告知作者。 |
| <a id="outline-fields"></a>[ADR-20261223-outline-fields](ADR-20261223-outline-fields.md) | R12 起 03 的提交、重验和首次起稿的前置检查，R13、R14、R17 | 每节须有读者问题、出处、反例和读者收获，出处与 02 逐条核对。没有正文的旧 03 补齐后才能起稿。调序不改节号。 |
| <a id="outline-visual"></a>[ADR-20261223-outline-visual](ADR-20261223-outline-visual.md) | R12 的大纲，R15、R17 | 图位可选，只写图形结构和读者要看懂什么。风格、配色和密度留给 R15。 |
| <a id="outline-original"></a>[ADR-20261223-outline-original](ADR-20261223-outline-original.md) | 局部修改的导入稿，R12–R14、R17 | 整篇建节，原标题按原顺序全部列出并标 `edit` 或 `keep`，点名的标题包含其子标题，一节可含多个标题，允许混合。不能调序、加节或拆节。全是保留的节不写主张。 |
| <a id="handoff-sections"></a>[ADR-20261223-handoff-sections](ADR-20261223-handoff-sections.md) | 已授权的写稿和审稿交接 | 只发全部标为 `edit` 的节，其余节号由 `local_sections` 返回并留在本地。03 的新字段随节发送，原标题除外。 |
| <a id="current-directory"></a>[ADR-20261226-current-directory](ADR-20261226-current-directory.md) | `szw-init` 和核心命令 `init` | 只在当前目录建栏，没有目录参数，不询问位置。一个目录只能有一个专栏，已在专栏内以 2 停下，不探测作者的子目录。 |
| <a id="other-columns"></a>[ADR-20261226-other-columns](ADR-20261226-other-columns.md) | `szw-init` 的建栏流程和 `inspect` | 访谈前问有没有其他专栏，逐个目录同意后只读设置，文章只读点名的。用于查重叠和沿用设置，逐条确认后采用。 |
| <a id="drafting"></a>[ADR-20261226-drafting](ADR-20261226-drafting.md) | R13 起的写稿、进度、帮助和审稿前置，R16、R17、R20、R27 | 新增活动状态 `drafting`，可保存缺节的 04，写齐后进入 `draft_done`。仍有效的完整正文不能被缺节的稿件替换。 |
| <a id="partial-body"></a>[ADR-20261226-partial-body](ADR-20261226-partial-body.md) | 局部修改的导入稿，R13、R14、R17、R19 | 原标题统一下移到节标题之下。范围外文字与原稿相同，否则拒绝，只有经确认的衔接改动例外，记入 `ARTICLE.md` 的 `bridges`。 |
| <a id="draft-history"></a>[ADR-20261226-draft-history](ADR-20261226-draft-history.md) | R13 起的写稿提交、重验和审稿对比，R16、R18 | 手改重验和整篇覆盖前补存快照。`progress history` 只读取回，恢复走普通写稿提交。 |
| <a id="handoff-intent"></a>[ADR-20261226-handoff-intent](ADR-20261226-handoff-intent.md) | 已授权的写稿交接 | 增发 01 的承诺、读者收获和本次方式。导入原稿和衔接记录仍不发送。 |

## 替代关系

| 原编号与归档 | 现行决定 | 生效时间及原因 |
|---|---|---|
| [core](#core) 的 R04 宿主数量说明 | [hosts](#hosts) | 2026-12-20 19:11，本批实测 Claude Code 和 Codex 的项目安装。核心布局不变。 |
| [handoff](#handoff)、[hosts](#hosts) 的跨宿主实测条款 | [file-handoff](#file-handoff) | 2026-12-20 23:36，作者按指令选工具。其余条款继续生效，原文留存。 |
| [hosts](#hosts) 留给 R06 的宿主范围、[guides](#guides) 的指引清单 | [column-hosts](#column-hosts) | 2026-12-22 13:03，第三种宿主为 Antigravity，由 `AGENTS.md` 覆盖。两份指引和提交边界不变。 |
| [handoff](#handoff) 的必要材料范围 | [handoff-type](#handoff-type) | 2026-12-22 13:03，增加当前题材说明。其余条款继续生效。 |
| [output-format](#output-format) 的旧输入条款、[install](#install) 的升级范围 | [greenfield](#greenfield) | 2026-12-22 13:03，开发期不承诺兼容此前专栏和跨文件集升级。原文留存。 |
| [approach](#approach) 第 6 条「建文后不可改」 | [approach-change](#approach-change) | 2026-12-23 09:29，讨论提交时可改。其余条款继续生效，原文留存。 |
| [handoff](#handoff)、[handoff-type](#handoff-type) 的写稿和审稿材料范围 | [handoff-diagnosis](#handoff-diagnosis) | 2026-12-23 09:29，02 的新字段随证据卡发出。其余条款继续生效。 |
| [handoff](#handoff)、[handoff-diagnosis](#handoff-diagnosis) 的写稿和审稿材料范围 | [handoff-sections](#handoff-sections) | 2026-12-23 19:26，含保留节时只发要改的节，03 新字段随节发出，原标题除外。其余条款继续生效。 |
| [approach](#approach) 第 3 条对点名范围的说明 | [outline-original](#outline-original) | 2026-12-23 19:42，点名的标题包含其子标题。匹配规则和其余条款继续生效。 |
| [outline-original](#outline-original) 第 7 条 | [partial-body](#partial-body) | 2026-12-26 14:37，范围外仍默认逐字保留，经作者确认的衔接改动可以例外。其余条款继续生效。 |
| [handoff](#handoff)、[handoff-diagnosis](#handoff-diagnosis)、[handoff-sections](#handoff-sections) 的写稿材料范围 | [handoff-intent](#handoff-intent) | 2026-12-26 14:37，增加承诺、读者收获和方式。其余条款继续生效。 |
