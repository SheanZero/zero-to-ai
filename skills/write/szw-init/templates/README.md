# 专栏基础模板

[建栏命令](../SKILL.md)从安装目录读取固定模板。表内目标都相对于专栏根目录，已有原稿和个人笔记保留原位。

| 模板 | 目标 | 用途 |
|---|---|---|
| [COLUMN.md](./COLUMN.md) | `COLUMN.md` | 定位、读者、题材和默认平台 |
| [EDITORIAL_CONTEXT.md](./EDITORIAL_CONTEXT.md) | `EDITORIAL_CONTEXT.md` | 按条编号的写作原则、术语、范围、论证、风格和语言规则 |
| [ROADMAP.md](./ROADMAP.md) | `ROADMAP.md` | 当前和备选选题 |
| [.gitignore](./.gitignore) | `.gitignore` | 排除本机设置和写入现场，保留原有规则 |
| [STATE.md](./STATE.md) | `.zero/STATE.md` | 进行中和最近完成的文章索引 |
| [szw-config.json](./szw-config.json) | `.zero/szw-config.json` | 语言、平台、题材、流程偏好和分阶段授权 |
| [adrs/](./adrs/) | `editorial-adr/` | 作者采纳的示例编辑决定 |

有接受的样稿习惯时，同一次写入另建 `.zero/style-profile.md`。新建其他编辑决定时可参考 [ADR.md](./ADR.md)。[双指引规则](./guides.md)适用于 [CLAUDE.md](./CLAUDE.md) 和 [AGENTS.md](./AGENTS.md)。生成摘要保存到 `.zero/guides.json`。`.zero/FORMAT` 单独写入 `2` 和一个 LF。两张文章表初始为空。

## 受管文件版本

`check` 先确认专栏边界。仅在最近的 `.zero/FORMAT` 严格为 `2` 加 LF 且标志和配置都是独立普通文件时，才读取专栏内的输入。随后各命令按需核对文件版本。

- 专栏资料、索引、示例决定、01–05、证据、预研记录、风格档案、写稿快照、查证快照和历史索引采用 Markdown。核心在首行写入 `<!-- szw-format: 2 -->` 和 LF。读取时也接受 CRLF。[双指引](./guides.md)和 `.gitignore` 在新增内容开头分别用同一注释和 `# szw-format: 2`，保留作者前缀。
- [文章元数据](../../szw-new-article/references/article-md-schema.md)在前置区用 `format_version: 2`。`.zero/szw-config.json` 和 `.zero/guides.json` 在顶层用整数 `format_version`。版本由核心维护，不放入 `--profile` 或阶段 `content`。
- 旧版和无标记输入直接使用，不因版本追问、补标或迁移。只有实际生成或改写的输出才用当前格式。单节替换、指引局部刷新和手改重验都保留范围外原字节。原始素材移件不改内容。
- 版本号必须为正整数。文件版本高于 2 时停止并提示升级工具。格式声明重复、错位或无效时退出 9，保留原件。若有歧义或不确定之处，按[接续规则](../../szw-help/references/commands-catalog.md#跨工具接续)提问。版本号不替代作者确认或 `prepare` 与 `guides` 返回的操作 `version`。

## 定位字段

查证、写稿与审稿独立设置。三个阶段初始均为 `{"tool":"current","model":"default","auto":false}`。建栏只接受这一组安全默认值。建栏后按[阶段与授权](../../szw-config/references/config-schema.md#阶段与授权)单独配置。

`--profile` 接受 JSON 对象。专栏名由 `--name` 指定，日期自动填写。`article_types` 必填，其余字段可省略。文字字段用非空单行纯文本，不传控制字符、尖括号或受管标记，全角空格和不换行空格也会被拒绝。未知字段退出 9，目标目录不写入。

### 题材和平台

| 字段 | 内容 |
|---|---|
| `article_types` | 必填。1 到 12 项的数组，每项含 `key`、`label`、`note`，写法见[题材示例](../references/article-types.md)。没有默认题材 |
| `platforms` | 可选。`blog`、`wechat`、`x`、`xhs` 的非空无重复数组，写入配置 `default_platforms`。省略时为 `["blog","wechat"]` |

`COLUMN.md` 展示建栏时确认的题材和平台，后续以配置为准。

### 单行文字字段

未提供的字段采用以下初始值，展示给作者确认后再创建。

| 字段 | 初始值 |
|---|---|
| `vision` | 围绕读者关心的真实问题，给出有依据的说明。 |
| `positioning` | 从具体情境切入，说明发生了什么、原因是什么，以及对读者意味着什么。 |
| `payoff` | 读完后能结合自己的情况作出判断。 |
| `primary` | 对专栏主题感兴趣的读者 |
| `secondary` | 刚接触这一主题的读者 |
| `avoid` | 待定 |
| `mix` | 根据选题，在已登记的题材间安排篇幅。 |
| `questions` | 按读者反馈调整选题范围。 |
| `active` | 暂无已排期选题。 |
| `backlog` | 暂无备选题。 |
| `writing_lang` | `zh`，也支持 `en` 和 `mixed` |

`mix` 可按作者口述填写，访谈不主动询问各题材占比。

### 编辑规则字段

七个规则字段各是非空单行文字的数组，一项一条，渲染成 `EDITORIAL_CONTEXT.md` 第 3 到 9 章的顶层条目，引用写作 `§N.M`。省略时用下列默认条目。空数组、空项、多行项、非字符串项、尖括号占位或受管标记都退出 9。

| 字段 | 章节 | 默认条目（依次编号） |
|---|---|---|
| `principles` | §3 Editorial Principles | 区分事实、解释与建议。／明确指出不确定之处，不把推测写成结论。 |
| `terms` | §4 Canonical Terms | 术语首次出现时给出定义，已有定义见 glossary/。 |
| `in_scope` | §5 In Scope | 与专栏定位相关的主题。 |
| `out_of_scope` | §6 Out of Scope | 与读者问题无关的内容。 |
| `evidence` | §7 Argument Standards | 给出可核对的依据，写明适用范围。／有反例或例外时一并说明。 |
| `style` | §8 Style Guide | 用具体例子解释判断。／保留作者确认的表达习惯。 |
| `language` | §9 Language | 随 `writing_lang` 变化，见下表 |

| `writing_lang` | 语言章节默认条目 |
|---|---|
| `zh` | 正文使用中文，外文名称首次出现时附中文说明。／使用中文标点，引语保留原文。 |
| `en` | 正文使用英文，其他语言的名称首次出现时附英文说明。／使用英文标点，引语保留原文。 |
| `mixed` | 术语首次出现时写全称并附另一种语言的说法，之后保持同一写法。／中文与英文、数字之间留一个空格。／标点跟随所在句子的正文语言。／引语保留原文，需要时另附译文。 |

`style` 只放作者口述的写作规则。从样稿提取的习惯不写在这里。

### 示例决定和样稿习惯

| 字段 | 内容 |
|---|---|
| `decisions` | 默认为空数组。可选 `"0001"`、`"0002"`、`"0003"`，仅采纳已确认的编号 |
| `decision_refs` | 可选对象，键为已选的决定编号，值为不重复的 `§N.M` 列表，如 `{"0002": ["§3.1"]}`。引用的条目必须存在 |
| `style_patterns` | 可选数组，每项含 `category`（`vocab`、`sentence`、`rhythm`、`punctuation`、`anti-pattern`）、`pattern`、`source`。来源是名称不是路径。空数组等同省略。见[样稿方法](../references/sample-style.md) |

示例决定默认引用如下。自定义规则删减了相应条目时，用 `decision_refs` 改指，否则建栏退出 9。

| 决定 | 默认引用 |
|---|---|
| `0001` 不堆砌未经解读的数据 | §3.1、§7.1 |
| `0002` 推荐与评价必须帮助读者作决定 | §3.2、§7.1 |
| `0003` 不靠制造焦虑吸引读者 | §3.2、§7.2 |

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

`.zero/scouting/` 存放[近期选题预研记录](../../szw-research/references/scouting.md)，建栏时不创建，首次保存记录时才建立。

更新 `02-research.md` 时，核心把旧 02 的正文存为 `.zero/writing-history/<slug>/research-NN-<时间>.md`。它不进写稿快照的索引和编号，`.gitignore` 不排除，随专栏一起进入 Git，因为旧证据没有别的副本。
