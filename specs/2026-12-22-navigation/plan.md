# 自然语言导航和进度查询 · 编号实施计划

工作树与基线见 [requirements.md](requirements.md)。完成的判断依据见 [validation.md](validation.md)。

## 任务组

| 编号 | 覆盖需求 | 前置组 | 实施步骤与可写路径 | 完成产物 |
|---|---|---|---|---|
| G01 | REQ-01 | — | 先写 `tests/writing/test_r08_intents.py` 并确认失败，再在 `skills/write/szw_core/reading.py` 的 `catalog` 增加 `intents`。可写：这两个文件。 | 静态帮助返回六项意图，原有字段不变。 |
| G02 | REQ-02、REQ-03 | G01 | 先写 `tests/writing/test_r08_next.py` 并确认新行为的用例失败。把 `column.py` 中由当前目录取 slug 的判断抽成一个函数，供 `resolve_article` 和推荐共用，`resolve_article` 的行为不变。`reading.py` 的 `recommend` 按目录或排序选稿并加 `selected_by`。对话验收用的合成专栏由 `tests/writing/r08_flow.py` 生成，可作命令行运行并接受安装目录和目标目录。两篇合成稿的五阶段正文各自与标题相符，返修意见对应 04 中真实存在的句子，避免宿主被夹具矛盾带偏。旧断言只改三处，都改为先去掉 `selected_by` 再做原来的比较：`test_r02_format.py` 中 `HELP` 与 `global_recommendation` 相等的一处，`test_r03_reading.py` 中 `global_recommendation` 与 `help --next` 相等的一处，以及同文件手改用例里 `assertIn(summary, active["articles"])` 的一处。不放宽其他断言。可写：`skills/write/szw_core/column.py`、`skills/write/szw_core/reading.py`、`tests/writing/test_r08_next.py`、`tests/writing/r08_flow.py`、`tests/writing/test_r02_format.py`、`tests/writing/test_r03_reading.py`。 | 目录优先的推荐、定位一致性与润色审稿规则的脚本证据，可重建的合成专栏。 |
| G03 | REQ-04、REQ-05 | G02 | 先写 `tests/writing/test_r08_docs.py`，再改入口。可写：`skills/write/szw-help/` 和 `skills/write/szw-progress/` 下的 `SKILL.md`、`references/`、`evals/trigger-evals.json`，`skills/write/szw-write/SKILL.md`，`skills/write/szw-review/SKILL.md`，`skills/write/szw-discuss/SKILL.md`，`tests/writing/test_r08_docs.py`，`tests/writing/fixtures/r08/dialogue.json`（六例原话、续答和预期，内容取自 validation.md 的 V10–V15）。 | 两个入口的导航规则、命令目录的「按说法找入口」、三个阶段入口的说明、触发样例和对话夹具。 |
| G04 | REQ-06 | G03 | 同步项目记录。可写：`study/fan.md`、`specs/tech-stack.md`、`specs/roadmap.md`（只加「容易遗漏的边界」一条）、`README.md`、`work/HANDOFF.md`、`tests/writing/README.md`、`tests/writing/differences.md`、`CLAUDE.md` 和 `AGENTS.md`（`roadmap-dev` 区块之外）。不改 R08 完成时间和 `TODO.md`。 | 与实现一致的蓝图、技术栈、说明、交接和指引。 |

- 外部前提与已有通过证据为 R07 已通过，证据见[验收记录](../2026-12-22-article-import/validation.md#r07)。本机有 `claude` 2.1.332，供对话层实测。
- 执行批次、组间交接与并行限制为批次一含 G01、G02，由一名 `opus` 子代理连续完成；批次二含 G03、G04，由一名 `sonnet` 子代理在批次一核对后开始。两批串行，不并行写入。全套回归较慢，可按测试模块分片并行运行，合计执行数须与一次发现的数量相同。每批结束后协调者核对改动是否都在可写范围内、改动文件的摘要、新增测试清单和结果，不派验收子代理。批次二发现核心需要改动时停下交协调者，不自行修改 `szw_core/`。
- 中断恢复和失败处理为所有运行都在 `/tmp` 的合成专栏进行，不碰仓库内的写作流程。中断后按下方日志和 `git status` 找到最后完成的任务组继续。遇到需求不成立、现有断言必须放宽或决策冲突时停下，不改约定。

<!-- execution-log -->

## 实施与接续

初始状态为未开始。完成审阅并取得开发批准后按组追加进度。

| 日本时间 | 组号 | 执行者与角色 | 状态、改动和自测 | 阻塞、交接或下一步 |
|---|---|---|---|---|
| 2026-12-22 21:10 | G01、G02 | 批次一，`opus` 开发子代理 | 开始实施。 | 完成后由协调者核对。 |
| 2026-12-22 21:25 | G01、G02 | 批次一，`opus` 开发子代理 | 完成。改动限于可写的 7 个文件：`reading.py` `901e48897c41`、`column.py` `0334ec508d50`、`r08_flow.py` `de1d34278d5d`、`test_r08_intents.py` `e26925c01681`、`test_r08_next.py` `e2480084668a`、`test_r02_format.py` `7904e4933c74`、`test_r03_reading.py` `9ff2f33851a3`。新增 17 项，实现前 G01 有 4 项、G02 有 7 项失败，其余固定的是现有行为。6 个分片合计 360 项，无失败无跳过。 | 疑点两项：情形清单多一项「04 过期而无手改」，用来检出 `stale` 条件写错；`next_action` 原文为「计划中」，按约定不改。 |
| 2026-12-22 21:25 | G01、G02 | 协调者核对 | 差异、可写范围和三处旧断言与计划一致，重跑新增 17 项通过。批准摘要未变。 | 批次二开始，交 `sonnet` 子代理。 |
| 2026-12-22 21:36 | G03、G04 | 批次二，`sonnet` 开发子代理 | 完成。改两个导航入口、命令目录、进度字段说明、写稿、审稿和讨论入口，新增两份触发样例、对话夹具和 `test_r08_docs.py`，同步 G04 列出的项目记录。改文档前 15 项用例全部未通过，改后通过。6 个分片合计 375 项，无失败无跳过。 | 交协调者核对。 |
| 2026-12-22 21:36 | G03、G04 | 协调者核对，退回一处后通过 | 改动都在可写范围内，批次一的文件未变，批准摘要未变。退回原因：`szw-help` 的 `description` 写入了 V13 的验收原话和夹具题材，会使对话实测失真，也会进发行包。原开发者把两份 `description` 改为通用类别词，并新增一项断言（旧文字上失败，改后通过）。发现总数为 376，等于基线 343 加本批 33。修正后没有重跑全套，由统一验收执行。 | 派独立子代理统一验收 V01–V17。 |
| 2026-12-22 21:53 | G01–G04 | 协调者 | 统一验收第 2 轮通过，用一轮修复。已同步路线图 R08、待办 W11 和 M2 计数。 | 本地提交，推送与合并等待授权。 |
