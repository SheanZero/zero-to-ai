"""R06 V18。未建栏目录里的每个专栏命令都先停下并指向建栏。"""

from __future__ import annotations

from r06_flow import ColumnCase

COMMANDS = (
    ("check",), ("guides",), ("guides", "--apply"), ("config", "show"), ("config", "set", "writing_lang", "en"),
    ("config", "set", "article_types", "[]"), ("new", "--slug", "a1", "--type", "essay"),
    ("new", "--slug", "a1"), ("new",), ("progress",), ("help", "--next"), ("prepare", "discuss"),
    ("commit", "discuss"), ("abort", "discuss"), ("handoff", "research", "--slug", "a1"),
    ("handoff", "research"), ("scout",), ("scout", "window"), ("scout", "window", "--days", "0"),
    ("scout", "save"), ("scout", "list"), ("scout", "show"), ("scout", "show", "--name", "a1"),
)


class GateTests(ColumnCase):
    def test_v18_commands_stop_before_any_write(self) -> None:
        (self.root / "draft.md").write_bytes("未入栏的稿件\r\n".encode())
        for args in COMMANDS:
            for data in (None, {"version": "0" * 64, "confirmed": True, "reason": "x"}):
                with self.subTest(args=args, data=data):
                    self.run_cli(*args, data=data, code=1)
                    self.assertIn("未建栏", self.message)
                    self.assertIn("/szw-init", self.message)
        self.assertIn("/szw-init", self.run_cli("help", readonly=True)["commands"])
