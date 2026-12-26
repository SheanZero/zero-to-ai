# 写作 Skills 套件 · 待办

[项目使命](specs/mission.md)和[技术栈](specs/tech-stack.md)界定交付范围。[路线图](specs/roadmap.md)安排功能单元、开发参考和直接依赖。本页保留 W01–W29 的稳定编号，跟踪完成情况。

## 里程碑进度

| 编号 | 完成时间 | 关键阶段 | 功能单元 | 已验收 | 对应待办 |
|---|---|---|---|---|---|
| [M1](specs/roadmap.md#m1) | 2026-12-20 23:57 | <a id="m1"></a>套件基础 | R01–R05 | 5/5 | W01–W07 |
| [M2](specs/roadmap.md#m2) | 2026-12-23 23:42 | <a id="m2"></a>从建栏到大纲 | R06–R12 | 7/7 | W08–W14 |
| [M3](specs/roadmap.md#m3) | — | <a id="m3"></a>长文完整交付 | R13–R20 | 2/8 | W15–W21 |
| [M4](specs/roadmap.md#m4) | — | <a id="m4"></a>套件发布验收 | R21–R27 | 0/7 | W22–W29 |

每条待办依次列出 **W 编号、完成时间、对应的路线图编号、交付范围**。时间采用日本时间 `YYYY-MM-DD HH:mm`，`—` 表示待验收。点击 R 或 M 编号可查看验收要求。上表按通过的 R 计数，一个 R 同时对应两项 W 仍只计一次。里程碑时间以联合验收通过为准。

## 当前入口与历史基线

[写作蓝图](study/fan.md)保留 26 项能力的完整去向。[R01 清单](tests/baseline/inventory.md)按原始提交记录 17 个包和 15 个非 Wiki 脚本，用于复验历史行为。当前使用[新版入口](skills/write/)和[统一核心](skills/write/szw_core/cli.py)，参见[项目决定](specs/adr/README.md)及[交接说明](work/HANDOFF.md)。

| 范围 | 现状 | 后续处理 |
|---|---|---|
| 蓝图中的 26 项写作能力 | 10 项已有入口，16 项尚未实现 | 全部覆盖，按作者任务合并相近入口 |
| 2 项辅助功能 | 双指引刷新并入 `szw-init`，单独选题追问并入 `szw-discuss` | 各功能均可单独请求，无旧别名 |
| 历史上的 5 个知识库包 | R02 已移除本仓库内的包与专用接入 | 不读取或迁移旧项目，原件留在原处 |
| 仓库维护工具 | `skills/basic/` 下的编写和校验工具，以及 `skills/workflow/` 下的项目开发流程 | 留作开发用途，排除在写作套件分发清单之外 |

当前 10 个主入口和 `szw_core/` 必须一起安装。新版专栏由 `.zero/FORMAT` 识别。后续任务按作者需要的能力验收，标为「补齐」的入口仍在规划中。

## 六个参考技能的拆解与融入

**交付目标。** 作者从建栏、找选题到生成平台稿，全程只使用自己的 `szw-*`。开发时分阶段阅读上游材料，把判断方法写进相应 Skill，把可重复的校验放进共用 Python 核心。套件不要求另装、注册、调用或更新这六个包。宿主提供的搜索和绘图能力按需使用，缺少时有本地处理路径。

**资料已就绪，集成待开发。** 六份参考资料共 289 个文件，存放在本地 `reference/skills/<名称>/`，已加入 Git 忽略规则。下表链接固定到本次核对的提交。[来源清单](reference/sources.json)记录仓库、子目录、提交、逐文件 SHA-256 和执行权限。新环境在仓库根运行 [`python3 -B reference/fetch.py`](reference/fetch.py) 补齐资料，追加 `--check` 可离线核验。开发时核对各来源的许可说明，未确认许可的内容只作方法研究。

| 参考 Skill 与固定版本 | 拆成哪些能力 | 由哪些自有入口承担 |
|---|---|---|
| [last30days](https://github.com/mvanhorn/last30days-skill/blob/930df75c30e135cb812d0284cbf1a33d536b7f07/skills/last30days/SKILL.md) · `930df75c` | 界定实体和时间窗，选择渠道，合并同源内容，对比争议与反证，复用追问结果 | `szw-research` 预研与查证，`szw-discuss` 选角度，`szw-review` 核时效，`szw-evidence-bank` 管理复用 |
| [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/be2a406907dbc61b73e6827ded415c96139d13a2/content-research-writer/SKILL.md) · `be2a4069` | 共同拟纲，定位缺证，改进开头，逐节反馈，引文管理，多稿修订 | `szw-discuss` → `szw-research` → `szw-outline` → `szw-write` → `szw-review` |
| [humanizer](https://github.com/blader/humanizer/blob/a7d8ee075f06e624024beac0d4485b179a5e16ab/SKILL.md) · `a7d8ee07` | 识别写给谁，处理空泛铺垫、借权威、机械节奏和对话残留，对照原意回读 | `szw-init` 收集样稿，`szw-write` 限定范围润色，`szw-review` 复核改动 |
| [humanizer-zh](https://github.com/op7418/Humanizer-zh/blob/f4518a8eab97b8bfebc66a89d34320a89bef6930/SKILL.md) · `f4518a8e` | 按中文文体校正句式、指代、标点与混排，检查否定、时态和确定程度 | `szw-config` 选择语言，`szw-write` 按段编辑，`szw-review` 保护原意，`szw-quick` 复用规则 |
| [copywriting](https://github.com/coreyhaines31/marketingskills/blob/913b9028f33948979784d5fe012f604d42eb9b7c/skills/copywriting/SKILL.md) · `913b9028` | 区分新写、保留原稿和局部改动，将功能转成读者收益，设计标题、开头和下一步 | `szw-discuss` 定读者，`szw-outline` 排论证，`szw-write` 写文案，`szw-review` 查承诺，`szw-publish` 适配平台 |
| [baoyu-article-illustrator](https://github.com/JimLiu/baoyu-skills/blob/bf1ff076e25f8da4a339eb1c8cf03361fea5ea4c/skills/baoyu-article-illustrator/SKILL.md) · `bf1ff076` | 判断是否需要图，设计图位与单图说明，处理参考素材、生成、验图、替代文本和链接 | `szw-outline` 标图位，`szw-write` 制作与插入，`szw-review` 验图，`szw-publish` 随稿交付 |

R01 统一核对六份来源，以下六项跟踪实际融入功能的进度。[开发对照](specs/roadmap.md#六项能力的开发对照)列出各包的阅读材料，每个单元的「开发参考 Skill」列标明该读哪些包。M3 通过时逐项核对自有套件的独立运行结果。有后续扩展的条目先注明余项。每次相关单元通过时复核，所列 R 和 M3 全部通过才勾选。

- [ ] **last30days**　R09、R10、R11、R17，扩展到 R25。把近期发现与正式查证分开。能解释查了什么、什么确实变了、哪些只是转载或意见。只问一条材料时不覆盖报告。
- [ ] **content-research-writer**　R07、R10、R11、R12、R13、R16、R17、R19，扩展到 R23、R25、R26。读者问题、主张、来源和章节能逐项对照。逐节协作可中断、可接续，点评不改稿，平台稿的引注可回查。
- [ ] **humanizer**　R06、R07、R14、R17、R18，扩展到 R22。按作者声音处理英文和通用表达，保留有意的节奏、引语、事实边界和指定修改范围。好句可以不改。
- [ ] **humanizer-zh**　R06、R14、R17、R18，扩展到 R22。处理中文长定语、翻译腔、主语和中英混排。保留专业用语、必要的「可能」和随笔语气，只有作者确认的重复偏好才能跨篇使用。
- [ ] **copywriting**　R07、R10、R12、R13、R17、R19，扩展到 R22、R26。标题与导语面向同一位读者，承诺能由正文兑现。行动提示有真实目标和入口，非营销文章允许自然结束。
- [ ] **baoyu-article-illustrator**　R12、R15、R16、R17、R19，扩展到 R23、R26。按信息需要选择图位，分别决定结构、风格、配色和密度，逐图制作、核验、插入和适配。无绘图服务时可做简单图解，其他素材明确标为待制作。

## A · 收敛范围

- [x] **W01** · 2026-12-16 10:29 · [R01](specs/roadmap.md#r01)　<a id="w01"></a>建立命令清单、既有脚本退出码和示例输出的回归基线，标明已实现、拟合并和待补齐的能力。逐个检查六份样本的适用场景、依赖和许可。
- [x] **W02** · 2026-12-16 12:24 · [R02](specs/roadmap.md#r02)　<a id="w02"></a>解除建栏、双指引刷新和选题讨论对 Wiki 和 Vault 的依赖，保留写作资料。
- [x] **W03** · 2026-12-16 12:24 · [R02](specs/roadmap.md#r02)　<a id="w03"></a>移除 5 个知识库包及其专用设计、计划和模板。将 README、项目指引、蓝图与交接记录改为写作套件口径。

## B · 一套安装与一份共享核心

- [x] **W04** · 2026-12-16 13:50 · [R03](specs/roadmap.md#r03)　<a id="w04"></a>统一十个入口的专栏定位、文章元数据、进度表和阶段产物解析。采用新版 CLI 和同义退出码，旧项目停止访问。
- [x] **W05** · 2026-12-16 13:50 · [R03](specs/roadmap.md#r03)　<a id="w05"></a>统一 11 种状态与带文章标识的下一步。校验提交版本、过期材料和跨工具冲突，验证多文件写入恢复及素材成功登记后移动。
- [x] **W06** · 2026-12-20 19:30 · [R04](specs/roadmap.md#r04)　<a id="w06"></a>整套分发 Skills 与 Python 核心，在项目中实测 Claude Code 与 Codex 发现、升级和调用，个人安装离线验证。Gemini 仅保留共享目录。排除调研副本和外部入口。
- [x] **W07** · 2026-12-20 23:56 · [R05](specs/roadmap.md#r05)　<a id="w07"></a>各指令用带版本的固定产物接续，旧输入直接用，歧义时结构化询问。作者自选工具，自动交接另行授权。

## C · 建立专栏并开始一篇长文

- [x] **W08** · 2026-12-22 17:45 · [R06](specs/roadmap.md#r06)　<a id="w08"></a>扩展 `szw-init` 的建栏和独立指引刷新，支持空目录及作者指定的样稿，初始化后才允许写作。
- [x] **W09** · 2026-12-22 17:45 · [R06](specs/roadmap.md#r06)　<a id="w09"></a>将题材和编辑规则扩展到多个领域，统一编辑规则模板、章节引用与各阶段的读法。
- [x] **W10** · 2026-12-22 19:53 · [R07](specs/roadmap.md#r07)　<a id="w10"></a>升级 `szw-new-article`，从想法或已有初稿建文，保护原件，记录来源。
- [x] **W11** · 2026-12-22 21:53 · [R08](specs/roadmap.md#r08)　<a id="w11"></a>升级 `szw-help`、`szw-progress`，按自然语言或明确命令选步骤，区分推荐与实际执行。
- [x] **W12** · 2026-12-23 11:19 · [R10](specs/roadmap.md#r10)　<a id="w12"></a>扩展 `szw-discuss` 的讨论和独立选题追问，从读者处境和可兑现的承诺确定切口，只追问缺失信息，由作者确认表达意图。
- [x] **W13** · 2026-12-23 14:53 · [R09](specs/roadmap.md#r09)、[R11](specs/roadmap.md#r11)　<a id="w13"></a>升级 `szw-research`，支持近 30 天或指定时段的预研（查找只读，确认后保存）、同源识别、反证和按主张查证，处理离线、冲突与跨篇复用。
- [x] **W14** · 2026-12-23 21:56 · [R12](specs/roadmap.md#r12)　<a id="w14"></a>升级 `szw-outline`，把读者问题、主张、出处、反例与配图建议落实到每一节，作者确认后再起稿或润色。

## D · 续写、返修与交付

- [ ] **W15** · — · [R13](specs/roadmap.md#r13)、[R14](specs/roadmap.md#r14)、[R15](specs/roadmap.md#r15)　<a id="w15"></a>升级 `szw-write`，支持全文与分节写作、逐节反馈、就近引证、标题和开头、中英文润色、按需配图、手改保护与历史快照。已有稿件也必须补齐前置材料。 已通过 R13、R14，待 R15。
- [ ] **W16** · — · [R16](specs/roadmap.md#r16)　<a id="w16"></a>补齐 `szw-pause`、`szw-resume`，能跨会话、跨工具恢复同一篇文章，遇到歧义先让作者选择。
- [ ] **W17** · — · [R17](specs/roadmap.md#r17)　<a id="w17"></a>升级 `szw-review`，按题材复核证据、标题承诺、原意和图文，支持返修复审，绑定作者确认的最终版本。
- [ ] **W18** · — · [R18](specs/roadmap.md#r18)　<a id="w18"></a>串起审稿与下次起稿的风格学习。重复出现的候选经作者确认后，才在本专栏生效。
- [ ] **W19** · — · [R19](specs/roadmap.md#r19)　<a id="w19"></a>补齐 `szw-publish`，适配博客、公众号、X、小红书的标题、引注和图片，生成本地稿，拒绝未经审稿或已过期的终稿。
- [ ] **W20** · — · [R20](specs/roadmap.md#r20)　<a id="w20"></a>补齐 `szw-complete`，区分正常完结与弃稿归档，维护进度表和成品。
- [ ] **W21** · — · [M3](specs/roadmap.md#m3)　<a id="w21"></a>验收长文完整交付。用分析文章和个人随笔分别走通建栏、写作、暂停、换工具、审稿、打包与完结。在从未安装六个参考包的隔离环境中重跑专项样例。

## E · 短评、系列和专栏维护

- [ ] **W22** · — · [R21](specs/roadmap.md#r21)　<a id="w22"></a>补齐 `szw-capture` 的灵感收集，再从收集入口复验 R03 的 `pending/` 到 `done/` 转文、冲突保护和重试去重。
- [ ] **W23** · — · [R22](specs/roadmap.md#r22)　<a id="w23"></a>补齐 `szw-quick`，在已建专栏内写短评，超出范围时保留材料转长文。
- [ ] **W24** · — · [R23](specs/roadmap.md#r23)　<a id="w24"></a>用 `szw-series` 同时承接系列创建和管理，支持计划、关联、排序和完结。
- [ ] **W25** · — · [R24](specs/roadmap.md#r24)　<a id="w25"></a>补齐 `szw-context`、`szw-adr`，让编辑规则及其取舍依据可以互相追溯。
- [ ] **W26** · — · [R25](specs/roadmap.md#r25)　<a id="w26"></a>补齐 `szw-glossary`、`szw-evidence-bank`，维护术语、来源时效与证据退役记录。
- [ ] **W27** · — · [R26](specs/roadmap.md#r26)　<a id="w27"></a>补齐 `szw-retro`、`szw-audit`，从读者反馈和跨篇差异提出修改建议，交由作者决定。
- [ ] **W28** · — · [R27](specs/roadmap.md#r27)　<a id="w28"></a>补齐 `szw-stats`、`szw-summary`，按文章统计进度和平台覆盖，输出指定周期的主题回顾。
- [ ] **W29** · — · [M4](specs/roadmap.md#m4)　<a id="w29"></a>完成 26 项能力和实际入口映射、三种工具安装与六项参考能力独立运行的回归验收，更新使用指南、示例及维护交接记录。

## 验收后立即同步

- **功能单元通过。** 同一次变更更新[路线图验收记录](specs/roadmap.md#验收与待办同步)、本页计数和对应 W。全部关联单元通过才勾选 W，填写最后一个单元通过的时间。部分通过时保留 `—` 和未勾选状态，在条目末尾写清已通过与待完成的编号。
- **关键阶段通过。** 将 M 的完成时间同步到本页进度表，核对该阶段全部 W 和六项参考能力。W21、W29 分别由 M3、M4 的联合验收决定。发现回归时同步撤销受影响的时间与勾选，重算计数，原结果保留在[复审记录](specs/roadmap.md#复审记录)。
- **验收依据。** 遵循[验证约定](specs/tech-stack.md#验证约定)，记录正常与失败路径、文件差异、实际使用的宿主以及未验证环境。已有实现、调研完成或仅部分测试通过均不勾选。
