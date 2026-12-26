"""R07 V15，共用样例 C。逐次移走前置材料都要补齐，恢复后只改目标节，原件始终可回查。"""

from __future__ import annotations

import unittest

from flow import FILES, REPAIR, SECTIONS, STAGES, payload
from output_fixture import stamped
from r07_flow import DRAFT, FIELDS, ORIGINAL, S, ImportCase, adapted, digest, mapped

FULL = adapted(DRAFT, ["沿堤走"])


class SampleTests(ImportCase):
    def trace(self, stage: str, *options: str) -> dict:
        """每一步都核对磁盘原件、元数据行和准备返回的校验值。"""
        prepared = self.prepare(stage, S, *options)
        self.assertEqual((self.folder() / ORIGINAL).read_bytes(), DRAFT)
        self.assertEqual(self.imported(), self.fields)
        self.assertEqual(prepared["article"]["original"]["sha256"], digest(DRAFT))
        return prepared

    def test_v15_sample_c(self) -> None:
        self.bring(self.write(), "partial_edit", "--scope=沿堤走")
        self.fields = self.imported()
        self.assertEqual(len(self.fields), len(FIELDS))
        for stage in STAGES[:4]:
            prepared = self.trace(stage)
            self.run_cli("commit", stage, "--slug", S, data=payload(stage, prepared["version"], **(
                {"content": mapped(["沿堤走"])} if stage == "outline" else
                {"content": FULL} if stage == "write" else {})))
        history = self.root / ".zero/writing-history" / S
        first = {p.name: p.read_bytes() for p in history.iterdir() if p.name != "INDEX.md"}
        self.assertEqual(len(first), 1)

        away = self.outside / "away.md"
        for stage in STAGES[:3]:
            path = self.folder() / FILES[stage]
            path.rename(away)
            for command in ("write", "review"):
                with self.subTest(removed=stage, command=command):
                    self.prepare(command, S, code=9)
                    self.assertIn(FILES[stage], self.message)
            away.rename(path)
            self.trace("write")

        draft = self.folder() / FILES["write"]
        self.assertEqual(draft.read_bytes(), stamped(FULL).encode())
        prepared = self.trace("write", "--section", "S2")
        self.run_cli("commit", "write", "--slug", S, "--section", "S2",
                     data=payload("write", prepared["version"], section="S2"))
        self.assertEqual(draft.read_bytes(), stamped(FULL.replace(SECTIONS["S2"], REPAIR)).encode())
        self.trace("review")
        snapshots = {p.name: p.read_bytes() for p in history.iterdir() if p.name != "INDEX.md"}
        self.assertEqual({name: snapshots.get(name) for name in first}, first)
        added = snapshots.keys() - first.keys()
        self.assertEqual(len(added), 1)
        self.assertIn("-S2-", added.pop())


if __name__ == "__main__":
    unittest.main()
