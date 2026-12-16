# R01 · 重放写作脚本基线

在工作树根执行一次即可。只需 Python 3 标准库、本树的脚本和模板，可离线运行。

```bash
python3 -B tests/baseline/replay.py
```

退出 0 时 stdout 为本轮实测 JSON，stderr 为空。它记录了基线 `7dd2f6b2b0e51a1c39b47d9740de64209927a87c` 的行为，**其中 D1–D5 通过表示五个缺陷仍可复现**。任一断言失败、漏跑、跳过、额外写入或样本差异都会非零退出，stderr 给出用例和差异。保留失败信息，按[验收判据](../../specs/2026-12-16-regression-baseline/validation.md)复核变化。[入口](replay.py)只读 [expected.json](expected.json)，没有更新选项。

## 如何读结果

| 分组 | 用例和来源 | 核对重点 |
|---|---|---|
| `workflow` | [V04–V08](test_workflow.py) 共 21 步 | 建文与重名、坏索引及漏检、从两处查询、失败渠道、非法推进 |
| `known_issues` | [V09_D1–V13_D5](test_known_issues.py) 共 11 步 | 对照[五项现象与修复目标](known-issues.md)，区分实测副作用和正确预期 |

每例按实际调用顺序记录。`scenario` 为独立专栏，`cwd` 相对专栏根目录，`phase` 区分 7 次建文准备（`setup`）与 25 次被测调用（`test`）。[夹具](support.py)把 `command` 的首项解析为本树脚本绝对路径，用当前解释器加 `-B` 运行。可回查 `stdin`（若有）、`exit`、`stdout`、`stderr` 和 `changes`。JSON 输出按字段比较，区分布尔、整数和浮点数。

`same_as` 引用命令、输入、输出、退出码及变更完全相同的首个实测步骤，从 0 编号。例如 `V06[5]` 在文章子目录执行了与 `V06[1]` 相同的查询。所有 32 步先独立运行，再压缩重复记录。

每轮在 `/tmp` 下新建一个 `szw-baseline-*` 临时根，退出时只清理本轮目录。若上级有 `.zero/szw-config.json` 或 `.zero/STATE.md` 则拒绝调用。每步按相对路径、类型和原始字节比对整个专栏，禁止额外目录和链接。`changes` 列出净变化，空对象表示无变化。`added`、`deleted`、`before`、`after` 的值为目录标记 `dir` 或规范化后文件的 SHA-256。

仅在核对实值后替换临时专栏路径、动态日期、快照和历史时间、日龄及排序派生值。D5 的索引只刷新活动日期，前后摘要相同仍列为修改。固定日期、状态、slug、快照序号和报错渠道保留。没有保存整套专栏。

## V16 · 两次独立重放

```bash
out=$(mktemp -d /tmp/szw-v16.XXXXXXXX)
python3 -B tests/baseline/replay.py > "$out/first.json" &&
python3 -B tests/baseline/replay.py > "$out/second.json" &&
cmp tests/baseline/expected.json "$out/first.json" &&
cmp "$out/first.json" "$out/second.json"
```

另记环境、前后工作树和两次临时根的创建与清理。逐项核对[入口清单 V01–V02](inventory.md)、[来源 V03](sources.md)、[对话候选 V14–V15](dialogues.md)及十例结果。脚本重放不覆盖许可核查、对话判读、宿主行为或正式发布。

## V17 · 仅在临时副本验证失败信号

从工作树根复制测试包和六个所需文件。以下 `copy` 是唯一编辑位置，原工作树始终只读。

```bash
src=$PWD
copy=$(mktemp -d /tmp/szw-v17.XXXXXXXX)
mkdir -p "$copy/tests"
cp -R tests/baseline "$copy/tests/"
for file in skills/write/szw-init/templates/STATE.md \
            skills/write/szw-new-article/templates/ARTICLE.md \
            skills/write/szw-new-article/scripts/new-article.py \
            skills/write/szw-progress/scripts/parse-state.py \
            skills/write/szw-research/scripts/prepare-research.py \
            skills/write/szw-write/scripts/finalize-write.py
do
    mkdir -p "$copy/$(dirname "$file")"
    cp "$file" "$copy/$file"
done
cd "$copy"
```

按表逐次只改一项。每次改后运行上方重放命令，检查非零退出、stderr 所列线索和副本样本未被入口改写。把 `file` 设为本次编辑的相对路径，用 `cp "$src/$file" "$copy/$file"` 还原，再次运行须退出 0 并匹配原样本，方可继续下一项。

| 副本文件 | 唯一改动 | stderr 必须包含 |
|---|---|---|
| ① `expected.json` | 把 `known_issues.V09_D1[0].changes` 中 `inbox/idea.md` 的 `deleted` 摘要改为 64 个零 | `V09_D1`、`inbox/idea.md` 和 `deleted` |
| ② `expected.json` | 删除 `known_issues` 下整个 `V13_D5` 项，保持 JSON 有效 | 预期缺少 `V13_D5` |
| ③ `parse-state.py` | 第 439 行找到专栏后，同缩进加 `(column_root / "keep.md").write_bytes(b"changed")` | `V05`、`keep.md` |
| ④ `prepare-research.py` | 只删第 341–345 行添加删除警告的调用，保留实际删除和第 372–374 行的状态提示 | `V12_D4`、`deleted previous articles/2026-12-sample/02-research.md` |
| ⑤ `finalize-write.py` | 在 `draft_md = article_dir / "04-draft.md"` 后同缩进加 `other = column_root / "articles/2026-12-other/04-draft.md"`，下一行加 `if other.exists(): other.write_bytes(b"changed")` | `V11_D3`、`articles/2026-12-other/04-draft.md` |
