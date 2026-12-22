# 专栏指引模板

[CLAUDE.md](./CLAUDE.md) 供 Claude Code 读取，[AGENTS.md](./AGENTS.md) 同时供 Codex 和 Antigravity 读取。Antigravity 由作者手动使用，套件不自动调用它，也未实测它触发技能的写法。建栏和刷新只处理这两份文件，不为其他宿主另建指引。首次生成时把 `<column_name>` 替换为专栏名。描述文章路径和命令用法的 `<slug>` 保留原样。

## 受管区

首次生成时，核心在追加部分前写一行 `<!-- szw-format: 2 -->`，保留文件原有前缀。旧版或无文件标记的指引直接使用，刷新已有区块时不改区外版本行。两份指引共用七个区块标识。每个开始标记只能对应一个同名的结束标记。

```markdown
<!-- szw-init:auto-start [section: red-lines, version: 2.0] -->
## 4. 原件保护

保留作者的原稿和编辑决定。
<!-- szw-init:auto-end [section: red-lines] -->
```

| 区块 | 内容 |
|---|---|
| `project-role` | 专栏的用途 |
| `directory-layout` | 写作资料和目录 |
| `core-abstractions` | 文章、索引和长期资料的关系 |
| `red-lines` | 作者原件、阶段授权和外发边界 |
| `skill-routing` | 宿主对话入口。Claude Code 用 `/szw-help`，Codex 用 `$szw-help`。`AGENTS.md` 在此注明 Antigravity 手动使用 |
| `style-prefs` | 语言、术语和风格依据 |
| `startup-check` | 选稿、只读准备、按授权交接、原宿主复核和恢复 |

## 维护约定

- 保持区块标识稳定，改名会造成旧块待删除和新块待添加。区块中的 `version: 2.0` 标识模板版本，独立于文件格式与预览凭据。判断手改要比较原生成内容的摘要。
- 未标记内容属于作者。刷新时保留原有位置、空白和换行，不重建整个文件。
- 遇到重复、嵌套、错配、缺失或无法识别的标记即停止。移除废弃块、替换手改块前按[确认流程](../SKILL.md)逐块征得同意。

## 预览和生成摘要

`guides` 的版本绑定实际专栏根目录的摘要、两份原始指引、`.zero/guides.json`、完整模板、选区、候选字节和需要逐块同意的标识。即使只操作一份指引，也先检查另一份的标记。

- `changes` 中的 `key` 采用 `CLAUDE.md:red-lines` 形式。`selected` 表明该块是否在本次选区内。`action` 为 `keep`、`add`、`update`、`edited` 或 `remove`。选中的 `edited` 和 `remove` 都列入 `required`。
- `.zero/guides.json` 的顶层 `format_version` 为整数 2，其余键用相同区块标识记录上次生成区块的 SHA-256 小写十六进制值。计算从开始标记首字节至结束标记末字节，包含内部换行，排除末尾行分隔符。值为 `null` 表示已确认删除，重复选择该项无需再次删除。
- 已有原文没有标记时只在末尾新增所选区块。已有标记时按原位置替换，结束标记后的换行保留。只更新已写入区块的摘要。缺少摘要时，任何覆盖现有差异的操作都需要逐块确认。
