"""B6 驗收：用 fixtures/fake_runs 的三個假 run 驗證評估程式（步驟 B6.4）。

預期：good = 4 分、crash = 1 分、partial = 2 或 3 分。
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from eval.acceptance import run_acceptance
from eval.collect import collect, is_excluded_task, sop_info, write_csv
from eval.executability import executability, executability_from_acceptance

ROOT = Path(__file__).resolve().parent.parent
FAKE = ROOT / "fixtures" / "fake_runs"
TASK = ROOT / "tasks" / "_dev" / "dev_calc"


@pytest.fixture(scope="module")
def results() -> dict[str, dict]:
    return {name: run_acceptance(FAKE / name, TASK) for name in ("good", "crash", "partial")}


def test_good_all_pass(results):
    acc = results["good"]
    assert acc["error"] is None, acc["error"]
    assert acc["smoke_ok"] is True
    assert acc["total"] > 0
    assert acc["passed"] == acc["total"]
    assert acc["pass_rate"] == 1.0
    assert executability_from_acceptance(acc) == 4


def test_crash_is_score_1(results):
    acc = results["crash"]
    assert acc["smoke_ok"] is False
    assert acc["error"] and "smoke" in acc["error"]
    assert acc["passed"] == 0
    assert executability_from_acceptance(acc) == 1


def test_partial_is_score_2_or_3(results):
    acc = results["partial"]
    assert acc["smoke_ok"] is True
    assert acc["total"] > 0
    assert 0 < acc["passed"] < acc["total"], "partial 應該部分通過、部分失敗"
    assert executability_from_acceptance(acc) in (2, 3)


def test_scores_are_ordered(results):
    score = {k: executability_from_acceptance(v) for k, v in results.items()}
    assert score["good"] > score["partial"] > score["crash"]


@pytest.mark.parametrize("smoke_ok,pass_rate,total,expected", [
    (False, 0.0, 0, 1),
    (False, 1.0, 10, 1),      # smoke 失敗一律 1 分
    (True, 0.0, 0, 1),        # 測試收集不到視為無法評估
    (True, 0.0, 10, 2),
    (True, 0.49, 10, 2),
    (True, 0.5, 10, 3),
    (True, 0.99, 10, 3),
    (True, 1.0, 10, 4),
])
def test_executability_boundaries(smoke_ok, pass_rate, total, expected):
    assert executability(smoke_ok, pass_rate, total) == expected


def test_missing_code_dir_is_an_error(tmp_path):
    acc = run_acceptance(tmp_path, TASK)
    assert acc["error"] and executability_from_acceptance(acc) == 1


def test_missing_main_py_is_an_error(tmp_path):
    (tmp_path / "code").mkdir()
    acc = run_acceptance(tmp_path, TASK)
    assert acc["error"] and "main.py" in acc["error"]


def test_fake_runs_meta_matches_shared_format():
    """假 run 要符合 README 2.3 的 meta.json 與 log.jsonl 格式。"""
    meta_keys = {"task_id", "group", "seed", "model", "status", "iterations",
                 "self_tests_passed", "self_tests_total", "total_tokens",
                 "total_cost", "total_time", "error"}
    log_keys = {"ts", "step", "role", "model", "tokens_in", "tokens_out", "cost_usd", "latency_s"}
    for name in ("good", "crash", "partial"):
        d = FAKE / name
        meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        assert meta_keys <= set(meta), f"{name} meta.json 缺欄位：{meta_keys - set(meta)}"
        lines = [json.loads(x) for x in (d / "log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        assert lines, f"{name} log.jsonl 是空的"
        for row in lines:
            assert log_keys <= set(row), f"{name} log.jsonl 缺欄位：{log_keys - set(row)}"


def test_sop_info_reads_steps_and_roles():
    n_steps, roles, cats = sop_info(FAKE / "good")
    assert n_steps == "5"
    assert len(roles.split("|")) == 5
    assert len(cats.split("|")) == 5


def test_sop_info_empty_without_sop(tmp_path):
    assert sop_info(tmp_path) == ("", "", "")


@pytest.mark.parametrize("task_id,excluded", [
    ("_preview", True),
    ("dev_calc", True),
    ("dev_todo", True),
    ("srdd_finance_expense_categorizer", False),
])
def test_excluded_tasks(task_id, excluded):
    assert is_excluded_task(task_id) is excluded


def test_collect_writes_all_columns(tmp_path):
    """collect 對正式 run 產生的 CSV 要有 README B6.3 要求的欄位。"""
    from eval.collect import FIELDS
    required = {"task_id", "type", "group", "seed", "status", "executability", "pass_rate",
                "passed", "total", "iterations", "self_tests_passed", "self_tests_total",
                "total_tokens", "total_cost", "total_time", "n_steps", "roles"}
    assert required <= set(FIELDS), f"缺欄位：{required - set(FIELDS)}"
    out = tmp_path / "r.csv"
    write_csv([], out)
    with out.open(encoding="utf-8") as f:
        assert next(csv.reader(f)) == FIELDS
