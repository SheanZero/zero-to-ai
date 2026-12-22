# 宿主对照

流程对各宿主相同，下表只列做法不同之处。Skill 源码在 `skills/workflow/roadmap-dev/`。各宿主的安装目录用未入库的相对软链接指向它，只放在主工作区。进入工作树后，参考文件和脚本从该树自己的 `skills/workflow/roadmap-dev/` 读取。

| 事项 | Claude Code | Codex |
|---|---|---|
| 安装位置与调用 | `.claude/skills/roadmap-dev`，`/roadmap-dev` | `.agents/skills/roadmap-dev`，`$roadmap-dev` |
| 分支 | `claude/YYYY-MM-DD-<编号>-<功能名>` | `codex/YYYY-MM-DD-<编号>-<功能名>` |
| 工作树路径 | 主工作区下的 `.claude/worktrees/<name>` | `$HOME/.codex/worktrees/<name>/<repo>` |
| 进入工作树 | 复制参考副本后调用 `EnterWorktree`，传 `path` | 建树后立即调用 `create_attachment`，传 `attachment_type=worktree` 和检出目录的绝对路径 |
| 结构化提问 | `AskUserQuestion`，同步返回，一次最多 4 问 | 当前可用的结构化提问工具，异步时等实际回复 |
| 访谈 Skill | `grill-me`，由插件提供时带命名空间，如 `grill-me:grill-me` | `grill-me` |
| 子代理 | `Agent` 工具启动的全新代理 | 宿主的子代理工具 |

`<name>` 取分支名去掉宿主前缀后的部分，如 `2026-12-22-r06-column-init`。`$tree` 用绝对路径赋值。续做历史批次时沿用它原来的分支和路径，不迁移。

缺少安装链接时在主工作区根目录重建，把 `.claude` 换成本宿主的目录。新开的会话才能发现它。

```bash
mkdir -p .claude/skills && ln -s ../../skills/workflow/roadmap-dev .claude/skills/roadmap-dev
```

## Claude Code

- **建树。** 只用 SKILL.md 里的 `git worktree add -b "$branch" "$tree" "$base"`，基线才是选定的 SHA。`EnterWorktree` 传 `name` 或给 `Agent` 加 `isolation: "worktree"` 会另建分支和目录，基线可能取落后于本地的远端默认分支。主工作区的 `.gitignore` 已忽略 `.claude/worktrees/`。
- **进入和续做。** 会话从主工作区开始。新批次在复制参考副本后用 `EnterWorktree` 的 `path` 进入目标树，再运行核验。续做时先按 `git worktree list --porcelain` 找到原树，同样用 `path` 进入。
- **子代理。** 访谈前查证和文档审阅用全新上下文的代理，选不带 `Edit`、`Write` 的类型。验收要建临时目录跑测试，只读类型（如 `Plan`）做不了，用 `general-purpose`，提示词限定只写 `/tmp`，协调者比对验收前后的改动摘要。`fork` 继承当前对话，不算独立上下文。分批委派的开发和修复用 `general-purpose`。`Agent` 的 `model` 传访谈选定的值，可选 `haiku`、`sonnet`、`opus`、`fable`，不传则沿用当前模型。给建议时按批次的难度说明理由：机械同步、文档和夹具用 `sonnet`，跨模块契约和状态逻辑用 `opus` 或沿用当前模型。每个提示词都给出工作树的绝对路径和可写范围，让全部子代理在同一棵树上工作。
