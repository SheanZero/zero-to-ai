# ADR-20261222-next-scope · 推荐下一步先看文章目录

- 确认于 2026-12-22 21:01（日本时间），依据为 [R08 访谈](../2026-12-22-navigation/requirements.md)第 1 轮 Q2 和第 4 轮的共识确认。
- 适用于不带 `--slug` 的 `help --next`。`progress active` 及其 `global_recommendation` 不受影响。
- 补充 [routing](ADR-20261216-routing.md)，不替代其中任何条款。

## 背景与选择

`help --next` 原来只按全专栏排序推荐。作者在 A 稿目录里问下一步时可能得到 B 稿，而 `progress article` 和 `prepare` 都定位 A 稿。备选做法有保持排序、改为目录优先、完全沿用写作定位（多稿时退出 9）。用户选择目录优先，多稿时仍能得到一条建议。

## 生效规则

1. 调用者位于 `articles/<slug>/` 或其子目录时，推荐该稿。其他位置仍按返修、暂停、最早触碰日期和 `slug` 排序。
2. 目录对应的稿件未登记、已结束或标识无效时退出 9，与 `progress article` 相同，不改推其他稿件。
3. 暂停记录和唯一活动稿不参与这里的选择，暂停稿不会因此排到待返修稿前面。
4. 结果始终带 `selected_by`，取值为 `slug`、`directory` 或 `ranking`。空专栏返回 `ranking` 和空的 `slug`。
5. 按 `ranking` 得到的稿件只是建议，不能当作「继续写」的目标。

## 影响与复核

在文章目录里调用 `help --next` 的结果会变，`help --next` 与 `global_recommendation` 的比较须先去掉 `selected_by`。R16 新增恢复入口时复核第 3 条。
