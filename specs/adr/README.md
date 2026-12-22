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
| <a id="approach"></a>[ADR-20261222-approach](ADR-20261222-approach.md) | R07 的元数据、五阶段准备结果及 R10–R14、R16、R17、R19、R20 | `approach` 三选一，导入时必选且不可改。只有局部修改带 `edit_scope`，为原稿标题列表，无标题时为整篇。 |
| <a id="intents"></a>[ADR-20261222-intents](ADR-20261222-intents.md) | R08 的帮助与进度入口，以及 R09、R15–R17、R19、R20 | 静态 `help` 的 `intents` 是说法与入口对应关系的唯一来源。规划中的意图不带命令，单元通过时同步更新。 |
| <a id="next-scope"></a>[ADR-20261222-next-scope](ADR-20261222-next-scope.md) | 不带 `--slug` 的 `help --next`，R16 复核 | 在文章目录里推荐该稿，否则按进度排序，并以 `selected_by` 说明依据。目录对应的稿件无效时退出 9。 |

## 替代关系

| 原编号与归档 | 现行决定 | 生效时间及原因 |
|---|---|---|
| [core](#core) 的 R04 宿主数量说明 | [hosts](#hosts) | 2026-12-20 19:11，本批实测 Claude Code 和 Codex 的项目安装。核心布局不变。 |
| [handoff](#handoff)、[hosts](#hosts) 的跨宿主实测条款 | [file-handoff](#file-handoff) | 2026-12-20 23:36，作者按指令选工具。其余条款继续生效，原文留存。 |
| [hosts](#hosts) 留给 R06 的宿主范围、[guides](#guides) 的指引清单 | [column-hosts](#column-hosts) | 2026-12-22 13:03，第三种宿主为 Antigravity，由 `AGENTS.md` 覆盖。两份指引和提交边界不变。 |
| [handoff](#handoff) 的必要材料范围 | [handoff-type](#handoff-type) | 2026-12-22 13:03，增加当前题材说明。其余条款继续生效。 |
| [output-format](#output-format) 的旧输入条款、[install](#install) 的升级范围 | [greenfield](#greenfield) | 2026-12-22 13:03，开发期不承诺兼容此前专栏和跨文件集升级。原文留存。 |
