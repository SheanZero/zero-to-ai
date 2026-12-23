"""R10 V12、V13。01 的四个必填小节在普通提交和手改重验时同样检查，旧 01 不影响下游准备。"""

from __future__ import annotations

from hashlib import sha256
import unittest

from r10_flow import BRIEF, S, SECTIONS, DiscussCase, payload, replaced, stamped

READY, NEW = "2026-12-ready", "2026-12-new"
REASON = "无，本文只写个人感受"


def variants(title: str) -> dict[str, str]:
    """同一节的各种不合格写法。其余三节始终合格，拒绝只能来自这一节。"""
    mark = f"## {title}\n"
    return {
        "缺少": BRIEF.replace(mark, f"### {title}\n"),
        "只在围栏里": BRIEF.replace(mark, f"```md\n{mark}```\n"),
        "只在引用里": BRIEF.replace(mark, f"> {mark}"),
        "只在缩进代码里": BRIEF.replace(mark, f"\n    {mark}"),
        "重复": mark + "再写一遍。\n\n" + BRIEF,
        **{f"按空处理 {body!r}": replaced(title, body)
           for body in ("", "  \t", "无", "- 待定。", "TODO", "（无）", "_（待定）_", "**暂无**", "- 无\n- 待补")},
    }


class SectionTests(DiscussCase):
    def test_v12_bad_sections_are_refused_both_ways(self) -> None:
        self.new(slug=NEW, title="想法稿")
        self.new(slug=READY, title="已有简报")
        self.discuss(READY)
        path = self.stage("discuss", READY)
        original = path.read_bytes()
        for title in SECTIONS:
            for reason, content in variants(title).items():
                with self.subTest(title=title, reason=reason, way="commit"):
                    self.assertNotEqual(content, BRIEF)
                    self.discuss(NEW, content=content, code=9)
                    self.assertIn(f"## {title}", self.message)
                    self.assertIn(f"{NEW} 的 01-brief.md", self.message)
                    for other in set(SECTIONS) - {title}:
                        self.assertNotIn(other, self.message)
                with self.subTest(title=title, reason=reason, way="revalidate"):
                    path.write_bytes(stamped(content).encode())
                    self.discuss(READY, action="revalidate", code=9)
                    self.assertIn(f"## {title}", self.message)
                    self.assertIn(f"{READY} 的 01-brief.md", self.message)
                    path.write_bytes(original)
        self.assertEqual(self.meta(NEW)["status"], "created")
        self.assertFalse(self.stage("discuss", NEW).exists())
        self.assertEqual(self.meta(READY)["status"], "brief_done")

    def test_v12_complete_and_explained_sections_are_accepted(self) -> None:
        cases = {"完整": BRIEF, **{title: replaced(title, REASON) for title in SECTIONS},
                 **{f"{title} 加括号": replaced(title, f"（{REASON}）") for title in SECTIONS},
                 "CRLF": BRIEF.replace("\n", "\r\n")}
        for number, (reason, content) in enumerate(cases.items()):
            slug = f"2026-12-ok-{number}"
            with self.subTest(reason=reason):
                self.new(slug=slug, title=reason)
                result = self.discuss(slug, content=content)
                self.assertEqual((result["status"], result["written"]), ("brief_done", True))
                self.assertEqual(self.stage("discuss", slug).read_bytes(), stamped(content).encode())
                self.assertEqual(self.meta(slug)["status"], "brief_done")
                edited = stamped(content + "- 手改补上的一条。\n").encode()
                self.stage("discuss", slug).write_bytes(edited)
                result = self.discuss(slug, action="revalidate")
                self.assertEqual((result["status"], result["changed"]), ("brief_done", {}))
                self.assertEqual(self.stage("discuss", slug).read_bytes(), edited)
                shown = self.prepare("research", slug)["artifacts"]["files"]["discuss"]
                self.assertEqual(stamped(shown).encode(), edited)


class GateTests(DiscussCase):
    def setUp(self) -> None:
        super().setUp()
        self.new()

    def test_v13_confirmation_is_still_required(self) -> None:
        version = self.prepare("discuss", S)["version"]
        request = payload("discuss", version)
        for value in (..., False, "true", 1):
            with self.subTest(confirmed=value):
                data = {key: item for key, item in {**request, "confirmed": value}.items() if item is not ...}
                self.run_cli("commit", "discuss", "--slug", S, data=data, code=9)
                self.assertIn("确认", self.message)
        self.discuss(version=version, alignment_check={"conflicts": ["与 §4.1 不符"]}, code=5)
        self.assertFalse(self.stage("discuss").exists())
        self.assertEqual(self.meta()["status"], "created")
        self.assertEqual(self.discuss(version=version)["status"], "brief_done")

    def test_v13_old_brief_does_not_block_downstream(self) -> None:
        """用换掉正文和摘要的办法造出升级前已确认的 01。"""
        self.discuss()
        old = "## Thesis\n旧主旨。\n\n## Supporting Claims\n- 第二次构建快了四秒。\n- 两次运行的缓存状态不同。\n"
        self.stage("discuss").write_bytes(stamped(old).encode())
        article = self.folder() / "ARTICLE.md"
        recorded = [sha256(text.encode()).hexdigest() for text in (BRIEF, old)]
        article.write_bytes(article.read_bytes().replace(*(value.encode() for value in recorded)))
        prepared = self.prepare("research", S)
        self.assertEqual((prepared["changed"], prepared["stale"]), ({}, []))
        self.assertEqual(self.submit("research", S)["status"], "research_done")
        self.assertEqual(self.submit("outline", S)["status"], "outline_done")
        self.discuss(action="revalidate", code=9)
        self.assertIn(f"## {SECTIONS[0]}", self.message)
        self.discuss(content=old, code=9)
        self.assertEqual(self.meta()["status"], "outline_done")


if __name__ == "__main__":
    unittest.main()
