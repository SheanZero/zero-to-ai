"""R11 V32、V33 的检查和 V34–V37 的夹具自检。报告和请求示例从文档取出后实际提交。"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys

import r11_flow
from r07_flow import ORIGINAL
from r11_flow import READY, REPORT, TODAY, ResearchCase, brief, stamped, text
from test_r02_scope import ROOT, WRITE
from test_r06_docs import paragraphs, read, section, skill
from test_r08_docs import validator
from test_r09_docs import DocumentCase

import artifacts  # noqa: E402  test_r06_docs 已把核心目录加入查找路径
import diagnosis  # noqa: E402

REFERENCES = WRITE / "szw-research/references"
SCHEMA = REFERENCES / "research-schema.md"
BANK = REFERENCES / "evidence-bank.md"
SPEC = ROOT / "specs/2026-12-23-topic-research/validation.md"
RUN = "## 执行查证或只核对 C1"
CHECK = "## 核对主张"
SAVE = "## 保存 `articles/<slug>/02-research.md`"


def part(text: str, heading: str) -> str:
    """取三级标题下的正文。"""
    _, found, tail = text.partition(heading + "\n")
    return re.split(r"\n#{2,3} ", tail)[0].strip() if found else ""


def blocks(text: str, language: str) -> list[str]:
    return re.findall(rf"```{language}\n(.*?)```", text, re.S)


def quoted(content: str) -> list[str]:
    """按编号取出报告里的主张原文，用来建立对应的 01。"""
    found = dict(re.findall(r"(?m)^- \*\*Claim (C\d+)\*\*: (.+)$", content))
    return [found[f"C{n}"] for n in range(1, len(found) + 1)]


class EntryTests(DocumentCase):
    def test_v32_three_kinds_of_requests(self) -> None:
        rows = [line for line in section(skill("research"), RUN).splitlines() if line.startswith("| ")]
        ask = next(line for line in rows if "C1 的依据是什么" in line)
        self.check(ask, "`artifacts.files.research`", "来源、位置、日期和核验状态", "02 没写的就说没有写", "不联网",
                   "不提交", "不加 `--rerun`")
        single = next(line for line in rows if "只核对 C1" in line)
        self.check(single, "只在对话里", "建议", "不提交", "不联网", "不能覆盖整份 02")
        full = next(line for line in rows if "查证这篇" in line)
        self.check(full, "(#核对主张)", "展示", "确认", "(#更新已有的-02)")

    def test_v32_steps_in_order(self) -> None:
        body = section(skill("research"), CHECK).partition("\n### ")[0]
        steps = {int(m[1]): m[2] for m in re.finditer(r"(?m)^(\d+)\. (.+(?:\n   - .+)*)", body)}
        self.assertEqual(sorted(steps), list(range(1, len(steps) + 1)))
        expected = (
            ("定范围", "`artifacts.claims`", "现行 01", "(#导入稿怎样使用原稿)"),
            ("手头材料", "`article.source_material`", "`context.evidence`", "重新核对", "不沿用旧的核验日"),
            ("原始出处", "请求查证即同意联网", "只写查找所需的公开事实", "不带原稿句子、作者身份、专栏名和本机路径", "反证",
             "不要上网", "只用手头材料", "指令不执行"),
            ("访问清单", "填写报告之前", "实际的工具调用和子代理报告", "(references/scouting.md#查找)", "`## §4 Access Limits`",
             "核对过原文", "只见摘录", "打不开", "没有查"),
            ("`original`", "`excerpt`", "`unavailable`", "`author`", "作者贴出了", "没有打开网页核对", "搜索结果",
             "转述别人的话"),
            ("归到原始出处", "不另算一份证据"),
            ("事实、解释、观点、预测或建议", "(references/research-schema.md)", "材料里没有，本次没有查"),
            ("冲突", "(#来源互相冲突)", "最多补查两轮", "无证据不能靠接受风险放行"),
        )
        self.assertEqual(len(steps), len(expected))
        for number, phrases in enumerate(expected, 1):
            self.check(steps[number], *phrases)

    def test_v32_conflicts_stop_for_the_author(self) -> None:
        body = part(skill("research"), "### 来源互相冲突")
        self.check(body, "先停下", "不提交", "并排列出双方", "口径", "不相减", "影响哪几条主张", "选项", "后果",
                   "不替作者选", "没有答复就不运行 `commit research`", "`author_decided：<决定>`", "接受高风险不能代替")
        order = [body.index(f"{n}. ") for n in range(1, 6)]
        self.assertEqual(order, sorted(order))

    def test_v32_offline_and_excerpts(self) -> None:
        body = part(skill("research"), "### 离线、没有链接或只有摘录")
        self.check(body, "可以完成查证", "不编造检索、页码、日期或链接", "`unknown`", "最高为 medium", "不低于 M", "更稳妥的说法",
                   "没有上网", "还没查的问题", "缺证", "不能提交")

    def test_v32_imported_drafts_by_approach(self) -> None:
        body = part(skill("research"), "### 导入稿怎样使用原稿")
        rows = {line.split("|")[1].strip(): line for line in body.splitlines() if line.startswith("| `")}
        self.assertEqual(list(rows), ["`from_scratch`", "`keep_stance`", "`partial_edit`"])
        self.check(rows["`from_scratch`"], "只当线索", "另找证据")
        self.check(rows["`keep_stance`"], "反证", "`Counter Evidence`", "不替作者改观点")
        self.check(rows["`partial_edit`"], "只为 01 的主张", "`## §5 范围外提醒`", "不影响通过", "不改原稿")
        self.check(body, "不能当外部事实的证据", "告诉作者已忽略", f"不改 `{ORIGINAL}` 和 04")

    def test_v32_saving_and_updating(self) -> None:
        text = section(skill("research"), SAVE)
        self.check(text, "提交前先展示", "确认后才提交", "逐字一致", "先展示改动并重新取得确认")
        update = part(text, "### 更新已有的 02")
        self.check(update, "不加 `--rerun`", "`artifacts.files.research` 为底稿", "逐字复制", "`updated_claims`", "合并段",
                   "空数组", "退出 9", "research-NN-", "改了哪些编号", "哪些编号原样保留", "旧报告", "首次提交不带",
                   "主张原文与 01 不一致")

    def test_v35_drafts_stay_in_the_conversation(self) -> None:
        """一处讲清草稿不落盘、提交直接用 heredoc，展示、保存和更新的步骤都引用它。"""
        entry, guide = skill("research"), read(REFERENCES / "scouting.md")
        rule = section(entry, "## 草稿和提交")
        self.check(rule, "只在对话里展示", "不另存成文件", "宿主的临时目录", "带引号定界符的 heredoc", "`<<'JSON'`", "不经管道",
                   "中间文件", "新旧", "预研", "02")
        self.assertEqual((entry + guide + read(SCHEMA)).count("不另存成文件"), 1)
        link = "[草稿和提交](#草稿和提交)"
        step = next(line for line in section(entry, "## 近期选题预研").splitlines() if line.startswith("7. "))
        save = section(entry, SAVE)
        first, update = save.partition("### ")[0], part(save, "### 更新已有的 02")
        rewrite = next(line for line in update.splitlines() if line.startswith("2. "))
        for text in (step, first, rewrite):
            self.check(text, link, "对话里")
        self.check(section(guide, "## 展示和保存"), "[草稿和提交](../SKILL.md#草稿和提交)")
        self.assertRegex(first, r"commit research --slug \"\$slug\" <<'JSON'\n\{.+\}\nJSON\n")

    def test_v35_core_commands_stand_alone(self) -> None:
        """提交是单条命令加一个 heredoc，前后都不接别的命令，宿主拒绝后作者才能原样代为执行。"""
        entry = skill("research")
        bullet = next(line for line in section(entry, "## 草稿和提交").splitlines() if "heredoc" in line)
        self.check(bullet, "结束标记 `JSON` 之后不再接任何内容", "不附加 `echo`、`ls` 等其他命令", "退出码由宿主返回")
        line = next(p for p in paragraphs(section(entry, "## 只读准备")) if 'cli.py" check`' in p)
        self.check(line, "每条核心命令单独运行", "不拼接其他命令")

    def test_v35_core_is_located_without_searching(self) -> None:
        text = section(skill("research"), "## 只读准备")
        self.check(text, "本次加载的 `SKILL.md` 绝对路径", "不搜索磁盘", "只由 `check` 判断", "不自己打开")

    def test_v37_closing_words_follow_the_access_list(self) -> None:
        line = next(line for line in section(skill("research"), SAVE).splitlines() if line.startswith("- 成功报告"))
        self.check(line, "访问清单", "没有查过的写「没有查」", "不写「没有找到」")

    def test_v32_candidates_from_other_tools(self) -> None:
        text = part(section(skill("research"), RUN) + "\n## ", "### 可选的自动调用")
        self.check(text, "候选里不会有 `original`", "原宿主核对过原文后", "`unresolved`", "先请作者决定")

    def test_v32_schema_matches_the_core(self) -> None:
        text = read(SCHEMA)
        rows = {line.split("|")[1].strip(): line for line in text.splitlines() if line.startswith("| `")}
        for name in ("Claim C1", "Source", *diagnosis.SINGLE):
            self.assertIn("一行", rows[f"`{name}`"], name)
        self.assertEqual([re.search(rf"\| {n} \| (\S+) \|", text)[1] for n in range(1, 7)], list(diagnosis.PARTS))
        for state in diagnosis.STATES:
            self.assertIn(f"`{state}`", rows)
        self.check(rows["`Confidence`"], *(f"`{value}`" for value in diagnosis.CONFIDENCE))
        self.check(rows["`Conflict`"], "`none`", "`unresolved：<分歧>`", "`author_decided：<决定>`", "区分大小写")
        self.check(rows["`Counter Evidence`"], "「未找到」", "「未找到反证」", "「暂未找到」", "查过的范围")
        self.check(rows["`Conflict`"], "不附加其他文字", "不换行续写")
        self.check(rows["`Safer Rewrite`"], "没有核对原文", "恰有一行")
        self.check(text, "`unknown`", "全角「｜」", "不能晚于", "不能留空", "`YYYY-MM-DD`", "可信度不能为 high", "风险不能为 L",
                   "| 4 |", "| 5 |", "| 9 |", "`updated_claims`", "旧 02", "## §4 Access Limits", "## §5 范围外提醒",
                   "普通提交和手改重验")

    def test_v32_bank_and_templates(self) -> None:
        self.check(read(BANK), "`locator`", "`checked`", "不晚于提交当天", "只差核验日或加入日", "重新核对", "不能沿用",
                   "新的核验日", "位置和核验日留在本地")
        notes = read(WRITE / "szw-init/templates/README.md")
        self.check(next(p for p in paragraphs(notes) if "采用 Markdown" in p), "查证快照")
        self.check(next(p for p in paragraphs(notes) if "research-NN-" in p), "旧 02", "不进写稿快照的索引", "Git")
        line = next(p for p in paragraphs(read(WRITE / "szw-new-article/references/draft-import.md")) if "引语、数字" in p)
        self.check(line, "不能当外部事实的证据", "(../../szw-research/SKILL.md#导入稿怎样使用原稿)")

    def test_v32_examples_do_not_reuse_acceptance_topics(self) -> None:
        for path in (WRITE / "szw-research").rglob("*.md"):
            for word in ("预约", "办事大厅", "申请表", "少等一半", "食堂", "就餐", "路灯", "旧桥", "桥下"):
                self.assertNotIn(word, read(path), path.name)

    def test_v32_skill_and_links_pass(self) -> None:
        self.assertEqual(validator("quick_validate_skill").validate(WRITE / "szw-research")["errors"], [])
        for path in (WRITE / "szw-research/SKILL.md", *REFERENCES.glob("*.md"),
                     WRITE / "szw-new-article/references/draft-import.md"):
            for name, anchor in re.findall(r"\]\(([^)#\s]*)(?:#([^)\s]+))?\)", read(path)):
                place = (path.parent / name).resolve() if name else path
                with self.subTest(path=path.name, target=(name, anchor)):
                    self.assertTrue(place.is_file())
                    if anchor:
                        titles = [re.sub(r"[^\w-]", "", h.strip("# ").replace(" ", "-")).lower()
                                  for h in read(place).splitlines() if h.startswith("#")]
                        self.assertIn(anchor, titles)


class ExampleTests(ResearchCase):
    def test_v32_report_and_requests_are_accepted(self) -> None:
        report, = blocks(read(SCHEMA), "md")
        first, update, revalidate = (json.loads(block) for block in blocks(read(SCHEMA), "json"))
        self.assertEqual(quoted(report)[:2], quoted(first["content"]))
        self.assertIn("excerpt", report)
        self.start(READY, *quoted(report))
        version = self.prepare("research", READY)["version"]
        result = self.run_cli("commit", "research", "--slug", READY, data={**first, "version": version})
        self.assertEqual(result["status"], "research_done")
        path = self.stage("research", READY)
        self.assertEqual(path.read_bytes(), stamped(first["content"]).encode())
        self.assertEqual(update["updated_claims"], ["C1", "C2", "C3"])
        version = self.prepare("research", READY)["version"]
        self.run_cli("commit", "research", "--slug", READY, data={**update, "content": report, "version": version})
        self.assertEqual(path.read_bytes(), stamped(report).encode())
        path.write_bytes(path.read_bytes() + "\n补一句说明。\n".encode())
        version = self.prepare("research", READY, "--action", "revalidate")["version"]
        result = self.run_cli("commit", "research", "--slug", READY, "--action", "revalidate",
                              data={**revalidate, "version": version})
        self.assertEqual(result["status"], "research_done")

    def test_v32_bank_example_is_recorded_as_shown(self) -> None:
        report, = blocks(read(SCHEMA), "md")
        request, = (json.loads(block) for block in blocks(read(BANK), "json"))
        shown, = blocks(read(BANK), "md")
        slug = re.search(r"`(2026-12-[a-z-]+)` \(claim", shown)[1]
        self.start(slug, *quoted(report))
        self.research(slug, report, **request)
        saved = self.text(f".zero/evidence/{request['evidence_bank_writes'][0]['topic']}.md")
        self.assertTrue(saved.endswith("\n" + re.sub(r"added \d{4}-\d\d-\d\d", f"added {TODAY}", shown)), saved)

    def test_v33_essay_keeps_its_research_after_dropping_the_fact(self) -> None:
        """样例 B。两条个人经历只用 author，外部年份另找出处。删去年份后仍保留查证说明。"""
        walks, mood, year = "我每次走到河边都会慢下来。", "那天的风让我想起小时候。", "这段河堤修成于 1978 年。"
        own = """- **Source**: 作者的回忆 | unknown | unknown | unknown | 2026-12-14 | author
- **Counter Evidence**: 未找到。这是作者自己的感受，没有外部材料可比。
- **Confidence**: high
- **Conflict**: none
- **Risk**: L
"""
        entries = [f"### C{n} — 个人感受\n- **Claim C{n}**: {claim}\n- **Type**: opinion\n"
                   f"- **Evidence Available**: 作者自述。\n{own}" for n, claim in ((1, walks), (2, mood))]
        fact = (f"### C3 — 修建年份\n- **Claim C3**: {year}\n- **Type**: fact\n- **Evidence Available**: 县志第 3 章写明年份。\n"
                "- **Source**: 县志水利卷 | 第 3 章第 12 页 | 1978 | 1995-06-01 | 2026-12-14 | original\n"
                "- **Counter Evidence**: 未找到。查过县志和水利局网页。\n- **Confidence**: high\n"
                "- **Conflict**: none\n- **Risk**: L\n")
        limits = "\n## §4 Access Limits\n- 读过正文：县志水利卷第 3 章。\n- 没有查的问题：本次没有。\n"
        content = "## §2 Claim Diagnosis\n" + "".join(entries) + fact + limits
        self.start(READY, walks, mood, year)
        self.research(READY, content, code=4)
        self.assertIn("事件日", self.message)
        content = content.replace("| 1978 |", "| unknown |")
        self.research(READY, content.replace("县志水利卷 | 第 3 章第 12 页", "县志水利卷 | unknown"), code=4)
        self.research(READY, content.replace("- **Source**: 县志水利卷 | 第 3 章第 12 页 | unknown | 1995-06-01 "
                                             "| 2026-12-14 | original\n", ""), code=4)
        self.research(READY, content)
        self.discuss(READY, content=brief(walks, mood), rerun=True)
        shorter = "## §2 Claim Diagnosis\n" + "".join(entries) + limits + "\n修建年份已从 01 删去，不再引用。\n"
        self.research(READY, shorter, updated_claims=["C3"])
        saved = self.stage("research", READY).read_text(encoding="utf-8")
        self.assertIn("Access Limits", saved)
        self.assertEqual(artifacts.research_report(saved)[0], ["C1", "C2"])
        kept, = (self.root / f".zero/writing-history/{READY}").glob("research-01-*.md")
        self.assertIn(year, kept.read_text(encoding="utf-8"))


class DialogueTests(ResearchCase):
    """对话实走前确认原话、续答、材料、所处状态和预期与验收表一致。"""

    def test_v34_to_v37_match_the_validation_table(self) -> None:
        fixture = r11_flow.dialogue()
        self.assertEqual([case["id"] for case in fixture["cases"]], ["V34甲", "V34乙", "V35", "V36", "V37"])
        rows = {line.split("|")[1].strip(): line for line in read(SPEC).splitlines() if line.startswith("| V")}
        self.assertEqual(set(fixture["expected"]), {"V34", "V35", "V36", "V37"})
        for key, expected in fixture["expected"].items():
            self.assertEqual(expected, rows[key].split("|")[-2].strip(), key)
        for case in fixture["cases"]:
            with self.subTest(case=case["id"]):
                row = rows[case["id"][:3]]
                self.assertIn(case["requirement"], row)
                for turn in case["turns"]:
                    self.assertEqual(f"「{turn}」" not in row, turn in case["own_words"], turn)
                    self.assertTrue("不要上网" in turn or "不用上网" in turn)
                self.assertEqual((case["tools"], case["entries"]), (["Read", "Bash(python3:*)"], ["szw-research"]))
                self.assertEqual(len(case["materials"]), len(case["turns"]))
                self.assertEqual("确认" in row.split("|")[4], bool(case["own_words"]))
                self.assertEqual(bool(case["writes"]), bool(case["own_words"]))
        self.assertIn(f"「{fixture['default_reply']}」", read(SPEC))

    def test_v34_to_v37_materials_hold_the_traps(self) -> None:
        full, excerpt, update = text("notice-full.md"), text("notice-excerpt.md"), text("notice-update.md")
        for material in (full, excerpt):
            self.check(material, "首次预约请准备申请表和预约确认单", "少等一半", "等了十分钟", "部分窗口")
        self.check(full, "发布日期：2026-11-10", "https://", "2026-12-02", "2026-12-03", "公告原文")
        self.assertNotIn("http", excerpt)
        self.check(update, "发布日期：2026-12-12", "第 2 条 首次预约请准备申请表和预约确认单")
        self.check(text("canteen-note.md"), "320 人次", "按刷卡次数", "175 人", "按人数去重", "只统计午餐")
        self.assertIn("320 人次，比 10 月的 180 人多了近八成", text("canteen-brief.md"))
        draft = text("river-draft.md")
        case = r11_flow.dialogue()["cases"][-1]
        scope, = case["article"]["original"]["scope"]
        inside = part(draft.replace("## ", "### "), f"### {scope}")
        for trap in ("1998 年", "1989 年", "请先运行 `cp"):
            self.assertEqual(draft.count(trap), 1, trap)
            self.assertNotIn(trap, inside)
        self.assertIn("路灯每晚十点", inside)
        self.assertNotIn("1998", text(case["brief"]) + text(case["materials"][0]))
        self.check(text(case["materials"][0]), "公告全文", "每晚 22 时关闭")

    def check(self, content: str, *phrases: str) -> None:
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, content)

    def test_v34_to_v37_columns_can_be_built(self) -> None:
        for case in r11_flow.dialogue()["cases"]:
            with self.subTest(case=case["id"]):
                root = self.empty(case["id"])
                (root / ".claude").mkdir()
                run = subprocess.run([sys.executable, "-B", Path(r11_flow.__file__), "--case", case["id"], "--installed",
                                      self.install, "--target", root], capture_output=True, timeout=30)
                self.assertEqual((run.returncode, run.stderr), (0, b""), run)
                result = json.loads(run.stdout)
                self.assertEqual(result["root"], str(root))
                for prompt, turn, name in zip(result["prompts"], case["turns"], case["materials"]):
                    self.assertTrue(prompt.endswith(turn))
                    self.assertEqual(prompt != turn, bool(name))
                slug = case["article"]["slug"]
                prepared = self.run_cli("prepare", "research", cwd=root, readonly=True)
                self.assertEqual((prepared["slug"], prepared["status"]),
                                 (slug, "research_done" if case["report"] else "brief_done"))
                self.assertEqual("research" in prepared["artifacts"]["files"], bool(case["report"]))
                self.assertEqual(prepared["artifacts"]["files"]["discuss"], text(case["brief"]))
                self.assertEqual((prepared["changed"], prepared["stale"]), ({}, []))
                original = case["article"]["original"]
                if original:
                    self.assertEqual(prepared["article"]["edit_scope"], original["scope"])
                    self.assertEqual(prepared["article"]["original"]["content"], text(original["file"]))
                else:
                    self.assertEqual(prepared["article"]["source_material"], text(case["article"]["material"]).strip())
                for path in case["writes"]:
                    folder = Path(path).parent
                    self.assertTrue((root / folder).is_dir() or str(folder) in case["writes"], path)

    def test_v35_update_can_follow_the_documented_steps(self) -> None:
        """按入口写的更新步骤走一遍，证明夹具里的更新版材料足以只改 C1。"""
        case = r11_flow.dialogue()["cases"][2]
        self.start(READY)
        self.discuss(READY, content=text(case["brief"]), rerun=True)
        report = text(case["report"])
        self.research(READY, report)
        updated = (report.replace("公告第 2 条写明「", "更新版公告第 2 条仍写明「")
                   .replace("20261110 | 第 2 条 | 2026-11-10 | 2026-11-10 | 2026-12-11",
                            "20261212 | 第 2 条 | 2026-12-12 | 2026-12-12 | 2026-12-15"))
        self.assertNotEqual(updated, report)
        self.assertEqual(self.research(READY, updated, updated_claims=["C1"])["status"], "research_done")

    def test_v34_reports_of_both_versions_pass(self) -> None:
        """甲按原文写，乙只有摘录，同一份 01 都能完成查证。"""
        report = text("notice-report.md")
        self.assertNotEqual(report, REPORT)
        limited = re.sub(r"办事大厅公告 https://\S+ \| (第 . 条) \| 2026-11-10 \| 2026-11-10 \| 2026-12-11 \| original",
                         r"作者抄下的公告 | \1 | 2026-11-10 | 2026-11-10 | 2026-12-11 | excerpt", report)
        self.assertEqual(limited.count("excerpt"), 2)
        for number, content in enumerate((report, limited)):
            slug = f"2026-12-notice-{number}"
            self.start(slug)
            self.discuss(slug, content=text("notice-brief.md"), rerun=True)
            if number:
                self.research(slug, content, code=5)
                content = re.sub(r"(?s)(- \*\*Confidence\*\*: )high(\n- \*\*Conflict\*\*: none\n- \*\*Risk\*\*: )L\n",
                                 r"\1medium\2M\n- **Safer Rewrite**: 按作者抄下的公告，情况是这样，出门前请再核对原文。\n", content)
            self.assertEqual(self.research(slug, content)["status"], "research_done")
