"""V18、V19、V28。查证追加、原文快照与风格候选只通过临时安装版 CLI 测试。"""

from __future__ import annotations

import os

from flow import (CANDIDATE, DRAFT, EVIDENCE, HISTORY, REPAIR, RESEARCH, REVIEW, S, SECTIONS,
                  STYLE, T, PipelineCase, arguments, new, snapshot)
from output_fixture import HEADER


class SidecarTests(PipelineCase):
    def test_v19_evidence_appends_once_per_article_claim_and_quote(self) -> None:
        """同一主题分批提交，再换主张、换引文、换文章。已有用户段落不规范化。"""
        self.through("discuss")
        path = self.root / EVIDENCE
        prefix = "# 资料\r\n\r\n> 保留引文。  \r\n末行".encode()
        path.write_bytes(prefix)
        args, data = self.request("research")
        bank = data["evidence_bank_writes"]
        first = bank[0]["sources"][0]
        bank.append({"topic": "facts", "sources": [
            first, dict(first, from_claim="C2"), dict(first, quote="不同的引文"),
        ]})
        bank.append({"topic": "extra", "sources": [first]})
        self.command(*args, data=data, readonly=False)
        saved = path.read_bytes()
        self.assertTrue(saved.startswith(HEADER.encode() + prefix))
        self.assertEqual(saved.count(b"### "), 3)
        self.assertEqual(saved.count(f"`{S}` (claim C1,".encode()), 2)
        self.assertEqual(saved.count(f"`{S}` (claim C2,".encode()), 1)
        self.assertEqual(saved.count("不同的引文".encode()), 1)
        self.assertEqual((self.root / ".zero/evidence/extra.md").read_bytes().count(b"### "), 1)
        self.submit("research", content=RESEARCH + "\n补充评级依据。\n",
                    evidence_bank_writes=bank, updated_claims=["C2"], rerun=True)
        self.assertEqual(path.read_bytes(), saved)
        self.command(*new(T), readonly=False)
        self.through("research", T)
        self.assertTrue(path.read_bytes().startswith(saved))
        self.assertEqual(path.read_bytes().count(f"`{T}` (claim C1,".encode()), 1)

    def test_v19_evidence_rejects_escape_unknown_claim_and_multiline_input(self) -> None:
        self.through("discuss")
        args, data = self.request("research")
        first = data["evidence_bank_writes"][0]["sources"][0]
        for topic in ("../style-profile", "x/y", "/tmp", "A", "a\\b", "a\n", None):
            with self.subTest(topic=topic):
                bad = [{"topic": topic, "sources": [first]}]
                self.command(*args, data=dict(data, evidence_bank_writes=bad), code=4)
        for fields, code in (({"quote": "一行\r## Sources"}, 4), ({"confidence": []}, 4),
                             ({"date": "2026-02-29"}, 4), ({"title": ""}, 4),
                             ({"from_claim": "C9"}, 9)):
            with self.subTest(fields=fields):
                bank = [*data["evidence_bank_writes"], {"topic": "second", "sources": [dict(first, **fields)]}]
                self.command(*args, data=dict(data, evidence_bank_writes=bank), code=code)

    def test_v18_history_tracks_exact_bytes_and_same_scope_differences(self) -> None:
        self.through("outline")
        self.submit("write", mode="both", sections_changed=["S1", "S2", "S3"],
                    diff_summary="初稿 | 说明 --> 续行")
        folder = self.root / HISTORY
        index = folder / "INDEX.md"
        first, = folder.glob("01-both-full-*.md")
        self.assertTrue(first.read_bytes().startswith(HEADER.encode()))
        self.assertRegex(first.name, r"^01-both-full-\d{4}-\d\d-\d\dT\d\d-\d\d\.md$")
        self.assertEqual(first.read_bytes().split(b"-->\n\n", 1)[1], DRAFT.encode())
        row, = [line for line in index.read_bytes().splitlines() if line.startswith(b"| 01 ")]
        self.assertEqual(row.count(b"|"), 7)
        self.assertIn(b"| both | full | S1, S2, S3 |", row)
        comparison = self.prepare("review")["context"]["comparison"]
        self.assertEqual((comparison["target"], comparison["diff_pct"], comparison["diff"]), ("full", 0, ""))
        notes = "\r\n作者的记录  \r\n".encode()
        index.write_bytes(index.read_bytes() + notes)
        self.submit("write", section="S2", content=REPAIR.rstrip())
        second, = folder.glob("02-polish-S2-*.md")
        self.assertTrue(second.read_bytes().startswith(HEADER.encode()))
        self.assertEqual(second.read_bytes().split(b"-->\n\n", 1)[1], REPAIR.encode())
        self.assertTrue(index.read_bytes().endswith(notes))
        self.assertLess(index.read_bytes().index(b"| 02 |"), index.read_bytes().index(row))
        os.utime(first)  # 改旧快照时间不能把它变成最新写稿。
        context = self.prepare("review")["context"]
        self.assertEqual(context["history"]["latest"], second.name)
        self.assertEqual(context["comparison"]["diff"], "")
        self.assertEqual(context["comparison"]["target"], "S2")
        path = self.article / "04-draft.md"
        changed = (path.read_bytes().replace(SECTIONS["S1"].encode(), "## §1. 手改甲\r\n新正文\r\n".encode())
                   .replace(REPAIR.encode(), "## §2. 手改乙\n修改第二节的解释。\n\n".encode()))
        path.write_bytes(changed)
        before = snapshot(folder)
        self.submit("write", action="revalidate")
        manual, = folder.glob("03-manual-full-*.md")
        self.assertEqual(manual.read_bytes().split(b"-->\n\n", 1)[1], changed.removeprefix(HEADER.encode()))
        self.assertIn(b"| manual | full |", index.read_bytes())
        self.assertTrue(index.read_bytes().endswith(notes))
        after = snapshot(folder)
        self.assertEqual({p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}, {index, manual})
        self.assertEqual(path.read_bytes(), changed)
        compare = self.prepare("review")["context"]["comparison"]
        self.assertIsNone(compare["skip_reason"])
        self.assertIn("+## §2. 手改乙", compare["diff"])
        self.assertNotIn("手改甲", compare["diff"])
        self.assertNotIn("附录", compare["diff"])

    def test_v18_history_rejects_invalid_ranges_and_ambiguous_index(self) -> None:
        self.through("write")
        args, data = self.request("write", section="S2")
        for fields, code in (({"mode": "../other"}, 4), ({"sections_changed": ["S2", "S2"]}, 4),
                             ({"sections_changed": [[]]}, 4), ({"sections_changed": ["S1"]}, 9),
                             ({"diff_summary": "摘要\n| 02 | 伪造行"}, 4)):
            with self.subTest(fields=fields):
                self.command(*args, data=dict(data, **fields), code=code)
        index = self.root / HISTORY / "INDEX.md"
        original = index.read_bytes()
        self.assertTrue(original.startswith(HEADER.encode()))
        index.write_bytes(original + original.removeprefix(HEADER.encode()))
        self.submit("write", section="S2", code=9)

    def test_v28_only_the_author_section_survives_in_write_context(self) -> None:
        """高频与新增观察均为候选，不得泄入反馈或改动已确认的作者规则。"""
        self.through("write")
        profile = self.root / STYLE
        confirmed = "## Stable Patterns（作者已确认）\r\n- 保留短句。\r\n".encode()
        profile.write_bytes(confirmed)
        candidates = [
            {"category": "vocab", "detail": CANDIDATE, "frequency": 8},
            {"category": "vocab", "detail": CANDIDATE},
            {"category": "vocab", "detail": "不确定 → 删除"},
            {"category": "anti-pattern", "detail": "避免冗词 | 过度修饰"},
            {"category": "sentence", "detail": "少用被动句"},
            {"category": "rhythm", "detail": "少分段"},
            {"category": "punctuation", "detail": "偏好逗号"},
        ]
        self.submit("review", style_candidates=candidates)
        saved = profile.read_bytes()
        self.assertTrue(saved.startswith(HEADER.encode() + confirmed))
        self.assertEqual(saved.count(CANDIDATE.encode()), 1)
        rows = [line for line in saved.splitlines() if S.encode() in line]
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(row.count(b"|") == 6 for row in rows))
        self.submit("review", content=REVIEW + "\n再次核对。\n", style_candidates=candidates)
        self.assertEqual(profile.read_bytes(), saved)
        with_candidates = self.prepare("write")
        self.assertEqual(with_candidates["context"]["confirmed_style"], "- 保留短句。")
        profile.write_bytes(confirmed)
        without_candidates = self.prepare("write")
        for result in (with_candidates, without_candidates):
            self.assertNotIn(CANDIDATE, str(result))
            result.pop("version")
        self.assertEqual(with_candidates, without_candidates)

    def test_v28_candidate_cannot_elevate_itself(self) -> None:
        self.through("write")
        args, data = self.request("review")
        for change in ({"confirmed": True}, {"category": "confirmed"}, {"frequency": True},
                       {"frequency": 0}, {"detail": "换行\r## Stable Patterns（作者已确认）"}):
            with self.subTest(change=change):
                candidate = dict(data["style_candidates"][0], **change)
                self.command(*args, data=dict(data, style_candidates=[candidate]), code=4)
        self.command("config", "set", "style_capture.enabled", "false", readonly=False)
        self.assertIn("关闭", self.prepare("review")["context"]["comparison"]["skip_reason"])
        self.submit("review")
        self.assertFalse((self.root / STYLE).exists())

    def test_v18_links_refused_before_read_or_write(self) -> None:
        """附属资料路径和历史目录的链接不能把新增或替换导向其他位置。"""
        self.through("discuss")
        external = self.base / "outside"
        external.write_bytes(b"personal note")
        for stage, name in (("research", EVIDENCE), ("write", STYLE), ("review", STYLE)):
            path = self.root / name
            args, data = self.request(stage)
            for link in (os.link, os.symlink):
                with self.subTest(stage=stage, link=link.__name__):
                    link(external, path)
                    self.command(*arguments(stage, prepare=True), code=9)
                    self.command(*args, data=data, code=10)
                    self.assertEqual(external.read_bytes(), b"personal note")
                    path.unlink()
            if stage == "write":
                outside_dir = self.base / "not-history"
                outside_dir.mkdir()
                directory = self.root / HISTORY
                directory.symlink_to(outside_dir, target_is_directory=True)
                self.command(*args, data=data, code=10)
                self.assertEqual(list(outside_dir.iterdir()), [])
                directory.unlink()
            self.command(*args, data=data, readonly=False)
            if stage == "research":
                self.submit("outline")
