# 复用与追加证据

查证和审稿准备在 `context.evidence` 中返回 `.zero/evidence/` 下的 Markdown，键是相对路径。写稿依据当前 02。不要因别的稿件使用过某个来源，就默认它仍然准确或能支持当前主张。

## 追加请求

从已经核实的来源中选择有跨稿价值的条目。把下例的 `evidence_bank_writes` 字段加入[普通查证提交](research-schema.md)。例中网址和材料仅为演示，不能用作真实证据。

```json
{
  "evidence_bank_writes": [{
    "topic": "build-time",
    "sources": [{
      "title": "构建对照日志",
      "url": "https://example.org/build-log",
      "date": "2026-12-16",
      "quote": "首次九秒，第二次五秒。",
      "confidence": "high",
      "from_claim": "C1"
    }]
  }]
}
```

- `topic` 用小写字母或数字开头，只含小写字母、数字与连字符。不得填路径。每个主题的 `sources` 至少一条。
- `title`、`url`、`quote` 和 `from_claim` 为非空单行。`from_claim` 是 02 已引用的单个 C 编号。`confidence` 取 `high`、`medium` 或 `low`。日期用 `YYYY-MM-DD`，未知时省略。缺少合适的公开来源时省略追加项，不编造地址。
- 与 02 同次提交。仅实质改动报告时写入，不能靠重放相同内容追加证据。重验不传此字段。失败不单独补写。

## 磁盘记录

核心按主题归并，首次创建 `.zero/evidence/<topic>.md`，以后保留原文并追加。示例生成的单条记录如下，末尾是实际加入日期。

```md
### 构建对照日志 (2026-12-16)
- **URL**: https://example.org/build-log
- **Quote**: > 首次九秒，第二次五秒。
- **Confidence**: high
- **Used in**: `2026-12-sample` (claim C1, added 2026-12-16)
```

相同来源信息、引文、置信度、文章和主张的记录不因加入日期不同而重复。不同引文或用于其他文章的记录分别保留。
