# szw 写作套件 · 离线安装

使用 Python 3.9+ 标准库和支持目录锁、硬链接与排他改名的本地文件系统。只运行可信来源的包，SHA-256 清单用于核对完整性。

## 取得安装包

已有 ZIP 时将 `archive` 设为它的绝对路径，跳过构建。自行打包仅需在源码仓库根运行以下命令。构建器不随 ZIP 分发。

```sh
release=$(mktemp -d /tmp/szw-release.XXXXXXXX)
archive="$release/szw-1.0.1.zip"
python3 -B distribution/build.py --version 1.0.1 --output "$archive"
```

将 ZIP 解压到专栏外的空目录，保留隐藏文件和原包。已解压时直接把 `bundle` 设为含 `install.py` 的目录绝对路径。以下命令在同一终端执行。

```sh
bundle=$(mktemp -d /tmp/szw-package.XXXXXXXX)
python3 -B -m zipfile -e "$archive" "$bundle"
```

## 选择安装范围

**项目安装**适合一个专栏。示例新建临时项目。长期使用时把第一行换成 `target="/已有项目的绝对路径"`。安装不会建栏或刷新指引。已有专栏由包内核心先检查格式，旧版请保留原样，另选独立目录。

```sh
target=$(mktemp -d /tmp/szw-column.XXXXXXXX)
python3 -B "$bundle/install.py" install --project "$target" --host claude --host codex &&
  python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex
```

**个人安装**须显式选择 `--user`，写入 `$HOME` 下的对应目录。使用时另选项目根作为 `target`，不要把主目录作为项目。

```sh
python3 -B "$bundle/install.py" install --user --host claude --host codex &&
  python3 -B "$bundle/install.py" verify --user --host claude --host codex
```

每次至少选一个宿主，可删去不用的 `--host` 及其值。Claude Code 使用 `.claude/skills/`，Codex 使用 `.agents/skills/`。每处应返回 `verified`，包含十个入口、同级 `szw_core/` 和 `.szw-manifest.json`。`--host gemini` 只选择与 Codex 共享的目录，两者同选只处理一次。避免在 `.gemini/skills/` 放同名包。

## 在项目里调用

从项目根开启新会话，先在对话框请求静态帮助，核对十个入口及其实际来源。按需要逐项调用，把示例标识换成你的文章标识。已有专栏跳过建栏。

| 任务 | Claude Code | Codex |
|---|---|---|
| 离线用法 | `/szw-help` | `$szw-help` |
| 在当前目录建栏（确认题材、平台和编辑规则） | `/szw-init` | `$szw-init` |
| 查看配置 | `/szw-config show` | `$szw-config show` |
| 找近期选题角度（建文前，确认后才保存） | `/szw-research` | `$szw-research` |
| 登记文章 | `/szw-new-article 缓存能缩短构建时间吗` | `$szw-new-article 缓存能缩短构建时间吗` |
| 查询单篇 | `/szw-progress 2026-12-sample` | `$szw-progress 2026-12-sample` |
| 讨论意图 | `/szw-discuss 2026-12-sample` | `$szw-discuss 2026-12-sample` |
| 查证 | `/szw-research 2026-12-sample` | `$szw-research 2026-12-sample` |
| 确认大纲 | `/szw-outline 2026-12-sample` | `$szw-outline 2026-12-sample` |
| 写稿 | `/szw-write 2026-12-sample` | `$szw-write 2026-12-sample` |
| 审稿 | `/szw-review 2026-12-sample` | `$szw-review 2026-12-sample` |

宿主发现与调用的实测范围仅限 Claude Code 和 Codex 项目安装。个人安装仅离线核验。Gemini 客户端由作者手动接续，套件不调用或验证 Gemini。

从本次实际加载的 `SKILL.md` 绝对路径去掉文件名和技能目录，得到 `installed`。以下以项目内 Codex 为例，Claude Code 改用 `.claude`，个人安装用 `$HOME` 替换第一行的 `$target`。在专栏根或文章子目录原地运行，缺件时停止，不借用其他安装。

```sh
skill="$target/.agents/skills/szw-help/SKILL.md"
installed="${skill%/*/*}"
python3 -B "$installed/szw_core/cli.py" help
```

静态帮助无需专栏。已有专栏读取任何资料前先运行 `check`，核对 `root` 与 `format` 为预期目录和 2。检查失败立即停止，不回退外层。可从专栏根及 `articles/2026-12-sample/` 分别查询同一稿。

```sh
python3 -B "$installed/szw_core/cli.py" check &&
  python3 -B "$installed/szw_core/cli.py" progress article --slug 2026-12-sample
```

<a id="v17"></a>

## 每条指令自己选工具

例如，先在 Claude Code 执行 `/szw-discuss 2026-12-sample` 并确认保存 01。下一次可以在 Codex 打开同一专栏，直接请求 `$szw-research 2026-12-sample`。全程无需设置工具偏好、开启自动调用或测试两个工具互调。明确要求本次手动时，即使以前开过自动调用，也只在当前工具处理。

新工具从自己的安装位置重新 `check`、选稿和 `prepare`，从本地文件取回有效上下文。保存后按标识、状态、实际产物、未决项和下一步说明结果。只问进度或用法不会写入文件。十个入口的输入和输出见解压目录中的 `szw-help/references/commands-catalog.md`。

新版专栏内，套件生成的文件使用格式号 2。普通 Markdown 首行是 `<!-- szw-format: 2 -->`，文章元数据和 JSON 用 `format_version`。旧版和没有标记的文件直接用，不迁移或补写。实际遇到歧义时，工具会列出具体分歧、选项和影响供你决定。只有文件格式超出当前支持时，才会提示升级读取工具。专栏根检查、作者确认和手改保护仍然有效。

## 可选的自动交接

**请另一个 CLI 提供候选**时，通过 `szw-config` 单独设置下表中的阶段。每组初始值都是 `tool=current`、`model=default`、`auto=false`。当前宿主沿用现有模型。选择工具或模型只记录偏好。缺项时手动处理，非法组合先修正。

| 阶段 | 配置组 | 明确执行时允许交给已授权工具的材料 |
|---|---|---|
| 查证 | `stages.research` | 当前题材的名称和说明、选中的主张和匹配的公开出处、摘录。单核 C1 只给建议，不覆盖完整 02 |
| 写稿 | `stages.write` | 当前题材的名称和说明、意图、01 的承诺、读者收获和本次写稿方式、所需提纲（含读者问题、出处和图位）、主张，02 里对应的整段证据和诊断（含出处位置、日期、核验状态、反证和作者对冲突的决定）、已确认风格（含建栏样稿习惯的来源名和日期）、相关现稿和返修意见。仅改 S2 时限本节所需材料。局部修改的导入稿不发保留的节 |
| 审稿 | `stages.review` | 当前题材的名称和说明、当版全文、意图、结构（含读者问题、出处和图位）、主张，02 里对应的整段证据和诊断（含出处位置、日期、核验状态、反证和作者对冲突的决定）和核对标准。局部修改的导入稿不发保留的节 |

授权保存在专栏内的 `.zero/szw-config.json`。能改这个文件的人也能改变发送目标和开关。来历不明时先通过 `szw-config show` 和 `szw-config validate` 核对，确认前不要外发。选中材料仍须检查隐私，不要在配置中放密钥。查询、准备、取消和手改重验均不调用外部工具。以前已开启写稿或审稿的，升级后第一次交接前会先说明 02 的诊断整段发送，03 的读者问题、出处和图位也会发送，写稿另发 01 的承诺、读者收获和本次方式，不同意就手动进行。

仅 `claude` 和 `codex` 可开启自动调用。先通过 `szw-config` 读回并核对目标，再明确开启。授权对本专栏以后明确执行该阶段的请求持续有效，可能消耗账号额度。改换配置中的工具或模型会同时关闭该阶段，其他阶段不变。选回 `current` 同时恢复 `default`。Gemini 仅供手动接续。

接收端须在可信 PATH 中且能自行登录。本版仅接受 Claude Code 2.1.332 或 Codex CLI 0.162.1 的受限模式。接收端使用专栏外的临时空目录。Codex 若仍会加载个人指引，或无法确认隔离条件，改为手动处理，不修改个人设置。

接收端只能返回含 `content` 的候选。原宿主核对证据、风险、范围和作者的决定，用准备时的原 `version` 提交。若交接失败（9），保留原稿，按提示在本地核对主张或章节，带回同范围结果，不自动重试或切换工具。版本失效（10）时重新准备、核对和确认，不能给旧结果换版本。

## 核验和升级

结束在途写作，用原包核验，再解压更高版本到新目录，用新版升级并核验。沿用原来的宿主和范围，个人安装将每处 `--project "$target"` 换成 `--user`。

```sh
next_archive="/绝对路径/szw-1.0.2.zip"
next_bundle=$(mktemp -d /tmp/szw-package.XXXXXXXX)
python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex &&
  python3 -B -m zipfile -e "$next_archive" "$next_bundle" &&
  python3 -B "$next_bundle/install.py" upgrade --project "$target" --host claude --host codex &&
  python3 -B "$next_bundle/install.py" verify --project "$target" --host claude --host codex
```

升级只在新旧两版的运行文件清单相同时可用。清单不同（例如新版增加了参考文件）时 `upgrade` 和 `verify` 以 9 失败，旧安装原样保留，需另装到新项目目录。起稿和润色这一批新增了 `drafting.py`、`polish.py` 和 `szw-write` 的两份参考文件，此前的安装须另装。

按目录独立处理。完整同版重试不写入。成功退出 0，stdout 是 JSON。部分或全部失败时查 stderr，保留成功目录，仅重试失败处。

- 9 表示包无效或冲突。核对手改、同名项和缺件，损坏的包请重新解压。安装器不接管手动副本，不覆盖同号异内容或降级。
- 11 表示锁、写入或恢复失败。若有 `.szw-install/`，停止使用该处，另存现场和当前安装。按提示核对 `old/`、`new/` 与外部改动，人工恢复完整一版，不覆盖新内容。移走现场后用对应包核验。

升级或整套移位后重开会话，按新路径重新检查、选稿和准备。
