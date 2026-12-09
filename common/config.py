"""共用設定：全部從環境變數（.env）讀取，模型 ID 不寫死在程式裡。"""
from __future__ import annotations

import os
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
MAX_ITER = 3
REVIEW_ROUNDS = 2
RPM_LIMITS: Dict[str, int] = {
    "gemini": _int("RPM_GEMINI", 10),
    "groq": _int("RPM_GROQ", 25),
    "openrouter": _int("RPM_OPENROUTER", 15),
}

CACHE_DIR: Path = ROOT / ".cache"

__all__ = [
    "MAIN_MODEL",
    "REVIEWER_MODELS",
    "JUDGE_MODELS",
    "FALLBACK_MAIN_MODEL",
    "MAX_ITER",
    "REVIEW_ROUNDS",
    "RPM_LIMITS",
]
