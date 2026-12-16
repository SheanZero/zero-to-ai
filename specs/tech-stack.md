# 写作 Skills 套件 · 技术栈

当前写作套件有 [10 个主入口](../skills/write/szw-help/references/commands-catalog.md)和同级 [`szw_core/`](../skills/write/szw_core/)。[手动安装](../README.md#quick-start)整套复制同一版本的包、模板及核心。三种宿主的安装器、升级、发现实测和工具交接分别见 [R04](roadmap.md#r04)、[R05](roadmap.md#r05)。验收进度以[路线图](roadmap.md)和[待办清单](../TODO.md)为准。

## 架构决策

| 层次 | 选型 | 责任 |
|---|---|---|
| 作者入口 | `skills/write/szw-*/SKILL.md`，中文说明、英文命令与字段 | 理解请求、解释下一步、收集决策。按[范围决定](adr/ADR-20261216-scope.md)追踪 26 项能力，16 项仍在规划 |
| 宿主与模型 | Claude Code、Codex、Gemini CLI 为目标宿主 | 对话、证据判断、内容生成和审稿。工具偏好不授予转交权限 |
| 共享核心 | Python 3 标准库、[单一 CLI](../skills/write/szw_core/cli.py) | 定位专栏和稿件、校验输入和版本、读写文件、推进状态、处理失败 |
| 阶段接口 | `prepare <阶段>` 与 `commit <阶段>`，讨论另有 `abort discuss` | 准备只读，提交从标准输入接收带版本的 JSON。旧脚本路径、参数和别名已停用，自动化须按新接口改接 |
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

[核心](adr/ADR-20261216-core.md)从入口文件定位同版模块和相邻模板。保持调用者工作目录，`$installed` 是安装目录的绝对路径。以下操作均使用前缀 `python3 -B "$installed/szw_core/cli.py"`。缺少核心或模板时补齐同版安装，不能转调环境里的另一份。

| 操作 | 用途与依据 |
|---|---|
| `init "$target"` | 检查显式指定的已有独立目录和祖先，按[建栏模板](../skills/write/szw-init/templates/README.md)创建。可用 `--name` 和 `--profile` 定制，保留作者笔记 |
| `check`、`guides` | 先检查专栏格式。可单独请求 `szw-init` 预览与刷新[双指引](../skills/write/szw-init/templates/guides.md) |
| `config` | 按[配置说明](../skills/write/szw-config/references/config-schema.md)执行 `show`、`get`、`validate`、`set`、`reset` |
| `new --slug … --type …` | 按[建文说明](../skills/write/szw-new-article/SKILL.md)从[文章模板](../skills/write/szw-new-article/templates/ARTICLE.md)登记文章，可接收 `--from-inbox` 和 `--series` |
| `progress`、`help` | [进度](../skills/write/szw-progress/references/state-schema.md)有 `active`、`article`、`completed`、`validate` 四个视图。默认帮助只查静态目录，`help --next` 才读取专栏 |
| `prepare`、`commit` | 依次处理 [discuss](../skills/write/szw-discuss/references/brief-schema.md)、[research](../skills/write/szw-research/references/research-schema.md)、[outline](../skills/write/szw-outline/references/outline-schema.md)、[write](../skills/write/szw-write/references/write-schema.md)、[review](../skills/write/szw-review/references/review-schema.md)。各阶段链接给出 Markdown 与 JSON 输入 |
| `abort discuss` | 用 `prepare discuss --action abort` 单独准备，附确认与理由，移动原稿到 `articles/archived/<slug>/` 并更新两表 |
| `recover "$target"` | [检查中断写入](../skills/write/szw-init/SKILL.md)，显式指定实际根目录，默认只读 |

单独请 `szw-discuss` [追问选题](../skills/write/szw-discuss/references/topic-grill.md)时，只需本轮对话，不调用 CLI，不读写专栏。作者明确要求参考当前稿件时才检查格式并执行只读准备。

## 三种宿主如何协作

R04 计划先在隔离目录核对整套版本、冲突和入口可用性，升级失败时保留原安装。以下是项目级发现路径的候选，供安装实现和测试使用。路径来自各宿主的官方文档，不能据此认定套件已在本机验证通过。

| 宿主 | 项目级 Skills 发现目录 | 本套件的适配重点 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | 发现当前 10 个入口，项目指引只更新受管区块 |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | 从专栏及其文章子目录验证入口发现和核心加载 |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/` 或 `.agents/skills/` | 与 Codex 共用目录时只注册一次，避免出现同名的不同版本 |

**当前由作者手动接续。** 查证与审稿在当前宿主处理，不能根据工具偏好自动外发或调用其他代理。工具不可用时记录缺项和手动核对步骤。作者若换工具，在同一专栏重新检查、选稿和准备，按当前版本复核文章与未决事项。

**规划中的按阶段配置。** W07 将定义工具与模型偏好、单独授权和失败处理。自动调用默认关闭，开启后仅向选定工具提供对应阶段需要的材料。工具不可用、调用失败或结果未通过校验时，保留当前阶段，给出手动接续方法。配置和样例中不存密钥。

**可离线工作。** 有本地资料时，记录出处和核验范围。没有依据的外部事实标记为未核验，不生成虚构的检索记录。联网、子代理和特定宿主的钩子均不承担唯一的发布检查。

## 专栏文件与状态

新建由 `init` 自行检查目标，不能把格式检查失败当成重建许可。已有专栏在读取任何业务资料前先运行 `check`。对话和 CLI 都遵守[格式决定](adr/ADR-20261216-format.md)，从调用者目录向上遇到最近的 `.zero` 或中断现场就地判断。`.zero/FORMAT` 和 `.zero/szw-config.json` 必须是独立普通文件，标志严格为 `2` 加一个 LF。缺失、未知格式、异常链接或有中断记录均停止，不回溯外层。旧项目不读业务资料、不查询、不刷新、不写入或迁移，另选独立目录建栏。新版只用过滤后的配置，不读本机设置，不回显旧字段或私有路径，修改无关项时保留原数据。

| 位置（相对专栏根目录） | 约定 |
|---|---|
| `COLUMN.md`、`EDITORIAL_CONTEXT.md`、`ROADMAP.md` | 专栏定位、编辑规则、作者选题计划 |
| `CLAUDE.md`、`AGENTS.md`、`.zero/guides.json` | 双指引与受管块生成摘要。区外原文、未选区和换行原位保留 |
| `articles/<slug>/ARTICLE.md` | [单篇元数据](../skills/write/szw-new-article/references/article-md-schema.md)、主旨、素材与变更日志。阶段原文的 SHA-256 与依赖摘要写在 `stages`，过期阶段列入 `stale` |
| `articles/<slug>/01-brief.md` 至 `05-review.md` | 依次保存选题、查证、大纲、草稿和审稿。01 列表顺序定义 C1…Cn，02、03 可引用子集或组合。03 的 `### §n.` 和 04 的 `## §n.` 定义节号，05 按 S 编号定位 |
| `.zero/STATE.md` | 活动稿与最近完成分表。下一步包含目标 `slug`。提交时只更新最新表中的目标行，不覆盖旁稿 |
| `.zero/.continue-here`、`.zero/writing-history/<slug>/` | 可识别唯一有效的暂停记录。写稿保存全文或单节快照。暂停、恢复写作入口仍在规划 |
| `.zero/style-profile.md`、`.zero/evidence/`、`glossary/`、`editorial-adr/` | [风格档案](../skills/write/szw-review/references/style-profile-schema.md)、[可复核证据](../skills/write/szw-research/references/evidence-bank.md)、术语和编辑决定。写稿只用已确认的风格规则，候选频次不产生授权 |
| `inbox/pending/`、`inbox/done/`、`series/<name>/INDEX.md` | [登记文章、索引与所需系列关联后再移件](adr/ADR-20261216-inbox.md)。原件逐字保留，目标重名不覆盖，重复来源不重建，已有系列行不重复追加 |
| `published/<slug>/`、`published/quick/<slug>/` | 规划中的长文和短评本地交付位置，按选择生成 `blog.md`、`wechat.md`、`x.md`、`xhs.md` |
| `articles/<slug>/RETRO.md`、`.zero/audits/`、`summaries/` | 规划中的复盘、审计和周期汇总 |

核心采用[蓝图](../study/fan.md)的 11 种状态。新建、五阶段、返修与讨论弃稿有实际入口。

```text
created → brief_done → research_done → outline_done → draft_done
draft_done → review_failed → draft_done → 复审
draft_done → review_passed → 改稿后回到 draft_done
进行中的稿件 → 确认弃稿 → archived
```

- 进入 `brief_done` 和 `outline_done` 分别要求作者确认表达意图和大纲。查证缺证不得通过，残余高风险须作者明确接受。未解决弱节不能提交大纲。缺有效 01–03 不得起稿或润色。存在 HIGH 问题不能通过审稿。
- 另有三种状态仅实现核心规则。进行中可暂停到 `paused`，恢复时须核对原状态和前置。只有同版审核、终稿确认和所选平台本地成品齐备后才可进入 `published`，再正常完结到 `completed`。两个终态 `completed`、`archived` 在最近完成表分别记为 `published`、`archived`。
- 多领域与完整导入、暂停续写、终稿审批、配图校验、交付与正常完结均留待后续验收。素材转文和既有系列关联也不代表 [R21 灵感收集](roadmap.md#r21)或 [R23 系列创建与管理](roadmap.md#r23)完成。短评有独立规划，仍须建栏和核对事实。

## 读写与失败处理

1. **定位。** [选稿](adr/ADR-20261216-routing.md)依次看显式 `--slug`、当前文章目录、唯一有效暂停记录、唯一活动稿。明确目标无效或索引冲突即停。多稿有歧义时列出标题、状态、标识和下一步，由作者选择。进度优先推荐返修、暂停，同级按最久未触碰排序。推荐不授权写入。
2. **准备。** [准备版本](adr/ADR-20261216-version.md)绑定规范化根路径摘要、格式、文章、阶段、动作、范围、目标索引行、实际依赖和可能写入的文件，区分缺失和空文件。`prepare` 始终只读。重做的 `--rerun` 或仅改已有节的 `--section S2` 须在两端一致。只改 S2 时保留其他字节。写稿的 `mode` 是 JSON 字段。
3. **提交与重验。** 先展示 `changed` 中的文件和新旧摘要，按[依赖规则](adr/ADR-20261216-freshness.md)识别 `stale`。保留手改时，在该阶段的准备和提交两端都用 `--action revalidate`，去掉 `--section` 和 `--rerun`。按原文重新核验，附明确确认及阶段所需字段，不传替代正文。普通提交、重验和讨论归档均须在 stdin JSON 中原样回传对应的 `version`。重验更新元数据和索引，保留原文。上游实质变化时回到该阶段，保留下游并标为过期，改稿须复审。相同有效内容不重复记账。
4. **双指引。** 按[预览规则](adr/ADR-20261216-guides.md)逐块核对差异。替换手改块、缺可信摘要的差异块或删除废弃块须逐项同意。`--force` 不豁免。仅对原选区用 `guides --apply` 回传本次 `version` 和 `confirm` 列表。文件、摘要、模板、选区或候选变化时重新预览。任一目标标记损坏，两份都停写。
5. **写入与恢复。** [短锁、恢复记录和逆序撤销](adr/ADR-20261216-recovery.md)覆盖建栏、配置、指引、阶段稿、索引、证据、风格、历史、归档和素材移动。发布前记录原件与变更，每次替换、创建、移动和撤销均复核，拒绝覆盖外部新内容。普通失败尝试整体回滚。中断或无法安全还原时保留现场，阻止后续业务操作。

`recover "$target"` 报告 `pending`，有记录时核对 `action`、`paths` 和 `conflicts`。确认归属、没有冲突且作者同意后才加 `--apply`。未提交执行 `rollback`，已提交仅 `cleanup`。即使建栏中断缺标志，也只处理与本目录匹配的合法建栏记录。外部修改或凭据冲突时，保留原件和记录，不自行删除。恢复后重新检查、准备并确认。

写入需要 POSIX 目录锁与同文件系统硬链接。素材和归档移动还需排他改名，见[系统分支](../skills/write/szw_core/moves.py)。不支持时停止并尝试回滚。锁只协调套件内的写入，外部编辑仍可能在检查之间发生。禁止把写入现场和备份纳入 Git 或安装包。

**退出码。** 业务动作成功退出 0，stdout 是 JSON。失败时 stdout 为空，stderr 给出原因、目标和处理提示。阶段提交先检查根和中断现场，再查参数、输入、版本、当前状态和写入条件。按[错误决定](adr/ADR-20261216-exit.md)保留同义码，各操作细分见对应 `SKILL.md`。

| 退出码 | 典型情形与处理 |
|---|---|
| 1、2、8 | 建文遇未建栏或旧版、重名、索引损坏。分别核对目标、已有登记、索引 |
| 4、5、6 | 如写稿推进值非法、审稿通过与 HIGH 冲突、现状态不允许显式推进。核对输入与当前稿件 |
| 9 | 定位、格式、结构、确认或状态冲突。按诊断核对目标，不改选或降级 |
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
- 宿主验收分别记录实际版本、发现方式、调用结果和交接结果。模拟调用可验证参数与失败处理，真实工具没有运行时明确记为未验证。
