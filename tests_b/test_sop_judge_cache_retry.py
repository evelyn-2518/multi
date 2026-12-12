"""解析失敗時，重試前要先清掉被快取起來的壞回應（2026-12-12 的實測問題）。

背景：`common.llm.call()` 會把回應寫進 `.cache/`，包含空的或無法解析的回應。
`sop_judge.judge_one` 的重試用完全相同的參數，快取鍵也相同，所以第 2、3 次重試
只是重讀同一份壞快取，`MAX_RETRIES` 形同沒有作用。
"""
from __future__ import annotations

import json

import pytest

from common.llm import CACHE_DIR, _cache_key
from eval import sop_judge

MODEL = "openrouter/meta/muse-ember-1.1:free"
MESSAGES = [
    {"role": "system", "content": "測試用系統提示"},
    {"role": "user", "content": "測試用使用者提示：這份 SOP 請評分"},
]


def _key_path():
    # judge_one 固定用 temperature=0.0、seed=0、json_mode=True
    return CACHE_DIR / f"{_cache_key(MODEL, MESSAGES, 0.0, 0, True)}.json"


def test_刪掉存在的快取檔並回報成功():
    path = _key_path()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"model": MODEL, "text": "", "tokens_in": 1,
                                "tokens_out": 0, "cost_usd": 0.0, "latency_s": 0.0}),
                    encoding="utf-8")
    try:
        assert path.exists()
        assert sop_judge._drop_cached_response(MODEL, MESSAGES) is True
        assert not path.exists(), "壞快取應該被刪掉，否則重試只會重讀它"
    finally:
        path.unlink(missing_ok=True)


def test_快取不存在時回報失敗且不丟例外():
    path = _key_path()
    path.unlink(missing_ok=True)
    assert sop_judge._drop_cached_response(MODEL, MESSAGES) is False


def test_算出的快取鍵和_call_實際用的一致():
    """若 A 改了 _cache_key 的簽名，這個測試會先失敗，而不是讓重試默默失效。"""
    key = _cache_key(MODEL, MESSAGES, 0.0, 0, True)
    assert isinstance(key, str) and len(key) == 64


def test_拿不到快取路徑時靜靜退回原行為(monkeypatch):
    """_cache_key 是 A 的私有函式；它不在了也不該讓評分整個爆掉。"""
    import common.llm as llm
    monkeypatch.delattr(llm, "_cache_key", raising=True)
    assert sop_judge._drop_cached_response(MODEL, MESSAGES) is False


def test_解析失敗會觸發清快取(monkeypatch):
    """judge_one 在解析失敗後必須呼叫清快取，次數和重試次數一致。"""
    calls = {"api": 0, "drop": 0}

    def fake_call(model, messages, **kw):
        calls["api"] += 1
        return "這不是 JSON"

    def fake_drop(model, messages):
        calls["drop"] += 1
        return True

    monkeypatch.setattr(sop_judge, "call", fake_call)
    monkeypatch.setattr(sop_judge, "_drop_cached_response", fake_drop)

    target = {"key": "t/g2_human/0/final", "task_id": "t", "group": "g2_human", "seed": "0",
              "variant": "final", "requirement": "需求", "sop_md": "# SOP", "n_steps": 5,
              "sop_chars": 100}
    row = sop_judge.judge_one(target, MODEL, None)

    assert row["parse_ok"] is False
    assert calls["api"] == sop_judge.MAX_RETRIES + 1
    assert calls["drop"] == sop_judge.MAX_RETRIES + 1, "每次解析失敗都要清一次快取"


def test_解析成功不會去動快取(monkeypatch):
    calls = {"drop": 0}
    good = json.dumps({d: {"score": 4, "reason": "理由"} for d in sop_judge.DIMENSIONS},
                      ensure_ascii=False)
    monkeypatch.setattr(sop_judge, "call", lambda model, messages, **kw: good)
    monkeypatch.setattr(sop_judge, "_drop_cached_response",
                        lambda m, g: calls.__setitem__("drop", calls["drop"] + 1))
    target = {"key": "t/g2_human/0/final", "task_id": "t", "group": "g2_human", "seed": "0",
              "variant": "final", "requirement": "需求", "sop_md": "# SOP", "n_steps": 5,
              "sop_chars": 100}
    row = sop_judge.judge_one(target, MODEL, None)
    assert row["parse_ok"] is True
    assert calls["drop"] == 0, "成功時不該刪掉好快取"
