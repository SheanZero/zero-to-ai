"""R13 V14、V15。写稿交接带承诺、读者收获和方式，可以只交接还没写的一节。期望材料在本文件手写。"""

from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import unittest

from flow import BRIEF
from output_fixture import KIND
from r05_flow import HandoffCase
from r13_flow import (DRAFT, FILES, HEAD, ONE, ORIGINAL, OUTLINE, REPAIR, S, S1, S2, S3, SCOPE, DraftCase, PartialCase, arguments)
from test_r02_scope import WRITE
from test_r05_handoff_materials import CARDS, CLAIMS, SLICES, THESIS
from test_r06_docs import paragraphs, read, rows

PROMISE = "开头说明两次运行差在哪里，读完能照着记录自己的构建。"
PAYOFF = "读者下次看到构建变快时，会先核对缓存状态。"
KEEPING = ("保留数字、引语、链接、归因、否定、条件和作者口吻", "没有问题的段落原样返回", "不补事实")
# 基线 2d01070 对同一份专栏发出的标准输入摘要。
UNCHANGED = {"research": "92446cc9b28dd12d77f36fb5eaaf6eb04aaf738a989fd1e4dcd5fb6cb5425165",
             "review": "127efce62407ad878c3475b80b1ac7f3cfbbd000af57d26ccab234db0b4f378f"}


class ModeCase(HandoffCase, DraftCase):
    def send(self, content: str, *, section: str | None = None, mode: object = None, **options) -> dict:
        """准备并交接写稿。mode 为 None 时省略，由核心按正文是否齐全决定。"""
        prepared = self.prepare("write", section=section)
        request = {"version": prepared["version"], **({} if mode is None else {"mode": mode})}
        self.handoff(prepared, request=request, reply=json.dumps({"content": content}), **options)
        return prepared

    def got(self, mode: str, sections: tuple[str, ...] = ("S1", "S2", "S3"), **expected) -> None:
        message = dict(self.received)
        task = message.pop("task")
        claims = ("C1",) if sections == ("S1",) else ("C2",) if sections == ("S3",) else ("C1", "C2")
        self.assertEqual(message, {
            "stage": "write", "writing_lang": "zh", "article_type": KIND, "intent": THESIS, "promise": PROMISE,
            "payoff": PAYOFF, "mode": mode, "outline": {sid: SLICES[sid] for sid in sections},
            "claims": {cid: CLAIMS[cid] for cid in claims}, "evidence": [CARDS[int(cid[1]) - 1] for cid in claims], **expected})
        self.assertIn("同一承诺", task)
        self.assertIn(f"mode 为 {mode}", task)
        for phrase in KEEPING:
            self.assertEqual(phrase in task, mode != "draft", phrase)

    def same(self, prepared: dict, mode: str) -> None:
        """省略方式时与准备给出的建议出自同一个判断。"""
        self.assertEqual(self.received["mode"], mode)
        self.assertEqual(prepared["context"]["mode_recommendation"], "polish" if mode == "polish" else "both")


class ModeTests(ModeCase):
    def setUp(self) -> None:
        super().setUp()
        self.configure("write")

    def test_v14_whole_article(self) -> None:
        self.same(self.send(DRAFT), "draft")
        self.got("draft")
        self.send(DRAFT, mode="both")
        self.got("both")
        self.save(DRAFT)
        self.same(self.send(DRAFT), "polish")
        self.got("polish", draft=DRAFT)
        for mode in ("draft", "polish", "both"):
            self.send(DRAFT, mode=mode)
            self.got(mode, draft=DRAFT)

    def test_v14_one_section_of_a_finished_draft(self) -> None:
        self.save(DRAFT)
        self.same(self.send(REPAIR, section="S2"), "polish")
        self.got("polish", ("S2",), section="S2", draft=S2)
        self.send(REPAIR, section="S2", mode="draft")
        self.got("draft", ("S2",), section="S2", draft=S2)

    def test_v14_the_first_section_without_a_draft(self) -> None:
        prepared = self.send(REPAIR, section="S2")
        self.same(prepared, "draft")
        self.got("draft", ("S2",), section="S2")
        result = self.local(prepared, content=REPAIR, mode="draft")
        self.assertEqual((result["status"], self.draft()), ("drafting", REPAIR))

    def test_v14_an_unfinished_draft(self) -> None:
        self.save(ONE, partial=True)
        prepared = self.send(S3, section="S3")
        self.same(prepared, "draft")
        self.got("draft", ("S3",), section="S3")
        self.assertEqual(self.local(prepared, content=S3)["status"], "drafting")
        self.assertEqual(self.draft(), ONE + S3)
        self.same(self.send(S1, section="S1"), "polish")
        self.got("polish", ("S1",), section="S1", draft=S1)
        prepared = self.send(DRAFT)
        self.same(prepared, "draft")
        self.got("draft", draft=ONE + S3)
        self.assertEqual(self.local(prepared, content=DRAFT)["status"], "draft_done")

    def test_v14_an_expired_draft_is_not_sent(self) -> None:
        self.save(DRAFT)
        self.submit("outline", content=OUTLINE + "\n## §3 Decision Log\n没有搁置的主张。\n")
        self.same(self.send(DRAFT), "draft")
        self.got("draft")

    def test_v14_research_and_review_are_sent_as_before(self) -> None:
        self.configure("research")
        self.configure("review")
        self.command(*arguments("discuss", prepare=True))
        for stage in ("research", "review"):
            with self.subTest(stage=stage):
                if stage == "review":
                    self.submit("outline")
                    self.submit("write")
                found = []
                unlink = Path.unlink

                def keep(path: Path, *args, **options) -> None:
                    if path == self.log:
                        found.append(json.loads(path.read_bytes().splitlines()[-1])["data"])
                    unlink(path, *args, **options)

                Path.unlink = keep
                try:
                    self.handoff(self.prepare(stage))
                finally:
                    Path.unlink = unlink
                self.assertEqual(sha256(found[0].encode()).hexdigest(), UNCHANGED[stage])
                self.assertFalse(self.received.keys() & {"promise", "payoff", "mode"})


class RefusalTests(ModeCase):
    def setUp(self) -> None:
        super().setUp()
        self.configure("write")

    def refused(self, *words: str, **options) -> None:
        self.send(DRAFT, code=9, sent=False, **options)
        for word in ("手动", *words):
            self.assertIn(word, self.message)

    def test_v15_polish_needs_a_complete_valid_text(self) -> None:
        self.refused("polish", mode="polish")
        self.refused("polish", "S2", mode="polish", section="S2")
        self.save(ONE, partial=True)
        self.refused("polish", "S2、S3", mode="polish")
        self.refused("polish", "S2", mode="polish", section="S2")
        self.save(S2, section="S2")
        self.save(S3, section="S3")
        self.submit("outline", content=OUTLINE + "\n## §3 Decision Log\n没有搁置的主张。\n")
        self.refused("polish", "过期", mode="polish")

    def test_v15_invalid_modes(self) -> None:
        self.save(DRAFT)
        prepared = self.prepare("write")
        for mode in ("rewrite", "", None, True, 1, ["draft"], "Draft"):
            with self.subTest(mode=mode):
                self.handoff(prepared, code=9, sent=False, request={"version": prepared["version"], "mode": mode})
                for word in ("draft、polish 或 both", "手动"):
                    self.assertIn(word, self.message)
        self.configure("research")
        self.configure("review")
        for stage in ("research", "review"):
            with self.subTest(stage=stage):
                prepared = self.prepare(stage)
                self.handoff(prepared, code=9, sent=False, request={"version": prepared["version"], "mode": "draft"})
                self.assertIn("手动", self.message)
        self.handoff(prepared, code=9, sent=False, request={"version": prepared["version"], "mode": "draft", "bridges": []})

    def test_v15_private_text_in_the_promise_or_payoff(self) -> None:
        for title, text in (("Promise", PROMISE), ("Reader Payoff", PAYOFF)):
            for private in ("/Users/PRIVATE_NAME/note.md", "token=TEST_SECRET", "https://example.org/a?key=TEST_SECRET"):
                with self.subTest(title=title, private=private):
                    self.submit("discuss", content=BRIEF.replace(text, f"见 {private}"))
                    self.submit("research")
                    self.submit("outline")
                    self.refused()

    def test_v15_candidates_for_another_section(self) -> None:
        for draft in (None, ONE, DRAFT):
            if draft:
                self.save(draft, **({"partial": True} if draft == ONE else {}))
            for name, content in (("other", S1), ("two", S2 + S3), ("whole", DRAFT), ("lead", "先说一句。\n\n" + S2),
                                  ("heading", S2 + "## 附录\n一句。\n"), ("bare", "## §2. 对照\n"), ("unknown", "## §9. 多出\n一句。\n")):
                with self.subTest(draft=draft, name=name):
                    self.send(content, section="S2", code=9, sent=True)
                    self.assertIn("手动", self.message)
        self.send(ONE, code=9, sent=True)

    def test_v15_nothing_is_sent_without_permission(self) -> None:
        self.configure("write", enabled=False)
        self.refused("未授权")
        self.refused("未授权", section="S2")
        self.refused("未授权", section="S2", mode="draft")
        self.command(*arguments("write", prepare=True, section="S9"), code=9)


class ImportedTests(ModeCase, PartialCase):
    """原稿、衔接改动和保留的节都带独有标记，只有 S3 可以发送。"""

    TEXT = ORIGINAL.replace("出门前", "PRIVATE_LEAD 出门前").replace("旧的背景", "PRIVATE_KEPT 旧的背景").replace(
        "都不清楚", "PRIVATE_OLD 都不清楚")
    SCOPE = SCOPE
    BRIDGE = {"before": "上面说的三样东西都带了。", "after": "PRIVATE_BRIDGE 上面说的两样东西都带了。"}
    NEW = "## §3. 要花多少\n不用花钱。\n"

    def setUp(self) -> None:
        PartialCase.setUp(self)
        self.configure("write")

    def clean(self) -> None:
        sent = json.dumps(self.received, ensure_ascii=False)
        for private in ("PRIVATE_", "bridges", "original_draft", "Original", "三样", "两样", "办证记"):
            self.assertNotIn(private, sent)
        self.assertEqual(list(self.received["outline"]), ["S3"])
        self.assertEqual((self.received["promise"], self.received["payoff"]), (PROMISE, PAYOFF))

    def test_v14_the_first_section_of_an_imported_draft_with_a_lead(self) -> None:
        prepared = self.send(self.NEW, section="S3")
        self.same(prepared, "draft")
        self.clean()
        self.assertNotIn("draft", self.received)
        result = self.local(prepared, content=self.NEW, mode="draft")
        self.assertEqual(result["status"], "drafting")
        lead = self.given()["preface"]
        self.assertIn("PRIVATE_LEAD", lead)
        self.assertEqual(self.draft(), lead + self.NEW)

    def test_v14_recorded_bridges_and_kept_sections_stay_local(self) -> None:
        body = self.whole().replace(*self.BRIDGE.values())
        self.save(body, bridges=[self.BRIDGE], confirmed=True)
        prepared = self.send(self.NEW, section="S3")
        self.same(prepared, "polish")
        self.clean()
        self.assertEqual(self.received["draft"].strip(), self.composed()["S3"].strip())
        for section in ("S1", "S2", "S4"):
            self.send(self.NEW, section=section, code=9, sent=False)
            self.assertIn(section, self.message)


class ScopeDocTests(unittest.TestCase):
    def test_v15_every_description_names_the_new_material(self) -> None:
        places = {"szw-config/SKILL.md": rows(read(WRITE / "szw-config/SKILL.md"), "写稿")}
        for name, mark in (("szw-config/references/config-schema.md", "**核对发送范围。**"),
                           ("szw-write/SKILL.md", "核心仅取"),
                           ("szw-write/references/write-schema.md", "写稿交接发送"),
                           ("szw-write/references/section-naming.md", "只交接 S2")):
            places[name] = [text for text in paragraphs(read(WRITE / name)) if mark in text]
        for name, found in places.items():
            with self.subTest(place=name):
                self.assertEqual(len(found), 1)
                for phrase in ("承诺", "读者收获", "方式"):
                    self.assertIn(phrase, found[0])
                told = [text for text in paragraphs(read(WRITE / name)) if "升级后第一次交接前" in text]
                self.assertTrue(any(all(phrase in text for phrase in ("承诺", "读者收获", "方式", "作者", "手动"))
                                    for text in told), told)

    def test_v14_the_optional_mode_is_documented(self) -> None:
        text = read(WRITE / "szw-write/references/write-schema.md")
        for phrase in ('{"version":"<version>","mode":"polish"}', "省略 `mode`", "查证和审稿的交接不接受"):
            self.assertIn(phrase, text)
        config = read(WRITE / "szw-config/references/config-schema.md")
        for phrase in ("`manual`", "`kept`", "跳过", "可能不是 `context.history.latest` 那一份"):
            self.assertIn(phrase, config)


if __name__ == "__main__":
    unittest.main()
