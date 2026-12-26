"""R13 V04、V05。按节写入时，新节按 03 的先后插入，已有的节原位替换，其余字节不变。"""

from __future__ import annotations

import itertools
import re
import unittest

from flow import RESEARCH
from output_fixture import body_digest
from r13_flow import (DRAFT, FILES, HEAD, ONE, OUTLINE, REPAIR, S, S1, S2, S3, DraftCase, stamped)

ORDER = ("S2", "S1", "S3")
# 正文带 CRLF、emoji 和围栏里的节标题，都不能影响定位。
TEXTS = {"S1": "## §1. 计时\r\n第一次九秒 ⏱️。\r\n```md\r\n## §9. 示例\r\n```",
         "S2": "## §2. 对照\n第二次五秒。\n~~~\n## 附录\n~~~", "S3": "## §3. 复测\n再测一次 🧪。"}
APPENDIX = "## 附录\n计时单位为秒。\n"


def shuffled() -> str:
    """03 的节号先后为 S2、S1、S3。"""
    head, one, rest = OUTLINE.partition("### §1.")
    first, two, rest = rest.partition("### §2.")
    second, three, third = rest.partition("### §3.")
    return head + two + second + one + first + three + third


class InsertTests(DraftCase):
    def setUp(self) -> None:
        super().setUp()
        self.submit("outline", content=shuffled())

    def whole(self, *skip: str) -> str:
        return HEAD + "".join(f"{TEXTS[sid]}\n\n" for sid in ORDER if sid not in skip) + APPENDIX

    def test_v04_new_sections_follow_the_outline(self) -> None:
        self.assertEqual(list(self.prepare("write")["artifacts"]["outline"]), list(ORDER))
        for missing in ORDER:
            with self.subTest(missing=missing):
                before = self.whole(missing)
                self.submit("outline", content=shuffled() + f"## §3 Decision Log\n重写 {missing}。\n")
                self.save(before, partial=True)
                self.assertEqual(self.detail()["artifacts"]["sections_missing"], [missing])
                result = self.save(TEXTS[missing], section=missing)
                self.assertEqual(result["status"], "draft_done")
                text = self.draft()
                following = [TEXTS[sid] for sid in ORDER[ORDER.index(missing) + 1:]] + [APPENDIX]
                at = before.index(following[0])
                newline = "\r\n" if "\r\n" in TEXTS[missing] else "\n"
                self.assertEqual(text, before[:at] + TEXTS[missing] + newline * 2 + before[at:])

    def test_v04_any_order_of_writing_gives_the_outline_order(self) -> None:
        for number, order in enumerate(itertools.permutations(ORDER)):
            with self.subTest(order=order):
                self.submit("outline", content=shuffled() + f"## §3 Decision Log\n第 {number} 轮。\n")
                (self.article / FILES["write"]).unlink(missing_ok=True)
                for section in order:
                    result = self.save(TEXTS[section], section=section)
                self.assertEqual(result["status"], "draft_done")
                found = self.detail()["artifacts"]
                self.assertEqual((list(found["draft"]), found["sections_written"]), (list(ORDER), list(ORDER)))
                text = self.draft()
                for before, after in zip(ORDER, ORDER[1:]):
                    between = text.partition(TEXTS[before])[2].partition(TEXTS[after])[0]
                    self.assertEqual(between.replace("\r\n", "\n"), "\n\n")

    def test_v04_a_draft_without_a_final_newline(self) -> None:
        for ending in ("", "\n", "\r\n", "\n\n", "\n \n"):
            with self.subTest(ending=ending):
                before = HEAD + TEXTS["S2"] + "\n\n## §1. 计时\n九秒。" + ending
                self.submit("outline", content=shuffled() + f"## §3 Decision Log\n结尾 {ending!r}。\n")
                self.save(before, partial=True)
                self.save(TEXTS["S3"], section="S3")
                text = self.draft()
                self.assertTrue(text.startswith(before))
                self.assertTrue(text.endswith(TEXTS["S3"]))
                self.assertRegex(text[len("".join(before.rstrip())):], r"\A(?:\r?\n)[ ]?(?:\r?\n)## §3")
                self.assertEqual(list(self.detail()["artifacts"]["draft"]), list(ORDER))

    def test_v04_a_different_order_in_the_draft_is_kept(self) -> None:
        self.save(HEAD + S3 + "\n" + S2, partial=True)
        self.save(S1, section="S1")
        self.assertEqual(self.draft(), HEAD + S1 + S3 + "\n" + S2)

    def test_v04_replacing_leaves_other_bytes_alone(self) -> None:
        text = self.whole("S3")
        self.save(text, partial=True)
        self.save("## §1. 计时\n第一次用了九秒。\n\n\n", section="S1", mode="polish")
        self.assertEqual(self.draft(), text.replace(TEXTS["S1"], "## §1. 计时\n第一次用了九秒。"))
        self.assertEqual(self.meta()["status"], "drafting")

    def test_v04_a_section_can_start_the_draft(self) -> None:
        for content in (S2, "## §2. 对照\r\n第二次五秒。"):
            with self.subTest(content=content):
                (self.article / FILES["write"]).unlink(missing_ok=True)
                self.save(content, section="S2")
                self.assertEqual((self.article / FILES["write"]).read_bytes(), stamped(content).encode())


class SectionRefusalTests(DraftCase):
    def test_v05_wrong_sections_are_refused(self) -> None:
        for drafted in (False, True):
            with self.subTest(drafted=drafted):
                if drafted:
                    self.save(ONE, partial=True)
                self.refuse_prepare("S9", section="S9")
                for content in (S3, S2 + S3, S2 + "## 附录\n说明。\n", "# 标题\n\n" + S2, "## §2. 对照\n\n", "正文。\n"):
                    with self.subTest(content=content):
                        self.save(content, section="S2", code=5, words=("S2",))
        self.save(S2 + "```\n没有写完\n", section="S2", code=5)

    def test_v05_versions_belong_to_one_section(self) -> None:
        self.save(ONE, partial=True)
        full, second = self.request("write")[1], self.request("write", section="S2")[1]
        for version, section in ((full["version"], "S2"), (second["version"], "S3")):
            self.command("commit", "write", "--slug", S, "--section", section, code=10,
                         data={"version": version, "content": {"S2": S2, "S3": S3}[section], "mode": "draft",
                               "diff_summary": "写一段"})

    def test_v05_expired_drafts_take_no_sections(self) -> None:
        self.save(DRAFT)
        version = self.request("write", section="S2")[1]["version"]
        self.submit("outline", content=OUTLINE.replace("差值会波动", "差值可能波动"))
        for section in ("S1", "S2"):
            self.refuse_prepare("过期", section=section)
        self.command("commit", "write", "--slug", S, "--section", "S2", code=10,
                     data={"version": version, "content": REPAIR, "mode": "polish", "diff_summary": "改一段"})

    def test_v05_invalid_materials_stop_the_first_section(self) -> None:
        """没有 04 时可以按节准备，02 或 03 无效时仍然不行。"""
        self.prepare("write", section="S2")
        path = self.article / FILES["outline"]
        saved = path.read_bytes()
        path.write_bytes(saved + "手改。\n".encode())
        self.refuse_prepare("03-outline.md", section="S2")
        path.write_bytes(saved)
        self.submit("research", content=RESEARCH.replace("只有两次记录", "只有这两次记录"), updated_claims=["C1"])
        self.refuse_prepare("03-outline.md", section="S2")

    def test_v05_an_incomplete_outline_stops_the_first_section(self) -> None:
        """升级前确认的 03 缺必填字段。直接写盘并同步摘要，使它仍然有效。"""
        path, article = self.article / FILES["outline"], self.article / "ARTICLE.md"
        old = body_digest(path.read_bytes())
        path.write_text(stamped(re.sub(r"(?m)^- \*\*Reader payoff\*\*.*\n", "", OUTLINE)), encoding="utf-8")
        article.write_text(article.read_text(encoding="utf-8").replace(old, body_digest(path.read_bytes())), encoding="utf-8")
        self.refuse_prepare("Reader payoff", f"/szw-outline {S}", section="S1")


if __name__ == "__main__":
    unittest.main()
