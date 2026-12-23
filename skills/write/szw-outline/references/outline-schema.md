# 03-outline.md 与大纲请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

## 让每节能回查主张和出处

01 的 `## Supporting Claims` 按列表顺序定义 C 编号。以本次 `artifacts.claims` 为准。在 02 已查证的 `artifacts.research_claims` 里选出本篇使用的主张。允许引用子集，说明哪些暂时搁置及原因。下例接着[查证报告示例](../../szw-research/references/research-schema.md#报告写法)往下写，S3 在上一轮已停用。

```md
## §1 Thesis Map
### Main Thesis
比较两次构建前，要先核对缓存状态。
### Supporting
#### S1 · C1
日志记录了两次耗时，能证实差值。
#### S2 · C1 + C2
缓存状态变了，比较前要控制这一条件。
### Counter
读者可能把差值全部归功于缓存。两条记录没有排除其他变量。

## §2 Section Slices
### §1. 计时差能说明什么
- **Reader question**：第二次构建到底快了多少？
- **Core claim**：C1
- **Source**：C1 | 项目构建日志 build.log | 第 12 行和第 48 行
- **Evidence**：转述日志里的两次用时，九秒和五秒。
- **Counterargument**：单次结果会波动，只能说明这两次的差值。
- **Reader payoff**：能说清四秒差值从哪两行记录来。
- **Action**：用同一单位记录两次结果。
- **Acceptance criteria**：写出两次用时。区分观测值与推断。

### §4. 旧版本的缓存还在不在
- **Reader question**：隔几天再构建，缓存还算数吗？
- **Core claim**：C3
- **Source**：C3 | 论坛帖子 https://forum.example.org/t/cache | 第 2 楼
- **Evidence**：帖子转引的文档原话，没有核对原文，写成「有帖子引用文档说」。
- **Counterargument**：所用版本的默认值可能不同。
- **Reader payoff**：知道先查所用版本的保留天数。

### §2. 怎样复测
- **Reader question**：两次运行怎样才算可比？
- **Core claim**：C1 + C2
- **Source**：C1 | 项目构建日志 build.log | 第 12 行和第 48 行
- **Source**：C2 | 项目构建日志 build.log | 第 12 行和第 48 行
- **Counterargument**：还可能受并行任务影响，复测应保持条件一致。
- **Reader payoff**：能判断两次运行是否可比。
- **Visual**：comparison | 命中与未命中缓存时，哪些条件相同、哪些不同
- **Acceptance criteria**：注明缓存状态。列出一项待控制的变量。

## §3 Decision Log
- 停用节号：S3，并入 S2，避免重复计时数据。
- 缓存期限一节移到复测之前，编号不变。
```

## 每节的字段

提交和手改重验都检查下表。每个字段独占一行，写成 `- **字段名**：内容`，冒号全角半角均可。除 `Core claim` 只认 `-` 外，列表符号换成 `*` 或 `+` 同样计数。

| 字段 | 行数 | 写法 |
|---|---|---|
| `Reader question` | 恰好一行 | 读者带着什么问题读这一节 |
| `Core claim` | 恰好一行 | `C1` 或 `C1 + C2`，编号后不加说明，可写在紧接的两空格缩进行 |
| `Source` | 每条出处一行，每个 C 至少一行 | 「C 编号 \| 来源 \| 位置」，见[出处](#出处) |
| `Counterargument` | 恰好一行 | 反例、例外或不适用的条件。没有时写明原因。只写「无」「未找到反例」这类没有交代原因的话，按空处理 |
| `Reader payoff` | 恰好一行 | 读完能多知道或多判断什么 |
| `Visual` | 可省，可多行 | 「结构 \| 读者要看懂什么」，见[图位](#图位) |
| `Original` | 只用于局部修改的导入稿 | 「原稿标题 \| edit」或「原稿标题 \| keep」，见[导入稿怎样用于大纲](imported-draft.md#局部修改) |

`Evidence`、`Action` 和 `Acceptance criteria` 按题材需要写，核心不检查。`Evidence` 写明原话还是转述，`Acceptance criteria` 供写稿和审稿逐项核对。

### 出处

用「 | 」（两侧各一个空格）分成三段。来源和位置照抄 02 里该主张自己那条 `Source` 的前两段，`artifacts.research_sources` 已按 C 编号列好。只忽略连续空白的差异。写成别的主张的出处、编号不在本节的 `Core claim` 里，都会被拒绝。位置不写本机路径。02 的诊断没有 `Source` 时，先用 `/szw-research <slug>` 更新 02。

### 图位

| 结构 | 适合 |
|---|---|
| `infographic` | 一组数据或要点的概览 |
| `scene` | 一个具体场景或经历 |
| `flowchart` | 步骤和分支 |
| `comparison` | 两种以上情况的对照 |
| `framework` | 组成部分和关系 |
| `timeline` | 时间先后 |

不需要图就不写这一行。风格、配色、标签和尺寸留到制图时再定。

## 节号和结构

- 三级标题 `### §2. 怎样复测` 定义 S2。用正整数、半角句点、空格和非空标题。禁止重复编号。编号从第一次展示给作者起就固定，草稿还没保存时也一样。顺序变化时保留原节号，读者看到的次序以位置为准。论点图中的四级标题 `#### S2 · C2` 不定义章节。
- 停用的节号记在 `## §3 Decision Log`，写作「停用节号：S3，并入 S2」。新增的节从曾用过的最大号之后取。核心不检查这一条。
- 普通提交和手改重验都会核对论点图四级标题和每节 `Core claim` 引用的全部 C 编号。即使只出现在论点图中，每个主张也必须在 01 存在、在 02 有证据。同一组合内不可重复。
- 一级和二级标题结束当前节，同级三级标题也结束。围栏代码、缩进代码、引用中的示例不计入结构。封闭所有代码围栏。
- `artifacts.outline` 按 S 编号给出 `title`、`claims`、`question`、`sources`、`counter`、`payoff`、`visuals`、`original` 和 `part`。`sources` 每条含 `claim`、`name`、`place`，并附 02 里的 `event`、`published`、`checked` 和 `state`。缺的字段为空值。证据说明、行动与完成标准仍从 `artifacts.files.outline` 原文取得。

## 标准输入

`commit outline` 接收一个 JSON 对象。用本次准备的 `version` 替换占位。示例展示最小结构，实际 `content` 用经作者确认的完整 Markdown。

```json
{
  "version": "<version>",
  "content": "## §2 Section Slices\n### §1. 计时\n- **Reader question**：第二次快了多少？\n- **Core claim**：C1\n- **Source**：C1 | 项目构建日志 build.log | 第 12 行和第 48 行\n- **Counterargument**：只有两次记录。\n- **Reader payoff**：知道差值从哪来。\n",
  "verdict": "passed",
  "confirmed": true
}
```

有手改时两端使用 `--action revalidate`，对照原文重新确认，提交下列对象。

```json
{"version":"<version>","verdict":"passed","confirmed":true}
```

正文若列 `- **Verdict**: passed`，须与请求一致。

| 退出码 | 与 03 有关的原因 |
|---|---|
| 4 | 缺 `verdict` 或取值无效，`content` 为空 |
| 5 | `weak_section_unresolved`，未解决的 `SOURCE_NEEDED`，引用的主张缺少 02 证据，02 的诊断没有可用的 `Source` |
| 9 | 章节结构、未知引用、缺确认，字段缺少、重复、为空或写法不对，`Source` 与 02 对不上，`Original` 与原稿标题对不上 |

02–04 正文里的 `SOURCE_NEEDED` 即使紧邻中英文或改变大小写也会阻止保存。核心不会替作者判断弱节或填写字段。

升级前确认的 03 没有这些字段。还没有 04 时，写稿的准备、提交和交接会退出 9，进度的下一步指向 `/szw-outline <slug>`。补齐并确认后即可起稿，不需要 `--rerun`。已有 04 的旧稿照常使用。
