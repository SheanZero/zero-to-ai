# 01-brief.md 与讨论请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

`commit discuss` 的标准输入是一个 UTF-8 JSON 对象。示例中的 `version` 占位须换成本次 `prepare discuss` 的原值。`content` 由对话整理为完整 Markdown，核心不会根据零散字段代写正文。

## 普通提交

```json
{
  "version": "<version>",
  "confirmed": true,
  "content": "## Thesis\n评估构建速度时要记录缓存状态。\n\n## Reader Payoff\n读者看到构建变快时，会先核对缓存状态，再判断原因。\n\n## Promise\n开头说明两次运行差在哪里，读完能照着做一次可比较的记录。\n\n## Supporting Claims\n- 第二次构建快了四秒。\n- 两次运行的缓存状态不同。\n\n## Evidence Needed\n- 两次构建的原始日志，含用时和缓存状态。\n\n## Out of Scope\n不比较不同构建工具的速度。\n",
  "alignment_check": {"conflicts": []},
  "target_platforms": ["blog"]
}
```

- 必须有 `version`、非空 `content` 及作者已明确确认意图的 `confirmed: true`。字符串不能替代布尔值。
- 按实际比对结果填写 `alignment_check.conflicts` 字符串数组。缺省为空，非空拒写。适用决定、原则及处理结论另写入正文。
- 只在作者确认更改平台时传 `target_platforms`。使用 `blog`、`wechat`、`x`、`xhs` 的非空无重复列表。
- 核心只从唯一的 `## Supporting Claims` 下取顶格非空项目，按出现顺序生成 `artifacts.claims` 中的 C1、C2 等。用 `- ` 开头，续行缩进。不要手填编号。移动项目后重核所有下游引用。
- 普通提交和手改重验都要求恰好一个 `## Thesis`，标题下须有非空正文。缺少、重复或正文仅有空白时退出 9。围栏代码、缩进代码和引用中的标题不计数。
- `## Reader Payoff`、`## Promise`、`## Evidence Needed` 和 `## Out of Scope` 也各要有恰好一个，缺少、重复或没有内容时退出 9 并指出是哪一节。只写「无」「没有」「暂无」「待定」「待补」「none」「n/a」「TODO」「TBD」都按空处理，加上括号写成「（无）」也一样。确实没有内容时写明原因，例如「无，本文只写个人感受」。
- 核心只查有没有写，内容是否成立由作者确认。旧 01 缺少这几节时不影响查证等后续准备，再次提交或重验 01 时才要求补齐。
- 普通提交按主旨回填标准 `ARTICLE.md` 中素材区之前的同名段落。素材原话不改。01 是后续写作依据。

## 各节写什么

示例只展示结构。实际保存前，请把下列内容一并编入 `content`。必填的六节缺一不可，其余按实际情况写。

| 标题 | 是否必填 | 内容 |
|---|---|---|
| `## Thesis` | 必填 | 一句话核心判断，明确适用条件 |
| `## Reader Payoff` | 必填 | 读者是谁，有什么误解，读完会改变哪个判断或采取什么行动 |
| `## Promise` | 必填 | 标题和开头要兑现的承诺，不超出现有材料或计划取得的证据 |
| `## Supporting Claims` | 必填 | 每项一条可核对的主张 |
| `## Evidence Needed` | 必填 | 还要查的记录、来源、时间和可验证的问题 |
| `## Out of Scope` | 必填 | 明确排除的主题、场景和推断，含这次没选的写法 |
| `## Counterargument` | 建议 | 最有力的反驳及可能回应 |
| `## Target Platforms` | 建议 | 与本次平台选择一致 |
| `## 附录 A 选题问答` | 建议 | `### Standard` 用 Q1 等列已核对的九问，`### Deep Refinement` 用 D1 等列实际追问。每题分列问题、作者原话、建议与最终采纳内容 |
| `## 附录 B 编辑核对` | 用过预研时必填，其余建议 | 本次实际引用的编辑决定、原则、已解决的冲突和未决事项，以及用到的预研记录名和截止日 |

正文中的路径和链接作原文保留。用引用块包住可能与结构标记冲突的素材。不得把推荐答案冒充作者回答。

## 改起草方式或范围

只用于导入稿的普通提交。作者确认要改后，在普通提交的请求里加上 `approach` 和 `edit_scope`，其余字段照旧。

| 要改什么 | 加上的字段 |
|---|---|
| 改为保留原有立场或从零起草，原来的范围随之删去 | `"approach": "keep_stance"` |
| 改为局部修改 | `"approach": "partial_edit", "edit_scope": ["沿堤走"]` |
| 仍是局部修改，只换范围 | `"edit_scope": ["回程"]` |
| 改为局部修改，原稿没有标题，以整篇为范围 | `"approach": "partial_edit", "edit_scope": "whole"` |

- 三种方式和标题的写法与导入时相同，见[点名修改范围](../../szw-new-article/references/draft-import.md#点名修改范围)。标题按原件核对，每个须恰好出现一次。
- 01 正文不变也可以只改这两项。把本次准备返回的 `artifacts.files.discuss` 原样交回 `content`，01 文件不重写。
- 范围外看到的问题只提醒一次，不推荐扩大范围，也不把它列成要作者选的项。作者主动提出要改时，才按改范围处理。
- 改了任何一项，状态都回到 `brief_done`，已有的 02–05 保留原文并标为过期，要从查证起逐个重验或重做。提交前先告诉作者。
- 交回的值与现值相同时没有变化，不记录方式变更。
- `original_source`、`original_sha256` 和 `00-original.md` 始终不变。
- `approach` 取值错误，或 `edit_scope` 为空、重复、含换行时退出 4。标题对不上原件、方式与范围不配套、文章不是导入稿时退出 9。
- 手改重验、弃稿和其他阶段都不接受这两项。

## 手改重验与弃稿

两种操作各自重新准备，不能复用普通提交的版本，也不加 `--rerun`。下面两例分别是独立请求。

`prepare discuss --action revalidate` 核对磁盘 01，作者确认保留后交 `commit discuss --action revalidate`。只更新元数据及索引，不重写原文或回填 Thesis。

```json
{"version":"<version>","confirmed":true,"alignment_check":{"conflicts":[]}}
```

`prepare discuss --action abort` 后取得针对这次归档的明确授权，交 `abort discuss`。`reason` 是非空可打印单行，写入归档文章日志。归档位置已占用时拒绝覆盖。

```json
{"version":"<version>","confirmed":true,"reason":"与另一篇选题重复"}
```
