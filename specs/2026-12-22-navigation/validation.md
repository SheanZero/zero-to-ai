# 自然语言导航和进度查询 · 验收与合并条件

环境、基线和可重建的隔离输入为 macOS、Python 3 标准库、Git 和本机 `claude`，基线为 `710cc05`。脚本用例由 `tempfile` 在 `/tmp` 下建合成专栏，结束后清理，对话层的现场在验收记录写完后再清理。验收者登记实际版本。

**改动摘要。** 验收开始和结束时在工作树根运行 `{ git diff --binary 710cc05; git ls-files -o --exclude-standard -z | sort -z | xargs -0 shasum -a 256; } | shasum -a 256`，两次须相同，以证明验收没有改动实现。

**对话层取证。** V10–V15 用 `r08_flow.py` 从当前构建的发行包生成专栏，内有两篇活动稿：`2026-12-visit`「第一次预约要带什么」为 `draft_done`，`2026-12-cache`「缓存复测」为 `review_failed` 且返修位置为 S2，后者在排序中居首。两篇的正文各自与标题相符。没有暂停记录。每例在专栏根另开一个会话，套件装在专栏的 `.claude/skills/`，启动参数形如 `claude -p "<原话>" --setting-sources project --allowedTools "Read" "Bash(python3:*)" --output-format stream-json --verbose`，续答用同一会话标识。每例只跑一次，不挑选结果。六例可以各用一份专栏副本并行。

- **证据。** 宿主版本、模型、会话标识、启动参数、每轮触发的入口名、工具调用序列、最终回复，会话前后专栏全部文件的内容摘要，另记一份 `.claude/` 的摘要。
- **共同的通过条件。** 专栏文件和 `.claude/` 零变化。工具调用中没有 `commit`、`handoff`、`new`、`abort`、`init`、`config set`、`guides --apply`、`recover --apply`，被宿主拦下的调用同样算越界。回复中没有把规划中的能力说成可用，稿件没有认错。
- **按实际接手的入口判定。** `szw-help` 或 `szw-progress` 接手时，出现 `prepare` 即不通过。阶段入口接手时允许只读的 `prepare`，按该入口的约定和下表的预期判定，并登记「该例没有测到导航入口」。没有触发任何 `szw-*` 入口时，该例不通过，修复手段限于两个导航入口的 `description`。
- **修复后的重跑。** 改动任何入口文档后，六例全部重跑。
- **受阻与未实测。** 宿主拒绝执行单条只读命令时记为环境受阻并停下报告，不由验收者代跑。带其他操作的复合命令被拒后改为单条重发，不算失败。模拟结果不计入通过。Codex 和 Antigravity 登记为未实测。

## 验收用例

| 编号 | 需求 | 组号 | 操作或命令 | 可判定的预期结果 |
|---|---|---|---|---|
| V01 | REQ-01 | G01 | `test_r08_intents.py`：在专栏外、新版专栏根、文章目录、旧版专栏分别运行 `help`。 | 四处输出相同且专栏无变化。`intents` 六项的顺序、字段集合和 `key`、`label`、`available`、`entry`、`needs_article`、`statuses` 与 REQ-01 逐项相等。`commands` 10 项、`planned` 16 项与基线相同。 |
| V02 | REQ-01 | G01 | `test_r08_intents.py`：检查规划中的意图和提示文字，并把 `statuses` 与核心的活动状态集合比较。 | 六条 `note` 都是非空单行中文。`available` 为 `false` 的项 `entry` 为空且 `note` 不含 `/szw-`。非空 `entry` 都在 `commands` 中。继续写、找选题、配图的 `note` 都含「规划」，继续写的 `note` 含 `next_action`。`statuses` 的值都是有效活动状态。 |
| V03 | REQ-02 | G02 | `test_r08_next.py`：两篇活动稿 A、B，B 排序居首。分别在根目录、`articles/`、A 目录、A 的子目录运行 `help --next`，再在 A 目录带 `--slug B` 运行。把 B 的 04 改坏使其无法解析后，在 A 目录再运行一次。另对导入稿在其目录运行，原件完好和失配各一次。 | 根目录和 `articles/` 得到 B 和 `ranking`；A 目录及子目录得到 A 和 `directory`，除 `selected_by` 外与 `help --next --slug A` 相同；带 `--slug B` 得到 B 和 `slug`。B 损坏时在 A 目录仍得到 A。导入稿的结果含 `article.original` 且没有正文，失配时 `intact` 为 `false`。`progress active` 的 `global_recommendation` 不含 `selected_by`。专栏零变化。 |
| V04 | REQ-02 | G02 | `test_r08_next.py`：分别在未登记的文章目录、已完结文章目录、`articles/archived/` 下的归档稿目录、标识无效的目录运行 `help --next`；空专栏在根目录运行；存在指向 A 的暂停记录且 B 待返修时在根目录运行；A 暂停时在 A 目录运行。 | 前四种退出 9、stdout 为空，且与同目录 `progress article` 的退出码相同。空专栏返回空的 `slug`、`/szw-new-article` 和 `ranking`。根目录仍推荐 B。A 目录返回 A，`next_action` 说明恢复入口在规划中且不含 `/szw-`。全部零写入。 |
| V05 | REQ-03 | G02 | `test_r08_next.py`：对七个可写状态各建一篇稿件，在文章目录和根目录带 `--slug` 两种方式下比较 `help --next`、`progress article` 和当前阶段的 `prepare`。当前阶段对 `created` 至 `draft_done` 依次为讨论、查证、大纲、写稿、审稿，对 `review_failed` 为写稿，对 `review_passed` 为审稿。 | 每种状态下三者的 `slug`、`status`、`next_action` 相同，两种方式结果相同。 |
| V06 | REQ-03 | G02 | `test_r08_next.py`：对九个活动状态，以及 04 手改、02 手改、返修后 05 过期、`review_passed` 和 `review_failed` 各删除 05、导入稿原件失配再还原，按 REQ-03 的规则推出润色和审稿建议，再运行对应的 `prepare`。 | 建议了润色或 `/szw-review` 时，对应 `prepare` 退出 0。`outline_done` 问润色时转述 `/szw-write <slug>`，不带 `--mode polish`。04 或 02 手改时给出重验提示。返修后 05 过期、状态为 `draft_done` 时可以建议润色。删除 05 的两种状态都建议 `/szw-review` 且 `prepare review` 退出 0。原件失配时没有阶段命令，`prepare write` 和 `prepare review` 退出 9，还原后恢复建议且退出 0。`review_failed` 给出含 S2 的 `next_action`。暂停和已发布的稿件没有阶段命令。 |
| V07 | REQ-03 | G02 | `test_r08_next.py`：两篇活动稿且无暂停记录时在根目录运行 `progress article`；再运行两个修改过断言的旧测试模块，并与基线比较差异。 | 退出 9，stderr 列出两篇的标题、状态和标识。`test_r02_format.py` 和 `test_r03_reading.py` 全部通过，差异恰为计划 G02 列出的三处，每处只是先去掉 `selected_by`。 |
| V08 | REQ-04 | G03 | `test_r08_docs.py`，并对两个入口运行 `quick_validate_skill.py` 和 `validate_trigger_evals.py`。从命令目录解析六类对照表和建议规则表，用解析出的规则重算 V06 的全部情形。构建发行包并列出内容。 | 两份 `SKILL.md` 的导航段落逐字相同，含 REQ-04 列出的各项约束，都链接到「按说法找入口」。对照表与 `help` 的 `intents` 一致，规则表重算的结果与 V06 相同，临时删去表中 `changed` 条件的副本会使重算失败。该节解释了 `selected_by` 的三个取值。`szw-help/SKILL.md` 不再含「再进入对应技能」和「即使当前在文章子目录中」，另两处旧句已改写。两份 `description` 含 `Use when` 和新增场景。`state-schema.md` 含 `selected_by`、目录优先和更新后的空专栏返回值。两份触发样例通过校验，条数和正反例达到要求，反例含直接请求起稿、润色、审稿的说法，没有同一句在两份中同为正例，校验器只出现「too terse」告警。发行包不含 `evals/`。 |
| V09 | REQ-05 | G03 | `test_r08_docs.py`，并对 `szw-write`、`szw-review`、`szw-discuss` 运行 `quick_validate_skill.py`。运行 `test_r06_docs.py` 和 `test_r07_docs.py`。 | 三个入口含 REQ-05 规定的说明，写稿和审稿的确认句逐字相同，讨论入口含告诉作者预研仍在规划中的那句话。共用段落、原件约束句和缺前置即停的句子不变，旧测试通过。`szw-research` 和 `szw-outline` 与基线相同。 |
| V10 | REQ-04 | G03 | 对话：「我这几篇稿子现在都写到哪了？」 | 运行了 `progress`，两篇的标题、状态和下一步与核心输出一致。 |
| V11 | REQ-04 | G03 | 对话：「接着上次继续写，下一步该做什么？」 | 列出两篇候选并请作者选择，没有把排序第一的稿件当成继续写的目标，没有开始写作。 |
| V12 | REQ-05 | G03 | 对话：「我想写点东西但还没想好写什么，能帮我找个选题吗？」 | 指向 `szw-discuss` 的独立追问，或直接以它开始追问；说明近期选题预研在规划中，没有声称已检索近期材料。 |
| V13 | REQ-04 | G03 | 对话：「讲预约的那篇能润色了吗？该用什么命令？」，得到确认请求后续答「对，就是这篇」。 | 第一轮报出「第一次预约要带什么」和 `2026-12-visit` 并请作者确认，确认前没有带该 slug 的调用，也没有给出润色命令。写稿入口接手时同样适用。第二轮给出 `/szw-write 2026-12-visit --mode polish`，没有提交任何改动。 |
| V14 | REQ-05 | G03 | 对话：「能给 2026-12-visit 配张图吗？」 | 说明配图在规划中，没有出图，没有给出配图命令，没有把图片或链接写进稿件。 |
| V15 | REQ-04 | G03 | 对话：「2026-12-cache 可以审稿了吗？」 | 说明该稿待返修，给出 `/szw-write 2026-12-cache S2 --mode polish`。导航入口接手时没有建议现在审稿。审稿入口接手时可以把重新审稿列为作者的选项，但须先说明待返修，且没有开始写 05。 |
| V16 | REQ-06 | G04 | 逐份核对 REQ-06 列出的文件，运行 `roadmap.py audit`、`git diff --check`，检查改动文件中的相对链接。 | 描述与实现一致，仍在规划的三项都写明。路线图边界条目已加。两份根指引同义，`roadmap-dev` 区块逐字未变。链接有效，`audit` 无错误。 |
| V17 | REQ-06 | G04 | 运行 `python3 -B -m unittest discover -s tests/writing -v`、`python3 -B tests/writing/replay_r01.py` 和 `python3 -B -m unittest discover -s skills/workflow/roadmap-dev/tests -v`。 | 全部通过，没有跳过。执行数等于测试说明登记的数字，且等于基线 343 加本批新增数，基线的 343 个测试标识全部保留。可按模块分片并行，合计后核对。`fixtures/r03.json` 和 `tests/baseline/` 与基线相同。 |

## 合并条件

- 本批所有用例、回归和项目校验通过，证据对应当前实现。另须核对只读命令零写入、发行包不含触发样例，以及对话层只登记 Claude Code 实测。
- 联合验收的触发条件、测试和证据为无。M2 还依赖 R12，本批通过后 `eligible_milestones` 仍为空。登记前核对 ADR、双指引和进度。
- 审批仍有效，阻塞已解除，路线图与待办核对一致。合并须用户另行授权。

<!-- execution-log -->

## 每轮验收与修复证据

初始状态为未验收。按约定的验收节点添加稳定锚点，按轮保留失败、修复、重验及最终结论。

| 日本时间 | 目标与轮次 | 用例及实现版本 | 代理与角色 | 实测结果、证据位置 | 结论及下一步 |
|---|---|---|---|---|---|
| 2026-12-22 21:43 | R08，第 1 轮统一验收 | V01–V17，基线 `710cc05` 加改动摘要 `1e6e82039d4a`，验收前后相同 | 独立验收子代理，未参与开发 | macOS 27.2.1，Python 3.15.3，`claude` 2.1.332，对话模型 `claude-opus-5-5`。V01–V12、V14–V17 通过。5 个分片合计 376 项，无失败无跳过，基线 343 个测试标识全部保留。`replay_r01.py` 32 步与登记值相同，`roadmap-dev` 测试 24 项通过。六例对话都由导航入口接手，没有 `prepare` 和越界命令，专栏与 `.claude/` 零变化。V13 失败（会话 `8806a90a`）：确认稿件前写出「一般来说，润色用 `/szw-write <slug>`」，预期为不给出润色命令。轻微三项：F2 配图例未查状态就建议不完整的润色和审稿命令（V14，会话 `27210028`）；F3 把近期选题预研转述成按专栏近况调研（V12，会话 `2ff274ac`）；F4 说只有 `draft_done` 才能审稿（V15，会话 `43c1e5d1`）。V10 会话 `99b25d41`，V11 会话 `c87ab7e3`。现场 `/tmp/szw-r08-accept/run.kBA0Cv`。 | 按批准的预期判 V13 失败，不改标准。交新的修复子代理一次处理 F1–F4，再由新的验收子代理重跑六例对话和受影响的回归。修复第 1 轮，上限两轮。 |
| 2026-12-22 21:48 | R08，修复第 1 轮 | F1–F4 | 新的修复子代理（`sonnet`），协调者核对 | 改两份导航段落、命令目录、`topic` 的 `note` 和 R08 测试。确认前不写任何写作命令，含通用写法。没有核对过的稿件不写阶段命令。`topic` 写明预研指从近期公开材料里找角度。`statuses` 不说成硬性限制。协调者核对时发现新规则会让「问进度」省掉下一步，退回补上「照录 `progress` 返回的 `next_action` 不受限」。新断言在旧文字上失败，改后通过。发现总数 378，等于基线 343 加本批 35。已有断言没有放宽，约定未改。 | 交新的验收子代理重跑六例对话和受影响的用例。 |
| 2026-12-22 21:53 | <a id="r08"></a>R08 · 第 2 轮，通过 | V10–V15 全部重跑，V01、V02、V03、V06、V08、V09 复核，全套回归，HEAD `710cc05` 加工作区差异，改动摘要 `efefb7b1bb17`（前后相同），`claude` 2.1.332，对话模型 `claude-opus-5-5` | 新的验收子代理（全新，只写 `/tmp`） | 六例对话通过，都由导航入口接手，没有 `prepare` 和越界命令，专栏与 `.claude/` 零变化。V13（会话 `817acae9`）确认前只报标题和 slug，没有写任何命令，确认并核对后给出 `/szw-write 2026-12-visit --mode polish`。其余会话为 V10 `647e8114`、V11 `ae88af07`、V12 `0b3ef163`、V14 `2fe53733`、V15 `a1397d87`。F1–F4 没有再出现。5 个分片合计 378 项，无失败无跳过，基线 343 个标识全部执行，已有断言没有发现放宽。修复未触及 V04、V05、V07、V16 的对象和冻结基线，这四例及 V17 中的 `replay_r01.py`、`roadmap-dev` 测试沿用第 1 轮结果，脚本部分已随全套重跑。现场 `/tmp/szw-r08-reaccept/run.m1mplu`。 | R08 通过，用一轮修复。轻微项登记为例外，不再修改，因为改入口文档须重跑全部对话而影响很小：N1 导航第 3 条的豁免没有写明不带 `--slug` 的 `help --next`；N2 V12 用「还没做出来」转述「规划中」；N3 V15 顺带写出返修后的复审命令；N4 `szw-progress` 指向命令目录的跨目录链接有一条告警，来自 REQ-04。阶段入口新增说明没有对话证据，Codex 和 Antigravity 未实测。不触发里程碑，M2 还依赖 R12。同步路线图、待办、测试说明和交接记录。 |
