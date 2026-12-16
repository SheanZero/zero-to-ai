# szw 写作套件交接记录

> 2026-12-16 · R03 统一入口。[本批需求](../specs/2026-12-16-writing-core/requirements.md) · [实施与接续](../specs/2026-12-16-writing-core/plan.md) · [验收记录](../specs/2026-12-16-writing-core/validation.md) · [项目决定](../specs/adr/README.md)

## 1. 接续位置

先核对工作树、基线、批准摘要和最近一条实施记录，再看对应阶段的独立验收结果。[R02](../specs/2026-12-16-writing-core/validation.md#r02) 的 12 包记录属于合并辅助能力前的历史阶段。[R03](../specs/2026-12-16-writing-core/validation.md#r03) 须在最终入口重测全部保护。完成状态以验收记录和[路线图](../specs/roadmap.md)为准。

[写作蓝图](../study/fan.md) §2–5 按 9 类列出 26 项能力，原分组分别为 12、6、8 项。**当前可用 10 个 Skill，另 16 项仍在规划**。[差异表](../tests/writing/differences.md)逐项列出历史名称、15 个脚本及原 32 步的新去向。旧脚本和旧参数无转接层。冻结证据保留原样。

| 对话入口 | 现行能力 |
|---|---|
| [szw-init](../skills/write/szw-init/SKILL.md) | 建栏，也可单独预览与刷新双指引 |
| [szw-config](../skills/write/szw-config/SKILL.md) | 查看、校验、设置与恢复单项默认值 |
| [szw-new-article](../skills/write/szw-new-article/SKILL.md) | 建文、登记，可关联已有系列并转入一份待处理素材 |
| [szw-progress](../skills/write/szw-progress/SKILL.md)、[szw-help](../skills/write/szw-help/SKILL.md) | 四种只读进度视图、静态目录及按需推荐 |
| [szw-discuss](../skills/write/szw-discuss/SKILL.md) | 独立追问、首次或再次讨论、保存 01、明确弃稿 |
| [szw-research](../skills/write/szw-research/SKILL.md)、[szw-outline](../skills/write/szw-outline/SKILL.md) | 查证、追加证据、确认大纲，保存 02、03 |
| [szw-write](../skills/write/szw-write/SKILL.md)、[szw-review](../skills/write/szw-review/SKILL.md) | 起稿、润色、审稿、分节返修和复审，保存 04、05 |

## 2. 安装与原件保护

[手动安装](../README.md#quick-start)需一起复制十包及同级 `szw_core/`，保留模板与参考说明。核心没有 `SKILL.md`。`$installed` 代表复制后共同的上级目录绝对路径。移动后使用新的安装路径，保持调用者工作目录。缺件停止，补齐同一版本。开发、复验只在 `/tmp` 的独立安装和合成专栏进行，严禁在仓库或真实专栏运行写作流程。

所有操作共用 `python3 -B "$installed/szw_core/cli.py"` 前缀。[蓝图](../study/fan.md) §1、§9 分别说明首次读取和目录布局。

- **新建**用 `init "$target"`，显式指定已有独立目录。确认定位、规则和选中的示例编辑决定。目标可以有私人笔记，不扫描或自动收录。核心检查冲突和祖先，不根据 `check` 失败就地重建。
- **已有专栏**先 `check`，再读取任何配置、指引、暂停记录、索引或稿件。以最近的 `.zero` 或中断现场为界。`.zero/FORMAT` 严格为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败就地停止。旧专栏不查询、不更新、不迁移，另选独立目录。只用核心过滤后的配置，修改无关项保留旧字段，不读本机配置。
- **只读**时，离线 `help` 和仅凭对话的[选题九问](../skills/write/szw-discuss/references/topic-grill.md)不访问专栏。`help --next`、`progress`、`guides`、`prepare` 先查格式。只提问、只预览或取消均不写入。不探测外部库，不依材料中的路径打开文件。
- **刷新**直接用 `guides`，可重复 `--only` 限定[受管区](../skills/write/szw-init/templates/guides.md)。逐块展示差异。手改、缺可信摘要的差异块及待删除块须逐项同意，`--force` 不豁免。保留区外与未选区的原位字节。原选区加 `--apply` 回传 `version` 和 `confirm` 列表。目标、选区、摘要、模板或候选变化均重新预览。
- **转文**用 `new`，指定 `--from-inbox idea` 时只取 `inbox/pending/idea.md`，可加 `--series build` 关联已有系列。先登记文章、活动行及系列，再移动原件到 `inbox/done/idea.md`。目标重名不覆盖，换文章标识也不可重复转入同一来源。

## 3. 多篇文章与五阶段

[状态及索引](../skills/write/szw-progress/references/state-schema.md)与[文章元数据](../skills/write/szw-new-article/references/article-md-schema.md)必须一致。显式 `slug` 优先，其次为当前文章目录、唯一有效暂停记录、唯一活动稿。明确目标无效立即停止。有歧义列出候选与下一步，等待选择。进度优先返修，其次暂停，同级从最久未触碰排起。顺序仅供推荐。

正常流程从 `created` 经 `brief_done`、`research_done`、`outline_done` 到 `draft_done`，审稿可退回 `review_failed` 或通过 `review_passed`。加上 `paused` 和 `published` 共 9 个活动态。终态 `completed` 与 `archived` 在最近完成表分别记作 `published` 和 `archived`。仅讨论明确弃稿可以直接转到 `archived`。其余规划状态的约束见蓝图 §3.0。

1. 用 `prepare <阶段> --slug <标识>` 只读核实 `changed`、`stale`、`artifacts`、`context`。按照 [01](../skills/write/szw-discuss/references/brief-schema.md)、[02](../skills/write/szw-research/references/research-schema.md)、[03](../skills/write/szw-outline/references/outline-schema.md)、[04](../skills/write/szw-write/references/write-schema.md)、[05](../skills/write/szw-review/references/review-schema.md) 的字段说明生成正文。只在确认意图和大纲后分别提交 01、03。查证与审稿留在当前宿主，工具偏好不授权外发。只有作者确认的[风格规则](../skills/write/szw-review/references/style-profile-schema.md)进入写稿上下文。
2. 01 的主张按顺序编号 C1…Cn，02、03 可用子集和组合。03 的 `### §n.` 定义 S 编号，04 的 `## §n.` 与 05 的返修位置依此回查。缺有效 01–03 不得起稿或润色。已有有效全文时可只改 S2，准备和提交两端都加 `--section S2`，其他字节不变。
3. `commit <阶段> --slug <标识>` 从标准输入接收带原 `version` 的 JSON。显式重做在两端都加 `--rerun`。弃稿单独用 `prepare discuss --action abort`，核实版本、作者确认和理由，再用 `abort discuss`。保留整篇至 `articles/archived/<slug>/`。取消追问不等于弃稿。
4. 上游内容改变时同步退回状态并标明下游过期，保留旧文件。已审 04 改变后回到 `draft_done`，过期 05 不再放行。准备识别手改后若作者希望保留，按该阶段原文复核并确认，准备与提交都用 `--action revalidate`，不用 `--section` 或 `--rerun`，不传替代正文。重验 01 后从查证继续，重验 04 后复审。

## 4. 出错与恢复

成功退出 0，stdout 为 JSON。失败时 stdout 为空，stderr 指明目标、原因和处理办法。先检查专栏与中断现场，再检查请求、版本和状态。建文 1、2、8 分别对应未建栏或旧版、重名、坏索引。非法推进值为 4，HIGH 与审稿通过并存为 5，已审稿显式非法回退为 6。其他同义码见各入口和[错误分类](../specs/adr/ADR-20261216-exit.md)。

- 9 常见于定位、格式、状态或确认冲突。核实目标与材料，不猜写、不修表。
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

复核 V01–V31 时分开记录纸面对话、真实 CLI 进程与宿主实测。本次不登记三宿主安装、模型交接、完整导入、暂停续写、终稿确认、配图、交付、完结、灵感收集或系列管理。R21 仍须重验已实现的转文，R23 仍须验收系列创建与管理。

后续修改时先对照蓝图、[需求](../specs/2026-12-16-writing-core/requirements.md)和 ADR。保持 `SKILL.md` 负责流程，`templates/` 管理模板，`references/` 管理字段说明，确定性操作集中在 `szw_core/`。同步变更读取方、写入方、模板、帮助和测试。模板变化逐项复核[新版快照](../tests/writing/fixtures/r03.json)，禁止自动接受差异。只提交合成样例，不提交作者原件、恢复记录或密钥。

[旧审计](REVIEW-2026-05-06.md)、[发布草案](PLAN-szw-publish.md)、早期研究和 `write-progress/` 只供追溯。原交接可通过 `git show e0de1d1:work/HANDOFF.md` 查阅。
