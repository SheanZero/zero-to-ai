"""R10 V14、V15、V19。讨论提交时可改起草方式和范围，原件、来源和 01 之外的入口不受影响。"""

from __future__ import annotations

import json
from pathlib import Path
import signal
import subprocess
import sys
import unittest

from faults import pause
from flow import STAGES
from r07_flow import adapted, digest, mapped
from r10_flow import (BRIEF, DRAFT, FILES, ORIGINAL, S, STATE, UNTITLED, DiscussCase, payload, snapshot, stamped)

CORE = Path(__file__).resolve().parents[2] / "skills/write/szw_core"
sys.path.insert(0, str(CORE))
import column  # noqa: E402
from common import Problem  # noqa: E402

APPROACHES = ("from_scratch", "keep_stance", "partial_edit")
SCOPE = ["沿堤走"]
OTHER = "2026-12-other"
CHANGED = BRIEF.replace("把构建耗时拆开看", "先记下缓存状态")


def options(approach: str, scope: list[str] | str | None = None) -> tuple[str, ...]:
    if approach != "partial_edit":
        return ()
    return ("--scope-whole",) if scope == "whole" else tuple(f"--scope={title}" for title in scope or SCOPE)


class ApproachCase(DiscussCase):
    def submit(self, stage: str, slug: str, **changes) -> dict:
        """以标题为范围时，大纲要逐个对应原稿标题，正文照抄保留的部分。"""
        scope = self.meta(slug).get("edit_scope") if stage in ("outline", "write") else None
        if isinstance(scope, list):
            original = (self.folder(slug) / ORIGINAL).read_bytes()
            changes.setdefault("content", mapped(scope) if stage == "outline" else adapted(original, scope))
        return super().submit(stage, slug, **changes)

    def verify(self, approach: str, scope: list[str] | str | None, data: bytes, slug: str = S,
               stages: tuple[str, ...] = ("discuss", "research")) -> None:
        """磁盘元数据、准备结果和原件三处分别核对。"""
        meta = self.meta(slug)
        lines = [line for line in self.header(slug) if line.startswith("edit_scope")]
        self.assertEqual(meta["approach"], approach)
        self.assertEqual(lines, [] if scope is None else [
            "edit_scope: whole" if scope == "whole" else f"edit_scope: {json.dumps(scope, ensure_ascii=False)}"])
        self.assertEqual((meta["original_source"], meta["original_sha256"]), (f"{slug}.md", digest(data)))
        self.assertEqual((self.folder(slug) / ORIGINAL).read_bytes(), data)
        for stage in stages:
            article = self.prepare(stage, slug)["article"]
            self.assertEqual((article["approach"], article.get("edit_scope")), (approach, scope), stage)
            self.assertEqual("edit_scope" in article, scope is not None)
            self.assertEqual(article["original"]["content"].encode(), data)
        self.assertTrue(self.run_cli("progress", "validate", readonly=True)["valid"])


class ChangeTests(ApproachCase):
    def test_v14_first_discussion_can_switch_to_either_other_approach(self) -> None:
        for source in APPROACHES:
            for target in APPROACHES:
                if source == target:
                    continue
                slug = f"2026-12-{source}-to-{target}".replace("_", "-")
                with self.subTest(source=source, target=target):
                    data = self.import_as(source, *options(source), slug=slug)
                    before = self.tree()
                    scope = ["回程"] if target == "partial_edit" else None
                    result = self.discuss(slug, approach=target, **({"edit_scope": scope} if scope else {}))
                    self.assertEqual((result["status"], result["next_action"]),
                                     ("brief_done", f"/szw-research {slug}"))
                    folder = f"articles/{slug}"
                    self.assertEqual(self.changed(before),
                                     {f"{folder}/ARTICLE.md", f"{folder}/{FILES['discuss']}", STATE})
                    self.verify(target, scope, data, slug)
                    for value in (source, target):
                        self.assertIn(value, self.log(slug))
                    self.assertIn(f"| {slug} | brief_done |", self.text(STATE))

    def test_v14_scope_changes_alone_or_with_the_approach(self) -> None:
        data = self.import_as("partial_edit", *options("partial_edit"))
        self.discuss(edit_scope=["回程", "沿堤走"])
        self.verify("partial_edit", ["回程", "沿堤走"], data)
        for part in ("沿堤走", "回程"):
            self.assertIn(part, self.log())
        self.discuss(approach="partial_edit", edit_scope=["雨后的河堤"])
        self.verify("partial_edit", ["雨后的河堤"], data)
        self.discuss(approach="keep_stance")
        self.verify("keep_stance", None, data)
        self.discuss(approach="partial_edit", edit_scope=SCOPE)
        self.verify("partial_edit", SCOPE, data)

    def test_v14_whole_scope_for_an_untitled_draft(self) -> None:
        data = self.import_as("keep_stance", data=UNTITLED)
        self.discuss(approach="partial_edit", edit_scope="whole")
        self.verify("partial_edit", "whole", data)
        self.discuss(approach="from_scratch")
        self.verify("from_scratch", None, data)

    def test_v14_current_scope_is_kept_when_not_given(self) -> None:
        data = self.import_as("partial_edit", *options("partial_edit"))
        self.discuss(approach="partial_edit")
        self.verify("partial_edit", SCOPE, data)
        self.assertNotIn("approach", self.log())
        self.assertNotIn("edit_scope", self.log())

    def test_v14_whole_scope_is_kept_when_not_given(self) -> None:
        data = self.import_as("partial_edit", *options("partial_edit", "whole"), data=UNTITLED)
        self.discuss(approach="partial_edit")
        self.verify("partial_edit", "whole", data)
        self.assertNotIn("approach", self.log())
        self.assertNotIn("edit_scope", self.log())

    def written(self, reached: str) -> tuple[bytes, dict[str, bytes]]:
        """导入后依次写到指定阶段，返回原件和各阶段文件的字节。"""
        data = self.import_as("partial_edit", *options("partial_edit"))
        self.through(reached, S)
        return data, {stage: self.stage(stage).read_bytes() for stage in STAGES if self.stage(stage).exists()}

    def test_v14_rerun_with_a_new_brief(self) -> None:
        data, files = self.written("write")
        before = self.tree()
        result = self.discuss(rerun=True, content=CHANGED, approach="keep_stance")
        self.assertEqual((result["status"], result["stale"]), ("brief_done", ["research", "outline", "write"]))
        folder = f"articles/{S}"
        self.assertEqual(self.changed(before), {f"{folder}/ARTICLE.md", f"{folder}/{FILES['discuss']}", STATE})
        self.assertEqual(self.stage("discuss").read_bytes(), stamped(CHANGED).encode())
        for stage in ("research", "outline", "write"):
            self.assertEqual(self.stage(stage).read_bytes(), files[stage])
        self.verify("keep_stance", None, data)
        self.prepare("outline", S, code=9)

    def test_v14_same_brief_only_changes_the_approach(self) -> None:
        """01 一字不动，02–05 过期后按原文重交，逐级恢复。"""
        data, files = self.written("review")
        self.assertEqual(self.meta()["status"], "review_passed")
        for number, change in enumerate(({"approach": "keep_stance"},
                                         {"approach": "partial_edit", "edit_scope": ["回程"]},
                                         {"edit_scope": SCOPE})):
            with self.subTest(change=change):
                record = self.meta()["stages"]["discuss"]
                before = self.tree()
                result = self.discuss(rerun=number == 0, **change)
                self.assertEqual((result["status"], result["written"], result["changed"]), ("brief_done", True, {}))
                self.assertEqual(result["stale"], ["research", "outline", "write", "review"])
                self.assertEqual(result["next_action"], f"/szw-research {S}")
                self.assertEqual(self.changed(before), {f"articles/{S}/ARTICLE.md", STATE})
                meta = self.meta()
                self.assertEqual((meta["status"], meta["stale"]), ("brief_done", result["stale"]))
                self.assertEqual(meta["stages"]["discuss"], record)
                self.verify(meta["approach"], change.get("edit_scope"), data)
                self.prepare("outline", S, code=9)
                before = self.tree()
                result = self.submit("research", S)
                self.assertEqual((result["status"], result["stale"]), ("research_done", ["outline", "write", "review"]))
                self.assertEqual(self.changed(before), {f"articles/{S}/ARTICLE.md", STATE})
                self.assertEqual({stage: self.stage(stage).read_bytes() for stage in files}, files)
        for stage, status, stale in (("outline", "outline_done", ["write", "review"]),
                                     ("write", "draft_done", ["review"]), ("review", "review_passed", [])):
            result = self.submit(stage, S)
            self.assertEqual((result["status"], result["stale"]), (status, stale))
            self.assertEqual(self.stage(stage).read_bytes(), files[stage])

    def test_v14_same_brief_from_draft_done(self) -> None:
        data, files = self.written("write")
        result = self.discuss(rerun=True, approach="from_scratch")
        self.assertEqual((result["status"], result["stale"]), ("brief_done", ["research", "outline", "write"]))
        self.assertEqual({stage: self.stage(stage).read_bytes() for stage in files}, files)
        self.verify("from_scratch", None, data)
        self.assertEqual(self.submit("research", S)["status"], "research_done")
        self.assertEqual({stage: self.stage(stage).read_bytes() for stage in files}, files)

    def test_v14_expired_report_can_be_revalidated_after_the_change(self) -> None:
        self.written("research")
        self.discuss(approach="keep_stance")
        version = self.prepare("research", S, "--action", "revalidate")["version"]
        result = self.run_cli("commit", "research", "--slug", S, "--action", "revalidate",
                              data=payload("research", version, action="revalidate"))
        self.assertEqual((result["status"], result["stale"]), ("research_done", []))


class RejectionTests(ApproachCase):
    def refused(self, code: int, *words: str, slug: str = S, **changes) -> None:
        """每次都用刚准备的版本，拒绝只能来自字段本身。"""
        with self.subTest(slug=slug, changes=changes):
            self.discuss(slug, code=code, **changes)
            for word in words:
                self.assertIn(word, self.message)

    def test_v15_types_and_values(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        for value in ("rewrite", "", None, 1, ["keep_stance"], {"a": 1}, True):
            self.refused(4, "approach", *APPROACHES, approach=value)
        for value in ([], None, "", "沿堤走", 1, True, {"沿堤走": 1}, [1], [None], [["沿堤走"]], [""], ["  "],
                      ["沿堤走", "沿堤走"], ["沿堤\n走"], ["沿堤\r走"], ["沿堤\u2028走"], ["沿堤\u200b走"],
                      ["<!-- szw-format: 2 -->"], ["whole", 1]):
            self.refused(4, "edit_scope", edit_scope=value)
            self.refused(4, "edit_scope", approach="partial_edit", edit_scope=value)
        self.assertEqual(self.meta()["edit_scope"], SCOPE)

    def test_v15_scope_must_match_the_original(self) -> None:
        same = "## 回程\n一\n\n## 回程\n二\n".encode()
        self.import_as("partial_edit", *options("partial_edit"))
        self.import_as("keep_stance", slug=OTHER, data=DRAFT + same)
        self.import_as("keep_stance", slug="2026-12-plain", data=UNTITLED)
        self.refused(9, "没有对应的标题", edit_scope=["不存在"])
        self.refused(9, "第 2 个", "没有对应的标题", edit_scope=["回程", "雨后"])
        self.refused(9, "有标题", "edit_scope", edit_scope="whole")
        partial = {"approach": "partial_edit"}
        self.refused(9, "同名", slug=OTHER, **partial, edit_scope=["回程"])
        self.refused(9, "有标题", slug=OTHER, **partial, edit_scope="whole")
        self.refused(9, "没有标题", slug="2026-12-plain", **partial, edit_scope=["回程"])
        self.assertNotIn("--scope", self.message)

    def test_v15_combinations(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        self.import_as("keep_stance", slug=OTHER)
        for approach in ("keep_stance", "from_scratch"):
            for scope in (SCOPE, "whole"):
                self.refused(9, "edit_scope", "partial_edit", approach=approach, edit_scope=scope)
        self.refused(9, "edit_scope", "partial_edit", slug=OTHER, approach="partial_edit")
        self.refused(9, "edit_scope", "keep_stance", slug=OTHER, edit_scope=SCOPE)

    def test_v15_only_imported_articles(self) -> None:
        self.new()
        for change in ({"approach": "from_scratch"}, {"approach": "keep_stance"}, {"edit_scope": SCOPE},
                       {"approach": "partial_edit", "edit_scope": SCOPE}):
            self.refused(9, "导入", **change)
        self.discuss()
        self.assertEqual(self.imported(), [])

    def test_v15_only_ordinary_discussion_commits(self) -> None:
        self.import_as("keep_stance")
        self.discuss()
        for change in ({"approach": "from_scratch"}, {"approach": "keep_stance"}, {"edit_scope": SCOPE},
                       {"approach": "partial_edit", "edit_scope": SCOPE}):
            self.refused(9, "重验", action="revalidate", **change)
            version = self.prepare("research", S)["version"]
            self.run_cli("commit", "research", "--slug", S, code=9, data=payload("research", version, **change))
            self.assertIn("discuss", self.message)

    def test_v15_confirmation_and_conflicts_still_apply(self) -> None:
        self.import_as("keep_stance")
        self.discuss()
        self.refused(9, "确认", approach="from_scratch", confirmed=False)
        self.refused(5, "冲突", approach="from_scratch", alignment_check={"conflicts": ["与 §4.1 不符"]})

    def test_v15_same_values_are_not_a_change(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        self.through("research", S)
        for change in ({"approach": "partial_edit"}, {"edit_scope": SCOPE},
                       {"approach": "partial_edit", "edit_scope": SCOPE}):
            with self.subTest(change=change):
                before = self.tree()
                result = self.discuss(**change)
                self.assertEqual((result["status"], result["written"], result["stale"]), ("research_done", False, []))
                self.assertEqual(self.tree(), before)
        result = self.discuss(content=CHANGED, approach="partial_edit", edit_scope=SCOPE)
        self.assertEqual((result["status"], result["stale"]), ("brief_done", ["research"]))
        self.assertTrue(self.log().endswith("(commit)"), self.log())

    def test_v15_failed_write_rolls_back(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        self.through("research", S)
        for content in (BRIEF, CHANGED):
            version = self.prepare("discuss", S)["version"]
            data = payload("discuss", version, content=content, approach="keep_stance")
            before = snapshot(self.base)
            for at in (f"after:replace:articles/{S}/ARTICLE.md", f"before:replace:{STATE}", "before:commit"):
                with self.subTest(at=at, same=content == BRIEF):
                    with pause(self.cli, self.root, "commit", "discuss", "--slug", S, at=at, data=data) as process:
                        result = process.resume(fail=True)
                    self.assertEqual((result.returncode, result.stdout), (11, b""), result)
                    self.assertEqual(snapshot(self.base), before)

    def test_v15_interrupted_write_is_recovered(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        self.discuss()
        version = self.prepare("discuss", S)["version"]
        before = snapshot(self.base)
        with pause(self.cli, self.root, "commit", "discuss", "--slug", S, at=f"before:replace:{STATE}",
                   data=payload("discuss", version, approach="keep_stance")) as process:
            result = process.kill()
        self.assertEqual(result.returncode, -signal.SIGKILL)
        found = self.run_cli("recover", readonly=True)
        self.assertEqual((found["action"], found["conflicts"]), ("rollback", []))
        self.run_cli("recover", "--apply")
        self.assertEqual(snapshot(self.base), before)
        self.assertEqual(self.discuss(version=version, approach="keep_stance")["status"], "brief_done")


class MetadataTests(unittest.TestCase):
    """直接调用 update_article。默认拒绝见 test_r07_contract。"""

    fields = {"slug": S, "title": "雨后", "type": "essay", "target_platforms": ["blog"], "status": "created",
              "created_at": "2026-12-22", "approach": "partial_edit", "edit_scope": SCOPE,
              "original_source": "draft.md", "original_sha256": digest(b"original")}

    def data(self, newline: str = "\n") -> bytes:
        lines = ["---", "format_version: 2", *(f"{key}: {json.dumps(value, ensure_ascii=False)}"
                                               for key, value in self.fields.items()), "# 注释", "---", "正文"]
        return "".join(line + newline for line in lines).encode()

    def test_v15_sources_never_change(self) -> None:
        for reframing in (False, True):
            for key, value in (("original_source", "other.md"), ("original_sha256", digest(b"other"))):
                with self.subTest(key=key, reframing=reframing), self.assertRaises(Problem) as caught:
                    column.update_article(self.data(), {key: value, "approach": "partial_edit"}, reframing=reframing)
                self.assertEqual(caught.exception.code, 9)
                self.assertIn(key, str(caught.exception))

    def test_v14_removed_scope_leaves_other_lines_alone(self) -> None:
        for newline in ("\n", "\r\n"):
            data = self.data(newline)
            changes = {"approach": "keep_stance", "edit_scope": None, "stale": []}
            updated = column.update_article(data, changes, reframing=True).decode()
            scope = f'edit_scope: ["沿堤走"]{newline}'
            self.assertEqual(updated, data.decode().replace('"partial_edit"', "keep_stance").replace(scope, "")
                             .replace(f"# 注释{newline}", f"# 注释{newline}stale: []{newline}"))
            back = column.update_article(updated.encode(), {"approach": "partial_edit", "edit_scope": ["回程"]},
                                         reframing=True)
            self.assertEqual(column.parse_article(back)["edit_scope"], ["回程"])

    def test_v15_half_changes_are_refused(self) -> None:
        for changes in ({"approach": "keep_stance"}, {"edit_scope": None}, {"approach": "rewrite"}):
            with self.subTest(changes=changes), self.assertRaises(Problem) as caught:
                column.update_article(self.data(), changes, reframing=True)
            self.assertEqual(caught.exception.code, 9)


class VersionTests(ApproachCase):
    def external(self, name: str, text: str) -> bytes:
        """由另一个进程追加内容，模拟作者的编辑器。返回改后的字节。"""
        path = self.folder() / name
        subprocess.run([sys.executable, "-B", "-c", "import sys; open(sys.argv[1], 'a').write(sys.argv[2])",
                        path, text], check=True, timeout=10)
        return path.read_bytes()

    def test_v19_external_edits_expire_the_version(self) -> None:
        self.import_as("partial_edit", *options("partial_edit"))
        self.discuss()
        for name in ("ARTICLE.md", ORIGINAL):
            for moment in ("提交前", "取锁前"):
                with self.subTest(name=name, moment=moment):
                    path = self.folder() / name
                    original = path.read_bytes()
                    version = self.prepare("discuss", S)["version"]
                    data = payload("discuss", version, approach="keep_stance")
                    if moment == "提交前":
                        edited = self.external(name, "外部改动\n")
                        self.run_cli("commit", "discuss", "--slug", S, data=data, code=10)
                        self.assertIn("重新准备", self.message)
                    else:
                        with pause(self.cli, self.root, "commit", "discuss", "--slug", S, at="before:lock",
                                   data=data) as process:
                            edited = self.external(name, "外部改动\n")
                            expected = snapshot(self.base)
                            result = process.resume()
                        self.assertEqual((result.returncode, result.stdout), (10, b""), result)
                        self.assertEqual(snapshot(self.base), expected)
                    self.assertEqual(path.read_bytes(), edited)
                    meta = self.meta()
                    self.assertEqual((meta["approach"], meta["edit_scope"]), ("partial_edit", SCOPE))
                    path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
