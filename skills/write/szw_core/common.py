"""共用的专栏格式、路径与配置边界。查找根目录时不解析业务资料。"""

from __future__ import annotations

from datetime import date
import os
import re
import stat
from pathlib import Path, PureWindowsPath
from typing import BinaryIO
from unicodedata import category

LEGACY_KEYS = frozenset({"wiki", "vault", "assets", "inbox", "model_profile", "subagents"})
JOURNAL_NAME = ".szw-journal"
FORMAT_VERSION = 2
FORMAT_TAG = f"<!-- szw-format: {FORMAT_VERSION} -->".encode()
FORMAT_HEADER = FORMAT_TAG + b"\n"
FORMAT_PREFIX = re.compile(rb"<!--\s*szw-format\b", re.I)
FORMAT_LINE = re.compile(rb"(?:\xef\xbb\xbf)?[ \t]*<!--[ \t]*szw-format\b", re.I)
# 预留整个标记前缀。带拼写错误、额外文字或空白的标记不能悄悄变成普通段落。
RESERVED = re.compile(rb"<!--\s*szw\b|szw-init\s*:|auto-(?:start|end)\s*\[section", re.I)
DECISIONS = {
    "0001": "0001-no-data-dumping.md",
    "0002": "0002-advice-needs-action.md",
    "0003": "0003-no-fear-appeal.md",
}
DOCUMENTS = ("COLUMN.md", "EDITORIAL_CONTEXT.md", "ROADMAP.md", ".zero/STATE.md")
SCOUTING = ".zero/scouting"  # 近期选题预研记录，每份一个文件，不属于任何文章。
# 去掉列表、强调符号和句末标点后等于这些词，与没有填写相同。写明原因的「无，……」不受影响。
BLANKS = frozenset({"", "无", "没有", "暂无", "待定", "待补", "none", "n/a", "todo", "tbd"})
ORIGINAL = "00-original.md"  # 导入的作者原稿，不属于五个阶段的产物。


class Problem(Exception):
    """带有命令退出码和处理提示的可预期错误。"""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


class FormatConflict(Problem):
    """与内容过期分开报告，保留具体文件和需要确认的问题。"""

    def __init__(self, name: str, reason: str = "格式版本声明无效或重复") -> None:
        super().__init__(9, f"{name} {reason}，请与作者确认文件格式和要使用的原件。")


def check_version(name: str, value: object) -> None:
    """只检查显式版本。无声明的旧文件仍由原有结构校验判定。"""
    if type(value) is not int or value < 1:
        raise FormatConflict(name, "格式版本应为正整数")
    if value > FORMAT_VERSION:
        raise FormatConflict(name, f"格式版本高于当前支持的 {FORMAT_VERSION}，请升级写作套件")


def check_tag(name: str, tag: bytes) -> None:
    """校验独立 Markdown 版本注释或系列登记行末的同款注释。"""
    match = re.fullmatch(rb"<!-- szw-format: ([1-9][0-9]*) -->", tag)
    if not match:
        raise FormatConflict(name)
    check_version(name, int(match[1]))


def markdown_prefix(stream: BinaryIO, name: str) -> tuple[bytes, bytes]:
    """先核对首行，再读取正文开头。只识别连续的版本行，保留稿件内的代码示例。"""
    line = stream.readline()
    if not FORMAT_LINE.match(line):
        return b"", line
    check_tag(name, line.removesuffix(b"\n").removesuffix(b"\r"))
    if not line.endswith(b"\n"):
        raise FormatConflict(name, "格式版本行缺少换行")
    first = stream.readline()
    if FORMAT_LINE.match(first):
        raise FormatConflict(name, "格式版本行重复")
    return line, first


def read_markdown(stream: BinaryIO, name: str) -> tuple[bytes, bytes]:
    """分开返回原始版本行和纯正文，分节修改时保留原有行尾及无标记的旧稿。"""
    header, first = markdown_prefix(stream, name)
    return header, first + stream.read()


def markdown_output(name: str, body: bytes, header: bytes = FORMAT_HEADER) -> bytes:
    """只给新生成的正文加版本。调用者不能把文件标记当正文再次提交。"""
    if FORMAT_LINE.match(body):
        raise FormatConflict(name, "正文含格式版本行，请仅提交正文")
    return header + body


def managed_document(name: str) -> bool:
    """只识别受管的专栏资料。作者另建的术语、编辑决定及附件保持原样。"""
    return (name in DOCUMENTS or name == ".zero/style-profile.md"
            or name.startswith((".zero/evidence/", ".zero/writing-history/", f"{SCOUTING}/"))
            or name in (f"editorial-adr/{file}" for file in DECISIONS.values()))


def article_header(stream: BinaryIO) -> bytes:
    """仅读到元数据结束行，避免在选稿或核对版本时越过正文边界。"""
    first = stream.readline()
    lines = [first]
    if first.rstrip(b"\r\n") == b"---":
        for line in stream:
            lines.append(line)
            if line.rstrip(b"\r\n") == b"---":
                break
    return b"".join(lines)


def article_version(name: str, data: bytes) -> int | None:
    """只核对 ARTICLE.md 的 frontmatter，不把原始素材中的字段当作声明。"""
    if not data.startswith((b"---\n", b"---\r\n")):
        return None
    end = data.find(b"\n---", 4)
    header = data[4:end] if end >= 0 else data[4:]
    values = re.findall(rb"(?m)^[ \t]*format_version\b([^\n]*)", header)
    if not values:
        return None
    match = re.fullmatch(rb":[ \t]*([1-9][0-9]*)[ \t]*\r?", values[0])
    if len(values) != 1 or not match:
        raise FormatConflict(name, "format_version 字段重复或不是正整数")
    value = int(match[1])
    check_version(name, value)
    return value


def plain_line(value: object) -> bool:
    """作者输入只收非空单行文字，不含尖括号、不可打印字符和受管标记。"""
    return (isinstance(value, str) and bool(value.strip()) and value.isprintable()
            and "<" not in value and ">" not in value and not RESERVED.search(value.encode()))


def visible_line(value: object) -> bool:
    """作者原稿的标题和文件名。可含全角等空格和组合表情的连接符，不含换行、控制和隐藏字符。"""
    return (isinstance(value, str) and bool(value.strip())
            and all(c.isprintable() or c == "\u200d" or category(c) == "Zs" for c in value))


def is_blank(text: str) -> bool:
    """逐行判断，每行都没有实际内容才算空，加了括号的「（无）」同样算空。多行的「无」不能凑成一节正文。"""
    def bare(line: str) -> str:
        line = re.sub(r"^(?:[\s*_~`+•(（-]|[0-9]{1,3}[.)](?!\S))+", "", line)
        return re.sub(r"[\s*_~`。．.！!？?…；;)）]+$", "", line).lower()

    return all(bare(line) in BLANKS for line in text.splitlines())


def calendar_day(value: object) -> date | None:
    """只接受与 YYYY-MM-DD 逐字相同的真实日期。标准库在不同版本接受的写法不同。"""
    try:
        found = date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return found if found is not None and found.isoformat() == value else None


def clean_config(data: dict) -> dict:
    """过滤退役的顶层设置。保留原始对象供无关字段更新时写回。"""
    if not isinstance(data, dict):
        raise ValueError("请检查专栏配置，须为 JSON 对象。")
    return {key: value for key, value in data.items() if key.partition(".")[0] not in LEGACY_KEYS}


def _mode(path: Path, *, staged: Path | None = None) -> int | None:
    """只允许独立文件。排他发布中断时，目标可能与已验证的暂存文件共用 inode。"""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Problem(9, f"无法检查 {path}，请检查路径类型和访问权限。") from exc
    if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
        peer = staged.lstat() if staged is not None and staged != path else None
        if (peer is None or not stat.S_ISREG(peer.st_mode) or info.st_nlink != 2
                or peer.st_nlink != 2 or not os.path.samestat(info, peer)):
            raise Problem(9, f"{path} 存在硬链接，请使用专栏内的独立文件。")
    return info.st_mode


def safe_path(root: Path, relative: str, *, staged: Path | None = None) -> Path:
    """只接受规范的相对路径，包括尚未创建的目标，逐段拒绝链接和特殊文件。"""
    if (not isinstance(relative, str) or "\x00" in relative or "\\" in relative
            or PureWindowsPath(relative).drive
            or any(part in ("", ".", "..") for part in relative.split("/"))):
        raise Problem(9, "专栏目标路径无效，请使用不含空段、点段或盘符的相对路径。")
    if not stat.S_ISDIR(_mode(root) or 0):
        raise Problem(9, f"根目录 {root} 无效，请选择已有的普通目录。")
    path = root
    target = root / relative
    for part in relative.split("/"):
        path /= part
        mode = _mode(path, staged=staged if path == target else None)
        if mode is None:
            continue
        if stat.S_ISDIR(mode):
            if _mode(path / ".zero") is not None:
                raise Problem(9, f"{path} 存在嵌套专栏，请在目标专栏单独操作。")
        elif not stat.S_ISREG(mode):
            raise Problem(9, f"{path} 是链接或特殊文件，请改用专栏内的普通文件或目录。")
    return path


def _managed_place(root: Path, path: Path) -> bool:
    """按目录身份判断，大小写不同的写法和链接都不能绕过。path 须已解析。"""
    def same(folder: Path, other: Path) -> bool:
        try:
            return os.path.samestat(folder.stat(), other.stat())
        except OSError:
            return False

    places = [root / name for name in ("articles", "inbox/done", "published")]
    return any(same(folder, other) for folder in path.parents for other in (*places, folder.parent / ".zero"))


def read_external(root: Path, cwd: Path, value: str) -> tuple[str, bytes]:
    """读取作者点名的专栏外文件。只读普通文件，诊断只用文件名，不带目录。"""
    path = cwd / value
    name = path.name
    usable = visible_line(name) and "\\" not in name
    label = name if usable else "来源文件"
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise Problem(6, f"{label} 不是普通文件，请点名一份初稿文件。")
        resolved = Path(os.path.realpath(path))
        if _managed_place(root, resolved):
            raise Problem(9, f"{label} 位于专栏的受管目录，请改用作者自己保存的初稿。")
        if not usable:
            raise Problem(9, "来源文件名含不可用的字符，请先改名再导入。")
        # 检查之后若被换成管道，非阻塞打开也不会挂起。
        with open(os.open(resolved, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise Problem(6, f"{label} 不是普通文件，请点名一份初稿文件。")
            data = stream.read()
    except OSError as exc:
        raise Problem(6, f"{label} 不存在或不可读，请核对初稿的路径和访问权限。") from exc
    try:
        text = data.decode()
    except UnicodeError as exc:
        raise Problem(9, f"{label} 无法解码，请另存为 UTF-8 后再导入。") from exc
    if "\x00" in text or not text.removeprefix("\ufeff").strip():
        raise Problem(9, f"{label} 为空或含 NUL，请核对是否点错了文件。")
    return name, data


def has_journal(root: Path) -> bool:
    """即使现场是损坏的链接，也不能当作可用的空目录。"""
    try:
        (root / JOURNAL_NAME).lstat()
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError as exc:
        raise Problem(11, f"无法检查 {root} 的写入现场，请核对访问权限。") from exc
    return True


def nearest_root(start: Path) -> Path | None:
    """查找最近的标志目录或写入现场，绝不跳过损坏的内层目录。"""
    start = start.absolute()
    for root in (start, *start.parents):
        if has_journal(root) or _mode(root / ".zero") is not None:
            return root
    return None


def require_format(root: Path) -> None:
    """原地检查格式和配置文件类型。已有事务的恢复也须验证其专栏。"""
    if not stat.S_ISDIR(_mode(root) or 0):
        raise Problem(9, f"{root} 不是普通目录，请从专栏目录运行。")
    directory = root / ".zero"
    mode = _mode(directory)
    if mode is None:
        raise Problem(1, f"{root} 未建栏，请进入要建栏的目录后用 /szw-init 建栏。")
    if not stat.S_ISDIR(mode):
        raise Problem(9, f"{directory} 不是普通目录，请另建专栏。")
    marker = directory / "FORMAT"
    mode = _mode(marker)
    if mode is None:
        raise Problem(1, f"{root} 缺少 .zero/FORMAT，旧版专栏已停止支持。请另建专栏。")
    if not stat.S_ISREG(mode):
        raise Problem(9, f"{marker} 不是普通文件，请另建专栏。")
    try:
        with marker.open("rb") as stream:
            if stream.read(3) != b"2\n":
                raise Problem(9, f"{marker} 格式损坏或版本不支持，请另建专栏。")
    except OSError as exc:
        raise Problem(9, f"无法读取 {marker}，请检查访问权限。") from exc
    config = directory / "szw-config.json"
    if not stat.S_ISREG(_mode(config) or 0):
        raise Problem(9, f"{config} 缺失或不是普通文件，请核对新版配置或另建专栏。")


def find_root(start: Path) -> Path:
    """从调用位置逐层寻找，遇最近的 .zero 或中断现场即停止。"""
    root = nearest_root(start)
    if root is None:
        raise Problem(1, f"{start} 未建栏，请进入新版专栏，或进入要建栏的目录后用 /szw-init 建栏。")
    if has_journal(root):
        raise Problem(11, f"{root} 有未完成的写入，请先用 recover 检查并恢复。")
    require_format(root)
    return root


def identifier(name: str) -> str:
    """文章、素材和系列标识只占单个路径段。"""
    if not name or name in (".", "..") or "/" in name or "\\" in name or PureWindowsPath(name).drive:
        raise Problem(9, "标识无效，请使用不含目录或盘符的单个名称。")
    return name


def checked_directory(root: Path, relative: str) -> Path:
    """列出资料或历史记录前，先排除指向目录外的链接。"""
    path = safe_path(root, relative)
    if path.exists():
        if not path.is_dir():
            raise Problem(9, f"{path} 不是目录，请检查资料位置。")
        for entry in path.iterdir():
            safe_path(root, f"{relative}/{entry.name}")
    return path
