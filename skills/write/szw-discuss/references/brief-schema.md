# 01-brief.md 与讨论请求

`prepare` 返回的阶段稿和提交的 `content` 只含 Markdown 正文。核心负责写入[文件格式版本](../../szw-init/templates/README.md#受管文件版本)。提交时另传本次准备的 `version`。

`commit discuss` 的标准输入是一个 UTF-8 JSON 对象。示例中的 `version` 占位须换成本次 `prepare discuss` 的原值。`content` 由对话整理为完整 Markdown，核心不会根据零散字段代写正文。

## 普通提交

```json
{
  "version": "<version>",
  "confirmed": true,
  "content": "## Thesis\n评估构建速度时要记录缓存状态。\n\n## Supporting Claims\n- 第二次构建快了四秒。\n- 两次运行的缓存状态不同。\n",
  "alignment_check": {"conflicts": []},
  "target_platforms": ["blog"]
}
```

- 必须有 `version`、非空 `content` 及作者已明确确认意图的 `confirmed: true`。字符串不能替代布尔值。
- 按实际比对结果填写 `alignment_check.conflicts` 字符串数组。缺省为空，非空拒写。适用决定、原则及处理结论另写入正文。
- 只在作者确认更改平台时传 `target_platforms`。使用 `blog`、`wechat`、`x`、`xhs` 的非空无重复列表。
- 核心只从唯一的 `## Supporting Claims` 下取顶格非空项目，按出现顺序生成 `artifacts.claims` 中的 C1、C2 等。用 `- ` 开头，续行缩进。不要手填编号。移动项目后重核所有下游引用。
- 普通提交和手改重验都要求恰好一个 `## Thesis`，标题下须有非空正文。缺少、重复或正文仅有空白时退出 9。围栏代码、缩进代码和引用中的标题不计数。
- 普通提交按主旨回填标准 `ARTICLE.md` 中素材区之前的同名段落。素材原话不改。01 是后续写作依据。

## 编辑时补足的内容

示例只展示结构。实际保存前，请把下列内容一并编入 `content`。

| 标题 | 内容 |
|---|---|
| `## Thesis` | 一句话核心判断，明确适用条件 |
| `## Reader Payoff` | 读者画像、误解、判断变化和具体行动 |
| `## Supporting Claims` | 每项一条可核对的主张 |
| `## Counterargument` | 最有力的反驳及可能回应 |
| `## Evidence Needed` | 所需记录、来源、时间和可验证的问题 |
| `## Out of Scope` | 明确排除的主题、场景和推断 |
| `## Target Platforms` | 与本次平台选择一致 |
| `## 附录 A 选题问答` | `### Standard` 用 Q1 等列已核对的九问，`### Deep Refinement` 用 D1 等列实际追问。每题分列问题、作者原话、建议与最终采纳内容 |
| `## 附录 B 编辑核对` | 本次实际引用的编辑决定、原则、已解决的冲突和未决事项 |

正文中的路径和链接作原文保留。用引用块包住可能与结构标记冲突的素材。不得把推荐答案冒充作者回答。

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
