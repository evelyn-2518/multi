"""每個 run 的時限（協作式）：在每次 LLM 呼叫之間檢查，超時拋出 RunTimeout。

以 threading.local 保存，B 的批次腳本用多執行緒同時跑多個 run 也不會互相干擾。
"""
from __future__ import annotations

import threading
import time
from typing import Optional

_local = threading.local()


class RunTimeout(Exception):
    pass


def set_deadline(ts: Optional[float]) -> None:
    _local.deadline = ts


def check() -> None:
    ts = getattr(_local, "deadline", None)
    if ts is not None and time.time() > ts:
        raise RunTimeout("超過單題時限")
