# 专栏配置字段

新版专栏根下的 `.zero/szw-config.json` 是 UTF-8 JSON 对象。键名不能重复，数字必须有限。读取前按[入口说明](../SKILL.md)执行 `check`。首读检查只验证格式标志和文件类型，值校验由 `config` 完成。`version` 字段不能替代 `.zero/FORMAT`。

## 默认值与生效范围

默认值来自同级安装包的 [szw-config.json](../../szw-init/templates/szw-config.json)。`init --profile` 可在建栏时指定 `writing_lang`。下表各组均为对象，表内数字范围含两端。`config validate` 只校验已有的已知字段，另列缺失的模板叶字段。

| 路径 | 模板默认值 | 类型和用途 |
|---|---|---|
| `version` | `"1.1"` | 字符串，记录配置版本。 |
| `writing_lang` | `zh` | `zh`、`en` 或 `mixed`。阶段准备返回 `context.writing_lang`，缺省为 `zh`。 |
| `default_platforms` | `["blog","wechat"]` | `blog`、`wechat`、`x`、`xhs` 的非空无重复数组。建文未指定平台时取此项，缺项用模板。 |
| `model_profile` | `balanced` | `quality`、`balanced`、`budget` 或 `inherit`。保存偏好，核心不切换模型。 |
| `hooks.pre_tool_use`、`hooks.post_tool_use`、`hooks.stop` | 均为 `true` | 布尔，保存偏好，修改不会安装或执行钩子。 |
| `subagents.evidence_researcher`、`subagents.claim_diagnoser`、`subagents.skeptical_reviewer` | 均为 `codex` | 各选 `claude`、`codex` 或 `gemini`。仅存偏好，不能自动转交。 |
| `limits.review_revision_max`、`limits.diagnose_revision_max` | 均为 `2` | 整数 1–5，记录修订次数偏好。 |
| `limits.quick_word_limit` | `800` | 整数 200–3000，短文入口在规划中。 |
| `style_capture.enabled` | `true` | 布尔。关闭后跳过审稿快照比较和候选追加，保留已确认偏好。 |
| `style_capture.diff_threshold_pct` | `5` | 整数 0–100。审稿准备将当前稿和最新快照按相同范围比较，无变化或差异百分比低于阈值时给出跳过提示。 |
| `style_capture.merge_after_n_reviews` | `10` | 整数 1–100，保留设置，不自动合并。 |
| `style_capture.min_pattern_frequency` | `3` | 整数 1–50，保留设置，不按频次采纳或删除候选。 |
| `gates.block_draft_on_missing_brief`、`gates.block_publish_on_missing_review` | 均为 `true` | 布尔，不能解除阶段前置或启用交付。 |
| `gates.auto_archive_grill_failed` | `false` | 布尔，不能代替作者的弃稿确认。 |

查证和审稿默认在当前宿主执行，准备结果的 `context.execution` 为 `current_host`。未经明确授权不转交材料。写稿只采用 `.zero/style-profile.md` 中 `Stable Patterns（作者已确认）` 的内容，`Recent Edits（待确认）` 里的观察仅供讨论。

## 取值与写入

- CLI 接受 `config get 路径`、`config set 路径 值`、`config reset 路径`。路径以点分隔非空字段名，不要传文件路径。已知组可整组查看，只能逐项修改。取缺失字段返回 2。
- 平台用英文逗号分隔。布尔值接受 `true/false`、`yes/no`、`on/off`、`1/0`，不区分大小写。整数使用十进制。已知字符串按传入值处理。
- 未停用的自定义字段允许 `set`，先尝试按 JSON 取值，普通文本可直接传入。自定义项没有模板默认值，不能 `reset`。自定义项不赋予调用权限。
- 修改时保留其余字段，包括已停用且不会出现在查询或阶段上下文中的历史数据。写入使用 UTF-8、两空格缩进和末尾换行。原值相同则不写。不得拿过滤后的 `show` 输出覆盖源文件。
- 若变更模板字段，同步核对 `szw_core/column.py` 的校验、`actions.py` 的设置与重置、`reading.py` 和 `sidecars.py` 的消费逻辑。
