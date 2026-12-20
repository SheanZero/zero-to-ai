# 专栏基础模板

[建栏命令](../SKILL.md)从安装目录读取固定模板。表内目标都相对于专栏根目录，已有原稿和个人笔记保留原位。

| 模板 | 目标 | 用途 |
|---|---|---|
| [COLUMN.md](./COLUMN.md) | `COLUMN.md` | 定位、读者和文章类型 |
| [EDITORIAL_CONTEXT.md](./EDITORIAL_CONTEXT.md) | `EDITORIAL_CONTEXT.md` | 写作原则、术语和风格 |
| [ROADMAP.md](./ROADMAP.md) | `ROADMAP.md` | 当前和备选选题 |
| [.gitignore](./.gitignore) | `.gitignore` | 排除本机设置和写入现场，保留原有规则 |
| [STATE.md](./STATE.md) | `.zero/STATE.md` | 进行中和最近完成的文章索引 |
| [szw-config.json](./szw-config.json) | `.zero/szw-config.json` | 语言、平台、流程偏好和分阶段授权 |
| [adrs/](./adrs/) | `editorial-adr/` | 作者采纳的示例编辑决定 |

新建其他编辑决定时可参考 [ADR.md](./ADR.md)。[双指引规则](./guides.md)适用于 [CLAUDE.md](./CLAUDE.md) 和 [AGENTS.md](./AGENTS.md)。生成摘要保存到 `.zero/guides.json`。`.zero/FORMAT` 单独写入 `2` 和一个 LF。两张文章表初始为空。

## 定位字段

查证、写稿与审稿独立设置。三个阶段初始均为 `{"tool":"current","model":"default","auto":false}`。建栏只接受这一组安全默认值。建栏后按[阶段与授权](../../szw-config/references/config-schema.md#阶段与授权)单独配置。

`--profile` 接受 JSON 对象。专栏名由 `--name` 指定，日期自动填写。除编辑决定外，各字段用单行纯文本，不传控制字符、尖括号或受管标记。未提供的字段采用以下初始值，展示给作者确认后再创建。

| 字段 | 初始值 |
|---|---|
| `vision` | 围绕实际问题，解释技术选择及其依据。 |
| `positioning` | 从具体场景切入，说明变化、原因和可执行的下一步。 |
| `payoff` | 读完后能判断建议是否适合自己的工作。 |
| `primary`、`secondary`、`avoid` | 技术实践者、对主题感兴趣的读者、待定 |
| `mix` | 根据选题，在行业分析、程序员建议、产品分析和技术文章间安排篇幅。 |
| `questions` | 按读者反馈调整选题范围。 |
| `principles` | 区分事实、解释与建议，明确指出不确定之处。 |
| `terms` | 术语首次出现时给出定义，已有定义见 glossary/。 |
| `in_scope`、`out_of_scope` | 与专栏定位相关的实践和判断、与读者问题无关的内容 |
| `evidence` | 给出可核对的证据、适用范围和反例，写明读者可以采取的行动。 |
| `style` | 用具体例子解释判断，保留作者确认的表达习惯。 |
| `active`、`backlog` | 暂无已排期选题。暂无备选题。 |
| `writing_lang` | `zh`，也支持 `en` 和 `mixed` |
| `decisions` | 默认为空数组。可选 `"0001"`、`"0002"`、`"0003"`，仅采纳已确认的编号。 |

## 初始目录

```text
published/
articles/{quick,archived}/
editorial-adr/
glossary/
inbox/{pending,done}/
series/
summaries/
.zero/{evidence,audits,writing-history}/
```
