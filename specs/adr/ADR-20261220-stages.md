# ADR-20261220-stages · 按写作阶段选择工具和模型

- 2026-12-20 14:01（日本时间）经[访谈](../2026-12-20-install-handoff/requirements.md#访谈共识) Q6、修订 Q8–Q9、Q13 确认。适用于 R05、建栏模板及各写作入口。
- 无替代。配置写入沿用 [format](README.md#format) 与 [recovery](README.md#recovery)。实施状态见 [R05](../roadmap.md#r05)。

## 背景与选择

查证、写稿和审稿需要分别选工具。原型的全局档位和角色偏好无法直接表达这个选择。首发去掉 `model_profile` 和 `subagents`，不做导入、别名或兼容分支。

## 生效规则

`szw-config` 对 `stages.research`、`stages.write`、`stages.review` 分别管理 `tool`、`model`、`auto`。缺省为当前宿主、默认模型、关闭。按阶段明确开启才授权。工具或模型改变时，在同一次配置写入中关闭该阶段自动调用。再次启用前由作者核对目标。

## 影响与复核

其他写作配置、专栏格式号和五阶段提交规则不变。核实单项设置、重置、无变化、切换目标、失败回滚和三个阶段互不影响。对外发送遵循[交接决定](README.md#handoff)。
