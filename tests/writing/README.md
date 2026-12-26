# 写作与安装回归

[R04 安装与调用](#r04) · [R05 阶段交接](#r05) · [R06 建栏](#r06) · [R07 导入](#r07) · [R08 导航](#r08) · [R09–R11 预研、讨论与查证](#r09) · [R12 大纲](#r12) · [R13 起稿](#r13) · [R14 润色](#r14) · [R02、R03 验收用例](../../specs/2026-12-16-writing-core/validation.md) · [26 项能力、15 个旧脚本和 32 步差异](differences.md) · [写作蓝图](../../study/fan.md) · [新版完整样例](#v23)

在当前工作树根运行下列**测试命令**。需本地 Git 历史、Python 3.9+ 标准库及[文件系统支持](../../specs/tech-stack.md)。所有写作进程只在 `/tmp` 的一次性合成专栏中执行，保留调用者的工作目录，使用安装副本中 `szw_core/cli.py` 的绝对路径。不要从仓库根对所有 `tests/` 通用发现，也不要在新树直接执行冻结基线。

```sh
git rev-parse HEAD
git status --short
python3 -V
git --version
uname -srm
TZ=Asia/Tokyo date '+%Y-%m-%d %T %Z %z'
python3 -B -m unittest discover -s tests/writing -p 'test_r02*.py' -v
python3 -B -m unittest discover -s tests/writing -v
```

第一组在最终 10 包入口复验 R02 的 V01–V07、V24、V25、V29，预期 45 项。第二组含第一组，R02、R03 分别有 45 和 147 项，加 R04 的 26 项、R05 的 7 项配置、17 项交接及 5 项文件格式，R06 的 56 项，R07 的 51 项，R08 的 35 项，R09 的 56 项，R10 的 49 项，R11 的 74 项，R12 的 56 项，以及 R13 的 136 项和 R14 的 33 项，预期 793 项。R12 及以前的 624 项全部保留。子类复跑的用例按执行次数计数。每轮按验收约定登记环境、版本与差异标识、命令、实际执行数、原始结果及人工项。核对下表所有模块确实进入发现清单。漏例、跳过、预期失败或意外通过均须排查，不能仅看退出 0。已知问题只允许在隔离的 R01 旧副本中复现。

<a id="r06"></a>

## R06 多领域建栏

按[本批验收](../../specs/2026-12-22-column-init/validation.md)核对。脚本用例在临时目录建合成专栏。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r06*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01–V03 | [建栏](test_r06_init.py) | 题材和平台写入、无效输入零写入、生成文件不带领域预设 |
| 建栏迭代 | [当前目录与其他专栏](test_r06_inspect.py) | `init` 拒绝目录参数，一个目录只有一个专栏，`inspect` 只读返回设置，入口先申请权限再读取 |
| V04–V06 | [题材](test_r06_types.py) | 建文按专栏题材校验，`config` 整体替换与退出码 |
| V07–V10 | [规则](test_r06_rules.py) | `§N.M` 索引、示例决定引用、语言默认条目 |
| V11、V12 | [样稿习惯](test_r06_style.py) | 已确认区、来源标注、路径式来源拒绝与恢复 |
| V14、V15 | [指引](test_r06_guides.py) | 只有两份指引，Antigravity 说明与刷新 |
| V16、V17 | [交接](test_r06_handoff.py) | 材料含当前题材说明，外发检查 |
| V18 | [拦截](test_r06_gate.py) | 未建栏时各命令退出 1 且零写入 |
| V13 夹具、V24、V25 | [入口文档](test_r06_docs.py) | 禁用词、阶段入口共用段落、被拒即停、材料说明与合成样稿静态检查 |

对话层的 V13、V19、V21 使用[合成样稿和应答脚本](fixtures/r06/)在本机另开受限会话实走，不在上述脚本里模拟。模拟结果不计入通过，Codex 和 Antigravity 未做对话层实测。

<a id="r07"></a>

## R07 建文与原稿导入

按[本批验收](../../specs/2026-12-22-article-import/validation.md)核对。来源文件放在专栏外带标记串的临时目录，每次调用都核对标记串没有进入输出和专栏。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r07*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01、V02、V08 | [契约](test_r07_contract.py) | 想法建文字节不变，参数组合先于来源校验，导入字段成组，来源两项不可改，方式和范围默认拒绝改动（讨论提交的例外见 [R10](#r09)） |
| V03–V06、V09 | [导入](test_r07_import.py) | 原件逐字节、来源只读、拒绝零写入、中断恢复、两个方向的重复检查 |
| V07 | [范围](test_r07_scope.py) | 原稿标题的识别边界与读回 |
| V10–V14 | [准备](test_r07_prepare.py) | 五阶段带出原件、失配停下、版本绑定、弃稿放行、三种交接不含原件 |
| V15 | [样例 C](test_r07_sample_c.py) | 逐次移走 01–03、只改 S2、原件始终可回查 |
| V16，V17、V18 夹具 | [入口文档](test_r07_docs.py) | 导入说明、共用约束、缺前置即停、命令目录与对话夹具自检 |

R07 覆盖建文时的原件保存、来源与方式记录、讨论承接和前置门禁。讨论提交时改方式和范围、查证按方式使用原稿见 [R09–R11](#r09)。仍留给后续单元的几项也列在那里。

对话层的 V17、V18 使用[合成初稿和应答脚本](fixtures/r07/)在本机另开受限会话实走，模拟结果不计入通过。Codex 和 Antigravity 未做对话层实测。

<a id="r08"></a>

## R08 自然语言导航和进度查询

按[本批验收](../../specs/2026-12-22-navigation/validation.md)核对。脚本用例在临时目录建合成专栏。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r08*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01、V02 | [意图表](test_r08_intents.py) | 静态帮助在各处输出相同，六项意图的字段和说明，`commands` 与 `planned` 不变 |
| V03–V07 | [推荐与定位](test_r08_next.py) | 文章目录优先于排序，无效目录拒绝，三种查询定位一致，润色和审稿建议可直接执行 |
| V08、V09，V10–V15 夹具 | [入口文档](test_r08_docs.py) | 从命令目录解析对照表和建议规则表并重算全部情形，导航段落一致，阶段入口说明，触发样例，发行包不含样例 |

对话层的 V10–V15 用 [`r08_flow.py`](r08_flow.py) 在 `/tmp` 生成两篇活动稿的合成专栏，按[对话夹具](fixtures/r08/dialogue.json)的原话在本机另开受限会话实走，每例只跑一次，模拟结果不计入通过。结果见[验收记录](../../specs/2026-12-22-navigation/validation.md#r08)：六例都由导航入口接手，写稿、审稿和讨论入口新增的说明只有静态检查。触发样例只校验格式，不测实际触发。Codex 和 Antigravity 未做对话层实测。

R08 的 V12 要求「找选题」指向 `szw-discuss` 并说明预研仍待开发，只对应当时的版本。R09 起这个说法指向 `/szw-research`，夹具和当时的验收记录保持原样，不再按它判定。

<a id="r09"></a>

## R09–R11 预研、讨论与查证

按[本批验收](../../specs/2026-12-23-topic-research/validation.md)核对。脚本用例在 `/tmp` 建合成专栏，需要时把子进程里的今天固定为 2026-12-15。R09–R11 的验收状态以[路线图](../../specs/roadmap.md)为准。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r09*.py' -v
python3 -B -m unittest discover -s tests/writing -p 'test_r10*.py' -v
python3 -B -m unittest discover -s tests/writing -p 'test_r11*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01–V04 | [时间窗](test_r09_window.py) | 窗口两端都算在内，发文日和事件日归类，跟踪参数归一，参数错误退出 9，零写入 |
| V05–V07、V18 | [预研记录](test_r09_records.py) | 确认后保存、正文逐字读回、同名拒绝、损坏记录逐条注明、故障恢复和移位安装 |
| V08，V09–V11 夹具 | [预研入口](test_r09_docs.py) | 入口说明、访问清单、时段内事件的提问和句式、意图去向，文档示例实际运行 |
| V12、V13 | [简报](test_r10_brief.py) | 01 的四个必填小节在提交和重验时同样检查 |
| V14、V15、V19 | [方式变更](test_r10_approach.py) | 只在讨论的普通提交里改方式和范围，来源和原件不变，失败回滚 |
| V16 | [预研清单](test_r10_scouting.py) | `prepare discuss` 只列元数据，不绑定版本 |
| V17，V20–V22 夹具 | [讨论入口](test_r10_docs.py) | 只追问缺口、点名才读预研、示例请求实际提交 |
| V23–V26 | [诊断字段](test_r11_diagnosis.py) | 必填字段、日期和取值，`*` 和 `+` 列表、`none` 续行和只说没找到的反证，未核原文时的等级限制，冲突须由作者决定，主张原文与 01 一致 |
| V27 | [交接](test_r11_handoff.py) | 查证候选按新字段检查，写稿和审稿收到整段诊断，期望材料手写 |
| V28–V30 | [更新](test_r11_update.py) | 须带 `updated_claims`，未声明的段落逐字相同，旧 02 快照与写稿快照互不影响，故障恢复 |
| V31 | [证据库](test_r11_bank.py) | 位置和核验日可选，省略时字节不变，交接不发送 |
| V32、V33，V34–V37 夹具 | [查证入口](test_r11_docs.py) | 入口步骤、草稿只留在对话里、字段表与核心一致，文档示例实际提交，样例 B |
| V38、V39 | [项目记录](test_r11_records.py) | 记录没有过期说法，链接有效，本页的数字和完整样例按实际执行核对 |

对话层的 V09–V11、V20–V22、V34–V37 用 [`r09_flow.py`](r09_flow.py)、[`r10_flow.py`](r10_flow.py)、[`r11_flow.py`](r11_flow.py) 按用例在 `/tmp` 生成处于所需状态的合成专栏，原话和材料取自[预研](fixtures/r09/dialogue.json)、[讨论](fixtures/r10/dialogue.json)和[查证](fixtures/r11/dialogue.json)夹具，在本机另开受限会话实走。模拟结果不计入通过，Codex 和 Antigravity 未做对话层实测。

写稿按方式使用原稿和范围外逐字保留见 [R13](#r13)、[R14](#r14)。留给后续单元的有审稿按方式和范围使用原件（R17），还原原标题级别（R19），原件进入交接材料（须另行决定），以及灵感收集（R21）和证据库有效范围（R25）。

<a id="r12"></a>

## R12 可追溯的协作大纲

按[本批验收](../../specs/2026-12-23-traceable-outline/validation.md)核对。脚本用例在 `/tmp` 建合成专栏。R12 的验收状态以[路线图](../../specs/roadmap.md)为准。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r12*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01–V03、V07 | [节字段](test_r12_fields.py) | 每节的必填字段和可选图位，提交和重验同样检查，原有退出码不变 |
| V04–V06 | [出处](test_r12_sources.py) | 出处须属于该主张，调序后 S 编号仍对得上，旧大纲照常可读 |
| V08、V09 | [标题对应](test_r12_original.py) | 局部修改的大纲逐个对应原稿标题，改过范围后原样重交也核对 |
| V10、V11 | [旧大纲](test_r12_older.py) | 没有正文的先补齐，已有正文的照常使用 |
| V12–V14 | [交接](test_r12_handoff.py) | 只发全部要改的节，`local_sections`，期望材料手写，发送范围说明一致 |
| V15、V16，V17–V20 与 M2 夹具 | [大纲入口](test_r12_docs.py) | 入口步骤、字段表与核心一致，文档示例实际提交，样例 B |
| V21、V22 | [项目记录](test_r12_records.py) | 记录与实现一致，基线标识全部保留 |

对话层的 V17–V20 和 M2 用 [`r12_flow.py`](r12_flow.py) 在 `/tmp` 生成合成专栏，原话和材料取自[夹具](fixtures/r12/dialogue.json)。

<a id="r13"></a>

## R13 起稿与逐节协作

按[本批验收](../../specs/2026-12-26-drafting-polish/validation.md)核对。脚本用例在 `/tmp` 建合成专栏。R13 的验收状态以[路线图](../../specs/roadmap.md)为准。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r13*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V01–V03 | [缺节稿](test_r13_drafting.py) | `partial`、状态 `drafting`、下一步、方式建议和拒绝零写入 |
| V04、V05 | [按节插入](test_r13_sections.py) | 按 03 的先后插入，其余字节不变，错误节号和版本拒绝 |
| V06–V08 | [局部修改](test_r13_partial.py) | 标题下移，保留文字逐字比较，四条提交路径一致 |
| V09、V10 | [衔接改动](test_r13_bridges.py) | 声明、确认、定位、撤回和记录 |
| V11–V13 | [快照](test_r13_history.py) | 补存、取回、恢复和故障回滚 |
| V14、V15 | [交接](test_r13_handoff.py) | 承诺、读者收获和方式，查证和审稿不变 |
| V16、V17，V20–V22 夹具 | [入口文档](test_r13_docs.py) | 入口要求、示例实际提交、触发样例和发行清单 |
| V27、V28 | [项目记录](test_r13_records.py) | 记录与实现一致，基线标识全部保留 |

<a id="r14"></a>

## R14 保留原意的润色

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r14*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V18、V19 | [比对](test_r14_check.py) | `check` 四组与手写预期一致，只提示，不写盘 |
| V23、V24，V25、V26 夹具 | [润色规则](test_r14_docs.py) | 规则覆盖要求，示例实际提交，不带入上游内容，夹具自检 |

对话层的 V20–V22、V25、V26 用 [`r13_flow.py`](r13_flow.py) 在 `/tmp` 生成合成专栏，原话和材料取自[夹具](fixtures/r13/dialogue.json)，在本机另开受限会话实走。模拟结果不计入通过，Codex 和 Antigravity 未做对话层实测。

<a id="r04"></a>

## R04 安装与调用

从仓库根复跑离线用例。按[发行验收](../../specs/2026-12-20-install-handoff/validation.md)核对实际发现数，区分本批编号与下方 R02、R03 同号用例。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r04*.py' -v
```

- [V01、V02](test_r04_package.py) 在隔离源码构建 ZIP，对照审核过的运行文件及许可，验证缺件、篡改、夹带和链接。
- [V03–V07、V20、V21](test_r04_install.py) 在临时项目和临时 HOME 验证安装、同版重试、移位、核验、升级、共享目录去重和冲突。用[故障探针](r04_faults.py)检查目录竞争、回滚、中断和部分成功。`--host gemini` 仅映射目录，不调用 Gemini。
- **V08 单独实测**。只在 `/tmp` 合成项目中运行 Claude Code 和 Codex。记录实际版本和可用登录状态，隔离无关指令、扩展、钩子和个人技能，不读取或复制个人设置与凭据。个人安装仅离线核验。

按[包内说明](../../distribution/README.md)在隔离项目安装 A，核验两个目录。各开新会话，记录宿主实际列出的十个技能和来源，每项应只出现一次。分别从项目根请求 `/szw-help`、`$szw-help`，核对技能激活、绝对 CLI 路径和输出。用安装版核心在该项目建合成专栏，先 `check` 再登记 `2026-12-sample`。结束会话后按原范围升级至带帮助标记的 B，再核验。

从 `articles/2026-12-sample/` 分别重启，核对新版帮助标记，再请求 `/szw-progress 2026-12-sample` 或 `$szw-progress 2026-12-sample`。确认先 `check`，路径来自项目内对应的 `.claude/skills/` 或 `.agents/skills/`。只建文时应查到 `created`。若复用下方五阶段复审通过的夹具，主稿为 `review_passed`，旁稿仍为 `created`。只留脱敏证据。仅有 CLI 输出、模拟或清单不能判定宿主发现和调用通过。

<a id="r05"></a>

## R05 阶段交接

从仓库根执行受控测试。以[本批验收](../../specs/2026-12-20-install-handoff/validation.md)为准。只用受控程序验证自动交接分支。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r05*.py' -v
```

| 用例 | 文件 | 核对内容 |
|---|---|---|
| V09、V10、V22、V23 | [配置](test_r05_config.py) | 三组独立开关，读取缺项不补写。改目标同步关停。授权时两个期望参数都须匹配，非法组合和并发改动拒绝 |
| V11、V14、V16、V23 | [交接](test_r05_handoff.py) | 手动、取消、重验、缺前置、手改和阶段隔离。跨根、稿件、动作、节号、重做及中途变动保护。原宿主负责提交，保留风险、HIGH 和历史约束 |
| V18 | [文件版本](test_r05_output_format.py) | 旧输入和混合版本直接用，局部修改保留原头，冲突先确认，过新提示升级。 |
| V12、V13、V24–V26 | [材料](test_r05_handoff_materials.py) | 同文件按稿和编号筛选。单核 C1 不能覆盖 02，S2 不带其他节。合并卡、旧编号、路径、凭据及不安全链接不外发。材料另含当前题材的名称和说明，写稿和审稿整段带出 02 的诊断 |
| V13–V15 | [故障](test_r05_handoff_failures.py) | 隔离能力、超时、工具替换、无效回答与越权字段。拒绝时保留原件，手动可继续 |

[受控环境](r05_flow.py)只在临时 PATH 放[探针](r05_probe.py)，不接入真实账号。核对调用目标、空工作目录、参数、可见环境变量、实际标准输入、输出渠道和专栏全树。空输入版本预检和一次正式发送分别计数。未授权不得尝试调用。有效候选只含 `content`，原宿主核对后使用同一 `version` 和范围提交。

- **原 V17 已取消。** 依据[按指令选工具的决定](../../specs/adr/README.md#file-handoff)，后续指令从专栏文件获取上下文。复用现有的 22 步样例、读写、版本与状态回归，不再要求任意工具间的实机互调。
- **V18 走查。** 对照模板、双指引、帮助和技能，分别请求只看配置、只核 C1、开启查证、换模型、换宿主接续、仅改 S2。核对配置不触发发送，换模型关停，换宿主重新 `check`、选稿和准备，范围与原版本贯穿交接和提交。
- **V19 最终回归。** 复验 R02、全量发现、R01 独立重放与[22 步样例](#v23)。逐文件核对配置与模板差异。保留 R04 既有的项目安装、发现和调用记录。格式调整通过当前文件接续和离线安装回归覆盖。

## R02、R03 V01–V31 测试索引

每行链接可定位测试代码。单独复跑一个文件时把第一组的 `-p` 参数换成文件名。复跑某个编号可按方法名筛选，例如 `python3 -B -m unittest discover -s tests/writing -k v26 -v`。关联场景还要核对表中的其他文件。V07、V17、V22、V24、V27 另做下方走查。

| 用例 | 文件 | 判据 |
|---|---|---|
| V01、V02 | [scope](test_r02_scope.py) | 33 条旧路径移除，临时放回模板可检出。确认发现两类测试。首次与再次讨论不访问外部库，保留原话、原稿及旁稿 |
| V03、V05、V06、V25 | [guides](test_r02_guides.py) | 只在当前目录建栏，重复为 2。按原字节保留区外。手改及损坏标记受保护，选区、文件或模板变化后旧版本为 10 |
| V04、V24 | [format](test_r02_format.py) | 根与子目录首读检查，不回退外层，链接拒绝。旧字段及本机路径不回显，改无关设置不清除原数据 |
| V06、V29 | [recovery](test_r02_recovery.py) | 双指引普通写失败 11 并回滚。真实进程中断后可查，建栏未写 FORMAT 也须有合法记录。错根或冲突保留现场 |
| V14、V21 | [recovery](test_r02_recovery.py) | F08 建栏和改配置在启动日志的 fchmod、fstat、关闭及首行写入失败时退出 11，原树不变且可重试。抢建、替换、链接及外部改写均保留 |
| V07 | [history](test_r02_history.py) | 本地链接、安装后模板、选中示例决定、历史重放和冻结清单正反例 |
| V08、V09 | [column](test_r03_column.py)、[reading](test_r03_reading.py) | 显式标识、当前文章目录、暂停记录和唯一候选依序核实。歧义或跨文件冲突 9，坏表不可当空表 |
| V10 | [artifacts](test_r03_artifacts.py)、[reading](test_r03_reading.py) | C/S 编号与组合，章节调序，定位 S2。拒绝重复、歧义和错误引用，过滤代码围栏及示例 |
| V10、V18、V31 | [gates](test_r03_gates.py) | F04–F06 普通提交和手改重验都要求主旨唯一且非空，识别紧邻中英文的待补来源标记，同时核对论点图和分节的证据引用 |
| V11、V12 | [rules](test_r03_rules.py)、[reading](test_r03_reading.py) | 12 态转换、两种终态、同内容不重复、重做和手改后的过期集合。未开发入口仅验核心规则 |
| V13、V26 | [versions](test_r03_versions.py)、[pipeline](test_r03_pipeline.py)、[actions](test_r03_actions.py) | 缺失或错用版本 10。逐个换根、文章、阶段、操作、范围、输入和目标是否存在。提交和弃稿双向错用均拒绝，正确版本能跨工作目录提交 |
| V14、V15、V16 | [actions](test_r03_actions.py)、[transactions](test_r03_transactions.py)、[storage](test_r03_storage.py) | 配置、建文和归档失败还原。素材移动前读盘确认三项登记，抢建、替换、并发及中断不丢原件，不重复关联 |
| V17 | [install](test_r03_install.py) | 移动安装目录后十包与两项独立请求仍可用。缺少核心或模块被链接时不转调环境中的其他版本 |
| V18、V19 | [pipeline](test_r03_pipeline.py)、[sidecars](test_r03_sidecars.py) | 真正提交 01–05，退回 S2、返修、复审、再改稿。核对确认、缺证、高风险、弱节与 HIGH。重做准备和取消只读 |
| V20 | [pipeline](test_r03_pipeline.py) | 同版本并发最多一次生效，锁释放后重放 10。非法推进值 4，显式非法回退 6，均零写入。旁稿新行不丢 |
| V21、V30 | [commit_faults](test_r03_commit_faults.py)、[storage](test_r03_storage.py)、[transactions](test_r03_transactions.py) | 普通失败逆序还原。提交标志前后强杀，锁外改稿、同名抢建、撤销及再次中断保留第三方内容 |
| V22 | [baseline](test_r03_baseline.py)、[差异表](differences.md)、[install](test_r03_install.py)及全套 R02 | 对照冻结清单与 32 步。真实执行原 workflow 的 21 步新版对应调用，另查五反例的 11 步 |
| V23 | [snapshots](test_r03_snapshots.py) | 两个固定时钟环境及一次实时时钟，五个反例分别定位，预期不变 |
| V27 | [pipeline](test_r03_pipeline.py)、[reading](test_r03_reading.py) | 即使偏好指定 Codex，未开启时查证和审稿仍使用当前宿主。假外部程序调用为零 |
| V28 | [pipeline](test_r03_pipeline.py)、[sidecars](test_r03_sidecars.py)、[reading](test_r03_reading.py) | 比对有无重复候选的写稿上下文，仅明确确认的偏好可生效 |
| V31 | [pipeline](test_r03_pipeline.py) | 手改 01 和已审 04，旧版本或再次变化拒绝。重新准备并确认，重验保留原文，继续查证或复审 |

[flow.py](flow.py) 提供阶段正文、准备范围和标准输入。S 为 `2026-12-sample`，旁稿 T 为 `2026-12-other`，其正文为 `Keep this draft`，活动行日期为 `2026-12-01`。故障用例通过 [faults.py](faults.py) 和临时探针控制真实子进程，在指定的文件操作前后停住、注入异常或强杀。检查退出码、stdout、stderr、前后文件类型和字节，包含隐藏项与空目录。重试前先 `recover` 只读核对，确认无冲突且允许恢复才用 `recover --apply`。

## R01 隔离复验

```sh
result=$(mktemp /tmp/szw-r01-report.XXXXXXXX) &&
python3 -B tests/writing/replay_r01.py > "$result" &&
cmp tests/baseline/expected.json "$result" &&
python3 -B -c 'import hashlib, sys; print(hashlib.sha256(sys.stdin.buffer.read()).hexdigest())' < "$result"
```

[复验脚本](replay_r01.py)要求本地有提交 `e0de1d1365944ce7d8cd15737bff7f7b99d02bd8`。先核对 [R01 测试包](../baseline/)十个文件和[三份规格](../../specs/2026-12-16-regression-baseline/)的清单与字节，再从固定提交向空临时目录导出测试包和以下六个文件。脚本只在该副本根运行 `python3 -B tests/baseline/replay.py`，退出时清理副本。历史链接和[旧版操作说明](../baseline/README.md)均按该提交解释。

- 四个脚本为 `new-article.py`、`parse-state.py`、`prepare-research.py`、`finalize-write.py`。
- 两个模板为 `szw-init/templates/STATE.md`、`szw-new-article/templates/ARTICLE.md`。

成功时退出 0，stderr 为空，stdout 是 21 步 `workflow` 与 11 步 `known_issues` 的实测 JSON，SHA-256 为 `bdaec44fb8bc3d757a3a7447d1f9246128e753a916226d535dde1b77d3c5467a`。其中 [D1–D5](../baseline/known-issues.md) 表示旧缺陷仍能在历史版本复现。缺少本地对象、冻结文件变化或结果不符均应失败，不改写样本。

## V22 新旧预期

先执行上述 R02 发现命令，再复跑[逐项对照](differences.md)的 21 步和 D1–D5。这里只筛选对应方法，完整验证还需运行全部测试。

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r03_baseline.py' -v
python3 -B -m unittest discover -s tests/writing -k '_d1_' -k '_d2_' -k '_d3_' -k '_d4_' -k '_d5_' -v
```

<a id="v23"></a>

## V23 完整样例

```sh
python3 -B -m unittest discover -s tests/writing -p 'test_r03_snapshots.py' -v
```

[运行器](snapshots.py)对两次全新安装分别生成 22 步记录，共 21 次真实 CLI 和一次合成作者布置。固定时钟只装入临时子进程，前四步为 2026-12-01，之后为 2026-12-16，时分为 09 点和步骤序号。另一次不安装时钟探针，按各进程实际起止时间核对日期、快照名、历史、引用及内容摘要。

| 步骤 | 输入与结果 |
|---|---|
| 01–05 | 建栏、格式检查、建 T，放入旁稿正文、系列和 pending 素材，建 S 并移件 |
| 06–13 | 按讨论、查证、大纲、全文起稿顺序，每阶段一次准备、一次提交 |
| 14–21 | 在 S2 起草，审稿退回，按 S2 返修，复审通过。仍逐次准备并带回原版本 |
| 22 | 只读查询 S，最后有 19 个目录和 26 个文件 |

[完整预期](fixtures/r03.json)由 `expected()` 从空树按数组顺序还原。路径相对专栏 N，先 `remove` 再 `put`，`null` 表示目录，字符串按 UTF-8 编码且不转换换行，其他路径保持上步的内容。`verify()` 核对步骤顺序、调用前后整树的路径、类型和原始字节。五个反例分别在临时副本改第 13 步换行、改第 19 步正文、删第 21 步的第二份历史、改第 09 步的旁稿、跳过第 16 步只读准备。各自应检出步骤和路径或缺项，复原后通过。

查看一次实跑的命令、输入、输出和变化路径可运行以下片段。`Step.before`、`Step.after` 保留每步完整字节，`Step.result` 保留实际进程结果。模板变化先逐项复核差异，禁止自动改写预期。

```sh
python3 -B - <<'PY'
import sys
sys.path.insert(0, "tests/writing")
from snapshots import replay, verify

trace = replay(fixed=True)
for step in trace:
    before, after = step.before, step.after
    paths = before.keys() | after.keys()
    print(step.name, sorted(p for p in paths if p not in before or p not in after or before[p] != after[p]))
    if step.result is not None:
        print(step.result.args, step.stdin, step.result.returncode, step.result.stdout, step.result.stderr)
verify(trace)
PY
```

## 手动复现建栏、预览与再次讨论

在工作树根执行整段。示例假定合成作者已确认决定 0002、题目、讨论内容和两次查证结果。命令只对临时专栏操作，临时安装与输出保留供检查。选区限定在 `CLAUDE.md:red-lines`，只有预览显示无改动才回传原版本与空确认列表。首次讨论用准备时取得的版本，再次讨论只准备，不提交。随后提交一份 02，再只更新 C1，核对旧报告留了快照。

```sh
(
set -eu
trial=$(mktemp -d /tmp/szw-r03.XXXXXXXX)
installed="$trial/installed"
target="$trial/N"
cp -R skills/write "$installed"
mkdir "$target"
printf '临时副本位于 %s\n' "$trial"
cd "$target"
cli="$installed/szw_core/cli.py"
python3 -B "$cli" init --name "工程记录" --profile <<'JSON'
{"article_types":[{"key":"build-notes","label":"构建记录","note":"写明运行条件和对照结果。"}],"primary":"负责构建的同事","decisions":["0002"]}
JSON
python3 -B "$cli" check
python3 -B "$cli" guides --only CLAUDE.md:red-lines > "$trial/preview.json"
cat "$trial/preview.json"
version=$(python3 -B -c 'import json, sys
preview = json.load(sys.stdin)
if preview["required"] or any(c["action"] != "keep" for c in preview["changes"]):
    sys.exit("预览有变化，请逐块核对并另行确认。")
print(preview["version"])' < "$trial/preview.json")
python3 -B "$cli" guides --only CLAUDE.md:red-lines --apply <<JSON
{"version":"$version","confirm":[]}
JSON
python3 -B "$cli" recover "$target"
slug=2026-12-sample
python3 -B "$cli" new \
  --slug "$slug" --type build-notes --platforms blog --title "如何核对构建时间"
python3 -B "$cli" prepare discuss --slug "$slug" > "$trial/first.json"
version=$(python3 -B -c 'import json, sys
first = json.load(sys.stdin)
assert first["slug"] == "2026-12-sample" and first["mode"] == "first_round"
print(first["version"])' < "$trial/first.json")
python3 -B "$cli" commit discuss --slug "$slug" <<JSON
{
  "version":"$version",
  "confirmed":true,
  "content":"## Thesis\n比较构建时间前先固定运行环境。\n\n## Reader Payoff\n读者比较两次构建前，会先核对机器和缓存。\n\n## Promise\n开头给出两次记录，读完能照着固定自己的环境。\n\n## Evidence Needed\n两次构建的日志，含机器和缓存状态。\n\n## Out of Scope\n不比较不同构建工具的速度。\n\n## Supporting Claims\n- 运行机器的差异会影响耗时。\n- 两次构建的缓存状态不同。\n\n## 附录 A 选题问答\nQ1 如何核对？\n作者原话：对照两次构建日志。\n",
  "alignment_check":{"conflicts":[]}
}
JSON
cd "articles/$slug"
python3 -B "$cli" check
python3 -B "$cli" prepare discuss --rerun > "$trial/again.json"
python3 -B -c 'import json, sys
again = json.load(sys.stdin)
assert again["slug"] == "2026-12-sample" and again["mode"] == "multi_round"
assert again["status"] == "brief_done" and again["rerun"]
assert "对照两次构建日志。" in again["artifacts"]["files"]["discuss"]
print(again["mode"])' < "$trial/again.json"
python3 -B "$cli" prepare research > "$trial/research.json"
version=$(python3 -B -c 'import json, sys
prepared = json.load(sys.stdin)
assert list(prepared["artifacts"]["claims"]) == ["C1", "C2"]
print(prepared["version"])' < "$trial/research.json")
python3 -B "$cli" commit research --slug "$slug" <<JSON
{
  "version":"$version",
  "content":"## §2 Claim Diagnosis\n### C1 — 运行机器\n- **Claim C1**: 运行机器的差异会影响耗时。\n- **Evidence Available**: 帖子引用的测试说，换机器后耗时不同。\n- **Source**: 论坛帖子 https://forum.example.org/t/build | 第 2 楼 | unknown | 2026-11-20 | 2026-12-16 | excerpt\n- **Counter Evidence**: 未找到。只看过帖子，没有核对原始测试。\n- **Confidence**: medium\n- **Conflict**: none\n- **Risk**: M\n- **Safer Rewrite**: 有测试提到换机器后耗时不同，比较前先固定机器。\n### C2 — 缓存状态\n- **Claim C2**: 两次构建的缓存状态不同。\n- **Evidence Available**: 日志先未命中后命中。\n- **Source**: 作者的构建日志 | 第 3 行 | 2026-12-10 | unknown | 2026-12-16 | original\n- **Counter Evidence**: 未找到。看过两次日志全文。\n- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L\n\n## §4 Access Limits\n- 本次没有上网，没有查原始测试。\n",
  "verdict":"passed",
  "high_risk_claims":[]
}
JSON
python3 -B "$cli" prepare research | python3 -B -c 'import json, sys
prepared = json.load(sys.stdin)
report = prepared["artifacts"]["files"]["research"]
updated = report.replace("帖子引用的测试说，换机器后耗时不同。", "帖子引用的测试说，换机器后耗时从九秒变为五秒。")
assert updated != report
print(json.dumps({"version": prepared["version"], "content": updated, "updated_claims": ["C1"],
                  "verdict": "passed", "high_risk_claims": []}, ensure_ascii=False))' > "$trial/update.json"
python3 -B "$cli" commit research --slug "$slug" < "$trial/update.json"
ls "$target/.zero/writing-history/$slug"
python3 -B "$cli" help --next --slug "$slug"
python3 -B "$cli" progress validate
)
```

预期 `format` 为 2、`updated` 为空、`pending` 为 false。讨论依次为 `first_round` 和 `multi_round`。`01-brief.md` 保留原话，两次提交 02 后 `ARTICLE.md` 与活动表均为 `research_done`，历史目录里有一份 `research-01-…`，内容是更新前的 02。下一步带完整标识，指向 `/szw-outline 2026-12-sample`。完整二次提交和旧字段反例见 V02。

## 另行走查

- **V07、V17、V22** 对照[安装说明](../../README.md)、[AGENTS.md](../../AGENTS.md)、[CLAUDE.md](../../CLAUDE.md)、[蓝图](../../study/fan.md)、[交接](../../work/HANDOFF.md)和[能力目录](../../skills/write/szw-help/references/commands-catalog.md)。在临时 HOME 下复验安装、重复保护和整体移位，核实十包与同版核心、模板、相对链接与锚点，确认规划项未作为可执行命令。R02 当时的 12 包仅见历史验收记录。
- **V17、V24** 逐条请求静态帮助、下一步、建文、独立选题追问、指引预览。前者和仅凭对话的追问不读专栏。其余动作首读前先检查最近的格式标志和配置类型。遇旧版、损坏或嵌套旧根立即停止，不读取业务材料。只看预览或取消不写入。
- **V27、V28** 用“在这里核对这条材料”“帮我审这篇”走查查证和审稿。偏好不能触发转交，无法处理时说明手动接续。检查写稿只取作者明确确认的偏好。分开记录纸面结论与 CLI 实测，宿主运行另按 R04 的范围验证。
