"""解析模型輸出的多檔案格式（README 2.5）。"""
from __future__ import annotations

import re
from typing import Dict

_HEADER_RE = re.compile(r"^[ \t]*#{2,4}[ \t]*FILE[ \t]*:[ \t]*(.+?)[ \t]*$", re.MULTILINE)
_FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n")
_FIRST_BLOCK_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n(.*?)^[ \t]*\1[ \t]*$", re.MULTILINE | re.DOTALL)


def _clean_name(raw: str) -> str:
    name = raw.strip().strip("`'\"*").strip()
    name = name.replace("\\", "/")
    while name.startswith("./"):
        name = name[2:]
    return name


def _strip_fence(segment: str) -> str:
    """去掉段落最外層的 code fence；保留檔案內容中的巢狀 fence（例如 .md 裡的程式碼區塊）。"""
    seg = segment.strip("\n")
    m = _FENCE_OPEN_RE.match(seg + "\n")
    if not m:
        return seg.strip() + "\n" if seg.strip() else ""
    fence = m.group(1)
    body = (seg + "\n")[m.end():]
    lines = body.rstrip("\n").split("\n")
    # 找最後一個與開頭同型的收尾 fence
    for i in range(len(lines) - 1, -1, -1):
        s = lines[i].strip()
        if s and set(s) == {fence[0]} and len(s) >= len(fence):
            lines = lines[:i]
            break
    content = "\n".join(lines)
    return content + "\n" if content and not content.endswith("\n") else content


def parse_files(text: str) -> dict[str, str]:
    headers = list(_HEADER_RE.finditer(text))
    files: Dict[str, str] = {}
    if headers:
        for i, h in enumerate(headers):
            end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
            name = _clean_name(h.group(1))
            if name:
                files[name] = _strip_fence(text[h.end():end])
        return files

    m = _FIRST_BLOCK_RE.search(text)
    if m:
        content = m.group(2)
        files["main.py"] = content if content.endswith("\n") or not content else content + "\n"
    return files
