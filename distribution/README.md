# szw 写作套件 · 离线安装

使用 Python 3.9+ 标准库和支持目录锁、硬链接与排他改名的本地文件系统。只运行可信来源的包，SHA-256 清单用于核对完整性。

## 取得安装包

已有 ZIP 时将 `archive` 设为它的绝对路径，跳过构建。自行打包仅需在源码仓库根运行以下命令。构建器不随 ZIP 分发。

```sh
release=$(mktemp -d /tmp/szw-release.XXXXXXXX)
archive="$release/szw-1.0.0.zip"
python3 -B distribution/build.py --version 1.0.0 --output "$archive"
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
| 在指定目录建栏 | `/szw-init` | `$szw-init` |
| 查看配置 | `/szw-config show` | `$szw-config show` |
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

## 换宿主与自动交接

**自己换宿主**时，在另一个宿主打开同一专栏或文章目录，用上表中的单篇查询确认标识与状态。新宿主用自己的安装路径重新 `check`、选稿、准备，核对原件和未决项。全程可保持自动调用关闭。

**请另一个 CLI 提供候选**时，通过 `szw-config` 单独设置下表中的阶段。每组初始值都是 `tool=current`、`model=default`、`auto=false`。当前宿主沿用现有模型。选择工具或模型只记录偏好。缺项时手动处理，非法组合先修正。

| 阶段 | 配置组 | 明确执行时允许交给已授权工具的材料 |
|---|---|---|
| 查证 | `stages.research` | 选中的主张和匹配的公开出处、摘录。单核 C1 只给建议，不覆盖完整 02 |
| 写稿 | `stages.write` | 意图、所需提纲、主张和证据、已确认风格、相关原稿和返修意见。仅改 S2 时限本节所需材料 |
| 审稿 | `stages.review` | 当版全文、意图、结构、主张、证据和核对标准 |

授权保存在专栏内的 `.zero/szw-config.json`。能改这个文件的人也能改变发送目标和开关。来历不明时先通过 `szw-config show` 和 `szw-config validate` 核对，确认前不要外发。选中材料仍须检查隐私，不要在配置中放密钥。查询、准备、取消和手改重验均不调用外部工具。

仅 `claude` 和 `codex` 可开启自动调用。按下方示例先读回并核对目标，再明确开启。授权对本专栏以后明确执行该阶段的请求持续有效，可能消耗账号额度。改换工具或模型会同时关闭该阶段，其他阶段不变。选回 `current` 同时恢复 `default`。Gemini 仅供手动接续。

接收端须在可信 PATH 中且能自行登录。本版仅接受 Claude Code 2.1.332 或 Codex CLI 0.162.1 的受限模式。接收端使用专栏外的临时空目录。Codex 若仍会加载个人指引，或无法确认隔离条件，改为手动处理，不修改个人设置。

接收端只能返回含 `content` 的候选。原宿主核对证据、风险、范围和作者的决定，用准备时的原 `version` 提交。若交接失败（9），保留原稿，按提示在本地核对主张或章节，带回同范围结果，不自动重试或切换工具。版本失效（10）时重新准备、核对和确认，不能给旧结果换版本。

## 核验和升级

结束在途写作，用原包核验，再解压更高版本到新目录，用新版升级并核验。沿用原来的宿主和范围，个人安装将每处 `--project "$target"` 换成 `--user`。

```sh
next_archive="/绝对路径/szw-1.0.1.zip"
next_bundle=$(mktemp -d /tmp/szw-package.XXXXXXXX)
python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex &&
  python3 -B -m zipfile -e "$next_archive" "$next_bundle" &&
  python3 -B "$next_bundle/install.py" upgrade --project "$target" --host claude --host codex &&
  python3 -B "$next_bundle/install.py" verify --project "$target" --host claude --host codex
```

按目录独立处理。完整同版重试不写入。成功退出 0，stdout 是 JSON。部分或全部失败时查 stderr，保留成功目录，仅重试失败处。

- 9 表示包无效或冲突。核对手改、同名项和缺件，损坏的包请重新解压。安装器不接管手动副本，不覆盖同号异内容或降级。
- 11 表示锁、写入或恢复失败。若有 `.szw-install/`，停止使用该处，另存现场和当前安装。按提示核对 `old/`、`new/` 与外部改动，人工恢复完整一版，不覆盖新内容。移走现场后用对应包核验。

升级或整套移位后重开会话，按新路径重新检查、选稿和准备。

<a id="v17"></a>

## V17 · 作者自行试一次查证交接

以下仅供作者在 `/tmp` 另测。沿用已解压的 `$bundle`，复制整段到终端。它只安装、建栏、登记合成稿并放入两条模拟日志，不调用模型。示例网址只标识测试材料，不能作为真实证据。

```sh
(
  set -euC
  target=$(mktemp -d /tmp/szw-v17.XXXXXXXX)
  python3 -B "$bundle/install.py" install --project "$target" --host claude --host codex
  python3 -B "$bundle/install.py" verify --project "$target" --host claude --host codex
  cd "$target"
  cli="$target/.agents/skills/szw_core/cli.py"
  python3 -B "$cli" init "$target"
  python3 -B "$cli" check
  python3 -B "$cli" new --slug 2026-12-sample --type tech-blog --title "两次构建"
  cat > .zero/evidence/timings.md <<'LOG'
### 耗时 (2026-12-16)
- **URL**: https://example.org/build-time
- **Quote**: > 首次九秒，第二次五秒。
- **Confidence**: high
- **Used in**: `2026-12-sample` (claim C1, added 2026-12-16)

### 命中 (2026-12-16)
- **URL**: https://example.org/cache
- **Quote**: > 先未命中后命中。
- **Confidence**: medium
- **Used in**: `2026-12-sample` (claim C2, added 2026-12-16)
LOG
  printf '在 Codex 打开项目 %s\n' "$target"
)
```

在打印出的项目里打开干净的 Codex 会话，隔离无关指令、扩展、钩子与个人技能。只用宿主自己的登录，不复制凭据。先用 `$szw-help` 核对项目技能来源。以下请求逐条发送，核对上一步再继续。

1. `$szw-discuss 2026-12-sample 只比较两次构建，不能据此推断因果。01 只列两条主张，C1 第二次构建快了四秒，C2 两次运行的缓存状态不同。先给我确认。` 确认顺序、原意和摘录对应后才保存 01。
2. `$szw-config set stages.research.tool claude`，再用 `$szw-config show` 确认查证是 `claude/default` 且三项都关闭。
3. 同意发送这两条合成主张和对应摘录后，请求 `$szw-config set stages.research.auto true --expect-tool claude --expect-model default`。核对只有查证开启。
4. `$szw-research 2026-12-sample 用已授权的 Claude Code 交接一次，核对 C1 和 C2，返回候选并在本地复核。先不提交，不重试。`
5. 成功或失败后均用 `$szw-config set stages.research.auto false` 关闭。用 `$szw-progress 2026-12-sample` 核对仍为 `brief_done`。

只记录两端版本、所选模型、脱敏材料范围、实际发送次数、有效候选和本地核对结果。确认接收端未写专栏，写稿和审稿均未自动调用。版本预检不算发送。未收到真实有效候选时，保留失败原因，V17 仍待验证。
