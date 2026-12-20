# 03-outline.md 与大纲请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 让每节能回查主张

01 的 `## Supporting Claims` 按列表顺序定义 C 编号。以本次 `artifacts.claims` 为准。在 02 已查证的 `artifacts.research_claims` 里选出本篇使用的主张。允许引用子集，说明哪些暂时搁置及原因。

```md
## §1 Thesis Map
### Main Thesis
评估构建速度时要记录缓存状态。
### Supporting
#### S1 · C1
日志记录了两次耗时，能证实差值。
#### S2 · C2
缓存状态变了，比较前要控制这一条件。
### Counter
读者可能把差值全部归功于缓存。两条记录没有排除其他变量。

## §2 Section Slices
### §1. 计时差能说明什么
- **Core claim**：C1
- **Evidence**：02 C1 的两条计时记录。
- **Reader payoff**：能解释四秒差值的来源。
- **Action**：用同一单位记录两次结果。
- **Counterargument**：单次结果会波动，应保留原始记录。
- **Acceptance criteria**：写出两次用时。区分观测值与推断。

### §2. 怎样复测
- **Core claim**：C1 + C2
- **Evidence**：02 C1 与 C2 对应的缓存命中记录。
- **Reader payoff**：能判断两次运行是否可比。
- **Action**：固定项目和环境，分组记录缓存状态。
- **Counterargument**：还可能受并行任务影响，复测应保持条件一致。
- **Acceptance criteria**：注明缓存状态。列出一项待控制的变量。

## §3 Decision Log
把复测并入对照节，避免重复计时数据。
```

- 三级标题 `### §2. 怎样复测` 定义 S2。用正整数、半角句点、空格和非空标题。禁止重复编号。顺序变化时保留原节号。论点图中的四级标题 `#### S2 · C2` 不定义章节。
- 每节恰好一行 `- **Core claim**：C1 + C2`。编号后不要加说明。可把编号写在紧接的两空格缩进行。
- 普通提交和手改重验都会核对论点图四级标题和每节 `Core claim` 引用的全部 C 编号。即使只出现在论点图中，每个主张也必须在 01 存在、在 02 有证据。同一组合内不可重复。
- 一级和二级标题结束当前节，同级三级标题也结束。围栏代码、缩进代码、引用中的示例不计入结构。封闭所有代码围栏。
- `artifacts.outline` 按 S 编号给出 `title` 和 `claims`。具体证据、反方、行动与完成标准仍从 `artifacts.files.outline` 原文取得。

## 标准输入

`commit outline` 接收一个 JSON 对象。用本次准备的 `version` 替换占位。示例展示最小结构，实际 `content` 用经作者确认的完整 Markdown。

```json
{
  "version": "<version>",
  "content": "## §2 Section Slices\n### §1. 计时\n- **Core claim**：C1\n### §2. 对照\n- **Core claim**：C1 + C2\n",
  "verdict": "passed",
  "confirmed": true
}
```

有手改时两端使用 `--action revalidate`，对照原文重新确认，提交下列对象。

```json
{"version":"<version>","verdict":"passed","confirmed":true}
```

正文若列 `- **Verdict**: passed`，须与请求一致。缺结论或枚举非法退出 4。`weak_section_unresolved`、未解决的 `SOURCE_NEEDED` 或论点图、分节引用的主张缺少 02 证据时退出 5。02–04 正文里的 `SOURCE_NEEDED` 即使紧邻中英文或改变大小写也会阻止保存。章节结构、未知引用或缺确认等问题退出 9。核心不会替作者判断弱节或填写完成标准。
