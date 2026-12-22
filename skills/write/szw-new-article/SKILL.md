---
name: szw-new-article
description: Create and register one article in a writing column. Use when starting a new article, turning a pending note into an article, or linking a new article to an existing series.
---

# szw-new-article

## 何时使用（When to use）

作者要开一篇新稿，或明确希望把一条待处理素材转文、把新稿关联到已有系列。可同时指定素材和系列。

## 何时不用（When not to use）

尚未建栏用 `/szw-init`，查看已有稿件用 `/szw-progress`。只想推敲选题时请 `/szw-discuss` 独立追问，不创建文章。批量导入、灵感收集和系列创建、管理仍在规划中。

## 读取专栏前

从宿主本次加载的 `SKILL.md` 绝对路径去掉末尾 `/szw-new-article/SKILL.md`，得到 `$installed`。保持调用者工作目录，每次调用都代入该路径。缺少同级 `szw_core/` 或所需模板时停止，不借用其他安装。

读取或写入专栏前，先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 必须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败（退出码非 0）就停下，不读专栏资料，不回退外层，不就地建栏，告诉作者需要先建栏并指向 `szw-init`。旧版或嵌套目录另选独立目录。

核心按需核对文件格式。旧版或无标记的输入直接使用，不因版本追问、补标或迁移。高于 2 时提示升级工具。有歧义或不确定时只暂停相关步骤，结构化列出目标、分歧、选项和后果，等作者答复后继续。

通过后只在返回的 `root` 内操作。配置仅用核心过滤后的结果，不直接打开配置或本机设置。采用作者本次明确的选择，不依赖历史会话。只要建议或取消时不写文件。

## 确认建文信息

1. **文章标识**。从主题建议 `YYYY-MM-topic`，如 `2026-12-morning-walk`。确认 `slug` 后使用。年月可省略，只允许小写英文字母、数字和连字符，首字符不能是连字符，保留名为 `quick` 和 `archived`。`--title` 是非空单行标题，省略时从 `slug` 去掉年月前缀并按词推断。
2. **题材**。运行 `python3 -B "$installed/szw_core/cli.py" config get article_types` 读本专栏清单，按 `label` 和 `note` 请作者确认，`--type` 传对应的 `key`。专栏只有一个题材时可省略 `--type`。清单里没有合适的题材时先用 `szw-config` 整体替换清单，不要传未登记的键。
3. **目标平台**。可选 `blog`、`wechat`、`x`、`xhs`，至少一项，不重复。需要核对默认值时运行 `python3 -B "$installed/szw_core/cli.py" config get default_platforms`。省略 `--platforms` 由核心读取配置，缺项时采用模板的 `blog,wechat`。取值报错时先核对 `config validate`，不要将配置损坏当作缺项。
4. **可选关联**。只按作者指定的来源操作。`--from-inbox idea` 指 `inbox/pending/idea.md`，说明原件成功后将移到 `inbox/done/idea.md`。`--series engineering` 需要已有的 `series/engineering/INDEX.md`。两者都传单个名称，不含目录、盘符或路径跳转，素材名省略 `.md`。不扫描其他笔记或跟随素材中的路径。

## 建文和登记

将作者确认的值交给 `new`。以下示例分别展示普通建文和带关联的建文。每篇只运行一次对应命令。

```sh
python3 -B "$installed/szw_core/cli.py" new --slug 2026-12-morning-walk --type essay --title "清晨那条街"
```

```sh
python3 -B "$installed/szw_core/cli.py" new --slug 2026-12-sample --type essay \
  --title "雨后的河堤" --platforms blog,wechat --from-inbox idea --series engineering
```

核心按[文章契约](references/article-md-schema.md)和[正文模板](templates/ARTICLE.md)建立 `articles/<slug>/ARTICLE.md`，前置区含 `format_version: 2`。在 `.zero/STATE.md` 增加活动行，按需登记系列。三项完成后才在同一次可恢复写入中移动素材，`done` 保留原字节。不得手动先移件、删除素材、覆盖同名文件或重复追加系列。

退出 0 时 stdout 为 JSON。核对 `slug`、`title`、`type`、`target_platforms`、`created_at`、`linked_series`、`linked_inbox`、`status`、`article` 和 `next_action`。报告创建位置、实际关联、原件去向和待讨论的事项。下次讨论从 `prepare discuss` 取得文章类型、平台和 `article.source_material`。初态为 `created`，建议 `/szw-discuss` 并带实际 `slug`，不自动继续。

## 失败和恢复

失败时 stdout 为空，按 stderr 说明原因和目标。先核对专栏根与中断记录，再看参数、重名、平台、素材、系列和索引。最后复核原件并提交。

| 退出码 | 处理 |
|---|---|
| 1 | 未建栏或缺专栏标志。进入新版目录，或另建专栏。 |
| 2 | 活动、归档目录或索引已占用该 `slug`。先核对既有登记。 |
| 3 | `slug` 非法，或读取配置时发现题材清单或其他配置值无效。 |
| 4 | `--type` 缺少或未在本专栏登记（stderr 列出可用键），或所用配置无法解析。 |
| 5 | 平台为空、未知或重复。 |
| 6 | 待处理素材缺失、非文件或不可读。核对指定的 `pending` 原件。 |
| 7 | 既有系列索引缺失、非文件或不可读。核对系列名。 |
| 8 | 专栏索引缺失、不可读或表结构损坏。用 `progress validate` 定位问题。 |
| 9 | 参数、安装、格式、路径、编码、目标或跨文件冲突。检查同名 `done`、已用来源及重复系列行。 |
| 10 | 发布写入或移动前发现内容改变。保留外部改动，重新核对后再试。 |
| 11 | 锁、写入、移动或恢复失败。保留原件和记录，先只读检查。 |

普通失败会尝试整体回滚。中断时用 `python3 -B "$installed/szw_core/cli.py" recover` 检查。核实 `pending`、`action`、`paths`，有冲突就停止，确认 `conflicts` 为空且作者同意后才用 `recover --apply`。未提交则撤销，已提交仅清理。重新检查文章、系列和两端素材，已成功的请求不重做。
