#!/usr/bin/env python3
"""从当前源码中明确列出的运行文件构建可离线解压的写作套件。"""

from __future__ import annotations

import argparse
from importlib.util import find_spec
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import zipfile

HERE = Path(__file__).absolute().parent


def assemble(version: str) -> tuple[bytes, int]:
    """先收齐原件并校验清单，再生成顺序、权限和时间固定的 ZIP。"""
    installer = HERE / "install.py"
    info = installer.lstat()
    spec = find_spec("install")
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
            or not spec or spec.origin != str(installer)):
        raise ValueError(f"{installer} 缺失或来源异常")
    from install import MANIFEST, RUNTIME, Manifest, digest, read_tree

    if len(set(RUNTIME)) != len(RUNTIME):
        raise ValueError("运行清单重复")
    prefix = "skills/write/"
    paths = {name: prefix + name for name in RUNTIME}
    paths.update({"install.py": "distribution/install.py", "README.md": "distribution/README.md",
                  "LICENSE": "LICENSE"})
    source = read_tree(HERE.parent, list(paths.values()), exact=False)
    files = {name: source[path] for name, path in paths.items()}

    runtime = {name: digest(files[name]) for name in RUNTIME}
    docs = {name: digest(files[name]) for name in ("README.md", "LICENSE")}
    release_id = Manifest(version, runtime, docs).release_id()
    marker = b"@SZW_RELEASE@"
    if files["install.py"].count(marker) != 1:
        raise ValueError(f"{installer} 缺少唯一的发行摘要占位符")
    files["install.py"] = files["install.py"].replace(marker, release_id.encode())
    manifest = Manifest(version, runtime, {**docs, "install.py": digest(files["install.py"])})
    files[MANIFEST] = manifest.encode()
    Manifest.parse(files[MANIFEST])

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name)
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue(), len(runtime)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", required=True, help="发行版本，例如 1.0.0")
    parser.add_argument("--output", required=True, type=Path, help="尚不存在的 ZIP 文件")
    args = parser.parse_args()
    try:
        data, count = assemble(args.version)
    except (OSError, ValueError) as exc:
        print(f"构建 {args.output} 失败，{exc}。请核对版本及同一份源码中的必需文件。", file=sys.stderr)
        return 9
    try:
        with tempfile.NamedTemporaryFile(dir=args.output.parent) as temp:
            temp.write(data)
            temp.flush()
            os.link(temp.name, args.output)
    except OSError as exc:
        print(f"写入 {args.output} 失败，{exc}。请选择可写目录中的新文件。", file=sys.stderr)
        return 11
    print(json.dumps({"version": args.version, "output": str(args.output),
                      "runtime_files": count, "sha256": sha256(data).hexdigest()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
