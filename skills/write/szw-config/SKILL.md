---
name: szw-config
description: Inspect, validate, set, or reset writing settings for the current column. Use when checking defaults or adjusting language, target platforms, style capture, or workflow preferences.
---

# szw-config

## 何时使用（When to use）

查看专栏配置、读取单项、检查取值或缺失项、设置或重置一个字段。写前向作者说明实际影响和变更范围，已有明确请求时直接采用。

## 何时不用（When not to use）

建栏或刷新写作指引用 `/szw-init`。查命令用 `/szw-help`，查询文章用 `/szw-progress`。仅调整一篇新文章的平台时给建文命令传 `--platforms`，保留专栏默认值。

## 读取专栏前

保持调用者工作目录。`$installed` 是本技能和同版 `szw_core/` 的共同安装目录绝对路径。先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败就地停止，不读取配置、暂停记录、索引或稿件，不回退外层。旧版须另建专栏。

成功后只用核心对返回的 `root` 生成的过滤结果。不要自行打开配置文件或本机设置。停用字段不能查看、取值、启用或重置，不在对话或错误中回显旧键或私有路径。改动其他字段时保留原数据。

## 只读查看

```sh
python3 -B "$installed/szw_core/cli.py" config show
python3 -B "$installed/szw_core/cli.py" config get default_platforms
python3 -B "$installed/szw_core/cli.py" config validate
```

- `config` 和 `config show` 返回过滤后的配置对象。`get` 接受点分路径，返回 `path` 和 `value`，可取整组，如 `style_capture`。
- `validate` 检查已有的已知字段。有效时返回 `valid: true` 及 `missing` 数组。缺项不补写。无效时根据 stderr 提醒作者核对原件。
- 查具体取值、默认值和生效范围时参照[字段说明](references/config-schema.md)。工具偏好不授权外发文章，查证和审稿留在当前宿主。风格候选须由作者明确确认才可用于写稿。

## 设置或恢复单项默认值

以下为独立示例，仅执行作者要求的操作。使用完整字段名，字符串和含空格的值要安全传参。写自定义字段前明确告知该字段没有内置行为，核对拼写和意图。不要存储密钥或机器路径。

```sh
python3 -B "$installed/szw_core/cli.py" config set default_platforms blog,wechat,x
python3 -B "$installed/szw_core/cli.py" config set style_capture.enabled false
python3 -B "$installed/szw_core/cli.py" config reset style_capture.enabled
```

`set` 或 `reset` 成功返回 `path`、`value`、`changed` 和 `custom`。如 `changed` 为 `false`，原值相同，没有写入。若需列出旧值，先取该项，不能从提交结果推测。`reset` 只接受同版模板定义的叶字段，恢复模板默认值。

## 错误处理

退出 0 时 stdout 为 JSON。失败仅看 stderr，报告目标、原因和下一步。先检查根和未恢复现场，再核对参数、解析配置。写入前校验修改后的完整可见配置。已知字段值损坏时可按作者要求重置该项，其他错误也须排除才能保存。

| 退出码 | 处理 |
|---|---|
| 1 | 未建栏或旧版。进入新版专栏或另选独立目录。 |
| 2 | 参数、字段路径或操作不适用，含停用项、取值不存在或无默认值可重置。核对字段说明。 |
| 3 | 已知字段类型、范围或取值无效。核对提示中的字段。 |
| 4 | 配置无法解析。核对 UTF-8、JSON 对象和重复键，保护原件。 |
| 9 | 格式、文件类型、路径或安装异常。停止并核对目标。 |
| 10 | 替换文件前发现原件变化。保留外部编辑，核对后再试。 |
| 11 | 锁、写入、原件复核或恢复异常。停止写入，先用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查。 |

普通失败会尝试回滚。中断时保留现场，若 `pending` 为真，核实操作与路径、`conflicts` 为空并取得作者同意后才用 `recover --apply`。有冲突时保留原件、记录和外部改动。恢复后重新检查配置。
