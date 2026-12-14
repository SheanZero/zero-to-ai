# Deep Refinement Pattern

> Phase 1.5 的追问规则。给 AI 在 `/szw-discuss` Deep Refinement 循环中参考。
> 标准 9 问跑完后，如果用户选择继续追问，按本文档的覆盖率清单 + 提问模板执行。

---

## 设计前提

- **AI 100% 不能自己终止**。AI 只列覆盖率事实，**不**给"建议继续 / 建议收尾"。即便 8 维全覆盖、用户连续答模糊、看似"无新东西可问"，仍必须问用户"继续 / 收尾"——决定权完全在用户。
- **每题一个推荐答案**。Deep Refinement 比标准 9 问要求更具体的候选答案与一句话理由。
- **答案落入 `grill_qa[]` 同一数组**，加 `phase: "deep"` 字段；可选 `wiki_refs[]` 记录引用过的 wiki page。
- **wiki 命中页**只在 `wiki.enabled=true` 且 `prepare-discuss.py` 返回 `wiki_suggestions` 非空时才能引用；不要伪造。

---

## 覆盖率清单（8 维）

AI 在循环中维护这张表。每答一题更新一行；报告时只列 `✓ / ─` 状态：

| 维度 | 含义 | 触发例 |
|---|---|---|
| `consistency` | 标准 9 问之间是否自洽 | Q1 误解 ↔ Q5 thesis ↔ Q9 takeaway 是不是一条线 |
| `counterargument-strength` | 反方是否够尖锐 | 用户给的 counterargument 一句话能被推翻吗 |
| `boundary-tightness` | `out_of_scope` 是否够具体 | 别人能据此判断是否要写吗 |
| `wiki-connection` | wiki 命中页是否被吸收 | top 1-3 命中页有没有可借的视角 / 反例 |
| `reader-precision` | reader 是否精确到行为 | 不是"开发者"，是"用 GSD 但没用 Skills 的开发者" |
| `evidence-feasibility` | research 阶段能不能真做到 | "找一些数据"算不算可执行 |
| `type-emphasis` | 与 `article-type-emphasis.md` 红线对齐 | industry-analysis 有没有断言式 thesis |
| `payoff-specificity` | `reader_payoff` 是否落到"能做" | 不是"理解"，是"能照做的 N 步" |

不强制全打勾。覆盖率是**判断哪个维度还薄弱、下一题问哪个**的工具，不是验收门槛。

---

## 提问选择优先级

挑下一题时按以下顺序找出第一个可问的方向（不必每题面面俱到）：

1. **用户上一轮指定的方向**（用户驱动；优先级最高）
2. **未覆盖且 9 问明显薄弱的维度**（先补强）
3. **已覆盖但用户回答模糊 / 自相矛盾**（再挖一层）
4. **wiki 命中页未被吸收的视角**（wiki 关联）
5. **`type-emphasis` 红线**（兜底）

> 8 维全覆盖时：必须等用户给方向，**不要**自行选维度继续；见下文"8 维全覆盖时的处理"。

---

## 提问模板

### 通用模板

```
D<n>. <一句话提问，明确指向某维度>
    AI 推荐：<具体候选答案>。理由：<一句话；引用 9 问编号 / wiki page slug / ADR ID / type 任一>。
```

`理由` 段是 Deep Refinement 与标准 9 问的关键差别——明确告诉用户"为什么我觉得这个答案更好"。

### Wiki 关联模板

```
D<n>. wiki 已有 <type/slug>（status=<status>，summary 提到 <X>）。
    你 Q<m> 提到 <Y>，要不要把 <X> 视角并入 thesis / counterargument / out_of_scope？
    AI 推荐：<具体如何并入或不并入>。理由：<一句话>。
```

命中后：

- 把 wiki page slug 写入该 QA 的 `wiki_refs[]`（如 `["concepts/agentic-coding-loop"]`）
- 在 `alignment_check.notes` 简记一行（"D2 引用 concepts/agentic-coding-loop 收紧 out_of_scope"）

---

## 报覆盖率的格式（只列事实，不评判）

每问完一题，**简短**报一次（一两行内），并**始终**追问继续意向：

```
[已覆盖：consistency ✓ / counterargument-strength ✓ / boundary-tightness ─ / wiki-connection ─ / reader-precision ✓ / evidence-feasibility ─ / type-emphasis ✓ / payoff-specificity ─]

继续追问 / 收尾进 brief?
```

**禁止**：
- 写"建议继续 / 建议收尾 / 已具备 brief 条件 / 没新进展" 等带判断词的措辞
- 用覆盖率隐喻"够了"——例如"已覆盖 7/8 维，差不多可以了"

只陈述哪几维 ✓ / 哪几维 ─，把"继续 / 收尾"的选择权完整交给用户。

如果用户要求详细看，再展开每维度的判断依据。否则保持精简。

---

## 8 维全覆盖时的处理

当 8 维都打 ✓，**仍不能默认收尾**。AI 必须发起新问题让用户给方向：

```
[8 维全部 ✓]

8 维都覆盖到了。还想继续讨论吗？想聊哪些方面？
- 重选已覆盖维度（再挖一层）：consistency / counterargument-strength / ... / payoff-specificity
- 提自定义方向（如「公众号 vs blog 的标题策略」「这篇与系列其他文章的连贯性」「读者反驳脚本」等）
- 收尾进 brief
```

用户给方向 → AI 按该方向出下一题（**不受 8 维清单限制**，自定义方向也合法；该题仍记 `phase: "deep"`，可空 `wiki_refs[]`）。
用户说"收尾 / 进 brief" → 退出循环。
用户说"abort" → 跳到 abort 分支。

---

## 终止信号识别

| 用户信号 | 行为 |
|---|---|
| "继续 / 接着 / 还有什么" | 按"提问选择优先级"挑维度出下一题（8 维全覆盖时按上节处理） |
| "继续，聊 X / 想再挖 Q5 / 自定义方向 Z" | 按用户指定方向出下一题（覆盖既定优先级） |
| "够了 / 够用了 / 进 brief / 收尾 / 满意" | 退出循环，进 Phase 2 结构化 brief |
| "abort / 放弃 / 这选题不写了" | 跳到 SKILL.md 主流程的 abort 分支 |
| 沉默 / 模糊（连续 3 题用户答"随便 / 不知道"） | **不**主动建议收尾；继续追问"还想继续吗？想聊哪些方面？"——把决策权完整留给用户 |

---

## 反模式

- ❌ **复读 9 问**——deep 阶段问的是"9 问之外 / 9 问之间"的东西，不重复 standard
- ❌ **没有推荐答案**——每题必给具体候选，不出"开放问题"
- ❌ **没有理由**——Deep Refinement 比 standard 要求更强的理由
- ❌ **AI 主动建议收尾 / 自动终止**——AI 只列覆盖率事实，决定权 100% 在用户；包括"建议继续 / 建议收尾 / 已具备 brief 条件"等措辞都禁止
- ❌ **8 维全覆盖就默认收尾**——必须问用户是否继续 + 想聊哪些方面，由用户拍板
- ❌ **用户答模糊就 AI 收尾**——继续问"还想继续吗？想聊哪些方面？"，把决策权留给用户
- ❌ **wiki 没启用还引用 wiki**——`wiki_suggestions == null` 时不要伪造命中页
- ❌ **deep_qa 不打 phase 字段**——commit 落盘前每条 deep 项必须有 `phase: "deep"`
- ❌ **覆盖率长篇报告**——每轮报覆盖率应是一两行；详细只在用户要求时展开
