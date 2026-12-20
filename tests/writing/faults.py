"""真实 CLI 子进程的单次写入屏障。仅在 /tmp 测试副本加载探针。"""

from __future__ import annotations

from contextlib import contextmanager
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
from typing import Iterator


def _instrument() -> None:
    """在 sitecustomize 中装配，不改安装包。子进程抵达目标边界后等待父进程指令。"""
    control = socket.socket(fileno=int(os.environ["PROBE_FD"]))
    boundary = os.environ["PROBE_AT"]
    root = Path(os.environ["PROBE_ROOT"])

    def hit(name: str, path: Path | None = None) -> None:
        nonlocal boundary
        if path is not None:
            name += ":" + str(path.relative_to(root))
        if name != boundary and not ("*" in boundary and fnmatchcase(name, boundary)):
            return
        boundary = ""  # 回滚和恢复可再次经过同一调用，不得重复注入。
        control.sendall(b"!")
        instruction = control.recv(1)
        control.close()
        if instruction == b"F":
            raise OSError(5, "simulated I/O failure", str(path or root))
        if instruction != b"R":
            os._exit(90)

    def observe(module, method: str, event: str, target: int | None = None) -> None:
        function = getattr(module, method)

        def call(*args, **kwargs):
            path = Path(args[target]) if target is not None else None
            if path is not None and not path.is_relative_to(root):
                return function(*args, **kwargs)
            hit("before:" + event, path)
            result = function(*args, **kwargs)
            hit("after:" + event, path)
            return result

        setattr(module, method, call)

    import storage

    event = boundary.split(":")[1]
    if event in ("link", "replace"):
        observe(os, event, event, 1)
    elif event in ("unlink", "mkdir", "rmdir"):
        # Python 3.9 的 pathlib 在导入时缓存 os 函数。直接拦截事务实际调用的 Path 方法。
        observe(Path, event, event, 0)
    elif event == "lock":
        observe(storage, "_lock", event)
    elif event == "snapshot":
        observe(storage, "_snapshot", event)
    elif event == "move-check":
        observe(storage._Journal, "publish_move", event)
    elif event == "move":
        import moves

        observe(moves, "rename_exclusive", event, 1)
    elif event == "commit":
        append = storage._Journal.append

        def record(journal, item):
            if item == "commit":
                hit("before:commit")
            result = append(journal, item)
            if item == "commit":
                hit("after:commit")
            return result

        storage._Journal.append = record
    else:
        raise ValueError(boundary)


class StoppedCLI:
    def __init__(self, process: subprocess.Popen, control: socket.socket) -> None:
        self.process = process
        self.control = control

    def release(self, *, fail: bool = False) -> None:
        """分开放行和取结果，允许两个业务进程同时争锁。"""
        self.control.sendall(b"F" if fail else b"R")

    def result(self) -> subprocess.CompletedProcess:
        out, err = self.process.communicate(timeout=10)
        return subprocess.CompletedProcess(self.process.args, self.process.returncode, out, err)

    def resume(self, *, fail: bool = False) -> subprocess.CompletedProcess:
        self.release(fail=fail)
        return self.result()

    def kill(self) -> subprocess.CompletedProcess:
        self.process.kill()
        return self.result()


@contextmanager
def pause(cli: Path, root: Path, *args: str, at: str, data: dict | None = None) -> Iterator[StoppedCLI]:
    """例如 at='after:replace:.zero/STATE.md'。快照时间戳可用 * 占位。未到达该调用也算失败，不按延时猜测。"""
    temporary = Path("/tmp").resolve()
    if not all(path.resolve().is_relative_to(temporary) for path in (cli, root)):
        raise AssertionError("故障测试只允许 /tmp 下的安装和专栏副本")
    with tempfile.TemporaryDirectory(dir="/tmp") as probe, tempfile.TemporaryFile(dir="/tmp") as source:
        shutil.copyfile(__file__, Path(probe) / "sitecustomize.py")
        source.write(json.dumps(data or {}).encode())
        source.seek(0)
        parent, child = socket.socketpair()
        with parent, child:
            parent.settimeout(10)
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((probe, str(cli.parent))),
                       PROBE_FD=str(child.fileno()), PROBE_ROOT=str(root), PROBE_AT=at)
            process = subprocess.Popen([sys.executable, "-B", cli, *args], cwd=root, env=env,
                                       stdin=source, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       pass_fds=(child.fileno(),))
            child.close()
            stopped = StoppedCLI(process, parent)
            try:
                if parent.recv(1) != b"!":
                    raise AssertionError(f"未到达 {at}。子进程结果 {stopped.result()}")
                yield stopped
            finally:
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=10)


if __name__ == "sitecustomize":
    _instrument()
