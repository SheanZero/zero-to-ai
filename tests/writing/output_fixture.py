"""测试独立构造新版磁盘样本。CLI 输入、准备上下文和阶段摘要仍只使用正文。"""

from hashlib import sha256

HEADER = "<!-- szw-format: 2 -->\n"


def stamped(body: str) -> str:
    """在受管 Markdown 的正文前加版本行，保留原有换行。"""
    return HEADER + body


def body_digest(raw: bytes) -> str:
    """核对新文件的版本行，只按正文原始字节计算 ARTICLE.md 中的摘要。"""
    prefix = HEADER.encode()
    if not raw.startswith(prefix):
        raise AssertionError("新文件首行应为格式 2")
    return sha256(raw[len(prefix):]).hexdigest()
