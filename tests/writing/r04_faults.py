"""只在临时发行包的安装进程拦停一次，在包外记录实际发布路径。"""

from __future__ import annotations

from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
import resource
import signal
import socket
import subprocess
import sys
from typing import IO, TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from faults import StoppedCLI


def run() -> int:
    """包装实际目录锁和排他改名。沿用 faults.StoppedCLI 的单次屏障协议。"""
    boundary, folder, trace, fd = sys.argv[1:5]
    del sys.argv[:5]
    directory = Path(folder)
    channel = socket.socket(fileno=int(fd))
    sys.path.insert(0, str(Path(sys.argv[0]).parent))
    import install

    original_move = install.move_exclusive
    original_lock = fcntl.flock
    original_open = Path.open
    published = []

    def stop(event: str) -> None:
        nonlocal boundary
        if event != boundary:
            return
        boundary = ""
        with channel:
            channel.sendall(b"!")
            answer = channel.recv(1)
        if answer == b"F":
            raise OSError(5, "simulated I/O failure", str(directory))
        if answer != b"R":
            os._exit(90)

    def lock(descriptor: int, flags: int) -> None:
        if flags & fcntl.LOCK_EX and os.path.samestat(os.fstat(descriptor), directory.stat()):
            stop("lock")
        return original_lock(descriptor, flags)

    @contextmanager
    def stage(path: Path, mode: str = "r", *args, **kwargs) -> Iterator[IO]:
        """在第一个暂存文件关闭时放行外部改动，或模拟关闭和下一次创建失败。"""
        creating = mode == "xb" and path.is_relative_to(directory / ".szw-install/new")
        if creating and fail_next and not boundary:
            raise OSError(5, "simulated next write failure", str(path))
        with original_open(path, mode, *args, **kwargs) as stream:
            yield stream
        if creating:
            stop("stage close")
            stop("next write")

    def move(source: Path, target: Path) -> None:
        if directory in (source.parent, target.parent):
            stop("first move")
        sending = source.parent == directory / ".szw-install/new" and target.parent == directory
        if sending and published:
            stop("second publish")
        original_move(source, target)
        if sending:
            published.append(target)
            with Path(trace).open("a", encoding="utf-8") as stream:
                stream.write(target.name + "\n")
            stop("first published")

    fail_next = boundary == "next write"
    if boundary in ("stage close", "next write"):
        Path.open = stage
    if boundary in ("write error", "short write"):
        limit = 0 if boundary == "write error" else 100
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (limit, limit))
        stop(boundary)
    fcntl.flock = lock
    install.move_exclusive = move
    return install.main()


@contextmanager
def pause(args: list[str], cwd: Path, env: dict[str, str], directory: Path,
          trace: Path, at: str) -> Iterator[StoppedCLI]:
    """拦停实际安装进程。未触及预期边界时显示原命令和结果，禁止超时后假定成功。"""
    from faults import StoppedCLI

    for path in (Path(args[0]), cwd, Path(env["HOME"]), directory, trace):
        if not path.resolve().is_relative_to(Path("/tmp").resolve()):
            raise AssertionError(path)
    parent, child = socket.socketpair()
    with parent, child:
        parent.settimeout(15)
        command = [sys.executable, "-I", "-B", __file__, at, directory, trace, str(child.fileno()), *args]
        with subprocess.Popen(command, pass_fds=(child.fileno(),), cwd=cwd, env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            child.close()
            stopped = StoppedCLI(process, parent)
            try:
                if parent.recv(1) != b"!":
                    raise AssertionError(f"未到达 {at}，子进程结果 {stopped.result()}")
                yield stopped
            finally:
                if process.poll() is None:
                    process.kill()
                process.communicate(timeout=10)


if __name__ == "__main__":
    sys.exit(run())
