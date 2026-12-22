"""R06 V07–V10。规则按条编号，随五个阶段返回，并供示例决定引用。"""

from __future__ import annotations

import json
import re

from r06_flow import (BANNED, CONFIG, ESSAY, PAIR, RULES, STAGES, WRITE, ColumnCase, snapshot)

FIELDS = {
    "principles": ["先写结论。", "分开事实与看法。"], "terms": ["首次出现写全称。", "译名前后一致。"],
    "in_scope": ["两种做法的比较。", "适用条件。"], "out_of_scope": ["传闻。", "未经核实的数字。"],
    "evidence": ["注明出处。", "写出反例。"], "style": ["少用比喻。", "段落不过长。"],
    "language": ["正文用中文。", "引语保留原文。"],
}
ORDER = tuple(FIELDS)
ADRS = WRITE / "szw-init/templates/adrs"
MARKER = "说明 szw-init: 标记"
S = "a1"


class RuleTests(ColumnCase):
    def new(self, kind: str = "essay") -> None:
        self.run_cli("new", "--slug", S, "--type", kind)

    def edit(self, name: str, old: str, new: str) -> str:
        """返回原文，供用例还原。"""
        path = self.root / name
        original = path.read_text(encoding="utf-8")
        self.assertIn(old, original)
        path.write_text(original.replace(old, new, 1), encoding="utf-8")
        return original

    def commit_old(self, version: str) -> None:
        self.run_cli("commit", "discuss", "--slug", S, code=10,
                     data={"version": version, "confirmed": True,
                           "content": "## Thesis\n主旨\n## Supporting Claims\n- 甲\n"})

    def test_v07_index_and_type_in_all_five_stages(self) -> None:
        self.init(**FIELDS)
        text = self.text(RULES)
        titles = dict(re.findall(r"(?m)^## ([0-9]+)\. (.+)$", text))
        expected = []
        for number, field in enumerate(ORDER, 3):
            first, second = FIELDS[field]
            self.assertRegex(text, rf"(?m)^## {number}\. .+\n\n1\. {first}\n2\. {second}\n")
            expected += [{"id": f"{number}.{i}", "section": titles[str(number)], "text": item}
                         for i, item in enumerate(FIELDS[field], 1)]
        self.new()
        for stage in STAGES:
            context = self.prepare(stage, S)["context"]
            self.assertEqual(context["rules"], expected)
            self.assertEqual(context["article_type"], ESSAY)
            self.submit(stage, S)
        context = self.prepare("review", S, "--action", "revalidate")["context"]
        self.assertEqual((context["rules"], context["article_type"]), (expected, ESSAY))

    def test_v07_index_follows_hand_edits_and_skips_examples(self) -> None:
        self.init(**FIELDS)
        self.new()
        body = ("<!-- szw-format: 2 -->\r\n# 规则\r\n\r\n1. 章外\r\n\r\n## 12. 自拟\r\n说明\r\n"
                "3. 第三条\r\n   续行\r\n\r\n- 列表\r\n  1. 嵌套\r\n```\r\n4. 示例\r\n```\r\n> 5. 引文\r\n"
                "### 小节\r\n7. 第七条\r\n\r\n## 附录\r\n1. 未编号章节\r\n")
        (self.root / RULES).write_bytes(body.encode())
        self.assertEqual(self.prepare("discuss", S)["context"]["rules"], [
            {"id": "12.3", "section": "自拟", "text": "第三条 续行"},
            {"id": "12.7", "section": "自拟", "text": "第七条"}])
        (self.root / RULES).unlink()
        self.assertEqual(self.prepare("discuss", S)["context"]["rules"], [])

    def test_v08_changes_expire_versions_and_conflicts_stop(self) -> None:
        self.init(**FIELDS)
        self.new()
        version = self.prepare("discuss", S)["version"]
        self.edit(RULES, "2. 分开事实与看法。\n", "2. 分开事实与看法。\n3. 新增一条。\n")
        self.commit_old(version)
        added = {"id": "3.3", "section": "Editorial Principles", "text": "新增一条。"}
        self.assertIn(added, self.prepare("discuss", S)["context"]["rules"])
        article = f"articles/{S}/ARTICLE.md"
        for name, old, new, words in (
                (RULES, "2. 分开事实与看法。", "1. 分开事实与看法。", (RULES, "§3.1", "重复")),
                (RULES, "## 4. ", "## 3. ", (RULES, "第 3 章", "重复")),
                (article, "type: essay", "type: missing", ("missing", "题材"))):
            with self.subTest(new=new):
                original = self.edit(name, old, new)
                self.prepare("discuss", S, code=9)
                for word in words:
                    self.assertIn(word, self.message)
                abort = self.prepare("discuss", S, "--action", "abort")
                self.assertRegex(abort["version"], "^[0-9a-f]{64}$")
                self.assertEqual(abort["context"], {})
                (self.root / name).write_text(original, encoding="utf-8")
        version = self.prepare("discuss", S)["version"]
        changed = json.dumps([PAIR[0], {**ESSAY, "note": "改写后的说明。"}], ensure_ascii=False)
        self.run_cli("config", "set", "article_types", changed)
        self.commit_old(version)
        self.assertEqual(self.prepare("discuss", S)["context"]["article_type"]["note"], "改写后的说明。")
        self.edit(article, "type: essay", "type: missing")
        abort = self.prepare("discuss", S, "--action", "abort")
        result = self.run_cli("abort", "discuss", "--slug", S, data={
            "version": abort["version"], "confirmed": True, "reason": "题材已停用"})
        self.assertEqual(result["status"], "archived")

    def references(self, root) -> dict[str, list[str]]:
        rules = {f"{n}.{m[1]}" for n, body in re.findall(r"(?ms)^## ([0-9]+)\. .+?\n(.*?)(?=^## |\Z)",
                                                          self.text(RULES, root))
                 for m in re.finditer(r"(?m)^([0-9]+)\. ", body)}
        found = {}
        for path in sorted((root / "editorial-adr").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assert_neutral(path.name + text, BANNED, path.name)
            found[path.name[:4]] = re.findall(r"§([0-9.]+[0-9])", text)
            self.assertTrue(found[path.name[:4]])
            self.assertLessEqual(set(found[path.name[:4]]), rules)
        return found

    def test_v09_example_decisions_and_references(self) -> None:
        numbers = ["0001", "0002", "0003"]
        self.assertEqual(self.init(decisions=numbers)["decisions"], numbers)
        defaults = self.references(self.root)
        self.assertEqual(list(defaults), numbers)
        for path in (*ADRS.iterdir(), WRITE / "szw-init/templates" / RULES, WRITE / "szw_core/common.py"):
            self.assert_neutral(path.name + path.read_text(encoding="utf-8"), BANNED, path.name)
        needed = [n for n in numbers if "3.2" in defaults[n]]
        self.assertTrue(needed)
        self.root = self.empty("one")
        single = {"principles": ["只有一条。"], "decisions": needed[:1]}
        self.init(**single, code=9)
        for word in (needed[0], "§3.2"):
            self.assertIn(word, self.message)
        for refs, words in (({needed[0]: ["§9.9"]}, (needed[0], "§9.9")),
                            ({"0001": ["§3.1"], "0002": ["§3.1"], "0003": ["§3.1"]}, ("decision_refs",)),
                            ({"0009": ["§3.1"]}, ("decision_refs", "0009"))):
            self.init(**single, decision_refs=refs, code=9)
            for word in words:
                self.assertIn(word, self.message)
        for refs in ([], "§3.1", {needed[0]: "§3.1"}, {needed[0]: []}, {needed[0]: ["3.1"]},
                     {needed[0]: ["§3"]}, {needed[0]: [31]}, {needed[0]: ["§3.1", "§3.1"]},
                     {needed[0]: ["§3.1\n"]}, None):
            with self.subTest(refs=refs):
                self.init(**single, decision_refs=refs, code=9)
                self.assertIn("decision_refs", self.message)
        self.init(**single, decision_refs={needed[0]: ["§3.1", "§7.1"]})
        self.assertEqual(self.references(self.root), {needed[0]: ["3.1", "7.1"]})

    def test_v09_rule_fields_reject_anything_but_plain_items(self) -> None:
        for field in ORDER:
            for value, number in (("一段文字", None), ([], None), (["甲", ""], 2), (["甲\n乙"], 1),
                                  (["甲", 3], 2), (["<占位>"], 1), (["甲", "乙", MARKER], 3)):
                with self.subTest(field=field, value=value):
                    self.init(**{field: value}, code=9)
                    self.assertIn(f"建栏字段 {field} ", self.message)
                    if number:
                        self.assertIn(f"第 {number} 项", self.message)
        self.assertEqual(snapshot(self.root), {})

    def test_v09_positioning_cannot_shift_rule_numbers(self) -> None:
        for number, positioning in enumerate(("## 3. 标题", "1. 列表", "```", "- 条目")):
            self.root = self.empty(f"p{number}")
            self.init(positioning=positioning, **FIELDS)
            self.new()
            rules = self.prepare("discuss", S)["context"]["rules"]
            self.assertEqual([rule["text"] for rule in rules], sum(FIELDS.values(), []))

    def language(self, name: str, **fields) -> list[str]:
        self.root = self.empty(name)
        self.init(**fields)
        self.new()
        self.assertEqual(self.config()["writing_lang"], fields["writing_lang"])
        self.assertIn(CONFIG, {p.relative_to(self.root).as_posix() for p in snapshot(self.root)})
        return [rule["text"] for rule in self.prepare("discuss", S)["context"]["rules"]
                if rule["id"].startswith("9.")]

    def test_v10_language_defaults_follow_writing_lang(self) -> None:
        rules = {lang: self.language(lang, writing_lang=lang) for lang in ("zh", "en", "mixed")}
        for lang, others in (("zh", ("en", "mixed")), ("en", ("mixed",))):
            for other in others:
                self.assertNotEqual(rules[lang], rules[other])
        self.assertGreaterEqual(len(rules["mixed"]), 4)
        mixed = "\n".join(rules["mixed"])
        for word in ("首次出现", "空格", "标点", "引语"):
            self.assertIn(word, mixed)
        custom = ["产品名不译。", "日期写全。"]
        self.assertEqual(self.language("custom", writing_lang="mixed", language=custom), custom)
