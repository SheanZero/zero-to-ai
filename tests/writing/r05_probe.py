"""安装为临时假 CLI。仅从自身旁边读取合成应答和故障计划，不继承试验控制变量。"""

import json
import os
from pathlib import Path
import sys
import time


def main() -> None:
    tool = Path(sys.argv[0])
    plan = json.loads(tool.with_name("plan.json").read_bytes())
    args = sys.argv[1:]
    probe = "--version" in args
    data = sys.stdin.buffer.read().decode()
    event = dict(tool=tool.name, args=args, cwd=os.getcwd(), files=os.listdir(),
                 env=sorted(os.environ), home=os.environ.get("HOME"), data=data)
    with tool.with_name("calls.jsonl").open("a", encoding="utf-8") as log:
        print(json.dumps(event), file=log)

    edit = plan.get("edit")
    if edit and probe == edit["probe"]:
        Path(edit["path"]).write_bytes(edit["text"].encode())
    mode = plan["mode"]
    if probe:
        if mode == "replace":
            replacement = tool.with_name("replacement")
            replacement.write_bytes(tool.read_bytes())
            replacement.chmod(0o700)
            replacement.replace(tool)
        print("unknown" if mode == "unknown" else
              "2.1.332 (Claude Code)" if tool.name == "claude" else "codex-cli-exec 0.162.1")
        return
    if mode == "timeout":
        time.sleep(30)
    if mode == "failure":
        print("PRIVATE_OUTPUT", file=sys.stderr)
        print("PRIVATE_OUTPUT")
        sys.exit(1)
    if mode == "empty":
        return
    reply = plan["reply"]
    if tool.name == "codex":
        print('{"type":"thread.started"}')
        print('{"type":"turn.started"}')
        if mode == "reasoning":
            print('{"type":"item.completed","item":{"type":"reasoning","text":"PRIVATE_OUTPUT"}}')
        if mode == "action":
            print('{"type":"item.started","item":{"type":"command_execution","text":"PRIVATE_OUTPUT"}}')
        print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": reply}}))
        print('{"type":"turn.completed"}')
    else:
        print(reply)


if __name__ == "__main__":
    main()
