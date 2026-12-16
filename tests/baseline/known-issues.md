# R01 旧脚本的五个已知缺陷

基线提交 `7dd2f6b2b0e51a1c39b47d9740de64209927a87c`。[V09–V13 的判据](../../specs/2026-12-16-regression-baseline/validation.md#验收用例)对应 [test_known_issues.py](test_known_issues.py) 中的同编号方法。**通过表示缺陷仍能复现。** 现象改变时保留差异并复核修复目标，禁止自动更新预期。

在工作树根重放本组。单独检查一例时可在命令末尾加 `-k V12` 等编号。

```bash
python3 -B -m unittest discover -s tests/baseline -p 'test_known_issues.py' -v
```

[夹具与调用参数](support.py)使用临时专栏。`S` 为 `2026-12-sample`。除 D1 直接试建文外，每例先成功运行一次 `new-article.py`（退出 0，记录为 `setup`），再按下文设置 `ARTICLE.md`、`.zero/STATE.md` 和阶段文件。脚本调用前后逐路径比对类型与字节，以下只列净变化，未列出的文件和目录均须保持不变。

已审样例共用 `review_passed` 状态和 01–05 五份文件。04 的 `## §1. Sample` 下是 `Old text`，05 为 `review_passed`。索引指向 `/szw-publish 2026-12-sample`，活动日期设为建文日期前一天，尚无写作历史。这是预设状态，未运行审稿。下文写稿均直接调用 `finalize-write.py commit --slug 2026-12-sample`，以 `full` 写同一节标题和 `New text`，正文末尾有换行。

## D1 · V09 建文失败丢失唯一素材

**输入**　在损坏索引 `Broken index` 的专栏里放入 `inbox/idea.md`，内容为 `only copy`。建文加 `--from-inbox idea`。此处使用[旧版平铺路径](../../skills/write/szw-new-article/scripts/new-article.py#L238-L246)。

**实测**　退出 8，stdout 为空，stderr 指出 `'## Active Articles' heading not found in STATE.md`。仅 `inbox/idea.md` 消失。索引保持原样，[回滚](../../skills/write/szw-new-article/scripts/new-article.py#L345-L381)清除了新文章目录，未恢复素材。

**正确预期**　索引失败时保留原件与索引。[R21](../../specs/roadmap.md#r21) 在登记成功后才将素材从 `pending/` 移至 `done/`，并验证修复索引后重试只生成一篇文章。

## D2 · V10 拒绝回退前已经改稿

**输入**　已审样例以 `mode=polish` 写稿，显式指定 `advance_status_to=draft_done`。

**实测**　退出 6，stdout 为空，stderr 含 `explicit advance_status_to='draft_done' rejected: current_status='review_passed'`。仅 `04-draft.md` 被整篇替换。旧 05、文章状态和日志、索引均未改动，没有快照或历史索引。[脚本先写 04，再判定转移是否合法](../../skills/write/szw-write/scripts/finalize-write.py#L394-L443)。

**正确预期**　拒绝请求时零写入。[R03](../../specs/roadmap.md#r03) 与 [R13](../../specs/roadmap.md#r13) 应在覆盖前校验推进请求，并在提交失败时保留原稿。

## D3 · V11 缺查证和大纲仍可起稿

**输入**　S 为 `brief_done`，仅有 `ARTICLE.md` 与 `01-brief.md`。索引的 S 行前另有 `2026-12-other`，状态 `draft_done`，日期 `2026-12-01`，下一步 `/szw-review 2026-12-other`。旁稿有按模板生成的 `ARTICLE.md` 和内容为 `Keep this draft` 的 04。仅对 S 以 `mode=draft` 写稿。

**实测**　退出 0。stdout 显示 `brief_done → draft_done`，下一步带 S。[自动推进](../../skills/write/szw-write/scripts/finalize-write.py#L345-L353)同时改了 S 的文章状态和活动行，索引内建议为不带 slug 的 `/szw-review`。文章追加 `draft_done via /szw-write` 日志，新增 04、历史目录、`01-draft-full-<timestamp>.md` 与 `INDEX.md`。04 和快照头注后的正文均等于输入。旁稿目录、两个文件和整条索引行逐字不变。

**正确预期**　缺查证和已确认大纲时拦截提交，不改正文、状态、索引或历史。见 [R12](../../specs/roadmap.md#r12) 与 [R13](../../specs/roadmap.md#r13)。

## D4 · V12 准备重跑时删除旧报告

**输入**　S 为 `research_done`，备好 01、内容为 `Evidence` 的 02 和内容为 `Keep evidence` 的 `.zero/evidence/sample.md`。连续两次运行 [prepare-research.py](../../skills/write/szw-research/scripts/prepare-research.py#L333-L374)，均指定 `--slug 2026-12-sample`。

| 调用 | 退出码与 stdout JSON 模式 | 同一条 `warnings` 消息必须包含的连续文本 | 净变化 |
|---|---|---|---|
| 默认 | 0，`first_round` | `will overwrite 02-research.md` | 无 |
| 加 `--rerun` | 0，`rerun` | `deleted previous articles/2026-12-sample/02-research.md` | 仅删除该 02 |

两次 stderr 均为空。第二次另有普通状态提示，不能代替删除警告。证据库原件两次均保留，输出中的路径、大小、修改日期与该原件核对。只测显式调用的准备阶段，未运行查证提交，无法由此断定追问会触发重跑。

**正确预期**　[追问样例 D](dialogues.md) 只答疑并保留报告。[R11](../../specs/roadmap.md#r11) 正式更新时也须保护旧版及无关证据，准备阶段不删除报告。

## D5 · V13 改稿后仍推荐发布

**输入**　已审样例以 `mode=polish` 写稿，省略 `advance_status_to`，再运行 `parse-state.py active`。

**实测**　两次均退出 0，stderr 为空。[写稿](../../skills/write/szw-write/scripts/finalize-write.py#L445-L515)替换 04，新增历史目录、`01-polish-full-<timestamp>.md` 与 `INDEX.md`，追加 `write iteration via /szw-write` 日志并刷新 S 行日期。05 保持原样，文章与索引仍是 `review_passed`。写稿输出建议继续写或复审，但[进度查询](../../skills/write/szw-progress/scripts/parse-state.py#L241-L306)中该行和全局推荐仍指向 `/szw-publish 2026-12-sample`。查询无写入，未执行发布。

活动行只有日期刷新，因此原始字节有差异，替换动态日期后的索引摘要相同。D3 和 D5 都校验首份快照编号、路径、头注与正文、历史表首行及调用期间的日期和分钟，随后才规范化时间。旁稿的固定日期保留。

**正确预期**　修改正文后旧批准失效，要求复审。[R17](../../specs/roadmap.md#r17) 复审后由作者确认终稿，[R19](../../specs/roadmap.md#r19) 仅打包审核与确认所指的同一版本。
