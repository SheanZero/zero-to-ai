# R01 → R03 写作行为差异

[复验方法](README.md) · [冻结清单](../baseline/inventory.md) · [冻结输出](../baseline/expected.json) · [现行蓝图](../../study/fan.md) · [验收要求](../../specs/2026-12-16-writing-core/validation.md)

R01 用本地提交 `e0de1d1` 导出旧实现重放，保留当时的失败现象。下文旧名只供查找历史。现行入口见[帮助目录](../../skills/write/szw-help/references/commands-catalog.md)，程序调用统一使用 `python3 -B "$installed/szw_core/cli.py"` 加表中操作。在已有专栏先 `check`。新版本不转发旧路径或解释旧版请求格式。旧专栏原样保留，另建新版专栏。

## R06 后的差异

R06 起题材由专栏在 `article_types` 中声明，核心没有内置类型。以下为**历史名称**，只用于查阅旧记录和旧版重放，现行专栏不接受它们作为默认或内置值：R01–R05 的四个类型键 `industry-analysis`、`programmer-advice`、`product-analysis`、`tech-blog`，以及示例决定旧文件名 `0001-no-benchmark-dumping.md`、`0002-tool-review-needs-action.md`、`0003-no-anxiety-farming.md`（现为 `0001-no-data-dumping.md`、`0002-advice-needs-action.md`、`0003-no-fear-appeal.md`）。R01 重放用固定提交里的旧实现，结果不变。下面的逐项对照中，现行操作的建文改用合成题材键。

## R09–R11 后的差异

- 01 除主旨和主张外，另须有非空的 `Reader Payoff`、`Promise`、`Evidence Needed` 和 `Out of Scope`。旧 01 的下游准备不受影响，再次提交或重验时补齐。
- 02 的每个诊断另须有主张原文、逐条 `Source`、`Counter Evidence`、`Confidence` 和 `Conflict`。只有证据和风险两行的旧报告仍可读，再次提交或重验时退出 4。
- 已有 02 且正文有变化时须带 `updated_claims`，没有声明的主张段落逐字相同才放行，旧报告留 `research-NN-…` 快照。
- 新增 `scout` 命令组和 `.zero/scouting/`，历史上没有对应的脚本。

## R13、R14 后的差异

- 04 可以只存部分章节。缺节的全文带 `partial: true`，单节可以写 04 还没有的节，状态增为 `drafting`。不带 `partial` 的缺节全文仍退出 9。
- 以标题为范围的局部修改稿，原标题下移到节标题之下，范围外文字与原稿不同即退出 9，经确认的衔接改动除外。
- 新增 `progress history`，手改重验和整篇覆盖前补存快照。
- 润色提交返回 `check`。写稿交接增发 01 的承诺、读者收获和本次方式。
- 留给后续：审稿按方式和范围使用原件、核对标题承诺和终稿确认（R17），还原原标题级别（R19），原件进入交接材料（须另行决定）。

## 26 项能力

按原清单顺序核对。[路线图](../../specs/roadmap.md)编号对应后续验收。当前可调用 10 项，另 16 项仅规划。局部能力不代表整个后续单元已交付。

| 原名 | 当前去向 | 后续 |
|---|---|---|
| `szw-init` | 可用，多领域建栏（自定义题材、平台、规则、样稿习惯）及单独刷新双指引 | 各阶段按题材细化审查尺度见 R17 |
| `szw-stats` | 规划，按文章统计 | R27 |
| `szw-summary` | 规划，按周期汇总 | R27 |
| `szw-new-article` | 可用，建文、转入指定素材、关联已有系列、导入已有初稿（R07） | R07 已交付建文时的原件保存、来源与方式记录、讨论承接和前置门禁。R10 起讨论提交可改方式和范围，查证和大纲按方式使用原稿。R13、R14 的代码已让写稿按方式使用原稿、范围外逐字保留。待后续：审稿按方式和范围使用原件（R17），还原原标题级别（R19），原件进入交接材料（须另行决定） |
| `szw-new-series` | 规划，系列创建归入同一系列入口，无此别名 | R23 |
| `szw-discuss` | 可用，独立追问、确认含读者收获与承诺的选题稿、复用点名的预研、改导入稿的方式和范围、明确弃稿 | 无，R10 已通过 |
| `szw-write` | 可用，全文或逐节起稿、保留原意的润色、旧稿取回 | 验收状态见路线图 R13、R14。配图待 R15 |
| `szw-publish` | 规划，同版审批后打包本地平台稿 | R19 |
| `szw-complete` | 规划，正常完结及通用弃稿归档 | R20 |
| `szw-research` | 可用，建文前找近期选题角度，建文后按主张查证、受保护地更新报告、追加证据 | 验收状态见路线图 R09、R11 |
| `szw-outline` | 可用，每节的读者问题、主张、出处、反例、收获和可选图位，确认后保存，导入稿按方式处理 | 验收状态见路线图 R12。制图待 R15 |
| `szw-review` | 可用，反方审稿、返修与风格候选 | R17 终稿确认，R18 风格学习 |
| `szw-capture` | 规划，灵感收集并复验建文移件 | R21 |
| `szw-quick` | 规划，短文 | R22 |
| `szw-context` | 规划，编辑规则维护 | R24 |
| `szw-adr` | 规划，编辑决定维护 | R24 |
| `szw-glossary` | 规划，术语管理 | R25 |
| `szw-evidence-bank` | 规划，跨篇证据管理 | R25 |
| `szw-progress` | 可用，四种进度视图，按说法分类并停在建议（R08） | 恢复暂停稿见 R16 |
| `szw-resume` | 规划，按暂停记录恢复写作 | R16 |
| `szw-pause` | 规划，暂停并保存上下文 | R16 |
| `szw-retro` | 规划，读者反馈与复盘 | R26 |
| `szw-audit` | 规划，跨篇一致性审计 | R26 |
| `szw-series` | 规划，同一入口管理和创建系列 | R23 |
| `szw-help` | 可用，离线目录含意图表，按需推荐在文章目录内优先该稿（R08） | 配图（R15）、恢复暂停稿（R16）仍在规划 |
| `szw-config` | 可用，查看、校验、设置、重置 | R05 阶段配置与授权交接 |

蓝图外的 7 包也有明确去向。R02 移除 `szw-wiki-init`、`szw-wiki-import`、`szw-wiki-ingest`、`szw-wiki-suggest`、`szw-wiki-assets`，不再读写或推荐知识库。R03 把 `szw-claude-init` 的双指引功能并入 `szw-init`，把 `szw-topic-grill` 的独立追问并入 `szw-discuss`，两者都能单独请求。见 [V01–02](test_r02_scope.py) 和 [V17](test_r03_install.py)。

## 15 个历史脚本

表中 V 编号对应本批[测试索引](README.md)。每个旧文件仅在历史树中查阅。五阶段的 `prepare` 都只读，`commit` 通过标准输入接收含原 `version` 的 JSON 对象，普通提交用 `content` 传 Markdown。保留手改须单独准备并重验。弃稿和保存不能互用版本。

| 旧文件 | 统一 CLI | 验证重点 |
|---|---|---|
| `create-skeleton.sh` | `init` | V03、V29 同次建目录、索引、标志、配置及双指引，中断可查 |
| `analyze-context.py` | `check`、`guides`、`guides --apply` | V04–06、V25 只预览所选区块，按原字节、原版本、逐项确认更新 |
| `edit-config.py` | `config show/get/validate/set/reset` 五种操作 | V14、V24 过滤、取值、修改、重置与写失败还原 |
| `new-article.py` | `new` | V15–16、V22 先登记文章、索引、既有系列，再移件 |
| `parse-state.py` | `progress active/article/completed/validate` 四种视图 | V08–10、V22 从根和子目录一致查询，拒绝坏表 |
| `prepare-discuss.py` | `prepare discuss` | V02、V17 首次或再次讨论，独立口头追问无需 CLI |
| `prepare-research.py` | `prepare research` | V10、V19、V27 核实主张、证据，重做准备保留 02 |
| `prepare-outline.py` | `prepare outline` | V10、V19 核对有效 01、02，保留已有 03 |
| `prepare-write.py` | `prepare write` | V18、V26、V28 核对 01–03、范围和明确确认的偏好 |
| `prepare-review.py` | `prepare review` | V18、V27 核对 01–04，比较当前稿与同范围最新快照 |
| `finalize-discuss.py` | `commit discuss` 或另行准备 `--action abort` 后 `abort discuss` | V02、V14、V26 意图确认、拒绝冲突、归档原件 |
| `finalize-research.py` | `commit research` | V18–19、V21 缺证或未接受高风险时拒绝，证据追加可恢复 |
| `finalize-outline.py` | `commit outline` | V10、V18–19 核对 C/S、弱节与确认 |
| `finalize-write.py` | `commit write` | V18、V20–21、V31 全文或指定节、历史与旧审核失效 |
| `finalize-review.py` | `commit review` | V18、V21、V28 审稿通过与 HIGH 互斥，候选待确认 |

## 32 步逐项对照

第一列是 `expected.json` 的用例键和从 0 起算的数组下标。保留 `setup` 和 `same_as` 的真实调用，后者表明**旧结果**复用哪条记录。S 为 `2026-12-sample`，T 为 `2026-12-other`。新命令以相同意图、前置材料及文件影响核对，所有拒绝都应 stdout 为空、stderr 有诊断、无业务写入。成功只读也检查文件不变。

### workflow 的 21 步

由 [test_r03_baseline.py](test_r03_baseline.py) 的 `WorkflowTests` 逐项执行。末列为对应方法，调用主语均为 S。建栏单独准备，不计入 21 步。建文用 `new --slug 2026-12-sample --type build-notes --platforms blog --title Sample`（`build-notes` 是测试建栏时登记的合成题材）。

| R01 步 | 旧操作及结果 | 现行操作及预期 | 测试 |
|---|---|---|---|
| `V04[0]` | 建文 0，索引提示漏 slug | `new` 0，`created`，建议和活动行均带 S | `test_v22_r01_v04` |
| `V04[1]` | 重复建文 2 | `new` 2，保留原件 | `test_v22_r01_v04` |
| `V05[0]` | 空目录建文 1 | `new` 1，未建栏 | `test_v22_r01_v05` |
| `V05[1]` | 缺索引建文 8 | `new` 8 | `test_v22_r01_v05` |
| `V05[2]` | 坏索引建文 8 | `new` 8 | `test_v22_r01_v05` |
| `V05[3]` | 缺标题仍判有效空表 0 | `progress validate` 3，报告损坏 | `test_v22_r01_v05` |
| `V06[0]` | setup，same_as `V04[0]` | 独立建文 0 | `test_v22_r01_v06` |
| `V06[1]` | 根目录活动表 0 | `progress active` 0，推荐讨论 S | `test_v22_r01_v06` |
| `V06[2]` | 根目录查 S 0 | `progress article --slug S` 0，元数据符合且阶段稿为空 | `test_v22_r01_v06` |
| `V06[3]` | 根目录最近完成 0 | `progress completed` 0，空表 | `test_v22_r01_v06` |
| `V06[4]` | 根目录校验 0 | `progress validate` 0，活动 1，完成 0 | `test_v22_r01_v06` |
| `V06[5]` | 子目录，same_as `V06[1]` | `progress active` 0，与根相同 | `test_v22_r01_v06` |
| `V06[6]` | 子目录，same_as `V06[2]` | `progress article --slug S` 0，与根相同 | `test_v22_r01_v06` |
| `V06[7]` | 子目录，same_as `V06[3]` | `progress completed` 0，与根相同 | `test_v22_r01_v06` |
| `V06[8]` | 子目录，same_as `V06[4]` | `progress validate` 0，与根相同 | `test_v22_r01_v06` |
| `V07[0]` | 缺索引查活动表 1 | `progress active` 3，区别于未建栏 | `test_v22_r01_v07` |
| `V07[1]` | setup，same_as `V04[0]` | 独立建文 0 | `test_v22_r01_v07` |
| `V07[2]` | 查不到文章 2，stdout 返回错误 | `progress article --slug missing` 9，不改选 | `test_v22_r01_v07` |
| `V07[3]` | 日期非法 3，stdout 返回问题 | `progress validate` 3，仅 stderr 报错 | `test_v22_r01_v07` |
| `V08[0]` | setup，same_as `V04[0]` | 独立建文 0 | `test_v22_r01_v08` |
| `V08[1]` | 非法推进到 `published` 4 | `commit write` 4，输入错误先于缺版本 | `test_v22_r01_v08` |

### known_issues 的 11 步与五项修复

[旧反例](../baseline/known-issues.md)的“通过”表示旧缺陷仍能复现。以下新预期分别由 [D1](test_r03_actions.py)、[D2–D5](test_r03_pipeline.py) 的具名测试判定。每例都在新的临时专栏内独立运行。D2–D5 经 [PipelineCase](flow.py) 建文，再用真实提交准备相应状态。版本取自同一操作的准备，表中省略共用参数。

| R01 步 | 旧操作及结果 | 现行操作及预期 | 证据 |
|---|---|---|---|
| `V09_D1[0]` | 坏索引建文 8，唯一素材消失 | `new --from-inbox idea` 8，保留 pending 原件。排除损坏后登记一次再移到 done | D1 |
| `V10_D2[0]` | setup，same_as `V04[0]` | `new` 0，再走到 `review_passed` | D2 |
| `V10_D2[1]` | 显式回退 6，已覆盖 04 | `commit write` 6，04、05、索引、元数据与历史均不变 | D2 |
| `V11_D3[0]` | setup，same_as `V04[0]` | `new` 0，加入 T，确认 S 的 01 | D3 |
| `V11_D3[1]` | 缺 02、03 起稿 0，写 04 和历史 | `prepare write` 9，缺版本提交 10。准备后撤掉 02 或 03 也拒绝旧版本 10。无新稿或历史，T 不变 | D3 |
| `V12_D4[0]` | setup，same_as `V04[0]` | `new` 0，再生成含 02、03 及证据的完整稿件 | D4 |
| `V12_D4[1]` | 默认准备查证 0，保留 02 | `prepare research` 0，只读，取消无变化 | D4 |
| `V12_D4[2]` | 显式重跑准备 0，删除 02 | `prepare research --rerun` 0，02、03 及证据均保留。相同提交不重复记账 | D4 |
| `V13_D5[0]` | setup，same_as `V04[0]` | `new` 0，含 S2 返修及复审通过 | D5 |
| `V13_D5[1]` | 润色 0，沿用 `review_passed` | `commit write` 0，正文改变即回 `draft_done`，记录新历史，原 05 保留并过期 | D5 |
| `V13_D5[2]` | 进度 0，仍建议发布 | `progress` 默认活动表 0，推荐 `/szw-review 2026-12-sample` | D5 |

| 证据 | 新测试方法 | 另查 |
|---|---|---|
| D1 | `test_v09_v15_d1_broken_index_preserves_only_copy_and_retry` | [V16](test_r03_transactions.py) 在移件边界读盘和中断 |
| D2 | `test_v20_d2_invalid_advancement_and_independent_t_update` | V20 合法修改保留 T 的新行 |
| D3 | `test_v18_d3_confirmations_risks_weak_sections_and_missing_inputs` | [V11](test_r03_rules.py) 核对独立的状态矩阵 |
| D4 | `test_v19_d4_prepare_cancel_retry_and_invalidate_descendants` | V19 实质改变后只标记下游过期 |
| D5 | `test_v18_d5_chain_section_draft_repair_review_and_polish` | [V12](test_r03_reading.py) 手改也阻断旧审核 |

V22 复验这些底层保护。R13 的编辑质量、R17 终稿审批、R19 交付、R21 灵感收集和 R23 系列管理仍需各自验收。[新版完整样例](README.md#v23)按实际写作顺序逐步比对全树，步骤编号独立于上表。
