# 02-research.md 与查证请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 报告写法

使用本次 `artifacts.claims` 中的编号。02 可以引用子集。对尚未查证的主张说明缺口，不能把它用于大纲。下例前两条出自同一份日志，合在一起诊断。第三条只见到摘录，所以限制了等级。

```md
## §1 Evidence Cards
### C1 + C2 — 两次构建
同一项目的构建日志中，第一条记为 9 秒、未命中，第二条为 5 秒、命中。
两次记录均未注明并行任务情况。
### C3 — 缓存期限
论坛帖子引用了工具文档的一句话，文档页面打不开。

## §2 Claim Diagnosis
### C1 + C2 — 耗时与缓存状态
- **Claim C1**: 第二次构建比第一次少用四秒。
- **Claim C2**: 第一次构建没有命中缓存，第二次命中了。
- **Type**: fact
- **Evidence Required**: 两次构建的耗时和缓存状态
- **Evidence Available**: 日志显示相差四秒，缓存从未命中变为命中。
- **Source**: 项目构建日志 build.log | 第 12 行和第 48 行 | 2026-12-10 | unknown | 2026-12-12 | original
- **Counter Evidence**: 差值还可能受并行任务影响，日志没有记录。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
### C3 — 缓存期限
- **Claim C3**: 缓存默认保留七天。
- **Type**: fact
- **Evidence Available**: 帖子引用文档原话「缓存默认保留七天」。
- **Source**: 论坛帖子 https://forum.example.org/t/cache | 第 2 楼 | unknown | 2026-11-20 | 2026-12-12 | excerpt
- **Source**: 工具文档 https://docs.example.org/cache | unknown | unknown | unknown | 2026-12-12 | unavailable
- **Counter Evidence**: 未找到。看过帖子全文，没有核对文档的其他版本。
- **Confidence**: medium
- **Conflict**: none
- **Risk**: M
- **Safer Rewrite**: 有帖子引用文档说，缓存默认保留七天，用前请核对所用版本。

## §3 Recommended Action
- **High-Risk Claims**: _（无）_
- **Verdict**: passed

## §4 Access Limits
- 搜过的词：「构建缓存 保留 天数」，搜工具官网和论坛。
- 读过正文：build.log、论坛帖子。
- 只读到一部分：本次没有。
- 没有取得正文：https://docs.example.org/cache 返回 503。
- 只在搜索结果里见过：本次没有。
- 没有查的问题：文档其他版本的默认值。
```

- 标题用三级 `### C1 — 说明`，多个编号用 ` + ` 连接。说明前用长破折号 `—`。每个编号在证据区、诊断区各最多出现一次。也可在同一个三级标题下直接给证据和诊断。
- 诊断字段只写在含 `Evidence Available` 的那一段。合并诊断对所有列出的编号生效，证据、冲突或风险不同就拆开。缺证、空值或 `SOURCE_NEEDED` 不通过。
- `## §4 Access Limits` 写[访问清单](scouting.md#查找)的六类。导入稿只作局部修改时，范围外的疑点写进 `## §5 范围外提醒`。这两节核心不检查，由查证者如实写。

## 诊断字段

普通提交和手改重验都检查下列字段。每个字段独占一行，写成 `- **字段名**: 内容`。列表符号换成 `*` 或 `+` 同样计数。

| 字段 | 行数 | 写法 |
|---|---|---|
| `Claim C1` | 每个编号一行 | 照抄当前 01 的主张原文。01 里跨行的写成一行，换行处写一个空格 |
| `Evidence Available` | 一行 | 实有的证据。没有证据就不能提交 |
| `Source` | 至少一行，每条出处一行 | 见[出处](#出处) |
| `Counter Evidence` | 一行 | 反证、例外或证据的局限。没有找到时写明查过的范围，没有查时写明原因。只写「无」「未找到」「未查」，或「未找到反证」「暂未找到」这类没有交代查过什么的话，按空处理 |
| `Confidence` | 一行 | `high`、`medium` 或 `low` |
| `Conflict` | 一行 | 只有三种写法，区分大小写：`none`、`unresolved：<分歧>`、`author_decided：<决定>`。冒号全角半角均可，不附加其他文字，`none` 后面也不换行续写 |
| `Risk` | 一行 | `L`、`M` 或 `H` |
| `Safer Rewrite` | 没有核对原文时恰有一行，其他情况可省 | 更稳妥的说法。风险为 H 时也要给 |

`Type` 和 `Evidence Required` 可选。事实要有直接证据才给高可信度。解释要承认相反解释。观点要标出判断者。预测和建议要写反例及失效条件。

L 表示证据支撑当前说法。M 表示需要限制措辞，如事实依据偏弱、建议缺反例。H 表示重大风险，如仅凭两次记录就作因果推断。不要为通过校验而调低风险。

### 出处

用「 | 」（两侧各一个空格）分成六段，依次如下。来源文字本身含「 | 」时改用全角「｜」。

| 段 | 内容 | 写法 |
|---|---|---|
| 1 | 来源 | 名称，有链接时一并写上 |
| 2 | 位置 | 条款、页码、段落、行号或表号 |
| 3 | 事件日 | 所说的事发生的日期 |
| 4 | 发文日 | 来源发布的日期 |
| 5 | 核验日 | 这次核对它的日期 |
| 6 | 核验状态 | 下表四种之一 |

六段都不能留空，不知道的写 `unknown`。日期只接受真实存在的 `YYYY-MM-DD`，只知道年份或月份时写 `unknown`，把年份写进 `Evidence Available`。发文日不能晚于核验日，核验日不能晚于提交当天。

| 核验状态 | 什么时候用 |
|---|---|
| `original` | 这次读到了原文正文，须写明位置和核验日。作者贴出原文全文也算，在证据卡里注明没有打开网页核对 |
| `excerpt` | 只见到摘录、转述或搜索结果里的文字 |
| `unavailable` | 有出处，但这次打不开 |
| `author` | 作者自己的经历或观点，不能证明外部事实 |

出处不全是 `author`，又没有一条 `original` 时，可信度不能为 high，风险不能为 L，并且要写 `Safer Rewrite`。转载和转述不另写一条出处，在证据卡里注明转自哪里。

## 交接与本地复核

手动执行时跳过本节。仅在作者另行授权自动调用时遵守[交接前检查](../../szw-config/references/config-schema.md#交接前检查)。不能确定目标、材料公开性或隔离条件时留在本地。

[按请求执行查证](../SKILL.md#执行查证或只核对-c1)时，`handoff research --slug <slug>` 的标准输入只含原 `version` 和可选的 `claims`。例如 `{"version":"<version>","claims":["C1"]}`。省略 `claims` 取当前 01 的全部主张。空数组、重复、未知或不合格式的编号都会被拒绝，不得省略选区重试。

成功仅得 `{"content":"…"}`。候选必须恰好覆盖所选编号，满足上面的诊断字段，但不能用 `original` 和 `author_decided`。不能携带 `version`、`verdict`、`user_decision`、证据追加项等其他 JSON 字段。H 诊断和 `unresolved` 只报告风险和分歧，作者未明确接受或决定时不提交。仅核对部分主张时带回建议并停止。要替换 02，须另行核实完整报告和本次保存意图。

## 标准输入

`commit research` 接收一个 JSON 对象。下例展示紧凑报告，`version` 换成当前准备的原值。可另附[证据库追加项](evidence-bank.md)。

```json
{
  "version": "<version>",
  "content": "## §1 Evidence Cards\n### C1 + C2 — 两次构建\n- **Claim C1**: 第二次构建比第一次少用四秒。\n- **Claim C2**: 第一次构建没有命中缓存，第二次命中了。\n- **Evidence Available**: 日志记录首次九秒且未命中缓存，第二次五秒且命中。\n- **Source**: 项目构建日志 build.log | 第 12 行和第 48 行 | 2026-12-10 | unknown | 2026-12-12 | original\n- **Counter Evidence**: 差值还可能受并行任务影响，日志没有记录。\n- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L\n",
  "verdict": "passed",
  "high_risk_claims": []
}
```

| 情况 | 提交条件 |
|---|---|
| 没有 H | `verdict=passed` 且 `high_risk_claims=[]` |
| 有 H，作者明确接受所有剩余风险 | `verdict=passed_with_high_risk`，`user_decision=accept`，`high_risk_claims` 列出每个 H 编号 |
| 未通过、作者未接受或决定降低主张力度 | 停留在对话，补证或回讨论。`needs_rework` 不能提交成功 |

`high_risk_claims` 必填，使用无重复的字符串数组。若列出 `High-Risk Claims`，无风险写 `_（无）_`，有风险写 `C1 + C2` 等编号。它、H 诊断和请求中的编号集合必须一致。正文若列 `Verdict`，必须与请求相同。

已有 02 而正文有变化时，`content` 仍是完整报告，另加 `updated_claims` 列出改动、新增或删去的编号，见[更新已有的 02](../SKILL.md#更新已有的-02)。只改汇总文字时写空数组。核心按以 C 编号开头的三级标题逐段比对，没有声明的编号所在段落在新旧两份中须逐字相同，只忽略段尾空行。成功后旧 02 的正文另存为快照。

```json
{"version":"<version>","content":"<完整报告>","updated_claims":["C1","C2","C3"],"verdict":"passed","high_risk_claims":[]}
```

`--action revalidate` 保留磁盘原文，只复核并同步状态，不接受 `updated_claims`，也不留快照。仍须逐条诊断、核实高风险决定，并取得本次明确确认。无 H 时的输入如下。

```json
{"version":"<version>","confirmed":true,"verdict":"passed","high_risk_claims":[]}
```

| 退出码 | 与 02 有关的原因 |
|---|---|
| 4 | 诊断字段缺少、重复、为空或取值无效，日期不合规，风险编号集合不符。已有 02 却没带 `updated_claims`，或首次提交带了它 |
| 5 | 缺诊断或证据，没有核对原文却写 high 或 L 或缺 `Safer Rewrite`，冲突未解决，结论不一致，风险未获接受 |
| 9 | 主张引用未知或重复，主张原文与 01 不一致，未声明的段落有改动，声明了新旧两份都没有的编号 |

核心核对结构及一致性，证据是否真实、足够由查证者判断。
