"""R10 V16，另补 V07 中讨论准备的部分。清单只含元数据，不绑定版本，坏记录不妨碍讨论。"""

from __future__ import annotations

import json
import unittest

from flow import STAGES, payload
from r09_flow import FOLDER, S, ScoutCase

SECRET = "outside-secret"


class ListingCase(ScoutCase):
    def setUp(self) -> None:
        super().setUp()
        self.article()

    def context(self, stage: str = "discuss", *options: str) -> dict:
        """prepare 自身比较全树，任何情况都不写文件。"""
        return self.prepare(stage, S, *options)["context"]

    def commit(self, stage: str, version: str) -> dict:
        return self.run_cli("commit", stage, "--slug", S, data=payload(stage, version))


class ListingTests(ListingCase):
    def test_v16_no_records(self) -> None:
        for options in ((), ("--rerun",)):
            self.assertEqual(self.context("discuss", *options)["scouting"], [])
        self.assertFalse((self.root / FOLDER).exists())
        prepared = self.prepare("discuss", S)
        self.assertEqual(self.commit("discuss", prepared["version"])["status"], "brief_done")

    def test_v16_metadata_only_with_one_broken_record(self) -> None:
        self.save()
        self.save(name="older", object="图书馆开放时间", since="2026-11-01", until="2026-11-30", as_of="2026-12-05")
        self.save(name="broken")
        self.record("broken").write_bytes(b"<!-- szw-format: 2 -->\nno header\n")
        for options in ((), ("--rerun",)):
            with self.subTest(options=options):
                found = self.context("discuss", *options)["scouting"]
                self.assertEqual([item["name"] for item in found], ["visit-pilot", "older", "broken"])
                self.assertEqual(found, self.listed())
                self.assertEqual(found[0], {
                    "name": "visit-pilot", "path": f"{FOLDER}/visit-pilot.md", "object": "社区医院预约试点",
                    "region": "本市", "since": "2026-11-16", "until": "2026-12-15", "as_of": "2026-12-15",
                    "saved": "2026-12-15", "age_days": 0})
                self.assertEqual(found[1]["age_days"], 10)
                self.assertEqual(set(found[2]), {"name", "path", "error"})
                self.assertNotIn("## Angles", json.dumps(self.prepare("discuss", S, *options), ensure_ascii=False))

    def test_v16_only_ordinary_discussion_lists_records(self) -> None:
        self.save()
        for stage in STAGES:
            if stage != "discuss":
                self.assertNotIn("scouting", self.context(stage), stage)
                self.assertNotIn("scouting", self.context(stage, "--rerun"), stage)
            self.submit(stage, S)
            self.assertNotIn("scouting", self.context(stage, "--action", "revalidate"), stage)
        self.assertEqual(self.context("discuss", "--action", "abort"), {})
        self.assertEqual(len(self.context()["scouting"]), 1)

    def test_v16_new_record_keeps_the_version(self) -> None:
        self.save()
        prepared = self.prepare("discuss", S)
        self.save(name="later")
        again = self.prepare("discuss", S)
        self.assertEqual(again["version"], prepared["version"])
        self.assertEqual((len(prepared["context"]["scouting"]), len(again["context"]["scouting"])), (1, 2))
        result = self.commit("discuss", prepared["version"])
        self.assertEqual((result["status"], result["written"]), ("brief_done", True))
        self.assertEqual(self.prepare("discuss", S)["artifacts"]["files"]["discuss"],
                         payload("discuss", "")["content"])


class DamageTests(ListingCase):
    def test_v07_broken_records_do_not_stop_the_discussion(self) -> None:
        for name in ("good", "metadata", "newer", "linked", "folder", "encoding"):
            self.save(name=name)
        for name, old, new in (("metadata", "**As of**: 2026-12-15", "**As of**: 20261215"),
                               ("newer", "szw-format: 2", "szw-format: 3")):
            text = self.record(name).read_text(encoding="utf-8")
            self.record(name).write_text(text.replace(old, new), encoding="utf-8")
        outside = self.base / "outside.md"
        outside.write_bytes(self.record("good").read_bytes() + SECRET.encode())
        for name in ("linked", "folder"):
            self.record(name).unlink()
        self.record("linked").symlink_to(outside)
        self.record("folder").mkdir()
        self.record("encoding").write_bytes(self.record("good").read_bytes() + b"\xff")
        prepared = self.prepare("discuss", S)
        found = prepared["context"]["scouting"]
        self.assertEqual([item["name"] for item in found if "error" not in item], ["good"])
        self.assertEqual({item["name"] for item in found if "error" in item},
                         {"metadata", "newer", "linked", "folder", "encoding"})
        self.assertNotIn(SECRET, json.dumps(prepared, ensure_ascii=False))
        self.assertEqual(self.commit("discuss", prepared["version"])["status"], "brief_done")

    def test_v07_linked_folder_stops_only_the_listing(self) -> None:
        outside = self.empty("outside")
        folder = self.root / FOLDER
        for make in (lambda: folder.symlink_to(outside), lambda: folder.write_bytes(b"notes")):
            make()
            with self.subTest(link=folder.is_symlink()):
                self.prepare("discuss", S, code=9)
                self.assertIn(FOLDER, self.message)
                self.assertEqual(self.context("discuss", "--action", "abort"), {})
            folder.unlink()
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
