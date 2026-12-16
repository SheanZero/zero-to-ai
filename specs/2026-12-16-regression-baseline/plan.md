# R01 · 编号实施计划

工作树、访谈选择和基线见 [requirements.md](requirements.md)。每组须符合 [validation.md](validation.md) 中的对应判据。当前只进行文档审阅。

## 任务组

| 编号 | 覆盖需求 | 前置组 | 实施步骤与可写路径 | 完成产物 |
|---|---|---|---|---|
| G01 | REQ-01、REQ-02 | — | 从基线蓝图、写作包、脚本、清单和六份只读资料建立对照，仅写 `tests/baseline/inventory.md`、`tests/baseline/sources.md`。每条标明证据路径及适用的基线。 | 26 项能力与 17 包的映射、15 个脚本约定、6 份参考的版本与取舍。实跑项按 V 编号指向后续证据。 |
| G02 | REQ-03 | G01 | 在 `tests/baseline/support.py` 写隔离夹具、子进程调用、输出及目录差异采集，在 `tests/baseline/test_workflow.py` 实现 V04–V08。只使用标准库及本树脚本。 | 成功及错误路径测试，含只读和无副作用断言。每个用例有唯一编号，能单独重跑。 |
| G03 | REQ-04 | G02 | 复用 G02 夹具，在 `tests/baseline/test_known_issues.py` 和 `tests/baseline/known-issues.md` 建立 D1–D5 的复现与预期对照。 | 五例各有独立断言与差异说明，分开报告现状和修复目标。 |
| G04 | REQ-05 | G01 | 依据路线图样例 D、E（含中英句子和第一人称随笔）和原脚本的调用边界，只写 `tests/baseline/dialogues.md`。 | 供独立验收者逐项判读的正反对话和禁止写入清单。 |
| G05 | REQ-06 | G03、G04 | 汇合 G02、G03 实跑数据，独占 `tests/baseline/support.py` 后续改动和 `tests/baseline/replay.py`、`tests/baseline/README.md`、`tests/baseline/expected.json`。输出精简 JSON，人工检查后首次保存比对样本。 | 从新环境离线重放的单一入口、只读预期、判读说明和失败信号。 |

## 边界与交接

- R01 无前置，无已通过单元和预计触发的里程碑。开始前核对批准摘要、基线、当前分支、主线与本树 [ADR](../adr/README.md)、六份副本和 `roadmap.py audit`、`inspect R01`。资料缺失时按 [reference/README.md](../../reference/README.md) 恢复并复查。G01 使用需求文档中已核对的上游链接，日常回归不需要网络或上游安装。
- 用户批准后由开发子代理分组实现和自测。G02 与 G04 可并行。G02 完成交接后 `support.py` 只读，直到 G05 独占。只在新建的 `tests/baseline/` 下写入指定交付物，若有同名文件先核对归属。沙盒中不写测试目录以外的项目文件。测例操作仅发生在各自的临时专栏。
- G02、G03 在 G05 到位前分别用 `python3 -B -m unittest discover -s tests/baseline -p 'test_workflow.py' -v` 和相同命令替换为 `test_known_issues.py` 自测。G05 首次在临时目录检查采集结果，确认后方可由开发者按文件范围写入固定样本。正式执行入口永不更新预期。
- 中断时清理仅限本轮自建临时目录，旧资料、失败记录和用户改动保留。恢复时复核文档摘要、组间交接、基线差异、ADR 和参考副本，从未完成组续做。证据失效即重验。涉及约定变化时重新访谈、审阅和报批。
- 另派未参与开发的独立验收者复跑全部用例。每轮失败由新的修复者复现和处理，再换新验收者全量复验。仅协调者可在三份文档日志追加事实、验收通过后更新 `specs/roadmap.md` 与 `TODO.md`、按明确文件清单本地提交。禁止自动推送、合并、开 PR 或清理工作树。

<!-- execution-log -->

## 实施与接续

尚未开始实施。开发获批后按组追加进度。

| 日本时间 | 组号 | 代理与角色 | 状态、改动和自测 | 阻塞、交接或下一步 |
|---|---|---|---|---|
| 2026-12-16 10:13 | G01 | r01_g01_inventory、r01_g01_sources · 开发 | 完成 [入口清单](../../tests/baseline/inventory.md) 和 [来源对照](../../tests/baseline/sources.md)。按 Git 基线核对 26 个名称、17 包、15 个脚本，离线核验 6 份共 289 文件，补核 Python 3.12+ 与嵌套署名。 | 自测通过，G02 与 G04 分开写入。独立验收待后续。 |
| 2026-12-16 10:15 | G04 | r01_g04 · 开发 | 完成[对话判读](../../tests/baseline/dialogues.md)，D 组 8 项，E 组 12 项。逐一核对候选、原话、固定随笔、写入界限及链接。 | 自查通过。纸面判据不代替宿主实测。 |
| 2026-12-16 10:18 | G02 | r01_g02 · 开发 | `python3 -B -m unittest discover -s tests/baseline -p 'test_workflow.py' -v` 通过 5 例 21 步。两时区摘要一致，祖先专栏标志被拦截。6 种临时变体均被检出，复原后通过。 | V06 先核实日期、日龄及排序再比较，覆盖午夜边界。首次变体预期的报错文案有误，实测更早拦截了推荐优先级异常，另用小幅变体确认日龄断言。交接 G03。 |
| 2026-12-16 10:20 | G03 | r01_g03 · 开发 | `python3 -B -m unittest discover -s tests/baseline -p 'test_known_issues.py' -v` 通过 5 例 11 步。[五个反例](../../tests/baseline/known-issues.md)均可复现。删警告、拆警告、改旁稿三种临时变体均被检出，还原均通过。 | 仅确认现状。D5 用建文前一天作初始活动日期，区分日期刷新和旧审核保留。交接 G05。 |
| 2026-12-16 10:24 | G05 | r01_g05 · 开发 | 已人工核对 32 步再保存 [expected.json](../../tests/baseline/expected.json)，交付[单一重放入口](../../tests/baseline/replay.py)和[说明](../../tests/baseline/README.md)。两次重放输出相同。V17 五种变体及类型、跳过、漏例、漏步、重复键五个补充变体均报错，逐项恢复后通过。 | 开发自测完毕，交由独立验收者复跑。 |
