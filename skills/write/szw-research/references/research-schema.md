# 02-research.md 与查证请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 报告写法

使用本次 `artifacts.claims` 中的编号。02 可以引用子集。对尚未查证的主张说明缺口，不能把它用于大纲。下例把同一对日志支撑的两个事实合在一起诊断。

```md
## §1 Evidence Cards
### C1 + C2 — 两次构建
作者提供的同一项目构建日志中，第一条记为 9 秒、未命中，第二条为 5 秒、命中。
两次记录均未注明并行任务情况。

## §2 Claim Diagnosis
### C1 + C2 — 耗时与缓存状态
- **Type**: fact
- **Evidence Required**: 两次构建的耗时和缓存状态
- **Evidence Available**: 日志显示相差四秒，缓存从未命中变为命中。
- **Counter Evidence**: 差值还可能受并行任务影响。
- **Confidence**: high
- **Risk**: L
- **Safer Rewrite**: 第二次命中缓存，用时比第一次少四秒。原因仍需复测。

## §3 Recommended Action
- **High-Risk Claims**: _（无）_
- **Verdict**: passed
```

- 标题用三级 `### C1 — 说明`，多个编号用 ` + ` 连接。说明前用长破折号 `—`。每个编号在证据区、诊断区各最多出现一次。也可在同一个三级标题下直接给证据和诊断。
- 每个录入编号都要有唯一一组 `Evidence Available` 和 `Risk`，按示例各占一行。合并诊断对所有列出的编号生效。证据或风险不同就拆开。缺证、空值或 `SOURCE_NEEDED` 不通过。
- 写清来源、日期、原话、定位、可信度和反证。事实需要高可信度的直接证据。解释要承认相反解释。观点要标出判断者。预测和建议要写反例及失效条件。
- L 表示证据支撑当前说法。M 表示需要限制措辞，如事实依据偏弱、建议缺反例。H 表示重大风险，如仅凭两次记录就作因果推断。给每项 H 一条可替换的表述。不要为通过校验而调低风险。

## 交接与本地复核

手动执行时跳过本节。仅在作者另行授权自动调用时遵守[交接前检查](../../szw-config/references/config-schema.md#交接前检查)。不能确定目标、材料公开性或隔离条件时留在本地。

[按请求执行查证](../SKILL.md#执行查证或只核对-c1)时，`handoff research --slug <slug>` 的标准输入只含原 `version` 和可选的 `claims`。例如 `{"version":"<version>","claims":["C1"]}`。省略 `claims` 取当前 01 的全部主张。空数组、重复、未知或不合格式的编号都会被拒绝，不得省略选区重试。

成功仅得 `{"content":"…"}`。候选必须恰好覆盖所选编号，满足上面的证据与诊断结构。不能携带 `version`、`verdict`、`user_decision`、证据追加项等其他 JSON 字段。H 诊断只报告风险。作者未明确接受时不提交。仅核对部分主张时带回建议并停止。要替换 02，须另行核实完整报告和本次保存意图。

## 标准输入

`commit research` 接收一个 JSON 对象。下例展示紧凑报告。正式使用时补足来源与诊断，`version` 换成当前准备的原值。可另附[证据库追加项](evidence-bank.md)。

```json
{
  "version": "<version>",
  "content": "## §1 Evidence Cards\n### C1 + C2 — 两次构建\n- **Evidence Available**: 日志记录首次九秒且未命中缓存，第二次五秒且命中。\n- **Risk**: L\n",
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

`--action revalidate` 保留磁盘原文，只复核并同步状态。仍须逐条诊断、核实高风险决定，并取得本次明确确认。无 H 时的输入如下。

```json
{"version":"<version>","confirmed":true,"verdict":"passed","high_risk_claims":[]}
```

缺诊断或证据、结论不一致、未决风险退出 5。字段错误或风险编号集合不符退出 4。未知或重复主张引用退出 9。核心核对结构及一致性，证据是否真实、足够由查证者判断。
