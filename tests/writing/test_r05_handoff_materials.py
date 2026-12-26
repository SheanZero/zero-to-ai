"""V12、V13、V24–26。逐字段对照受控程序实际收到的 JSON 与合成记录。"""

from __future__ import annotations

import json

from flow import (BRIEF, DRAFT, EVIDENCE, FILES, HISTORY, OUTLINE, RESEARCH, S,
                  SECTIONS, STYLE, T, new)
from output_fixture import KIND, stamped
from r05_flow import HandoffCase

CLAIMS = {"C1": "第二次构建快了四秒。", "C2": "两次运行的缓存状态不同。"}
SOURCES = [
    dict(claim="C1", title="耗时 (2026-12-16)", url="https://example.org/build-time",
         quote="首次九秒，第二次五秒。", confidence="high"),
    dict(claim="C2", title="命中 (2026-12-16)", url="https://example.org/cache",
         quote="先未命中后命中。", confidence="medium"),
]
SINGLE = RESEARCH.partition("### C2")[0]
# 手写期望，不从夹具派生，否则发现不了整段发送的内容变化。
CARDS = ["### C1 — 耗时\n- **Claim C1**: 第二次构建快了四秒。\n"
         "- **Evidence Available**: 首次九秒，第二次五秒。\n"
         "- **Source**: 作者的构建记录 | 用时两行 | 2026-12-10 | unknown | 2026-12-10 | author\n"
         "- **Counter Evidence**: 只有两次记录，差值也可能来自并行任务。\n"
         "- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L",
         "### C2 — 缓存\n- **Claim C2**: 两次运行的缓存状态不同。\n"
         "- **Evidence Available**: 构建记录先显示未命中，后显示命中。\n"
         "- **Source**: 作者的构建记录 | 缓存两行 | 2026-12-10 | unknown | 2026-12-10 | author\n"
         "- **Counter Evidence**: 未找到。看过两次运行的全部记录。\n"
         "- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L"]
SLICES = {"S1": "### §1. 计时\n- **Reader question**：两次构建差了多少？\n- **Core claim**：C1\n"
                "- **Source**：C1 | 作者的构建记录 | 用时两行\n- **Counterargument**：只有两次记录，差值会波动。\n"
                "- **Reader payoff**：知道差值从哪两行来。",
          "S2": "### §2. 对照\n- **Reader question**：两次运行的条件一样吗？\n- **Core claim**：C1 + C2\n"
                "- **Source**：C1 | 作者的构建记录 | 用时两行\n- **Source**：C2 | 作者的构建记录 | 缓存两行\n"
                "- **Counterargument**：并行任务也可能影响用时。\n- **Reader payoff**：先核对缓存状态，再比较用时。",
          "S3": "### §3. 复测\n- **Reader question**：怎样再测一次才可比？\n- **Core claim**：C2\n"
                "- **Source**：C2 | 作者的构建记录 | 缓存两行\n- **Counterargument**：缓存之外的条件也要固定。\n"
                "- **Reader payoff**：照着固定条件重测。"}
THESIS = "把构建耗时拆开看，才能解释两次运行的差异。"
STYLE_RULE = "句子简短，保留具体数字。"
# 只有写稿带这两项和 mode。
AIM = dict(promise="开头说明两次运行差在哪里，读完能照着记录自己的构建。",
           payoff="读者下次看到构建变快时，会先核对缓存状态。")


def record(source: dict, slug: str = S) -> str:
    """手工构造规范磁盘记录，避免依赖生产端的格式化实现。"""
    return ("### {title}\n- **URL**: {url}\n- **Quote**: > {quote}\n"
            "- **Confidence**: {confidence}\n- **Used in**: `{slug}` "
            "(claim {claim}, added 2026-12-16)\n\n").format(slug=slug, **source)


class MaterialTests(HandoffCase):
    def compare(self, stage: str, **expected) -> None:
        """材料字段和值精确相等。任务说明只检查关键约束，不绑定提示词逐字排版。"""
        message = self.received.copy()
        instruction = message.pop("task")
        self.assertIn("content", instruction)
        self.assertNotIn(S, instruction)
        self.assertEqual(message, dict(stage=stage, writing_lang="zh", article_type=KIND, **expected))

    def private_context(self) -> None:
        """让错误地传递准备结果、整个资料库或其他稿件的实现产生独有标记。"""
        self.command(*new(T), readonly=False)
        (self.root / "articles" / T / FILES["write"]).write_bytes(b"PRIVATE_OTHER_DRAFT")
        path = self.article / "ARTICLE.md"
        path.write_bytes(path.read_bytes().replace(b"## Source Material\n",
                                                   b"## Source Material\nPRIVATE_SOURCE\n"))
        config = json.loads(self.config.read_bytes())
        config["custom"] = "PRIVATE_CONFIG"
        self.config.write_bytes(json.dumps(config).encode())
        (self.root / STYLE).write_text(
            f"## Stable Patterns（作者已确认）\n{STYLE_RULE}\n## 候选\nPRIVATE_STYLE\n", encoding="utf-8")
        history = self.root / HISTORY
        history.mkdir(exist_ok=True)
        (history / "INDEX.md").write_bytes(
            b"# PRIVATE_HISTORY\n\n| # | When | Mode | Target | Sections | Diff summary |\n"
            b"|---|---|---|---|---|---|\n")
        (self.root / "EDITORIAL_CONTEXT.md").write_bytes(b"PRIVATE_EDITORIAL")
        (self.root / ".zero/evidence/other.md").write_bytes(b"PRIVATE_UNRELATED")

    def test_v12_v25_exact_sources_by_article_and_claim_even_after_full_report(self) -> None:
        self.submit("discuss")
        self.configure("research", "codex", "demo-1")
        self.private_context()
        other = dict(SOURCES[0], quote="PRIVATE_OTHER_C1")
        path = self.root / EVIDENCE
        path.write_text(record(SOURCES[0]) + record(other, T) + record(SOURCES[1]), encoding="utf-8")
        prepared = self.prepare("research")
        self.assertIn("PRIVATE_SOURCE", prepared["article"]["source_material"])
        self.assertIn("PRIVATE_OTHER_C1", prepared["context"]["evidence"][EVIDENCE])
        self.handoff(prepared)
        self.compare("research", claims=CLAIMS, evidence=SOURCES)
        version = prepared["version"]
        for invalid in (["C99"], [], ["C1", "C1"], None, "C1", [[]], ["C1", "C99"]):
            with self.subTest(invalid=invalid):
                self.handoff(prepared, code=9, request=dict(version=version, claims=invalid))
        for full in (False, True):
            if full:
                self.local(prepared, evidence_bank_writes=[])
                prepared = self.prepare("research")
            selected = dict(version=prepared["version"], claims=["C1"])
            self.handoff(prepared, request=selected, reply=json.dumps({"content": SINGLE}))
            self.compare("research", claims={"C1": CLAIMS["C1"]}, evidence=SOURCES[:1])
            self.handoff(prepared, request=selected, code=9, sent=True)  # C1 请求不能夹带 C2
        self.assertEqual((self.article / FILES["research"]).read_bytes(), stamped(RESEARCH).encode())

    def test_v13_switch_tools_for_each_stage_whole_and_section(self) -> None:
        self.submit("discuss")
        self.private_context()
        full = dict(intent=THESIS, claims=CLAIMS, evidence=CARDS, outline=SLICES)
        for stage in ("research", "write", "review"):
            if stage == "write":
                self.submit("outline")
            for tool, model in (("codex", "default"), ("claude", "named-2")):
                self.configure(stage, tool, model)
                prepared = self.prepare(stage)
                self.handoff(prepared)
                if stage == "research":
                    self.compare(stage, claims=CLAIMS, evidence=[])
                elif stage == "write":
                    self.compare(stage, **full, **AIM, mode="draft", style=STYLE_RULE)
                else:
                    self.compare(stage, **full, draft=DRAFT)
            self.local(prepared)
            if stage == "write":
                for tool, model in (("claude", "default"), ("codex", "named-3")):
                    self.configure(stage, tool, model)
                    self.handoff(self.prepare("write", section="S2"))
                    self.compare("write", intent=THESIS, claims=CLAIMS, evidence=CARDS,
                                 outline={"S2": SLICES["S2"]}, section="S2",
                                 draft=SECTIONS["S2"], style=STYLE_RULE, **AIM, mode="polish")

    def test_v24_third_claim_single_card_and_mixed_card(self) -> None:
        self.configure("write")
        third = "第三条主张 THIRD_CLAIM。"
        claims = dict(CLAIMS, C3=third)
        self.submit("discuss", content=BRIEF + "- " + third + "\n")
        separate = (f"### C3 — 复测\n- **Claim C3**: {third}\n- **Evidence Available**: THIRD_ONLY_457\n"
                    "- **Source**: 作者的复测记录 | 全文 | 2026-12-10 | unknown | 2026-12-10 | author\n"
                    "- **Counter Evidence**: 只复测了一次。\n"
                    "- **Confidence**: high\n- **Conflict**: none\n- **Risk**: L")
        combined = (CARDS[0].replace("### C1", "### C1 + C3").replace("九秒", "九秒 THIRD_ONLY_457")
                    .replace("- **Evidence", f"- **Claim C3**: {third}\n- **Evidence"))
        for mixed, cards, update in ((False, CARDS + [separate], {}),
                                     (True, [combined, CARDS[1]], {"updated_claims": ["C1", "C3"]})):
            with self.subTest(mixed=mixed):
                # C3 的出处随所在的卡片变化，两轮各用与 02 相配的大纲。
                place = "C3 | 作者的构建记录 | 用时两行" if mixed else "C3 | 作者的复测记录 | 全文"
                slices = dict(SLICES, S3=SLICES["S3"].replace("C2 | 作者的构建记录 | 缓存两行", place)
                              .replace("**Core claim**：C2", "**Core claim**：C3"))
                outline = OUTLINE.replace(SLICES["S3"], slices["S3"])
                report = "## §1 Evidence Cards\n" + "\n".join(cards) + "\n"
                self.submit("research", content=report, **update)
                self.submit("outline", content=outline)
                self.handoff(self.prepare("write"))
                self.compare("write", intent=THESIS, claims=claims, evidence=cards, outline=slices, **AIM, mode="draft")
                self.submit("write")
                prepared = self.prepare("write", section="S2")
                if mixed:
                    self.handoff(prepared, code=9)
                    self.assertIn("手动", self.message)
                else:
                    self.handoff(prepared)
                    self.compare("write", intent=THESIS, claims=CLAIMS, evidence=CARDS,
                                 outline={"S2": SLICES["S2"]}, section="S2", draft=SECTIONS["S2"],
                                 **AIM, mode="polish")

    def private_markers(self) -> tuple[str, ...]:
        return (self.root.as_uri() + "/PRIVATE_FILE", "https://demo:TEST_SECRET@example.org/",
                "https://example.org/log?token=TEST_SECRET", str(self.root / "PRIVATE_NOTE"))

    def test_v26_selected_sources_rejected_and_old_numbering_not_reused(self) -> None:
        self.configure("research")
        self.submit("discuss")
        path = self.root / EVIDENCE
        for n, marker in enumerate(self.private_markers()):
            source = {**SOURCES[0], "url" if n != 3 else "quote": marker}
            path.write_text(record(source) + record(SOURCES[1]), encoding="utf-8")
            prepared = self.prepare("research")
            self.handoff(prepared, request=dict(version=prepared["version"], claims=["C1"]), code=9)
            self.assertIn("手动", self.message)
        path.write_text(record(SOURCES[0]) + record(SOURCES[1]), encoding="utf-8")
        self.handoff(self.prepare("research"))
        self.compare("research", claims=CLAIMS, evidence=SOURCES)
        changed = BRIEF.partition("- ")[0] + "- " + CLAIMS["C2"] + "\n- " + CLAIMS["C1"] + "\n"
        self.submit("discuss", content=changed)
        swapped = RESEARCH.replace(CLAIMS["C1"], "临时").replace(CLAIMS["C2"], CLAIMS["C1"]).replace("临时", CLAIMS["C2"])
        self.handoff(self.prepare("research"), reply=json.dumps({"content": swapped}))
        self.compare("research", claims=dict(C1=CLAIMS["C2"], C2=CLAIMS["C1"]), evidence=[])

    def test_v26_embedded_urls_are_checked_past_punctuation_in_quotes(self) -> None:
        """仅改引文里的链接，独立 URL 字段始终公开。拒绝时连版本探测都不允许。"""
        self.configure("research")
        self.submit("discuss")
        path = self.root / EVIDENCE
        for tail in ("/a,b?X-Amz-Signature=TEST_SECRET", "/build;run=1?sig=TEST_SECRET",
                     "/x)?sig=TEST_SECRET", "/x'y?sig=TEST_SECRET", '/x"y?sig=TEST_SECRET',
                     "/x]?sig=TEST_SECRET", "/x&amp;#59;y?sig=TEST_SECRET", "/x,y#TEST_SECRET",
                     "/x&amp;Tab;?sig=TEST_SECRET", "/x&amp;#32;#TEST_SECRET",
                     ",dev:TEST_SECRET!@example.org/", ":8443/TEST_SECRET", "/x,/private/TEST_SECRET"):
            with self.subTest(tail=tail):
                source = dict(SOURCES[0], quote="日志 https://example.org" + tail)
                path.write_text(record(source), encoding="utf-8")
                prepared = self.prepare("research")
                self.handoff(prepared, code=9, request=dict(version=prepared["version"], claims=["C1"]))
                self.assertIn("手动", self.message)
        safe = dict(SOURCES[0], quote="见[日志](https://example.org/build)。 <http://example.org/cache>，"
                                     " 另见 “https://docs.example.org/v1/guide.html”。")
        path.write_text(record(safe), encoding="utf-8")
        self.handoff(self.prepare("research"))
        self.compare("research", claims=CLAIMS, evidence=[safe])

    def declared(self, stage: str) -> dict:
        """测试文本只落在 C1 里，已有 02 时声明它。"""
        return {"updated_claims": ["C1"]} if stage == "research" and (self.article / FILES[stage]).exists() else {}

    def test_v26_each_selected_claim_outline_card_and_draft_blocks_delivery(self) -> None:
        """逐项真实提交受保护文本。S2 和审稿都有完整、有效的 01–04，拒绝与版本无关。"""
        for stage in ("research", "write", "review"):
            self.configure(stage)
        originals = dict(discuss=BRIEF, research=RESEARCH, outline=OUTLINE, write=DRAFT)
        # 逐层向下验证。恢复刚改的上游后，下一组从失效的首个下游重新提交。
        remaining = list(originals)
        for target, word in (("discuss", "快了"), ("research", "首次"),
                             ("outline", "对照"), ("write", "只用")):
            for marker in (*self.private_markers(), "https://example.org/a,b?sig=TEST_SECRET"):
                with self.subTest(target=target, marker=marker):
                    for stage in remaining:
                        body = originals[stage]
                        if (target, stage) == ("discuss", "research"):
                            body = body.replace(word, marker)  # 02 须照抄改过的主张原文
                        self.submit(stage, content=body.replace(word, marker) if stage == target else body,
                                    **self.declared(stage))
                    requests = [self.prepare("write", section="S2"), self.prepare("review")]
                    if target == "discuss":
                        requests.append(self.prepare("research"))
                    for prepared in requests:
                        self.assertIn(marker, prepared["artifacts"]["files"][target])
                        self.handoff(prepared, code=9)
                        self.assertIn("手动", self.message)
            self.submit(target, content=originals[target], **self.declared(target))
            remaining.remove(target)
        for prepared in (self.prepare("research"), self.prepare("write", section="S2"),
                         self.prepare("review")):
            self.handoff(prepared)
