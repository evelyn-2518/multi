import copy
import json

import pytest

from agents import sop_generator as g


def test_few_shot_example_passes_checks():
    assert g.check_generated(g.FEW_SHOT_SOP) == []


def test_check_generated_requires_on_test_fail_to_code_step():
    sop = copy.deepcopy(g.FEW_SHOT_SOP)
    sop["steps"][3]["next"] = "on_test_fail: 1"   # 指向沒有產出程式的需求分析師
    assert any("沒有產出程式檔" in e for e in g.check_generated(sop))
    sop["steps"][3]["next"] = None
    assert any("on_test_fail" in e for e in g.check_generated(sop))


def test_generation_retries_with_errors_then_succeeds(monkeypatch):
    bad = copy.deepcopy(g.FEW_SHOT_SOP)
    bad["steps"][2]["output"] = ["app.py"]        # 沒有 main.py
    replies = ["不是 JSON", json.dumps(bad, ensure_ascii=False), json.dumps(g.FEW_SHOT_SOP, ensure_ascii=False)]
    seen = []

    def fake_call(model, messages, **kw):
        seen.append((messages, kw))
        return replies[len(seen) - 1]

    monkeypatch.setattr(g, "call", fake_call)
    sop = g.generate_sop("需求", "groq/qwen/x", 0, None)
    assert [s["role"] for s in sop["steps"]] == ["需求分析師", "UI 設計師", "工程師", "測試員"]
    assert "analysis" in sop
    assert len(seen) == 3
    assert all(kw["json_mode"] and kw["seed"] == 0 for _, kw in seen)
    assert "main.py" in seen[2][0][-1]["content"]          # 第 2 次的錯誤訊息有附回對話
    assert seen[2][1]["step"] == "sop_generate_fix2"


def test_generation_gives_up_after_max_attempts(monkeypatch):
    calls = []
    monkeypatch.setattr(g, "call", lambda *a, **k: calls.append(1) or "{}")
    with pytest.raises(g.SOPGenerationError) as ei:
        g.generate_sop("需求", "groq/qwen/x", 0, None)
    assert len(calls) == g.MAX_FIX_ATTEMPTS + 1
    assert ei.value.errors
