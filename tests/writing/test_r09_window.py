"""R09 V01–V04。时间窗两端都算，材料逐条归类，只合并去掉跟踪参数后相同的链接。"""

from __future__ import annotations

import unittest

from r09_flow import S, TODAY, ScoutCase
from test_r02_scope import snapshot

NOTICE = "https://city.example.org/notice/2026-11"
LINK = "https://example.org/a?id=1"


class WindowTests(ScoutCase):
    def statuses(self, *options: str, dates: tuple[str, ...]) -> list[str]:
        """发文日和事件日用同一套归类，各放在其中一个位置核对。"""
        first = self.window(*options, items=tuple(f"{day} - -" for day in dates))
        second = self.window(*options, items=tuple(f"- {day} -" for day in dates))
        found = [item["published_status"] for item in first["items"]]
        self.assertEqual([item["event_status"] for item in second["items"]], found)
        self.assertEqual({item["event_status"] for item in first["items"]}, {"unknown"})
        self.assertEqual({item["published_status"] for item in second["items"]}, {"unknown"})
        self.bounds = (first["since"], first["until"], first["as_of"])
        return found

    def test_v01_default_window_includes_both_ends(self) -> None:
        dates = ("2026-11-15", "2026-11-16", "2026-12-15", "2026-12-16", "-", "2026-02-30", "12/02",
                 "20261202", "2026-W49-3")
        for options in ((), ("--days", "30")):
            with self.subTest(options=options):
                self.assertEqual(self.statuses("--as-of", "2026-12-15", *options, dates=dates),
                                 ["before", "in_window", "in_window", "future", "unknown", *["invalid"] * 4])
                self.assertEqual(self.bounds, ("2026-11-16", "2026-12-15", "2026-12-15"))

    def test_v01_explicit_range(self) -> None:
        dates = ("2026-10-31", "2026-11-01", "2026-11-30", "2026-12-01", "2026-12-15", "2026-12-16")
        found = self.statuses("--since", "2026-11-01", "--until", "2026-11-30", "--as-of", "2026-12-15",
                              dates=dates)
        self.assertEqual(found, ["before", "in_window", "in_window", "after", "after", "future"])
        self.assertEqual(self.bounds, ("2026-11-01", "2026-11-30", "2026-12-15"))

    def test_v01_shortest_and_longest(self) -> None:
        self.assertEqual(self.statuses("--as-of", "2026-12-15", "--days", "1",
                                       dates=("2026-12-14", "2026-12-15")), ["before", "in_window"])
        self.assertEqual(self.bounds[:2], ("2026-12-15", "2026-12-15"))
        self.assertEqual(self.statuses("--as-of", "2026-12-15", "--days", "366",
                                       dates=("2025-12-14", "2025-12-15")), ["before", "in_window"])
        self.assertEqual(self.bounds[:2], ("2025-12-15", "2026-12-15"))

    def test_v02_sample_d(self) -> None:
        items = (f"2026-11-10 2026-11-10 {NOTICE}", "2026-12-02 2026-11-10 https://news.example.org/a",
                 "2026-12-03 2026-11-10 https://blog.example.org/b", "2026-12-05 2026-12-05 -")
        result = self.window("--as-of", "2026-12-15", items=items)
        self.assertEqual([(i["published_status"], i["event_status"]) for i in result["items"]],
                         [("before", "before"), ("in_window", "before"), ("in_window", "before"),
                          ("in_window", "in_window")])
        self.assertEqual(result["items"][0], {
            "published": "2026-11-10", "published_status": "before", "event": "2026-11-10",
            "event_status": "before", "link": NOTICE, "normalized": NOTICE})
        self.assertEqual((result["items"][3]["link"], result["items"][3]["normalized"]), (None, None))
        self.assertEqual([group["items"] for group in result["groups"]], [[1], [2], [3]])

    def test_v03_same_link_after_removing_tracking(self) -> None:
        links = (LINK, f"{LINK}&utm_source=x", "https://example.org/a?UTM_Medium=mail&id=1",
                 f"{LINK}&gclid=1&fbclid=2&dclid=3&msclkid=4&yclid=5&igshid=6&mc_cid=7&MC_EID=8",
                 "https://EXAMPLE.org/a?id=1", "HTTPS://example.org:443/a?id=1")
        result = self.window(items=tuple(f"2026-12-02 - {link}" for link in links))
        self.assertEqual(result["groups"], [{"link": LINK, "items": [1, 2, 3, 4, 5, 6],
                                             "published": ["2026-12-02"], "published_differs": False}])
        self.assertEqual([item["link"] for item in result["items"]], list(links))
        self.assertEqual({item["normalized"] for item in result["items"]}, {LINK})
        lone = self.window(items=("- - http://Example.org:80/x?utm_source=1#s2",))
        self.assertEqual(lone["items"][0]["normalized"], "http://example.org/x#s2")

    def test_v03_other_differences_stay_apart(self) -> None:
        links = (LINK, "https://example.org/a?id=2", f"{LINK}&ref=x", f"{LINK}#s1",
                 "https://example.org/a?x=2&y=3", "https://example.org/a?y=3&x=2", "http://example.org/a?id=1",
                 "https://example.org:8443/a?id=1", "https://example.org/A?id=1",
                 "https://example.org/a?id=1#?utm_source=x")
        result = self.window(items=tuple(f"- - {link}" for link in links))
        self.assertEqual([group["link"] for group in result["groups"]], list(links))
        self.assertEqual([group["items"] for group in result["groups"]], [[n] for n in range(1, len(links) + 1)])

    def test_v03_unusable_links_are_kept_without_a_group(self) -> None:
        links = ("ftp://example.org/a", "-", "https:///a", "https://:443/a", "https://example.org:99999/a",
                 "https://example.org:port/a", "https://[::1/a", "https://exa\\mple.org/a", "example.org/a", "随手记的")
        result = self.window(items=tuple(f"2026-12-02 - {link}" for link in links))
        self.assertEqual(result["groups"], [])
        self.assertEqual({item["normalized"] for item in result["items"]}, {None})
        self.assertEqual([item["link"] for item in result["items"]], [None if v == "-" else v for v in links])
        self.assertEqual({item["published_status"] for item in result["items"]}, {"in_window"})

    def test_v03_different_dates_in_a_group_are_marked(self) -> None:
        result = self.window(items=(f"2026-12-03 - {LINK}", f"2026-12-02 - {LINK}&utm_source=x",
                                    f"- - {LINK}", f"2026-02-30 - {LINK}"))
        self.assertEqual(result["groups"], [{"link": LINK, "items": [1, 2, 3, 4],
                                             "published": ["2026-12-02", "2026-12-03"],
                                             "published_differs": True}])
        same = self.window(items=(f"2026-12-03 - {LINK}", f"- - {LINK}"))
        self.assertFalse(same["groups"][0]["published_differs"])

    def test_v04_invalid_arguments_name_the_option(self) -> None:
        span = ("--since", "2026-11-01", "--until", "2026-11-30")
        cases = (
            (("--as-of", "2026-12-16"), "--as-of"), (("--as-of", "2026-02-30"), "--as-of"),
            (("--as-of", "20261215"), "--as-of"), (("--as-of", "0001-01-05"), "--days"),
            (("--since", "2026-11-30", "--until", "2026-11-01"), "--since"),
            (("--since", "2026-11-01", "--until", "2026-12-02", "--as-of", "2026-12-01"), "--until"),
            (("--since", "2026-11-01"), "--until"), (("--until", "2026-11-30"), "--since"),
            (("--since", "2026-02-30", "--until", "2026-11-30"), "--since"),
            (("--since", "2026-11-01", "--until", "11/30"), "--until"),
            ((*span, "--days", "30"), "--days"), (("--since", "2026-11-01", "--days", "30"), "--days"),
            *((("--days", value), "--days") for value in ("0", "367", "-1", "x", "3.5", "")),
            (("--item=2026-12-02 https://example.org/",), "--item"),
            (("--item=2026-12-02 - https://example.org/ 多余",), "--item"),
            (("--item=- - -", "--item="), "第 2 条"),
        )
        for options, name in cases:
            with self.subTest(options=options):
                self.window(*options, code=9)
                self.assertIn(name, self.message)
        for args in (("scout",), ("scout", "unknown"), ("scout", "window", "--unknown", "x")):
            with self.subTest(args=args):
                self.run_cli(*args, code=9)

    def test_v04_defaults_without_items(self) -> None:
        self.assertEqual(self.window(), {"as_of": TODAY, "since": "2026-11-16", "until": TODAY,
                                         "items": [], "groups": []})
        self.article()
        self.assertEqual(self.window(cwd=self.root / "articles" / S), self.window())

    def test_v04_column_state_comes_first(self) -> None:
        old = self.empty("O")
        (old / ".zero").mkdir()
        broken = self.empty("B")
        self.init(root=broken)
        (broken / ".szw-journal").write_bytes(b"interrupted")
        damaged = self.empty("D")
        self.init(root=damaged)
        (damaged / ".zero/FORMAT").write_bytes(b"3\n")
        for cwd, code, word in ((self.base, 1, "未建栏"), (old, 1, "旧版"), (broken, 11, "recover"),
                                (damaged, 9, "FORMAT")):
            for options in ((), ("--days", "0"), ("--unknown",)):
                with self.subTest(cwd=cwd.name, options=options):
                    self.run_cli("check", cwd=cwd, code=code)
                    expected = self.message
                    self.window(*options, cwd=cwd, code=code)
                    self.assertEqual(self.message, expected)
                    self.assertIn(word, self.message)

    def test_v04_zero_writes(self) -> None:
        """基类对只读调用逐次比较全树。这里另证比较范围含专栏的隐藏文件。"""
        before = snapshot(self.root)
        self.assertIn(self.root / ".zero/STATE.md", before)
        self.window("--as-of", "2026-12-01", items=(f"2026-12-02 - {LINK}",))
        self.assertEqual(snapshot(self.root), before)


if __name__ == "__main__":
    unittest.main()
