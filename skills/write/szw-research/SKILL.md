---
name: szw-research
description: Check article claims against evidence and explain remaining risks. Use when verifying a source in place, preparing research after discussion, or revisiting evidence before outlining or revising a draft.
---

# szw-research

## 何时使用（When to use）

核对具体材料，或用 `/szw-research <slug>` 给已确认的简报补证、复核风险并整理 02。写到一半发现证据不稳，也可回到这一步。

## 何时不用（When not to use）

没有有效 01 或需要改变主张，用 `/szw-discuss <slug>`。已有充分查证、只想编排论证，用 `/szw-outline <slug>`。

## 留在当前宿主

只核对作者给出的一条材料时，就地说明它支持什么、不能说明什么。无需专栏时不读取专栏，也不写报告。涉及专栏先按下节检查。

查证在当前宿主完成。工具偏好即便指向 Codex 也不构成授权。不自动转交稿件，不代调其他模型、命令行代理或子代理。无法处理时说明缺哪条记录，给出可手动接续的核对步骤和需要带回的结果。不要把未核对的来源写成已验证。

## 只读准备

保持调用者工作目录，`$installed` 是本技能和同版 `szw_core` 的共同安装目录绝对路径。先运行 `python3 -B "$installed/szw_core/cli.py" check`。最近的 `.zero/FORMAT` 须为 `2` 加 LF，标志和 `.zero/szw-config.json` 均须为独立普通文件。失败立即停止，不读配置、暂停记录、索引或稿件，不回退外层。旧版另建专栏。

只使用返回的 `root` 内经核心检查的专栏材料。不读本机设置，不跟随稿件里的路径。将 `$slug` 设为指定的文章标识。未指定时，准备命令省去 `--slug "$slug"`，依次按当前文章目录、唯一有效暂停记录、唯一候选定位。无效目标不改选，多稿有歧义时列出标题、状态、标识与下一步，等作者选择。暂停稿先恢复，恢复入口尚在规划。

```sh
python3 -B "$installed/szw_core/cli.py" prepare research --slug "$slug"
```

核对 `slug`、`article`、`status`，保留 `version`。先报告 `changed` 的文件及新旧摘要、`stale` 和 `artifacts.errors`。过期稿只能对照。显式重做时在准备和提交两端都加 `--rerun`。准备、只看建议或取消都不写文件。

核对本次 `stage`、`action`、`section` 和 `rerun`。换专栏、换工具接续或改变操作范围，都要重新检查和准备，依据新上下文核实内容。仅通过核心更新阶段稿、`ARTICLE.md` 和 `.zero/STATE.md`。

## 核对主张

1. 以 `artifacts.files.discuss` 和 `artifacts.claims` 为准，按 C 编号核对命题、反方和所需证据。重做时从现行 01 开始，不能沿用旧编号的结论。
2. 核对 `context.execution=current_host`、专栏的 `context.editorial_context` 和 `context.decisions`。查看 `article.source_material` 和 `context.evidence` 的相关条目。复用前检查出处、时间、适用范围及上下文。
3. 每条主张分清事实、解释、观点、预测或建议。写出证据要求、实有材料、反证、可信度、风险和更稳妥的措辞。按[查证报告](references/research-schema.md)编排，适合跨稿复用的来源可附[证据库追加项](references/evidence-bank.md)。
4. 对高风险项最多补查两轮，每轮仅复核相关主张。仍有风险时逐条展示原话、证据局限和改写方案。作者可明确接受所列风险，回讨论调整主张，或暂缓提交。无证据不能靠接受风险放行。

例如两条日志只证明第二次快四秒、缓存状态不同。要断言“缓存节省四秒”，还需控制并行任务等条件后复测。给作者的手动接续提示可列出待复测条件、所需日志字段和对应的主张编号。

## 保存 `articles/<slug>/02-research.md`

把本次 `version`、完整 Markdown `content`、`verdict`、`high_risk_claims` 等组为一个 JSON 对象。只有明确接受全部剩余高风险时才传 `user_decision=accept`。以准备返回的 `slug` 提交，JSON 走标准输入。

```sh
python3 -B "$installed/szw_core/cli.py" commit research --slug "$slug"
```

- 作者要保留手改时，两端均用 `--action revalidate`，去掉 `--rerun`。按这次准备的 02 原文重核证据、风险和接受范围，取得作者明确确认。回传原 `version` 和 `confirmed: true`，保留结论、风险编号与必要的接受决定。省去 `content` 和 `evidence_bank_writes`。
- 按返回的 `slug`、`written`、`status`、`high_risk_claims`、`stale` 和 `next_action` 汇报。02 实质变化进入 `research_done`，已有 03–05 留存并过期。通常下一步是 `/szw-outline <slug>`。相同提交不重复追加证据，不自动进入下阶段。

## 出错时

退出 0 时从 stdout 取 JSON。失败仅在 stderr 提示。先检查专栏和未恢复现场，再核对输入、版本和当前写入条件。1 未建栏或旧版，3 索引或配置值异常，4 请求或配置格式错误，5 缺证、风险未获接受或结论冲突，9 定位、结构、确认或状态冲突。按提示核实后再操作。

10 表示版本缺失、过期或范围不符。重新准备，刷新上下文、比对差异，重新取得本次所需的确认，不给旧结果补版本。11 表示锁、写入或恢复异常。停止写入，用 `python3 -B "$installed/szw_core/cli.py" recover` 只读检查。有冲突保留现场，仅在核实无冲突并获同意后加 `--apply` 显式恢复。
