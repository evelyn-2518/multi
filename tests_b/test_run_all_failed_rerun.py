"""run_all 對「失敗的 run」與「沒被判定為 QuotaExhausted 的額度用盡」的處理。

背景：供應商的每日額度用盡不一定會被 common.llm 判定為 QuotaExhausted
（實測 Cloudflare 只回「429: Error code: 429」，沒有可比對的細節文字）。
這時該 run 會留下 status="failed" 的 meta.json，而 run_all 原本只看 meta.json
存不存在，就會把它當成已完成而永遠跳過。本檔驗證修正後的行為。
"""
from __future__ import annotations

import json

import pytest

from experiments.run_all import (
    build_plan,
    discard_run,
    is_done,
    is_quota_failure,
    run_status,
)


def write_meta(d, status, error=None):
    d.mkdir(parents=True, exist_ok=True)
    (d / "meta.json").write_text(json.dumps(
        {"task_id": "t", "group": "g3_ai", "seed": 0, "model": "m", "status": status,
         "iterations": 0, "self_tests_passed": 0, "self_tests_total": 0,
         "total_tokens": 0, "total_cost": 0.0, "total_time": 0.0, "error": error},
        ensure_ascii=False), encoding="utf-8")
    return d


# ---------------------------------------------------------------- run_status / is_done

def test_run_status_none_without_meta(tmp_path):
    assert run_status(tmp_path / "nope") is None
    assert is_done(tmp_path / "nope") is False


def test_ok_run_is_done(tmp_path):
    d = write_meta(tmp_path / "ok", "ok")
    assert run_status(d) == "ok"
    assert is_done(d) is True


def test_failed_run_is_not_done_by_default(tmp_path):
    """這是修正的重點：失敗的 run 要被重跑，不能當成已完成。"""
    d = write_meta(tmp_path / "bad", "failed", "RuntimeError('429: Error code: 429')")
    assert is_done(d) is False


def test_failed_run_is_done_with_keep_failed(tmp_path):
    d = write_meta(tmp_path / "bad", "failed", "x")
    assert is_done(d, keep_failed=True) is True


def test_timeout_run_counts_as_done(tmp_path):
    """status=timeout 是真的跑過（超過 45 分鐘），不重跑。"""
    d = write_meta(tmp_path / "to", "timeout")
    assert is_done(d) is True


def test_unparsable_meta_is_not_done(tmp_path):
    d = tmp_path / "broken"
    d.mkdir()
    (d / "meta.json").write_text("{ not json", encoding="utf-8")
    assert run_status(d) is None
    assert is_done(d) is False


# ---------------------------------------------------------------- is_quota_failure

@pytest.mark.parametrize("error,expected", [
    # Cloudflare 額度用盡：實測就只有這一行，沒有細節
    ("RuntimeError('LLM 呼叫失敗（cloudflare/@cf/qwen/qwen3.8-27b）：429: Error code: 429')", True),
    ("Error code: 429 - daily free allocation exceeded", True),
    ("code 4006: out of neurons", True),
    ("429: Error code: 429 - ... on tokens per day (TPD): Limit 200000, Used 200000", True),
    ("common.llm.QuotaExhausted: 今日額度用盡", True),
    # 不是額度：連線錯誤、每分鐘限流、其他
    ("APIConnectionError: Connection error.", False),
    # Groq 的每分鐘限流也以 "429: Error code: 429 - " 開頭，不可被 bare-429 規則誤判
    ("429: Error code: 429 - Request too large for model `qwen/qwen3.8-27b` in organization "
     "`org_x` service tier `on_demand` on output tokens per minute (OTPM): Limit 1000, "
     "Requested 3816. The request's expected output tokens exceed the enforced limit", False),
    ("413: Error code: 413 - ... on input tokens per minute (ITPM): Limit 7000, Requested 7089", False),
    ("ValueError('REVIEWER_MODELS 未設定')", False),
    ("", False),
])
def test_is_quota_failure_classification(error, expected):
    assert is_quota_failure({"status": "failed", "error": error}) is expected


def test_is_quota_failure_needs_failed_status():
    """成功的 run 不管 error 寫什麼都不算額度用盡。"""
    assert is_quota_failure({"status": "ok", "error": "429: Error code: 429"}) is False


def test_otpm_is_not_quota_but_still_failure():
    """每分鐘上限（OTPM/ITPM）不是每日額度用盡：不該讓批次停工。"""
    meta = {"status": "failed",
            "error": "RuntimeError(\"LLM 呼叫失敗（groq/qwen/qwen3.8-27b）：429: Error code: 429 - "
                     "Request too large for model `qwen/qwen3.8-27b` ... on output tokens per "
                     "minute (OTPM): Limit 1000, Requested 1436.\")"}
    assert is_quota_failure(meta) is False, "每分鐘限流被誤判成每日額度用盡，批次會提早停工"


# ---------------------------------------------------------------- build_plan / discard_run

def test_build_plan_marks_failed_as_pending(tmp_path, monkeypatch):
    import experiments.run_all as ra

    task = tmp_path / "tasks" / "srdd_x"
    (task / "acceptance").mkdir(parents=True)
    (task / "requirement.md").write_text("# X\n", encoding="utf-8")
    (task / "meta.json").write_text(json.dumps({"task_id": "srdd_x"}), encoding="utf-8")
    runs = tmp_path / "runs"
    monkeypatch.setattr(ra, "RUNS_DIR", runs)

    write_meta(runs / "srdd_x" / "g1_nosop" / "0", "ok")
    write_meta(runs / "srdd_x" / "g2_human" / "0", "failed", "429: Error code: 429")
    # g3 完全沒跑過

    plan = ra.build_plan([task], ["g1_nosop", "g2_human", "g3_ai"], [0])
    done = {j["group"]: j["done"] for j in plan}
    assert done == {"g1_nosop": True, "g2_human": False, "g3_ai": False}

    plan_keep = ra.build_plan([task], ["g1_nosop", "g2_human", "g3_ai"], [0], keep_failed=True)
    assert {j["group"]: j["done"] for j in plan_keep}["g2_human"] is True


def test_failed_run_does_not_lock_the_task_to_its_model(tmp_path, monkeypatch):
    """用 Groq 失敗過的題目不該被鎖在 Groq：task_models 只看已完成的組合。"""
    import experiments.run_all as ra

    task = tmp_path / "tasks" / "srdd_x"
    (task / "acceptance").mkdir(parents=True)
    (task / "requirement.md").write_text("# X\n", encoding="utf-8")
    (task / "meta.json").write_text(json.dumps({"task_id": "srdd_x"}), encoding="utf-8")
    runs = tmp_path / "runs"
    monkeypatch.setattr(ra, "RUNS_DIR", runs)

    d = write_meta(runs / "srdd_x" / "g1_nosop" / "0", "failed", "OTPM")
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    meta["model"] = "groq/qwen/qwen3.8-27b"
    (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    plan = ra.build_plan([task], ["g1_nosop"], [0])
    assert ra.task_models(plan) == {}


def test_discard_run_removes_everything(tmp_path):
    d = write_meta(tmp_path / "r", "failed", "429: Error code: 429")
    (d / "code").mkdir()
    (d / "code" / "main.py").write_text("x = 1\n", encoding="utf-8")
    discard_run(d)
    assert not d.exists()


def test_discard_run_is_safe_when_missing(tmp_path):
    discard_run(tmp_path / "nothing")  # 不應拋例外
