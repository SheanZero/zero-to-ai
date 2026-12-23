"""R09 V05–V07、V18。确认后才保存，正文逐字保留，坏记录只影响自己，中断后可恢复。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import unittest
import zipfile

from faults import pause
from r09_flow import CONTENT, FOLDER, MISSING, RECORD, S, SECTIONS, TODAY, ScoutCase
from test_r02_scope import ROOT, WRITE, snapshot

sys.path.insert(0, str(WRITE / "szw_core"))
import common  # noqa: E402

NAME = "visit-pilot"
PATH = f"{FOLDER}/{NAME}.md"
METADATA = {"object": "社区医院预约试点", "region": "本市", "since": "2026-11-16", "until": "2026-12-15",
            "as_of": "2026-12-15", "saved": TODAY}
HEAD = ("<!-- szw-format: 2 -->\n# Scouting: 社区医院预约试点\n\n- **Region**: 本市\n"
        "- **Window**: 2026-11-16 to 2026-12-15\n- **As of**: 2026-12-15\n- **Saved**: 2026-12-15\n\n")
TRICKY = ("```\n## Angles\n```\r\n- **As of**: 2026-01-01\r\n" + CONTENT.replace("\n", "\r\n")
          + "\r\n候选 👩‍💻 先放着\u3000不删").rstrip("\n")


def replaced(title: str, body: str) -> str:
    """只换掉一节的正文，其余四节照旧。"""
    before, _, rest = CONTENT.partition(f"## {title}\n")
    _, mark, after = rest.partition("\n## ")
    return f"{before}## {title}\n{body}\n{mark.lstrip()}{after}"


class SaveTests(ScoutCase):
    def tree(self) -> dict:
        return {str(p.relative_to(self.root)): v for p, v in snapshot(self.root).items()}

    def test_v05_saved_bytes_and_readback(self) -> None:
        self.article()
        (self.root / "inbox/pending/note.md").write_bytes(b"idea\r\n")
        before = self.tree()
        result = self.save(content=TRICKY)
        self.assertEqual(result, {"name": NAME, "path": PATH, **METADATA, "age_days": 0})
        after = self.tree()
        self.assertEqual({p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}, {FOLDER, PATH})
        self.assertEqual(self.record().read_bytes(), HEAD.encode() + TRICKY.encode())
        self.assertEqual(self.show(NAME), {**result, "content": TRICKY})
        self.assertEqual(self.listed(), [result])

    def test_v05_order_and_age(self) -> None:
        older = {"since": "2026-11-01", "until": "2026-11-30", "as_of": "2026-12-05"}
        self.save(name="older", **older)
        self.save(name="newest")
        self.save(name="another")
        self.save(name="a-old", since="2026-01-01", until="2026-01-01", as_of="2026-01-01")
        found = self.listed()
        self.assertEqual([(item["name"], item["age_days"]) for item in found],
                         [("another", 0), ("newest", 0), ("older", 10), ("a-old", 348)])
        self.assertEqual({key: found[2][key] for key in older}, older)
        self.assertNotIn("content", found[0])

    def test_v05_empty_column(self) -> None:
        self.assertEqual(self.listed(), [])
        self.assertFalse((self.root / FOLDER).exists())
        self.save()
        self.record().unlink()
        (self.root / FOLDER / ".DS_Store").write_bytes(b"\xff")
        self.assertEqual(self.listed(), [])

    def test_v06_field_errors(self) -> None:
        cases = [(key, value) for key in ("name", "object", "region", "content") for value in (MISSING, "", " ", 7, None)]
        cases += [(key, value) for key in ("since", "until", "as_of")
                  for value in (MISSING, "", 20261202, "20261202", "12/02", "2026-02-30", "2026-W49-3")]
        cases += [("name", value) for value in ("Visit", "预约", "-a", "a.b", "../a", "a/b", "/tmp/a", "a\n", "a.md")]
        cases += [(key, value) for key in ("object", "region")
                  for value in ("一\n二", "一\r二", "一\u2028二", "a\x07", "<!-- szw-format: 2 -->")]
        cases += [("since", "2026-12-16"), ("until", "2026-12-16"), ("until", "2026-11-15"),
                  ("as_of", "2026-12-14"), ("as_of", "2026-12-16"), ("extra", "x"), ("saved", TODAY)]
        for key, value in cases:
            with self.subTest(field=key, value=value):
                self.save(code=4, **{key: value})
                self.assertIn("scout save", self.message)
                self.assertIn(key, self.message)
        self.assertFalse((self.root / FOLDER).exists())

    def test_v06_input_must_be_one_json_object(self) -> None:
        for raw in (b"", b"x", b"[]", b'"a"', b'{"name":"a","name":"b"}', b"\xff"):
            with self.subTest(raw=raw):
                before = snapshot(self.base)
                result = subprocess.run([sys.executable, "-B", self.cli, "scout", "save"], cwd=self.root,
                                        input=raw, capture_output=True, timeout=10)
                self.assertEqual((result.returncode, result.stdout), (4, b""), result)
                self.assertIn("scout save", result.stderr.decode())
                self.assertEqual(snapshot(self.base), before)

    def test_v06_confirmation_comes_from_the_author(self) -> None:
        for value in (MISSING, False, "true", 1, None):
            with self.subTest(value=value):
                self.save(code=9, confirmed=value)
                self.assertIn("确认", self.message)

    def test_v06_required_sections(self) -> None:
        for title in SECTIONS:
            block = f"## {title}\n"
            cases = {
                "缺少": CONTENT.replace(block, f"### {title}\n"), "只在代码里": CONTENT.replace(block, f"    {block}"),
                "重复": CONTENT + block + "再写一遍\n",
                **{f"按空处理 {body!r}": replaced(title, body)
                   for body in ("", "  ", "无", "- 待定。", "**无**", "- 无\n- 暂无", "TODO", "N/A.", "1. tbd")},
            }
            for reason, content in cases.items():
                with self.subTest(title=title, reason=reason):
                    self.save(code=9, content=content)
                    self.assertIn(f"## {title}", self.message)
            with self.subTest(title=title, reason="写明原因"):
                name = title.lower().replace(" ", "-")
                content = replaced(title, "无，作者只给了四条材料，没有别的讨论。")
                self.save(name=name, content=content)
                self.assertEqual(self.show(name)["content"], content)

    def test_v06_reserved_marks_and_open_fences(self) -> None:
        for content in (f"<!-- szw-format: 2 -->\n{CONTENT}", f"{CONTENT}<!--szw-format: 9 -->\n",
                        f"{CONTENT}```\n<!-- szw-format: 2 -->\n```\n"):
            with self.subTest(content=content[-40:]):
                self.save(code=9, content=content)
                self.assertIn("格式", self.message)
        self.save(code=9, content=CONTENT + "```\n")

    def test_v06_same_name_is_kept(self) -> None:
        self.save()
        original = self.record().read_bytes()
        for changes in ({}, {"content": CONTENT + "补充\n"}):
            self.save(code=9, **changes)
            self.assertIn(NAME, self.message)
        self.assertEqual(self.record().read_bytes(), original)

    def test_v06_blank_values(self) -> None:
        for text in ("", " \n\t", "无", "没有。", "暂无！", "待定……", "待补", "None", "n/a", "TODO", "Tbd.",
                     "**无**。", "_待定_", "* 无", "1) 无", "-", "- **无。**", "- 无\n\n- 待定",
                     "（无）", "(none)", "_（待定）_", "- （无）。", "（无。）", "（**TODO**）", "（（无））", "()", "1. (n/a)"):
            with self.subTest(blank=text):
                self.assertTrue(common.is_blank(text))
        for text in ("无，公告没有写费用", "未找到", "没有核对原文", "todo list", "无\n公告第 2 条", "0", "2026",
                     "（无，本文只写个人感受）", "（公告没有写费用）", "无（公告没有写费用）", "（无）公告第 2 条"):
            with self.subTest(filled=text):
                self.assertFalse(common.is_blank(text))
        for number, title in enumerate(SECTIONS):
            for body in ("（无）", "_（待定）_", "(none)"):
                with self.subTest(title=title, body=body):
                    self.save(code=9, content=replaced(title, body))
                    self.assertIn(f"## {title}", self.message)
            with self.subTest(title=title, reason="括号里写明原因"):
                content = replaced(title, "（无，作者只给了四条材料）")
                self.save(name=f"explained-{number}", content=content)
                self.assertEqual(self.show(f"explained-{number}")["content"], content)


class DamageTests(ScoutCase):
    def broken(self) -> dict[str, str]:
        """两份正常，五份各坏一处。返回坏记录名和诊断里应有的说法。"""
        for name in ("good", "metadata", "newer", "linked", "folder", "encoding"):
            self.save(name=name)
        self.save(name="early", as_of="2026-12-10", until="2026-12-10")
        path = self.record("metadata")
        path.write_bytes(path.read_bytes().replace("- **As of**: 2026-12-15".encode(), b"- **As of**: 20261215"))
        path = self.record("newer")
        path.write_bytes(path.read_bytes().replace(b"szw-format: 2", b"szw-format: 3"))
        secret = self.base / "outside.md"
        secret.write_bytes(HEAD.encode() + b"outside-secret")
        for name in ("linked", "folder"):
            self.record(name).unlink()
        self.record("linked").symlink_to(secret)
        self.record("folder").mkdir()
        self.record("encoding").write_bytes(HEAD.encode() + CONTENT.encode() + b"\xff")
        return {"metadata": "首部", "newer": "格式版本", "linked": "链接", "folder": "普通文件", "encoding": "UTF-8"}

    def test_v07_broken_records_only_affect_themselves(self) -> None:
        reasons = self.broken()
        found = self.listed()
        self.assertEqual([item["name"] for item in found[:2]], ["good", "early"])
        self.assertEqual([item["name"] for item in found[2:]], sorted(reasons))
        for item in found[2:]:
            with self.subTest(name=item["name"]):
                self.assertEqual(set(item), {"name", "path", "error"})
                self.assertIn(reasons[item["name"]], item["error"])
                self.show(item["name"], code=9)
                self.assertIn(reasons[item["name"]], self.message)
        self.assertNotIn("outside-secret", json.dumps(found))
        self.assertEqual(self.show("good")["content"], CONTENT)
        self.save(name="later")
        self.assertEqual(len(self.listed()), 8)

    def test_v07_header_is_read_from_its_fixed_place(self) -> None:
        self.save()
        original = self.record().read_bytes()
        cases = {
            "无效日期": original.replace(b"to 2026-12-15", b"to 2026-02-30", 1),
            "区间倒置": original.replace(b"2026-11-16 to 2026-12-15", b"2026-12-15 to 2026-11-16", 1),
            "首部前有文字": original.replace(b"# Scouting", "说明\n# Scouting".encode(), 1),
            "缺保存日": original.replace(b"- **Saved**: 2026-12-15\n", b"", 1), "空文件": b"",
        }
        for reason, data in cases.items():
            with self.subTest(reason=reason):
                self.assertNotEqual(data, original)
                self.record().write_bytes(data)
                self.assertIn("首部", self.listed()[0]["error"])
                self.show(NAME, code=9)

    def test_v07_as_of_later_than_today_is_damage(self) -> None:
        self.save(name="good")
        self.save()
        original = self.record().read_bytes()
        for value in ("2026-12-16", "2027-12-15"):
            with self.subTest(as_of=value):
                self.record().write_bytes(original.replace(b"- **As of**: 2026-12-15", f"- **As of**: {value}".encode(), 1))
                self.article(slug=f"{value}-idea")
                for found in (self.listed(), self.prepare("discuss", f"{value}-idea")["context"]["scouting"]):
                    self.assertEqual([item["name"] for item in found], ["good", NAME])
                    self.assertEqual(found[0]["age_days"], 0)
                    self.assertEqual(set(found[1]), {"name", "path", "error"})
                    self.assertIn("截止日晚于今天", found[1]["error"])
                self.show(NAME, code=9)
                self.assertIn("截止日晚于今天", self.message)
                self.assertEqual(self.show("good")["content"], CONTENT)
        self.record().write_bytes(original)
        self.assertEqual(self.show(NAME)["age_days"], 0)

    def test_v07_show_unknown_names(self) -> None:
        for name in ("missing", "../../COLUMN", "Visit", ""):
            with self.subTest(name=name):
                self.show(name, code=9)
        self.run_cli("scout", "show", code=9)
        self.save()
        self.record().rename(self.record("改过名"))
        self.assertIn("文件名", self.listed()[0]["error"])

    def test_v07_linked_places_are_refused(self) -> None:
        outside = self.empty("outside")
        folder = self.root / FOLDER
        folder.mkdir()
        self.record().symlink_to(outside / "x.md")
        self.save(code=9)
        self.record().unlink()
        self.record().mkdir()
        self.save(code=9)
        self.record().rmdir()
        folder.rmdir()
        for make in (lambda: folder.symlink_to(outside), lambda: folder.write_bytes(b"notes")):
            make()
            with self.subTest(link=folder.is_symlink()):
                self.save(code=9)
                self.run_cli("scout", "list", code=9)
                self.show(NAME, code=9)
                self.assertIn(FOLDER, self.message)
            folder.unlink()
        self.assertEqual(list(outside.iterdir()), [])

    def test_v07_column_state_comes_before_arguments(self) -> None:
        old = self.empty("O")
        (old / ".zero").mkdir()
        broken = self.empty("B")
        self.init(root=broken)
        (broken / ".szw-journal").write_bytes(b"interrupted")
        for cwd, code, word in ((self.base, 1, "未建栏"), (old, 1, "旧版"), (broken, 11, "recover")):
            self.run_cli("check", cwd=cwd, code=code)
            expected = self.message
            self.assertIn(word, expected)
            for args, data in ((("save",), RECORD), (("list",), None), (("show", "--name", NAME), None)):
                with self.subTest(cwd=cwd.name, args=args):
                    self.run_cli("scout", *args, data=data, cwd=cwd, code=code)
                    self.assertEqual(self.message, expected)


class RecoveryTests(ScoutCase):
    def test_v07_failure_rolls_back(self) -> None:
        for exists in (False, True):
            if exists:
                self.save(name="first")
            before = snapshot(self.base)
            points = [f"after:link:{PATH}", f"before:link:{PATH}", "before:commit"]
            for at in points + ([] if exists else [f"before:mkdir:{FOLDER}"]):
                with self.subTest(at=at, exists=exists), pause(self.cli, self.root, "scout", "save", at=at,
                                                               data=RECORD) as process:
                    result = process.resume(fail=True)
                self.assertEqual((result.returncode, result.stdout), (11, b""), result)
                self.assertEqual(snapshot(self.base), before)

    def test_v07_interruption_is_undone(self) -> None:
        before = snapshot(self.base)
        with pause(self.cli, self.root, "scout", "save", at=f"after:link:{PATH}", data=RECORD) as process:
            result = process.kill()
        self.assertEqual(result.returncode, -signal.SIGKILL)
        self.assertTrue(self.record().is_file())
        self.run_cli("scout", "list", code=11)
        found = self.run_cli("recover", readonly=True)
        self.assertEqual((found["pending"], found["action"], found["conflicts"]), (True, "rollback", []))
        self.assertIn(PATH, found["paths"])
        self.run_cli("recover", "--apply")
        self.assertEqual(snapshot(self.base), before)
        self.save()
        self.assertEqual(self.show(NAME)["content"], CONTENT)

    def test_v07_interruption_after_commit_keeps_the_record(self) -> None:
        with pause(self.cli, self.root, "scout", "save", at="after:commit", data=RECORD) as process:
            process.kill()
        self.assertEqual(self.run_cli("recover", readonly=True)["action"], "cleanup")
        self.run_cli("recover", "--apply")
        self.assertEqual(self.show(NAME)["content"], CONTENT)

    def test_v07_concurrent_saves_of_one_name(self) -> None:
        other = {**RECORD, "content": CONTENT + "另一份\n"}
        with pause(self.cli, self.root, "scout", "save", at="before:lock", data=RECORD) as first:
            with pause(self.cli, self.root, "scout", "save", at="before:lock", data=other) as second:
                first.release()
                second.release()
                results = [first.result(), second.result()]
        codes = sorted(result.returncode for result in results)
        self.assertEqual(codes[0], 0, results)
        self.assertIn(codes[1], (9, 11), results)
        winner = (CONTENT, other["content"])[[r.returncode for r in results].index(0)]
        self.assertEqual(self.show(NAME)["content"], winner)
        self.assertEqual(len(self.listed()), 1)

    def test_v07_file_appearing_during_the_save_is_kept(self) -> None:
        with pause(self.cli, self.root, "scout", "save", at=f"before:link:{PATH}", data=RECORD) as process:
            self.record().write_bytes(b"other")
            result = process.resume()
        self.assertEqual((result.returncode, result.stdout), (11, b""), result)
        self.assertEqual(self.record().read_bytes(), b"other")


class InstalledTests(ScoutCase):
    def test_v18_release_works_from_any_place(self) -> None:
        archive, bundle = self.base / "suite.zip", self.base / "解压 包"
        project = self.empty("带 空格的项目")
        env = {"HOME": str(self.empty("home")), "PATH": os.environ["PATH"]}
        subprocess.run([sys.executable, "-B", ROOT / "distribution/build.py", "--version", "0.0.9",
                        "--output", archive], check=True, capture_output=True, timeout=30)
        with zipfile.ZipFile(archive) as package:
            package.extractall(bundle)
        subprocess.run([sys.executable, "-B", bundle / "install.py", "install", "--project", project,
                        "--host", "claude"], check=True, capture_output=True, env=env, timeout=30)
        self.article()
        here = self.root / "articles" / S
        installed = project / ".claude/skills"
        shown = []
        for number, place in enumerate((installed, self.base / "移动 后")):
            if number:
                installed.rename(place)
            self.cli = place / "szw_core/cli.py"
            name = f"pilot-{number}"
            with self.subTest(place=place.name):
                saved = self.save(name=name, cwd=here)
                self.assertEqual(saved["path"], f"{FOLDER}/{name}.md")
                self.assertEqual(self.record(name).read_bytes(), (HEAD + CONTENT).encode())
                self.assertEqual(len(self.listed(cwd=here)), number + 1)
                shown.append({k: v for k, v in self.show(name, cwd=here).items() if k not in ("name", "path")})
        self.assertEqual(shown[0], shown[1])


if __name__ == "__main__":
    unittest.main()
