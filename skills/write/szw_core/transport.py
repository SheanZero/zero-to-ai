"""只向已核对的本机 CLI 发送一次文本，不读取登录凭据或项目设置。"""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
from typing import Callable

from column import parse_json
from common import Problem, nearest_root

TIMEOUT = 120
VERSIONS = {"claude": "2.1.332 (Claude Code)", "codex": "codex-cli-exec 0.162.1"}
INSTRUCTIONS = "Process only the supplied text. Do not use tools. Return only the requested JSON."
CLAUDE = [
    "--print", "--safe-mode", "--restricted", "--tools", "", "--strict-mcp-config",
    "--disable-slash-commands", "--no-session-persistence", "--permission-mode", "dontAsk",
    "--settings", '{"disableAllHooks":true}', "--max-turns", "1", "--output-format", "text",
    "--system-prompt", INSTRUCTIONS,
]
# 内建 read-only 仍允许读取专栏。此配置只准读临时空目录，不准写入或提权。
CODEX = [
    "exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--skip-git-repo-check",
    "--strict-config", "--json", "-c", 'approval_policy="never"', "-c", 'approvals_reviewer="user"',
    "-c", 'default_permissions="szw"',
    "-c", 'permissions.szw.filesystem={ ":workspace_roots" = "read" }',
    "-c", 'web_search="disabled"', "-c", "mcp_servers={}", "-c", "project_root_markers=[]",
    "-c", "suppress_unstable_features_warning=true",
    "-c", "project_doc_max_bytes=0", "-c", "include_environment_context=false",
    "-c", "skills.include_instructions=false", "-c", "skills.bundled.enabled=false",
    "-c", f'instructions="{INSTRUCTIONS}"', "--enable", "skip_host_skill_discovery",
]
DISABLED = (
    "shell_tool", "shell_snapshot", "view_image", "hooks", "multi_agent", "multi_agent_v2",
    "apps", "plugins", "remote_plugin", "skill_search", "skill_mcp_dependency_install",
    "tool_suggest", "code_mode", "code_mode_host", "computer_use", "browser_use",
    "browser_use_external", "goals", "memories", "image_generation", "workspace_dependencies",
    "unbounded_connection_retries",
)


class TransportError(Exception):
    """只报告固定原因，调用方补充阶段、目标和手动步骤。"""


def _check_instructions(home: str) -> None:
    """Codex 不会跳过全局指引。只查这两个入口是否存在，不读取内容。"""
    for name in ("AGENTS.md", "AGENTS.override.md"):
        try:
            (Path(home) / ".codex" / name).lstat()
        except FileNotFoundError:
            continue
        raise TransportError("Codex 仍会加载个人指引，无法隔离")


def _command(tool: str, model: str) -> tuple[list[str], dict[str, str]]:
    """从可信 PATH 定位程序。子进程只继承登录和启动所需变量。"""
    if (not isinstance(tool, str) or tool not in VERSIONS or not isinstance(model, str)
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", model)):
        raise TransportError("工具或模型不支持自动交接")
    program = Path(shutil.which(tool) or "")
    home = Path(os.environ.get("HOME", ""))
    if not program.is_absolute() or not home.is_absolute():
        raise TransportError("未找到指定 CLI 或有效的登录目录")
    executable = program.resolve(strict=True)
    paths = (program.parent.resolve(), executable.parent, home.resolve(), Path("/tmp").resolve())
    if any(nearest_root(path) for path in paths):
        raise TransportError("无法将程序、登录目录和临时工作目录与专栏隔离")
    env = {"HOME": str(home), "PATH": f"/usr/bin:/bin:{program.parent}"}
    command = [str(executable)]
    if tool == "claude":
        # 本机登录需要系统用户身份。凭据始终由 Claude 自行读取。
        env.update({key: os.environ[key] for key in ("USER", "LOGNAME") if key in os.environ})
        command.extend(CLAUDE)
    else:
        _check_instructions(env["HOME"])
        command.extend(CODEX)
        for feature in DISABLED:
            command.extend(("--disable", feature))
    if model != "default":
        command.extend(("--model", model))
    return command, env


def _run(command: list[str], env: dict[str, str], data: bytes, timeout: float) -> str:
    """为预检和正式请求分别创建空目录。超时终止整个进程组，含启动器的子进程。"""
    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
        with subprocess.Popen(command, cwd=directory, env=env, start_new_session=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL) as process:
            try:
                output, _ = process.communicate(data, timeout=timeout)
            except BaseException:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                raise
            if process.returncode != 0:
                raise TransportError("指定 CLI 执行失败或不支持受限模式")
            return output.decode()


def _codex_reply(output: str) -> str:
    """只接受完成的一轮回答。工具事件、错误、额外消息和残缺记录均拒绝。"""
    events = [parse_json(line) for line in output.split("\n") if line.strip()]
    if not all(isinstance(event, dict) for event in events):
        raise TransportError("Codex 返回格式无效")
    types = [event.get("type") for event in events]
    if (len(types) < 4 or types[:2] != ["thread.started", "turn.started"]
            or types[-1] != "turn.completed"):
        raise TransportError("Codex 未返回单轮纯文本回答")
    # 此版本只在完成时报告回答或可选的推理摘要。忽略摘要，不传给调用方。
    for i, event in enumerate(events[2:-1], 2):
        item = event.get("item")
        expected = "agent_message" if i == len(events) - 2 else "reasoning"
        if (event.get("type") != "item.completed" or not isinstance(item, dict)
                or item.get("type") != expected):
            raise TransportError("Codex 返回了非回答事件")
    text = events[-2]["item"].get("text")
    if not isinstance(text, str):
        raise TransportError("Codex 回答缺少文本")
    return text


def _identity(executable: str) -> tuple[int, int, int, int]:
    """启动预检本身可能更新访问时间，只比对身份和修改记录。"""
    info = os.stat(executable)
    return info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns


def request(tool: str, model: str, prompt: str, *, before_send: Callable[[], None] | None = None) -> str:
    """先以空输入核对受限命令版本，再复查原件并发送。候选内容交调用方校验。"""
    try:
        command, env = _command(tool, model)
        identity = _identity(command[0])
        version = _run([*command, "--version"], env, b"", 10)
        if version.strip() != VERSIONS[tool]:
            raise TransportError("CLI 版本或隔离能力未经核对")
    except (OSError, ValueError, Problem, RuntimeError, subprocess.SubprocessError):
        raise TransportError("无法核对指定 CLI 的隔离能力") from None
    if before_send is not None:
        before_send()
    try:
        if tool == "codex":
            _check_instructions(env["HOME"])
            command.append("-")
        if identity != _identity(command[0]):
            raise TransportError("指定 CLI 在预检后已改变")
        output = _run(command, env, prompt.encode(), TIMEOUT)
        reply = _codex_reply(output) if tool == "codex" else output
        if not reply.strip():
            raise TransportError("指定 CLI 未返回回答")
        return reply
    except subprocess.TimeoutExpired:
        raise TransportError("指定 CLI 执行超时") from None
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        raise TransportError("指定 CLI 不可用或返回格式无效") from None
