"""共用設定：全部從環境變數（.env）讀取，模型 ID 不寫死在程式裡。"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _str(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def _list(name: str) -> List[str]:
    return [m.strip() for m in _str(name).split(",") if m.strip()]


def _int(name: str, default: int) -> int:
    raw = _str(name)
    try:
        return int(raw) if raw else default
    except ValueError:
        return default


MAIN_MODEL: str = _str("MAIN_MODEL")
REVIEWER_MODELS: List[str] = _list("REVIEWER_MODELS")
JUDGE_MODELS: List[str] = _list("JUDGE_MODELS")
FALLBACK_MAIN_MODEL: Optional[str] = _str("FALLBACK_MAIN_MODEL") or None
MAX_ITER = 2        # 縮小規模（方案 C）：原為 3；g1、g2、g3 共用，修正機會相同
REVIEW_ROUNDS = 1   # 縮小規模（方案 C）：原為 2；只影響 g3
RPM_LIMITS: Dict[str, int] = {
    "gemini": _int("RPM_GEMINI", 10),
    "groq": _int("RPM_GROQ", 25),
    "openrouter": _int("RPM_OPENROUTER", 15),
    "cloudflare": _int("RPM_CLOUDFLARE", 30),
}

CACHE_DIR: Path = ROOT / ".cache"

# 依「模型名稱」判斷家族（不看供應商）。順序有意義：
# nemotron 常以 llama 為底（如 llama-3.1-nemotron），須先於 llama 判斷。
_FAMILY_PATTERNS = [
    (re.compile(r"gpt-oss"), "OpenAI"),
    (re.compile(r"nemotron"), "NVIDIA"),
    (re.compile(r"ernie"), "Baidu"),
    (re.compile(r"qwen"), "Qwen"),
    (re.compile(r"gemini|gemma"), "Google"),
    (re.compile(r"(?<![a-z])phi"), "Microsoft"),  # 避免誤判 dolphin 之類
    (re.compile(r"mistral"), "Mistral"),
    (re.compile(r"muse|llama"), "Meta"),
]
_PROVIDER_PREFIXES = ("groq/", "openrouter/", "ollama/", "cloudflare/")


def family_of(model: str) -> Optional[str]:
    """回傳模型家族；無法判斷時回傳 None。先去掉供應商前綴（避免 ollama/ 被當成 llama）。"""
    name = (model or "").strip().lower()
    for p in _PROVIDER_PREFIXES:
        if name.startswith(p):
            name = name[len(p):]
            break
    for pattern, family in _FAMILY_PATTERNS:
        if pattern.search(name):
            return family
    return None

__all__ = [
    "MAIN_MODEL",
    "REVIEWER_MODELS",
    "JUDGE_MODELS",
    "FALLBACK_MAIN_MODEL",
    "MAX_ITER",
    "REVIEW_ROUNDS",
    "RPM_LIMITS",
]
