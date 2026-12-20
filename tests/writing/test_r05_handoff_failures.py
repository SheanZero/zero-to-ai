"""V13–15。候选无写入权。工具、隔离能力或候选失效时拒绝且能本地接续。"""

from __future__ import annotations

import json

from flow import DRAFT, FAILED, FILES, REPAIR, RESEARCH, REVIEW, S, SECTIONS
from output_fixture import stamped
from r05_flow import ANSWERS, HandoffCase


class FailureTests(HandoffCase):
    def test_v14_misplaced_high_issue_cannot_pass_review(self) -> None:
        """交接与本地写回都不能漏掉改成列表、错误标题或移至其他区域的问题。"""
        self.through("write")
        self.configure("review")
        prepared = self.prepare("review")
        notes = "\n## §3 Notes\n- **Verdict**: review_passed\n"
        invalid = [FAILED.replace("#### I1", mark + " I1") + notes for mark in ("##", "###", "#####", "-")]
        for issue in ("- [ ] I1 · HIGH · `fact` · `S2`",
                      "- I1 · __HIGH__ · `fact` · `S2`",
                      "| 编号 | 级别 | 类型 | 位置 |\n|---|---|---|---|\n| I1 | HIGH | `fact` | `S2` |",
                      "- I1 · 🔴\ufe0f HIGH · `fact` · `S2`",
                      "- I1 · ＨＩＧＨ · `fact` · `S2`",
                      "#### I1 · **high** · `fact` · `S2第三段`"):
            invalid.append(FAILED.replace("#### I1 · HIGH · `fact` · `S2`", issue) + notes)
        invalid.extend((REVIEW + notes + "* **I1 · HIGH · `fact` · `S2`**\n",
                        FAILED + "* **Verdict**：`review_passed`\n"))
        for content in invalid:
            with self.subTest(content=content):
                self.handoff(prepared, code=9, sent=True, reply=json.dumps({"content": content}))
                self.local(prepared, content=content, code=5)
                self.local(prepared, content=content, verdict="review_failed", code=5)
        misplaced = FAILED.replace("#### I1", "1. I1")
        self.handoff(prepared, code=9, sent=True, reply=json.dumps({"content": misplaced}))
        self.local(prepared, content=misplaced, verdict="review_failed", code=9)
        self.assertEqual(self.local(prepared, **self.handoff(prepared))["status"], "review_passed")

    def test_v13_v15_preflight_capability_instructions_and_executable_replacement(self) -> None:
        self.submit("discuss")
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                self.configure("research", tool)
                prepared = self.prepare("research")
                self.handoff(prepared)
                for mode in ("unknown", "replace"):
                    self.handoff(prepared, mode=mode, code=9, probe_only=True)
                    self.assertIn("手动", self.message)
        self.configure("research", "codex")
        prepared = self.prepare("research")
        folder = self.home / ".codex"
        folder.mkdir()
        for name in ("AGENTS.md", "AGENTS.override.md"):
            instruction = folder / name
            instruction.write_bytes(b"PRIVATE_OUTPUT")
            self.handoff(prepared, code=9)
            instruction.unlink()
        self.handoff(prepared, mode="action", code=9, sent=True)
        self.handoff(prepared, mode="reasoning")

    def test_v15_no_retry_or_fallback_and_manual_completion(self) -> None:
        """两种受控 CLI 在各阶段均先命中，再逐项制造故障。结尾用本地结果和原版本提交。"""
        self.submit("discuss")
        for stage in ANSWERS:
            if stage == "write":
                self.submit("outline")
            for tool in ("claude", "codex"):
                self.configure(stage, tool, "sample-2")
                prepared = self.prepare(stage)
                self.handoff(prepared)
                for mode in ("missing", "timeout", "failure", "empty", "malformed", "wrong"):
                    with self.subTest(tool=tool, stage=stage, mode=mode):
                        reply = None
                        if mode == "missing":
                            moved = (self.bin / tool).rename(self.base / tool)
                        elif mode == "malformed":
                            reply = "PRIVATE_OUTPUT {"
                        elif mode == "wrong":
                            wrong = REVIEW if stage == "research" else RESEARCH
                            reply = json.dumps({"content": wrong + "PRIVATE_OUTPUT\n"})
                        try:
                            self.handoff(prepared, mode=mode, reply=reply, code=9, sent=mode != "missing")
                        finally:
                            if mode == "missing":
                                moved.rename(self.bin / tool)
                        for word in (S, stage, tool, "sample-2", "手动",
                                     "C1" if stage == "research" else "S2"):
                            self.assertIn(word, self.message)
                        if mode == "timeout":
                            self.assertIn("超时", self.message)
            self.local(prepared)
            self.assertEqual((self.article / FILES[stage]).read_bytes(), stamped(ANSWERS[stage]).encode())
        self.command("progress", "validate")

    def test_v14_no_extra_fields_or_instructions_and_exact_stage_structure(self) -> None:
        """只给格式正确的正文。不采纳外部确认、推进、写入、版本或额外工具请求。"""
        marker = self.base / "would_execute"
        extras = dict(confirmed=True, user_decision="accept", version="PRIVATE_OUTPUT",
                      advance_status_to="draft_done", evidence_bank_writes=[], style_candidates=[],
                      command=f"/usr/bin/touch {marker}")
        self.submit("discuss")
        for stage, content in ANSWERS.items():
            if stage == "write":
                self.submit("outline")
            self.configure(stage, "claude" if stage == "write" else "codex")
            prepared = self.prepare(stage)
            for key, value in extras.items():
                with self.subTest(stage=stage, extra=key):
                    self.handoff(prepared, code=9, sent=True,
                                 reply=json.dumps({"content": content, key: value}))
                    self.assertFalse(marker.exists())
            for field in ("auto", "tool", "model", "confirmed", "content"):
                self.handoff(prepared, code=9, request={"version": prepared["version"], field: "a"})
            if stage != "research":
                self.handoff(prepared, code=9, request=dict(version=prepared["version"], claims=["C1"]))
            self.submit(stage)
        invalid = {
            "research": [RESEARCH.replace("C2", "C9"), RESEARCH.replace(": L", ": A"),
                         RESEARCH.replace("首次九秒，第二次五秒。", "无")],
            "write": [DRAFT.replace(SECTIONS["S2"], ""), DRAFT.replace("§2.", "§4.")],
            "review": [FAILED.replace("S2", "S9"), FAILED + "- **Verdict**: review_passed\n",
                       "## §1 Phase 1 — Skeptical Review\n"],
        }
        for stage, bodies in invalid.items():
            prepared = self.prepare(stage)
            for body in bodies:
                self.handoff(prepared, code=9, sent=True, reply=json.dumps({"content": body}))
        section = self.prepare("write", section="S2")
        bad = [None, 1, ["PRIVATE_OUTPUT"], "", " \n", SECTIONS["S1"], DRAFT, REPAIR + SECTIONS["S3"]]
        for body in bad:
            self.handoff(section, code=9, sent=True, reply=json.dumps({"content": body}))
        self.handoff(section, code=9, sent=True, reply='{"content":"PRIVATE_OUTPUT","content":'
                     + json.dumps(REPAIR) + '}')
        self.handoff(section)
