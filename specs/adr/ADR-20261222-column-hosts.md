# ADR-20261222-column-hosts · 专栏两份指引覆盖三种宿主

- 确认于 2026-12-22 13:03（日本时间），依据为用户在 [R06 访谈](../2026-12-22-column-init/requirements.md) Q1.1、Q2.1、Q3.1、Q7.1 的选择，关联 REQ-05。
- 适用于 R06 的建栏和指引刷新，以及此后生成或刷新专栏指引的入口。不改变安装器、阶段工具枚举和 M4 的实测要求。
- 补充 [guides](README.md#guides) 和 [hosts](README.md#hosts)，无被替代的 ADR。[hosts](README.md#hosts) 留给 R06 确认的宿主范围以本文为准。

## 背景与选择

路线图 R06 原写「三种宿主指引」，[guides](README.md#guides) 只列 `CLAUDE.md` 和 `AGENTS.md`，[hosts](README.md#hosts) 把 R06 的宿主范围留待确认。用户指出 Gemini CLI 已停用。经核实，Gemini CLI 对个人用户已于 2026-06-18 停止服务（来自第三方迁移指南和维基百科，未找到 Google 公告原文），接替它的 Antigravity 按[官方 Rules 文档](https://antigravity.google/docs/rules/)读取工作区及上级目录的 `AGENTS.md`。备选方案有新增受管的 `GEMINI.md`、只放转引的 `GEMINI.md`、只做两宿主且不提第三宿主。用户选择两份文件覆盖三种宿主。

## 生效规则

专栏只生成和刷新 `CLAUDE.md` 与 `AGENTS.md`，两份指引和摘要仍作为一次提交。`AGENTS.md` 同时供 Codex 和 Antigravity 读取，受管区写明 Antigravity 由作者手动使用、套件不自动调用。不生成 `GEMINI.md`，不为 Antigravity 开发适配器。第三种宿主指 Antigravity。指引文字不声称未经实测的调用语法。

## 影响与复核

路线图 R06 行改写为两份指引覆盖 Claude Code、Codex 和 Antigravity。R06 不安装、不调用、不实测 Antigravity，验收记录须写明这一点。路线图 M4 行、技术栈、安装器 `--host gemini` 和阶段工具枚举中的 Gemini 措辞本批不改，M4 立项时按届时的宿主现状另行确认。Antigravity 停止读取 `AGENTS.md` 或用户要求独立文件时重开本决定。
