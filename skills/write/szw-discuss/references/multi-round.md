# Multi-Round Discuss Pattern

> 当 `/szw-discuss` 在 `mode: "multi_round"` 下被调起，按本文档的 Phase 0.5 Alignment Audit
> + 两条分支（divergence-driven / aspect-driven）执行。
> 触发条件：04-draft.md 存在 OR status ∈ {research_done, outline_done, draft_done,
> review_failed, review_passed, published} OR 用户传 `--rerun`。

---

## 设计前提

- **不重做标准 9 问全套**。多轮场景里用户已知道选题轮廓；重问 9 问浪费时间。AI 只挑标准 9 问中**因 draft 而需要重新作答的题**重问。
- **draft 是事实**。用户手改 04-draft.md 体现真实写作意图；brief / research / outline 是过去的设计意图。两者不一致时，**以 draft 为锚追问**。
- **AI 主动推荐 + 给理由**。多轮场景下用户在重新设计，AI 应**多给候选**，不出无引导的开放问题。
- **终止 100% 用户驱动**（同 Phase 1.5）。AI 报告差异 / 候选方向，但不替用户判断"该不该继续"。

---

## Phase 0.5：Alignment Audit

`/szw-discuss` multi-round 的入口阶段。在标准 9 问 / Phase 1.5 之前执行。

### 0.5.1 读全产物

按 `prepare-discuss.py` 输出的 `artifact_state` 路径，依次 Read：

1. `01-brief.md` —— 旧 thesis / supporting_claims / counterargument / out_of_scope / evidence_needed / target_platforms
2. `02-research.md` —— 已找到的证据 + claim diagnosis（视存在性）
3. `03-outline.md` —— thesis_map + section_slices（视存在性）
4. `04-draft.md` —— 实际成文，包含用户手改

### 0.5.2 列差异（diff matrix）

按 5 个维度对照 brief 与 draft：

| 维度 | 检查方式 | 触发"差异显著"的标志 |
|---|---|---|
| `thesis-shift` | brief.thesis vs draft 开头 / 结论的核心断言 | 词义重心明显变化（例：从「流水线无用」→「流水线价值是学习闭环密度」） |
| `claims-added` | draft 新引入的支撑论点不在 `brief.supporting_claims[]` | 出现 ≥ 1 条 brief 里没有的 claim |
| `claims-dropped` | brief 里某条 supporting_claim 在 draft 里完全找不到论证 | ≥ 1 条 brief claim 在 draft 缺失 |
| `boundary-violation` | draft 写了 brief.out_of_scope 列出的话题 | ≥ 1 条 out_of_scope 项目在 draft 出现 |
| `structure-shift` | draft 章节数 / 顺序 vs `outline.section_slices` | 章节数差 ≥ 2 或顺序明显重排 |

### 0.5.3 分支决策

- **若 ≥ 2 个维度触发"差异显著"** 或 **任意一条 boundary-violation** → 进 `divergence-driven` 分支
- **否则** → 进 `aspect-driven` 分支

无论哪个分支，先把差异矩阵呈给用户看：

```
检测到 multi_round 模式（status=draft_done，04-draft.md 存在）。

Alignment Audit 结果：
- thesis-shift   : ⚠️ 显著变化
  brief: 「流水线越完整越专业是错的」
  draft: 「流水线价值 = 学习闭环密度」
- claims-added   : ⚠️ 1 条新论点
  draft §3 引入「review 是隐式风格学习」（brief 中无）
- claims-dropped : ─ 无
- boundary       : ─ 无违反
- structure      : ─ 章节数 4→4 一致
```

---

## 分支 A：divergence-driven（差异显著）

AI 用 draft 里的新方向锚定追问，而**不**走标准 9 问。

### A.1 第一题永远问 thesis

draft 体现的新 thesis 是不是用户真实意图：

```
D1. draft 体现的核心断言是「<draft 提取的 thesis>」，
    而 brief 里写的是「<brief.thesis>」。
    新的 thesis 你想锁定哪个？
    AI 推荐：把 brief.thesis 改为 <draft thesis>，因为 §<n> 已用大量篇幅论证它，
              而旧 thesis 在 draft 中没有正面展开。
    （或：保留旧 thesis 重写 §<n>；或：合成新版本）
```

### A.2 后续题按差异矩阵优先级出

- claims-added（新论点）→ 是否提为 supporting_claim？提到第几位？
- claims-dropped（旧论点不见了）→ 真要去掉？还是要补回 draft？
- boundary-violation → 明确是收边界还是改 out_of_scope？
- structure-shift → 重新拆 section（这一项要回头跑 `/szw-outline --rerun`）？

每题都用 Phase 1.5 的"AI 推荐 + 一句话理由"模板，记入 `grill_qa[]` 加 `phase: "deep"` 字段。

### A.3 可选：用户确认后跳过标准 9

询问：

```
divergence-driven 已覆盖主要差异。还要回头跑标准 9 问吗？
- [Y] 跑（用 draft 视角重答 9 问）
- [N] 跳过，直接结构化新 brief
```

跳过是默认推荐——多轮场景下重问 9 问大多数题答案不变。

### A.4 进 Phase 1.5（可选 + 用户驱动）

差异矩阵每条都讨论完后，照常问"还要 Deep Refinement 吗？"，按 SKILL.md / deep-refinement.md 的常规流程。

---

## 分支 B：aspect-driven（无显著差异）

draft 大体仍按 brief 设计走。用户主动重 discuss 说明仍有想法要捋清。AI 不能假设"那就没事可问"——必须问用户**想改哪些方面**。

### B.1 列候选方向

直接列出可改的方面让用户挑：

```
没检测到 brief / draft 之间的显著差异。你重 discuss 一定有新想法——想从哪聊起？

候选方向（你也可以提自定义）：
- (1) thesis 措辞 / 锐度（重新打磨核心断言）
- (2) reader 精度（受众再具体化）
- (3) counterargument（反方再尖锐）
- (4) out_of_scope（边界更清楚）
- (5) evidence_needed（research 阶段要补的东西）
- (6) target_platforms（平台策略 / 标题策略）
- (7) 与系列其他文章的连贯性
- (8) 自定义方向

AI 建议：按 draft 阅读印象，<具体推荐 1-2 个方向，附一句话理由>。
```

### B.2 用户挑了方向 → 出题

按用户指定方向出第一题（套用 Phase 1.5 通用模板：`AI 推荐 + 理由`），落入 `grill_qa[]`，`phase: "deep"`。

### B.3 进 Phase 1.5 循环

之后照常走 Phase 1.5 的"每题报覆盖率 + 始终追问继续意向"循环；终止 100% 用户驱动。

---

## 与 Phase 1（标准 9 问）的关系

| 场景 | 标准 9 问行为 |
|---|---|
| `first_round` | 全跑 |
| `multi_round` + divergence-driven | 默认跳过；用户可显式要求重跑 |
| `multi_round` + aspect-driven | 跳过；直接进 Deep Refinement |

---

## Commit 行为

`finalize-discuss.py` commit 在 multi-round 下：

- 覆盖 `01-brief.md`（融合 standard + deep + 用户最终决策）
- ARTICLE.md status 回到 `brief_done`（"newest valid artifact = brief"）
- STATE.md `next_action` 智能选：
  - `02-research.md` 存在 → `/szw-research --rerun`
  - 否则 `03-outline.md` 存在 → `/szw-outline --rerun`
  - 否则 → `/szw-write`
- 04-draft.md **保留**（用户内容不能删）；CLI 输出明确告知 draft 现已 stale

---

## 反模式

- ❌ **跑标准 9 问当 first round**——multi_round 下用户已经知道选题轮廓
- ❌ **不读 04-draft.md 就追问**——draft 是事实，必须先 Read 再开口
- ❌ **diff 矩阵列了但没让用户看**——差异结论必须呈现给用户判定
- ❌ **divergence-driven 没给具体候选**——多轮场景比 first round 更需要 AI 主动推荐
- ❌ **删 04-draft.md 重起稿**——用户手改的内容是 source of truth，不能丢
- ❌ **commit 后默认跳到 /szw-write**——multi_round 应推 --rerun 链路重做下游

---

## 示例对话：multi_round + divergence-driven

```
[内部] 跑 prepare-discuss.py → mode=multi_round, artifact_state.draft.exists=true

📍 检测到 multi_round 模式（status=draft_done，04-draft.md 存在 412 行）。
   先读全 4 个产物做 Alignment Audit。

[读 01-brief.md / 02-research.md / 03-outline.md / 04-draft.md]

Alignment Audit 结果：
- thesis-shift   : ⚠️ 显著变化
  brief : 「流水线越完整越专业是错的」
  draft §1 : 「流水线价值 = 学习闭环密度，节点数无关」
- claims-added   : ⚠️ 1 条新论点
  draft §3「review 不是验收，是隐式风格学习」（brief.supporting_claims 中无）
- claims-dropped : ─ 无
- boundary       : ─ 无违反
- structure      : ─ 章节 4→4 一致

→ divergence-driven 分支（thesis-shift + claims-added 两维显著）

D1. draft 体现的核心断言是「流水线价值 = 学习闭环密度，节点数无关」，
    brief 写的是「流水线越完整越专业是错的」。
    新 thesis 锁定哪个？
    AI 推荐：改 brief.thesis 为 draft 版本。
    理由：draft 已用 §1+§3 正面论证「学习闭环密度」，旧 thesis 在 draft 中没有展开，
          且「闭环密度」更断言式（industry-analysis 红线达标）。

> 同意改

D2. draft §3 引入「review 是隐式风格学习」。
    要不要把它提为 supporting_claim 的第 2 位？
    AI 推荐：是。提到第 2 位，第 1 位仍是「流水线节点数 ≠ 价值」（thesis 直接论据）。
    理由：draft §3 是新 thesis 的关键论据；不提为 supporting_claim 后续 research 不会去找证据。

> 同意

[已覆盖：thesis-shift ✓ / claims-added ✓ / claims-dropped ─ / boundary ─ / structure ─]
继续追问 / 收尾进 brief?

> 继续，聊一下 evidence_needed 是否要补

D3. claims-added 后 evidence_needed 也要更新——「review 是隐式风格学习」需要什么证据？
    AI 推荐：(a) 实际写过 N 篇文章后 review-edit 的 diff 模式统计；(b) 一两段 wiki/concepts/style-learning 引用。
    理由：(a) 来自 draft 自身经验，可信度高；(b) 给读者外部锚点。

> 采纳 + 加一条「读 5 篇同主题文章对照」

[已覆盖：thesis-shift ✓ / claims-added ✓ / evidence ✓ / boundary ─ / structure ─]
继续追问 / 收尾进 brief?

> 够了，进 brief

✅ 退出 Alignment Audit（divergence-driven 3 题）。standard 9 问跳过（multi_round 默认）。
正在结构化新 brief 并落盘...

✅ Committed brief for 2026-05-skills-vs-gsd
   wrote: articles/2026-05-skills-vs-gsd/01-brief.md
   updated: articles/2026-05-skills-vs-gsd/ARTICLE.md (status → brief_done)
   updated: STATE.md (Active row → brief_done)

⚠️ Multi-round commit: brief overwritten while downstream artifacts exist
   (02-research.md, 03-outline.md, 04-draft.md). They are now stale relative to the new brief.
   04-draft.md is preserved (user content); research/outline can be regenerated via --rerun.

👉 Next: /szw-research --rerun 2026-05-skills-vs-gsd
```
