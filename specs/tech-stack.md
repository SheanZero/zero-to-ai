# 写作 Skills 套件 · 技术栈

本章描述目标架构。现有仓库仍按单个 Skill 放置脚本，部分解析和状态更新逻辑有多个副本。共享核心、整套安装和三种宿主的实际验收均在[待办清单](../TODO.md)中，尚未交付。

## 架构决策

| 层次 | 选型 | 责任 |
|---|---|---|
| 作者入口 | `skills/write/szw-*/SKILL.md`、中文说明、英文命令与字段 | 理解自然语言、解释下一步、收集决策。保留明确命令和已有入口 |
| 宿主与模型 | Claude Code、Codex、Gemini CLI | 在同一专栏目录工作。每个阶段可指定偏好的工具和模型，模型负责内容判断 |
| 共享核心 | Python 3 标准库，整套安装 | 定位专栏、校验参数、读写文件、检查前置条件、推进状态、处理失败 |
| 阶段接口 | 保留现有脚本入口，沿用 `prepare-<verb>.py` 与 `finalize-<verb>.py` | 准备阶段提供上下文，提交阶段接收结构化结果。兼容已有参数和退出码 |
| 存储 | UTF-8 Markdown、受约束的 frontmatter、JSON | 正文与审稿意见可直接编辑，配置可校验，阶段间以本地文件交接 |
| 辅助与测试 | Shell、`unittest`、`tempfile`、仓库校验脚本 | Shell 仅保留必要的引导工作，业务规则由 Python 实现。测试使用临时专栏 |

## 代码如何组织

建议在仓库内采用以下布局。带「拟建」的目录及名称供实现时审阅，给作者安装的是同一版本的整套 Skills 和核心。

```text
skills/
  basic/                         维护工具，不随写作套件分发
  workflow/roadmap-dev/          路线图开发管理，仅供项目贡献者使用
  write/
    szw_core/                    共享 Python 包（拟建，无 SKILL.md）
    szw-<verb>/
      SKILL.md                   触发、适用边界、对话与停止条件
      scripts/                   兼容命令行入口，调用共享核心
      templates/                 可独立修改的产物模板
      references/                字段规范、题材示例和格式要求
      evals/trigger-evals.json   需要测试触发边界时使用
reference/
  fetch.py、sources.json         受版本管理的获取脚本与固定来源清单
  skills/                        本地参考资料，每棵开发工作树独立持有，Git 忽略
specs/adr/                       项目决策索引、有效决定及归档
tests/                           跨阶段回归与专栏样例（拟建）
```

[路线图开发流程](../skills/workflow/roadmap-dev/SKILL.md)使用 Git 工作树、结构化访谈与独立子代理，在 `specs/YYYY-MM-DD-feature-name/` 中保留计划、需求和验收记录。项目级的选择进入[决策索引](adr/README.md)。这些开发工具、记录及参考源码都不进入写作套件，作者无需安装它们。

将专栏定位、表格解析、文章标识校验、状态转换和写入恢复各自集中维护。现有脚本逐个迁入，每迁一个入口就用同一份输入对照旧行为。访谈明确改变的行为单列新预期，例如旧版允许仅凭选题稿直接起草，新版要求先完成查证并确认大纲。

共享核心从安装位置解析，专栏从作者工作目录定位。避免把两者都绑定到当前目录，也不把开发机上的绝对路径写入发行包。安装器先在隔离目录检查整套版本、冲突和入口可用性，升级失败时沿用原版本。

## 三种宿主如何协作

以下是项目级发现路径的候选，供安装实现和测试使用。路径来自各宿主的官方文档，不能据此认定套件已在本机验证通过。

| 宿主 | 项目级 Skills 发现目录 | 本套件的适配重点 |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/` | 保留既有 `szw-*` 调用，项目指引只更新套件维护的区块 |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/` | 从专栏及其文章子目录验证入口发现和核心加载 |
| [Gemini CLI](https://geminicli.com/docs/cli/skills/) | `.gemini/skills/` 或 `.agents/skills/` | 与 Codex 共用目录时只注册一次，避免出现同名的不同版本 |

**默认手动交接。** 例如 Claude Code 整理选题，作者打开 Gemini CLI 进行查证，再用 Codex 审稿。各工具读取同一篇文章的状态、已确认结论、对应阶段文件、未解决事项和下一步。换工具时无需复制对话，也可以由同一工具连续完成各阶段。

**按阶段配置。** `.zero/szw-config.json` 表达工具偏好、模型偏好和是否启用自动调用。具体字段在 W07 先定义再实现。偏好不授予执行权限。自动调用默认关闭，开启后仅向选定工具提供对应阶段需要的材料。工具不可用、调用失败或结果未通过校验时，保留当前阶段，给出手动接续方法。配置和样例中不存密钥。

**可离线工作。** 有本地资料时，记录出处和核验范围。没有依据的外部事实标记为未核验，不生成虚构的检索记录。联网、子代理和特定宿主的钩子均不承担唯一的发布检查。

## 专栏文件与状态

套件源码和作者的专栏分开存放。新文章、短评和导入稿件都要先找到已初始化的专栏。找不到时提示建栏，不能在任意工作目录自动散落文章文件。

| 位置（相对专栏根目录） | 约定 |
|---|---|
| `COLUMN.md`、`EDITORIAL_CONTEXT.md`、`ROADMAP.md` | 专栏定位、可修改的编辑规则、作者的选题计划。此处的选题计划与套件开发路线图分开 |
| `articles/<slug>/ARTICLE.md` | 单篇标识、题材、目标平台、状态与变更日志。保留已有标识，扩展当前偏技术的题材选项 |
| `articles/<slug>/01-brief.md` 至 `05-review.md` | 依次保存选题、查证、大纲、草稿和审稿。查证通过 `C1…Cn` 对应主张，草稿与审稿通过 `S1…Sn` 对应章节 |
| `.zero/STATE.md` | 多篇文章索引。进行中和最近完成分表，下一步命令携带目标 `slug`。索引与单篇状态冲突时先报告差异 |
| `.zero/.continue-here`、`.zero/writing-history/<slug>/` | 暂停前的阶段、未决问题和草稿快照。多篇暂停时按文章区分，避免覆盖 |
| `.zero/style-profile.md`、`.zero/evidence/`、`glossary/`、`editorial-adr/` | 本专栏的风格候选与已确认偏好、可复核证据、术语和编辑决策记录 |
| `inbox/pending/`、`inbox/done/`、`series/<name>/INDEX.md` | 灵感转为文章并登记成功后再移入已处理目录。系列索引记录计划和进度 |
| `published/<slug>/`、`published/quick/<slug>/` | 按选择生成 `blog.md`、`wechat.md`、`x.md`、`xhs.md`。短评与长文分开存放 |
| `articles/<slug>/RETRO.md`、`.zero/audits/`、`summaries/` | 单篇复盘、专栏审计和周期汇总 |

沿用[蓝图](../study/fan.md)的 11 个状态。下列是目标流程，历史文档里例外放行的路径在对应阶段一并修订。

```text
created → brief_done → research_done → outline_done → draft_done
draft_done → review_failed → draft_done → 重新审稿
draft_done → review_passed → published → completed
可暂停的进行中状态 → paused → 暂停前的状态
放弃进行中的文章 → archived
```

- `brief_done` 和 `outline_done` 分别要求作者确认表达意图和大纲。个人随笔的查证记录可以说明没有需要核验的外部事实。导入稿件必须补齐同样的前置材料。
- `review_passed` 只表示当前版本通过审稿。打包还要求作者确认同一版本。建议记录稿件内容的哈希值，在审稿、终稿确认和打包时比对，改稿后原批准失效。查证冲突不能靠换工具或修改配置绕过。
- `published` 表示所选平台稿已全部在本地就绪。只有正常打包后才能进入 `completed`。弃稿进入 `archived`，保留原文，不能计为正常完结。
- 短评走单独的轻量流程，仍要求初始化、如实标注事实和由作者决定交稿。避免把长文改名为短评来跳过未解决的审稿问题。

## 读写与失败处理

1. **准备。** 只读定位专栏和文章，校验所需产物，向宿主返回 JSON 上下文。显式指定的文章优先。没有明确目标时，先看当前文章目录和暂停记录，仍有多个候选则请作者选择。
2. **判断。** 宿主组织对话、核验材料和生成正文。作者决定单独记录。缺少确认时可以保存候选，不推进已确认状态。
3. **提交。** 核心复核前置状态、输入版本和必要确认。先准备新文件，再替换目标文件。涉及多文件时保留恢复信息，遇到失败恢复或明确报告待恢复项。单个文件的原子替换无法保证整组文件同时成功。
4. **复核。** 检查文章、索引、阶段产物和下一步一致。另一工具已改动同一稿件时拒绝用旧结果覆盖。重复提交不能重复登记文章或累计同一次风格修改。

现有[文章字段](../skills/write/szw-new-article/references/article-md-schema.md)、[进度表](../skills/write/szw-progress/references/state-schema.md)、[配置](../skills/write/szw-config/references/config-schema.md)和[风格档案](../skills/write/szw-review/references/style-profile-schema.md)是迁移起点。变更字段时同步模板、读写脚本、相关 `references/*-schema.md` 和蓝图。保留各脚本已有退出码的意义，新增失败条件要写入对应说明和测试。

## 验证约定

每个改动的 Skill 都要运行仓库校验。以 `szw-outline` 为例，若存在触发样例则一并检查。

```bash
skill_dir=skills/write/szw-outline
python3 skills/basic/update-skills/scripts/quick_validate_skill.py "$skill_dir"
if test -f "$skill_dir/evals/trigger-evals.json"
then
    python3 skills/basic/update-skills/scripts/validate_trigger_evals.py "$skill_dir/evals/trigger-evals.json"
fi
```

- 脚本测试由 `tempfile` 在 `/tmp` 下创建一次性专栏。断言退出码、约定的标准输出、生成的 Markdown、状态变化及失败时应保持不变的文件。禁止在本仓库或作者真实专栏运行写作流程。
- 对话测试记录作者原话、已知资料、应追问内容和必须停下的位置。对照分析文章与个人随笔，避免把所有题材套进同一份问题清单。
- 宿主验收分别记录实际版本、发现方式、调用结果和交接结果。模拟调用可验证参数与失败处理，真实工具没有运行时明确记为未验证。
