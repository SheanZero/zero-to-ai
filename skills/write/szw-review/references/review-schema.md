# 05-review.md 与审稿请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 写一份能指导返修的报告

按严重程度列问题。技术事实用 `fact`，推论用 `claim`，反方回应、越界和明确的编辑要求可用 `counterargument`、`boundary`、`style`。类别表达本稿的问题，不替作者推断长期偏好。

```md
## §1 Phase 1 — Skeptical Review
### HIGH issues
#### I1 · HIGH · `claim` · `S2 第三段`
原句“缓存命中省了四秒”把伴随现象写成了因果。
02 的 C1 和 C2 只证明耗时不同、缓存状态不同。并行任务是另一种解释。
建议改为“第二次命中缓存，用时五秒。原因仍需复测。”

## §2 Phase 2 — Style Capture
最近快照只覆盖 S2，本次无明显手改。

## §3 Notes
- **Verdict**: review_failed
```

- 返修只读取有效 05 中二级标题以 `§1 Phase 1` 开头的正文作为 `context.feedback`，并使用解析出的 `artifacts.issues`。建议只写一个这样的区域。候选偏好不要写入这里。
- 问题标题必须是四级，四项用中点 `·` 分隔。编号唯一，级别用 `HIGH`、`MEDIUM` 或 `LOW`，类别和位置各用反引号包住。
- 位置用当前 `artifacts.draft` 中一个真实的 S 编号，可加空格和段落说明。全篇问题用 `overall`。跨两节的局部问题拆开写，不能把两个节号塞进同一位置。
- HIGH 表示关键事实不实、核心推论无法成立或突破明确边界。MEDIUM 表示影响理解或说服力。LOW 用于局部清晰度。标注能复核的证据和修正后的可验收结果。没有问题时说明核对结论，不编造占位问题。
- 第二部分可标出快照范围、差异比例或跳过原因。快照指最近一次写稿提交留下的那一份，由 `context.comparison` 给出。待确认偏好只交[候选数组](style-profile-schema.md)。正文若写 `Verdict` 必须与 JSON 一致。

## 交接与本地复核

手动执行时跳过本节。仅在作者另行授权自动调用时遵守[交接前检查](../../szw-config/references/config-schema.md#交接前检查)。不能确定目标、材料公开性或隔离条件时留在本地。

[按请求执行整篇审稿](../SKILL.md#执行整篇审稿)时，`handoff review --slug <slug>` 的标准输入仅为 `{"version":"<version>"}`。不接受 `--section`。外部只给 `{"content":"…"}`，正文须有且只有一个非空的 `## §1 Phase 1` 部分。问题位置须在当版正文内。回答夹带其他字段、含 HIGH 又在正文声明通过，均退出 9。

原宿主独立核对结论，按本地快照处理风格观察。外部不能提交 `verdict`、`style_candidates`、确认或状态。即使候选结构有效，也不能凭它批准终稿。

局部修改的导入稿有节没有送审时，结果另带 `local_sections`，问题只能定位到送审的节或 `overall`。候选的结论不覆盖没有送审的节，补审后才能定结论。

## 标准输入

`commit review` 接收一个 JSON 对象。用本次 `prepare review` 的 `version` 替换占位。退回示例假设 04 中已有 S2，且写了未经证实的因果断言。

```json
{
  "version": "<version>",
  "content": "## §1 Phase 1 — Skeptical Review\n### HIGH issues\n#### I1 · HIGH · `claim` · `S2`\n两次观测不足以证明缓存节省了四秒。请只陈述时间差和缓存状态。\n",
  "verdict": "review_failed"
}
```

复审通过时使用当前正文对应的新版本。

```json
{
  "version": "<version>",
  "content": "## §1 Phase 1 — Skeptical Review\nS2 已保留时间差并说明尚不能确定原因。无待解决的问题。\n",
  "verdict": "review_passed"
}
```

两端指定 `--action revalidate` 时，核对并确认当前磁盘报告，不传正文或风格候选。示例只适用于原文结论为退回的情况。

```json
{"version":"<version>","confirmed":true,"verdict":"review_failed"}
```

`review_failed` 可不含 HIGH，例如一组 MEDIUM 问题合起来影响主旨。保留理由。`review_passed` 与任何 HIGH 互斥，冲突退出 5。结论值非法退出 4。重复编号、未知节号、歧义定位及直接重验未更新的过期报告退出 9。

返修推荐取报告中第一个带具体节号的 HIGH。若所有 HIGH 都指向 `overall`，按全文处理。返修完成后以当前 04 重新审读，旧 05 只可参考。
