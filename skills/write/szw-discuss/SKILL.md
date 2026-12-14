---
name: szw-discuss
description: Stress-test the topic AND structure it into an article brief in one command. Three-phase workflow (1) interview-style grill (via szw-topic-grill) against the column's editorial constitution (EDITORIAL_CONTEXT + ADRs); (1.5) optional Deep Refinement loop that interviews relentlessly until the user explicitly stops — AI never self-terminates, never recommends "wrap up", and at full 8-dimension coverage still asks the user which aspects to deepen; pulls wiki suggestions when wiki.enabled; (2) structure into 01-brief.md with the grill Q&A as appendix (standard + deep). Use right after /szw-new-article when starting the article pipeline. Auto-routes to the latest active article if no slug given.
---

# szw-discuss

把"选题拷问"和"写 brief"合并成一条命令。AI 主导拷问对话；脚本管 IO + 状态推进。

## 何时使用

- 跑完 `/szw-new-article` 后准备启动流水线
- ARTICLE.md 已存在但 status 还是 `created`
- 用户主动说"开始拷问 / 写 brief / 讨论选题"

## 何时不用

- ARTICLE.md 不存在 → 先 `/szw-new-article`
- status 已是 `brief_done` → 通常去 `/szw-write`；除非用户明说要重新 discuss
- 想看流程现状 → `/szw-progress`

---

## 调用语法

| 形式 | 行为 |
|---|---|
| `/szw-discuss` | 默认：取 STATE.md last_touched 最大的 active slug；自动检测 first_round / multi_round |
| `/szw-discuss <slug>` | 指定 article |
| `/szw-discuss <slug> --rerun` | 强制 multi_round（非交互 / CI 场景）；触发 Phase 0.5 Alignment Audit |
| `/szw-discuss --abort <slug> --reason "..."` | 手动 abort（grill 失败已确认） |

底层脚本：

```bash
scripts/prepare-discuss.py [--slug <slug>] [--rerun]          # Phase 0：收集上下文 + 检测模式
scripts/finalize-discuss.py commit --slug <slug> < <json>     # Phase 3：落盘 brief + 推进 status
scripts/finalize-discuss.py abort  --slug <slug> --reason "...."  # 移到 archived/
```

---

## 执行流程（最多 6 phase）

```
Phase 0  → Phase 0.5 (multi_round only) → Phase 1 → Phase 1.5 (optional) → Phase 2 → Phase 3
```

### Phase 0：上下文收集（脚本）

```
prepare-discuss.py [--slug <slug>] [--rerun]
```

输出 JSON：
- `slug` 路由结果
- `mode` —— **v2 新增**：`"first_round"` 或 `"multi_round"`；自动检测（status / 04-draft.md 存在）或 `--rerun` 强制
- `article` 当前 frontmatter / type / thesis 占位 / source_material
- `context_paths` —— EDITORIAL_CONTEXT.md / COLUMN.md 路径（按需 Read）
- `artifact_state` —— **v2 新增**：brief / research / outline / draft 的 `{exists, path, mtime_iso, size_lines}`；multi_round 下 AI 用此清单驱动 Read + diff
- `adrs` —— 所有 ADR 的 ID + 标题 + 路径
- `wiki_suggestions` —— 当 `wiki.enabled=true` 且 `wiki.auto_suggest_in_discuss != false`，prepare 调相邻 skill `szw-wiki-suggest --json` 拉 top 12 命中页 + 关联 resources；否则为 `null`
- `warnings` —— 例如"status 已是 brief_done，重跑会覆盖" / "multi_round mode detected"；wiki 抓取失败也会追加一条

收到 JSON 后：
- 读 `context_paths.editorial_context` 的 §3 Principles + §5 Topic Boundaries（用于拷问对齐）
- 视拷问需要按需 Read 单个 ADR 文件
- 若 `wiki_suggestions` 非空：心里**先扫一遍** top 命中页（concepts / topics / connections 三类优先），让 Phase 1 的 evidence / counterargument / boundary 三类问题能引用 wiki 视角
- **若 `mode == "multi_round"`：跳到 Phase 0.5 Alignment Audit；不要直接跑 Phase 1 标准 9 问**

### Phase 0.5：Alignment Audit（multi_round 专属）

按 [`references/multi-round.md`](./references/multi-round.md) 执行：

1. **读全产物**：用 `artifact_state` 列表 Read brief / research / outline / draft 全文
2. **列差异矩阵**：5 维（thesis-shift / claims-added / claims-dropped / boundary-violation / structure-shift）逐条对照
3. **呈给用户看**：把差异矩阵简短列出来（每维一行 + 关键引文）
4. **分支决策**：
   - **divergence-driven**（≥ 2 维显著差异 或 任一 boundary-violation）→ 用 draft 锚定的追问，第一题永远问 thesis 是否要改成 draft 体现的方向；后续按差异矩阵优先级出题
   - **aspect-driven**（无显著差异）→ 列候选方向（thesis 锐度 / reader 精度 / counterargument / boundary / evidence / 平台策略 / 系列连贯性 / 自定义）让用户挑；AI 主动推荐 1-2 个并给一句话理由
5. **决定是否跑标准 9 问**：默认跳过；用户显式要求才回 Phase 1

multi_round 下每条追问都加 `phase: "deep"` 进 `grill_qa[]`，与 Phase 1.5 共享存储与渲染规则。

> 关键：04-draft.md **保留**（用户内容不能删）。multi_round commit 后 04-draft.md 会被标注 stale，但仍在硬盘上；用户可对照新 brief 决定是否手改 draft 或走 `/szw-write` 重生。

### Phase 1：标准 9 问（AI 主导对话）

参考 [`../szw-topic-grill/SKILL.md`](../szw-topic-grill/SKILL.md) 的 9 问，逐题作答。

> **multi_round 跳过**：Phase 0.5 Alignment Audit 已锁定差异方向 / 用户已挑选 aspect，**不跑标准 9 问全套**；只在用户显式要求时挑选若干题（通常用 draft 视角重答 thesis / boundary / evidence 三题）。

**每问完一题后默念三件事**：

1. 这条答复是否与某条 ADR 直接冲突？（记 `alignment_check.adrs_consulted`）
2. 这条答复是否与 EDITORIAL_CONTEXT §5 的 Out of Scope 冲突？（记 `conflicts`）
3. 是否触发 type 侧重的红线？（参考 [`references/article-type-emphasis.md`](./references/article-type-emphasis.md)）

每条 QA 落入 `grill_qa[]`，`phase: "standard"`（或省略，缺省即 standard）。

### Phase 1.5：Deep Refinement（可选；用户决定是否进入）

9 问跑完后，向用户提示：

```
✅ 标准 9 问完成。

是否进入 Deep Refinement？我会：
- 结合 9 问答案 + 当前选题 + ADR / 宪法[+ wiki 命中页] 持续追问
- 一次一题，每题给推荐答案 + 一句话理由
- 重点是质疑、加强、收边界，让 thesis 更尖锐
- 终止 100% 由你决定——我只列覆盖率事实，不替你判断"该不该停"

继续 [Y] / 直接 commit [n]?
```

用户选 N → 跳到 Phase 2。
用户选 Y → 进 Deep Refinement 循环（详细行为见 [`references/deep-refinement.md`](./references/deep-refinement.md)）。

#### 循环骨架

每轮一题：

1. **挑方向**：
   - 若用户上一轮指定了方向 → 按用户方向出题（最高优先级）
   - 否则按 `references/deep-refinement.md` 的覆盖率清单 8 维找下一个未覆盖 / 仍薄弱的维度
   - 若 8 维全覆盖 → 跳到下文"8 维全覆盖时的处理"
2. **wiki 优先**：若 `wiki_suggestions` 中有未被吸收的 top 命中页且与该方向相关，优先用 wiki 关联模板出题
3. **出题**：一次一题，附 AI 推荐答案 + 一句话理由（"我推荐 X，因为 Q5 你说 Y / wiki concepts/foo 提到 Z"）
4. **记录**：用户回答 → 追加到 `grill_qa[]`，`phase: "deep"`；若引用了 wiki page，写入该题的 `wiki_refs[]`
5. **报覆盖率（只列事实，不评判）**：一两行内列已覆盖 / 未覆盖维度；**禁止**写"建议继续 / 建议收尾 / 已具备 brief 条件"
6. **始终追问继续意向**：每题后都问"继续追问 / 收尾进 brief？" 不论覆盖率高低、回答清晰与否
7. **等用户决定**：用户说"继续"+ 方向 → 出下一题；说"收尾 / 进 brief"→ 退出循环进 Phase 2；说"abort"→ 跳到 abort 流程

#### 8 维全覆盖时的处理

**仍不能默认收尾**。AI 必须发起新问题让用户给方向：

```
[8 维全部 ✓]

8 维都覆盖到了。还想继续讨论吗？想聊哪些方面？
- 重选已覆盖维度（再挖一层）
- 提自定义方向（如「公众号 vs blog 的标题策略」「与系列其他文章的连贯性」「读者反驳脚本」）
- 收尾进 brief
```

用户给方向 → 按用户方向出下一题（**不受 8 维清单限制**，自定义方向也合法；该题仍记 `phase: "deep"`）。
用户说"收尾 / 进 brief" → 退出循环。
用户说"abort" → 跳到 abort 分支。

#### 终止策略（100% 用户驱动）

- **AI 不能自己终止**。无论覆盖率高低、回答清晰与否，每题后都问"继续追问 / 收尾进 brief？"
- 8 维全覆盖时仍要询问用户是否继续 + 想聊哪些方面，**不假设用户已满意**
- 连续 3 题模糊回答时，AI **不**主动建议收尾，而是追问"还想继续吗？想聊哪些方面？"
- 没有硬上限；唯一退出路径是用户明说"够了 / 收尾 / 进 brief / abort"
- 详细信号识别表见 [`references/deep-refinement.md`](./references/deep-refinement.md) 的"终止信号识别"节

### Escalation / Abort 判断

- **Abort** —— 任意一条直接冲突（如 ADR 0001 + 选题就是 benchmark dump），可发生在 Phase 1 或 Phase 1.5
  - 跟用户确认"建议放弃这个选题，理由：XXX"
  - 用户同意 → 调 `finalize-discuss.py abort --slug <slug> --reason "..."`
  - 用户坚持继续 → 把冲突写进 `alignment_check.conflicts`（commit 会拒绝，强制走 abort 或修选题）
- **Escalation（标准 9 问内）** —— 5 题以上用户答"不知道 / 不确定"
  - 把情况说清楚 + 列出可选项给**用户**选；AI 不替选：
    > "选题模糊到拷问难以收敛。可选：
    > (a) `/szw-capture` 把灵感入 inbox 沉淀，再开 article（abort）
    > (b) 继续走完标准 9 + Deep Refinement，brief 会标注'5+ 题模糊'
    > (c) 跳过 Deep Refinement 直接 commit 一份低成熟度 brief
    > 你选？"
  - 用户选 (a) → abort
  - 用户选 (b) → 继续；commit 时 `alignment_check.notes` 标注"5+ 题模糊"
  - 用户选 (c) → 进 Phase 2 commit；`alignment_check.notes` 标注"5+ 题模糊 + 跳过 Phase 1.5"

### Phase 2：结构化 brief（AI 整理）

按 [`references/brief-schema.md`](./references/brief-schema.md) 的 stdin JSON 字段，AI 在对话内完成结构化：

- 把拷问 Q&A 全部转成 `grill_qa` 数组（保留 q / user_answer / ai_recommendation / final / phase / wiki_refs）
  - 标准 9 问：`phase: "standard"`（或省略）
  - Deep Refinement 追问：`phase: "deep"`，引用过的 wiki page slug 写入 `wiki_refs[]`
- 提炼 thesis / reader_payoff / supporting_claims / counterargument / evidence_needed / out_of_scope（融合 standard + deep 阶段最终结论，以 deep 阶段结论优先）
- 视 article type 加权（见 [`references/article-type-emphasis.md`](./references/article-type-emphasis.md)）
- 填 `alignment_check`（adrs_consulted / principles_consulted / conflicts / notes）；deep 阶段引用过的 wiki page 在 `notes` 留一行简记

**对齐 self-check**（在 commit 前）：
- thesis 是否过模糊？industry-analysis 必须断言式
- counterargument 是否单薄？industry/product 类型必须至少 1 条尖锐反方
- evidence_needed 列表是否够具体？避免"找一些数据"这种空话

### Phase 3：落盘（脚本）

```bash
cat <<'EOF' | scripts/finalize-discuss.py commit --slug <slug>
{ ... brief json ... }
EOF
```

脚本动作：
- 渲染 `articles/<slug>/01-brief.md`（正文 + 附录 A `### Standard` + 可选 `### Deep Refinement` + 附录 B 宪法对齐）
- 改写 `articles/<slug>/ARTICLE.md`：
  - frontmatter `status: created → brief_done`
  - frontmatter `target_platforms`（若 JSON 提供新值）
  - Thesis 段落内容替换为 brief 的 thesis
  - Status Log 追加 `brief_done via /szw-discuss` 一行
- 改写 `.zero/STATE.md` Active 表该行：`status / last_touched / next` 三列

---

## 失败处理

| 退出码 | 含义 | 应对 |
|---|---|---|
| `0` | 成功 | — |
| `1` | 不在专栏目录 | 提示 cd 到容器根 |
| `2` | slug 不存在 / ARTICLE.md 缺失 | 跑 `/szw-progress` 看 active 表 |
| `3` | STATE.md 缺失 / 默认路由失败（无 active article） | `/szw-new-article` 起新文章 |
| `4` | stdin JSON 缺字段 / 解析失败 | 看错误信息，参考 brief-schema.md 补字段 |
| `5` | alignment_check.conflicts 非空 | 二选一：(a) 跟用户确认 abort；(b) 修 brief 解冲突 |
| `6` | abort 时 archived/<slug>/ 已存在 | 旧 abort 残留，需手动清理或换 slug |

---

## Gates

- **Pre-flight**：ARTICLE.md 必须存在；status 不强制（允许重 discuss，会覆盖）
- **拷问对齐 gate**：commit 时 `alignment_check.conflicts` 非空 → exit 5；强制走 abort 或修 brief
- **Stdin JSON gate**：8 个 required 字段缺一不可；grill_qa 必须非空
- **Abort gate**：archived/<slug>/ 已存在 → 拒绝（避免覆盖历史 abort）
- **回填一致性**：commit 把 thesis 同步到 ARTICLE.md（让 `/szw-resume` 不读 brief 也能看到）

---

## 完成 marker

### Commit 成功

```
✅ Committed brief for <slug>
   wrote: articles/<slug>/01-brief.md
   updated: articles/<slug>/ARTICLE.md (status → brief_done)
   updated: STATE.md (Active row → brief_done)

👉 Next: /szw-write <slug>
```

### Abort 成功

```
⚠️ Aborted <slug>
   moved: articles/<slug>/ → articles/archived/<slug>/
   reason: <reason>
   updated: STATE.md (Active → Recently Completed, archived)
```

---

## 设计原则

1. **AI 拷问 / 脚本落盘**：grill 是对话过程，脚本碰不到；commit 是确定性 IO，AI 不直接写 STATE.md
2. **拷问与宪法绑定**：每问都要对照 ADR + EDITORIAL_CONTEXT；commit 阶段 conflicts 非空 = 强制 abort
3. **brief 自带追溯**：附录 A 完整保留 grill Q&A（standard + deep 分组），附录 B 保留对齐结论；后续 retro / audit 不用回看对话历史
4. **abort 是首选 escape hatch**：拷问失败不要硬塞 brief；移到 archived/ 保留启发价值
5. **thesis 单点真相**：写在 01-brief.md 是权威源；同步回填 ARTICLE.md 仅作快捷查看（resume 用）
6. **支持重 discuss**：status != created 时 warnings 提示，但不阻断；用户改主意可以重跑
7. **Deep Refinement 100% 用户驱动**：AI 只报覆盖率事实，**不**给"建议继续 / 收尾"判断；8 维全覆盖时仍询问用户"想再聊哪些方面"；连续模糊回答也不主动建议收尾——唯一退出路径是用户明说"够了 / 收尾 / abort"
8. **Wiki 是辅助不是替代**：`wiki_suggestions` 仅当 `wiki.enabled=true` 时由 prepare 一次性返回；AI 引用过的 page slug 必须真实落进 `wiki_refs[]`，不可凭印象伪造

---

## 与其他命令的关系

- `/szw-new-article` —— 必须先（创建 ARTICLE.md + Active 行）
- `/szw-discuss`（本命令） —— 拷问 + Deep Refinement + brief
- `/szw-wiki-suggest` —— 由 prepare-discuss 在 `wiki.enabled=true` 时自动调（`auto_suggest_in_discuss != false`）；用户也可手动跑 `/szw-wiki-suggest <slug>` 预先看 wiki 命中
- `/szw-research`（v2.0） —— 接 brief 找证据；commit 后 v2.0 推荐它
- `/szw-write`（v1.0） —— 接 brief 直接起稿；commit 后 v1.0 推荐它
- `/szw-progress` —— 看 active 表 / 下一步推荐
- `/szw-resume <slug>` —— 跨 session 回到本 article 的拷问中断点（暂未实现自动恢复对话）

## References

- [`references/brief-schema.md`](./references/brief-schema.md) —— commit stdin JSON 字段契约 + 渲染契约
- [`references/article-type-emphasis.md`](./references/article-type-emphasis.md) —— 4 种 type 在 brief 阶段的侧重（Phase 1 / 1.5 / 2 都参考）
- [`references/deep-refinement.md`](./references/deep-refinement.md) —— Phase 1.5 行为契约：8 维覆盖率清单 + 提问选择优先级 + 提问模板 + 终止信号识别 + 反模式
- [`references/multi-round.md`](./references/multi-round.md) —— Phase 0.5 Alignment Audit + divergence-driven / aspect-driven 分支：multi_round 模式下的差异检测、追问模板、commit 行为

---

## 输出示例

### 示例 1：默认路由 + grill + commit

用户：`/szw-discuss`

```
[内部] 跑 prepare-discuss.py → slug=2026-05-skills-vs-gsd, type=industry-analysis

📍 准备拷问 2026-05-skills-vs-gsd（industry-analysis）。
   读了 EDITORIAL_CONTEXT §3 Principles + §5 Topic Boundaries。
   ADR 关注：0001（no-benchmark-dumping）、0002（tool-review-needs-action）。

开始 9 问拷问。逐题作答。

Q1. 这篇文章挑战哪个流行误解？
   AI 推荐：误解"流水线越完整越专业"
   你的答案？

> （用户答：是的，正是这个）

[...省略 Q2-Q9...]

✅ 拷问通过。无 ADR 冲突。
正在结构化 brief 并落盘...

✅ Committed brief for 2026-05-skills-vs-gsd
   wrote: articles/2026-05-skills-vs-gsd/01-brief.md
   updated: articles/2026-05-skills-vs-gsd/ARTICLE.md (status → brief_done)
   updated: STATE.md (Active row → brief_done)

👉 Next: /szw-write 2026-05-skills-vs-gsd
```

### 示例 2：拷问发现 ADR 冲突 → abort

```
Q4. 这是哪种 article type？

> 我想做一个 GSD vs Skills 的 benchmark 跑分对比，列各种维度的得分

⚠️ 发现冲突：
   你描述的方向是 benchmark 跑分搬运，违反 ADR 0001（no-benchmark-dumping）。

建议：
  1. 改方向 → 写"工作流取舍"而非"得分对比"
  2. 放弃此选题 → /szw-discuss --abort

你选 1 还是 2？

> 2

正在 abort...

⚠️ Aborted 2026-05-skills-vs-gsd
   moved: articles/2026-05-skills-vs-gsd/ → articles/archived/2026-05-skills-vs-gsd/
   reason: 选题方向是 benchmark 跑分搬运，违反 ADR 0001
   updated: STATE.md (Active → Recently Completed, archived)
```

### 示例 3：标准 9 问跑完 → Deep Refinement → 8 维全覆盖仍问用户 → 用户拍板收尾

```
Q9. 程序员能拿走的具体建议？

> 把流水线拆成三类指挥棒，按 article type 选

✅ 标准 9 问完成。

是否进入 Deep Refinement？我会：
- 结合 9 问答案 + 当前选题 + ADR / 宪法 + wiki 命中页 持续追问
- 一次一题，每题给推荐答案 + 一句话理由
- 终止 100% 由你决定——我只列覆盖率事实，不替你判断"该不该停"

继续 [Y] / 直接 commit [n]?

> Y

D1. wiki 已有 concepts/agentic-coding-loop（active，summary 提到「闭环里 review 是隐式风格学习」）。
    你 Q5 的 thesis 是「流水线越完整越专业是错的」，要不要把「review 不是验收，是学习」并入 thesis？
    AI 推荐：把 thesis 收紧为「流水线价值 = 学习闭环密度，不是节点数」，比单纯反驳更尖锐。
    理由：Q1 误解 + concepts/agentic-coding-loop 视角合流，对 industry-analysis 的断言度更高。

> 同意

[已覆盖：consistency ✓ / counterargument-strength ─ / boundary-tightness ─ / wiki-connection ✓ / reader-precision ✓ / evidence-feasibility ─ / type-emphasis ✓ / payoff-specificity ✓]
继续追问 / 收尾进 brief?

> 继续，挑反方

D2. Q7 反方"流水线是给团队的"——一句话反驳就是"个人也要交付"。
    AI 推荐：把反方升级为"GSD 团队场景里流水线的 audit 价值大于学习价值"，更难直接推翻。
    理由：保留尊严的反方更值得回应，弱反方读者会觉得作者立稻草人。

> 采纳

[已覆盖：consistency ✓ / counterargument-strength ✓ / boundary-tightness ─ / wiki-connection ✓ / reader-precision ✓ / evidence-feasibility ─ / type-emphasis ✓ / payoff-specificity ✓]
继续追问 / 收尾进 brief?

> 继续

D3. boundary：out_of_scope 仅写"不写工程项目"过宽。
    AI 推荐：明确不写"工程项目里 GSD 怎么用 / Skills 怎么部署到 CI / 团队场景"——只覆盖个人写作场景。
    理由：审计 ADR 0001——避免又写成 benchmark。

> 采纳

[已覆盖：consistency ✓ / counterargument-strength ✓ / boundary-tightness ✓ / wiki-connection ✓ / reader-precision ✓ / evidence-feasibility ─ / type-emphasis ✓ / payoff-specificity ✓]
继续追问 / 收尾进 brief?

> 继续

D4. evidence-feasibility：Q6 的"对照三种工作流跑稿"——research 阶段真能跑完三组吗？
    AI 推荐：缩成"跑两组（GSD 流水线 vs Skills 拼装）+ 一组对照（不用任何系统）"，工作量减半但论证强度不减。
    理由：避免 research 卡死；evidence_needed 列 3 条具体数据。

> 采纳

[8 维全部 ✓]

8 维都覆盖到了。还想继续讨论吗？想聊哪些方面？
- 重选已覆盖维度（再挖一层）
- 提自定义方向（如「与系列其他文章的连贯性」「公众号 vs blog 的标题策略」「读者反驳脚本」）
- 收尾进 brief

> 聊一下与系列其他文章的连贯性

D5. 自定义：与系列其他文章的连贯性。
    上一篇《写作流水线 v2 设计》定义了「流水线」概念，本篇要不要在开头复用，还是重新定义？
    AI 推荐：开头一句话回链上一篇，正文重新定义"学习闭环密度"作为本篇专有视角。
    理由：避免读者误以为是续集，又能借上一篇的术语。

> 采纳

[8 维全部 ✓ + 自定义方向 1 条已讨论]
继续追问 / 收尾进 brief?

> 够了，进 brief

✅ 退出 Deep Refinement（standard 9 + deep 5）。
正在结构化 brief 并落盘...

✅ Committed brief for 2026-05-skills-vs-gsd
   wrote: articles/2026-05-skills-vs-gsd/01-brief.md (含附录 A.Standard 9 + Deep Refinement 5)
   updated: articles/2026-05-skills-vs-gsd/ARTICLE.md (status → brief_done)
   updated: STATE.md (Active row → brief_done)

👉 Next: /szw-research 2026-05-skills-vs-gsd
```

### 示例 4：multi_round（draft 已存在）→ Alignment Audit → divergence-driven 追问

完整对话见 [`references/multi-round.md`](./references/multi-round.md) 末尾的"示例对话"节（divergence-driven 3 题 + 跳过标准 9 + multi_round commit 推 `/szw-research --rerun`）。

### 示例 5：拷问中模糊回答超过 5 题 → escalation

```
Q6. 你需要找哪些证据？

> 不知道，先看再说

[已 5 题模糊回答]

⚠️ 拷问 5 题以上用户回答"不知道 / 不确定"。

选题尚未到能写的成熟度。建议：
  1. /szw-capture 把当前思考存到 inbox/<slug>.md（kind: idea），沉淀几天再开
  2. 强行继续（brief 会标注"5+ 题模糊"，质量风险）

你选？

> 1

正在 abort（理由：选题成熟度不足，转 inbox 沉淀）...

[abort 输出 + 提示 /szw-capture]
```

---

## 不实现的事

- **不调用证据查询子 agent**：那是 `/szw-research`（v2.0）的事
- **不写 outline / draft**：分别由 `/szw-outline`（v2.0）/ `/szw-write` 负责
- **不修改 EDITORIAL_CONTEXT / ADR**：拷问中发现新原则建议，应口头提示用户跑 `/szw-context` 或 `/szw-adr`，不自动写
- **不 git commit**：用户自行决定何时提交
- **不重启对话恢复拷问**：被打断后下次重跑，从 Q1 重新开始（grill_qa 的 user_answer 短，重答成本可控）
