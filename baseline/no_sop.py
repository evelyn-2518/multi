"""g1 無 SOP（README_B B4）。

不使用 SOP、不分角色：一次呼叫主模型，依需求與介面規格寫出完整程式「和」pytest 測試。
修正迴圈與 g2、g3 完全相同（三組唯一的差別是 SOP）：
  每輪先讓模型檢查自己寫的測試，只修測試本身的錯誤（不可減少測試數量），
  仍失敗再把錯誤與目前程式交回同一個模型修正程式；最多 config.MAX_ITER 輪。
只讀題目的 requirement.md 與 meta.json；不讀 acceptance/、_reference/。
"""
from __future__ import annotations

import time
from pathlib import Path

from agents import role_agent
from common.config import MAX_ITER
from common.llm import QuotaExhausted
from common.sop_schema import Step
from executor import deadline
from executor.run import (RUN_TIMEOUT_S, _clean_run_dir, _read_requirement, _remove_partial_run, _task_id,
                          _totals, _write_json)
from executor.sop_runner import (_build_feedback, _read_dir, _run_tests, _step_tests, _trim_output,
                                 _write_outputs, accept_test_fixes)

GROUP = "g1_nosop"
ROLE = "軟體工程師"
INSTRUCTION = ("依需求與介面規格，用 Python 標準函式庫寫出完整程式 main.py 和 pytest 測試 test_main.py；"
               "import main 時不可自動執行 CLI；需要讀寫檔案的測試使用 tmp_path，不可依賴網路")
ACCEPTANCE = "程式完整符合介面規格中的函式與 CLI；測試涵蓋介面規格的正常與邊界情況並全部通過"

# 一次寫完程式與測試（這不是 SOP：只有一次呼叫，沒有分工與中間文件）
WRITE_ALL = Step(id=1, role=ROLE, instruction=INSTRUCTION, input=["requirement"],
                 output=["main.py", "test_main.py"], acceptance=ACCEPTANCE)
# 修正程式時只收程式檔，避免順手改寫測試（測試只能走 accept_test_fixes 的防刪檢查）
FIX_CODE = WRITE_ALL.model_copy(update={"output": ["main.py"]})


def _develop(requirement: str, out: Path, model: str, seed: int, log: str) -> dict:
    for d in ("code", "tests"):
        (out / d).mkdir(parents=True, exist_ok=True)
    files = role_agent.run_role(WRITE_ALL, {}, requirement, model, seed, log)
    _write_outputs(out, files)

    iterations = 0
    ok, smoke_ok, smoke_err, result = _run_tests(out)
    while not ok and iterations < MAX_ITER:
        deadline.check()
        iterations += 1

        # 1) 先檢查測試本身（import main 失敗時一定是程式的問題，略過）
        tests = _step_tests(out, WRITE_ALL)
        if smoke_ok and tests:
            proposed = role_agent.review_tests(WRITE_ALL, tests, _read_dir(out / "code"), requirement,
                                               _trim_output(result["output"]), iterations, MAX_ITER,
                                               model, seed, log)
            accepted = accept_test_fixes(tests, proposed)
            if accepted:
                _write_outputs(out, accepted)
                new = _run_tests(out)
                if new[3]["total"] < result["total"]:
                    _write_outputs(out, {n: tests[n] for n in accepted})   # 收集到的測試變少：還原
                else:
                    ok, smoke_ok, smoke_err, result = new
                    if ok:
                        break
            deadline.check()

        # 2) 仍失敗：修正程式
        feedback = _build_feedback(out, smoke_ok, smoke_err, result, iterations)
        fixed = role_agent.run_role(FIX_CODE, {}, requirement, model, seed, log, feedback=feedback)
        _write_outputs(out, fixed)
        ok, smoke_ok, smoke_err, result = _run_tests(out)

    return {"iterations": iterations, "self_tests_passed": result["passed"],
            "self_tests_total": result["total"]}


def run_nosop(task_dir, out_dir, model, seed) -> dict:
    """與 executor.run.run_task 相同的 meta.json 格式；QuotaExhausted 時刪除半成品並重新拋出。"""
    task_path, out = Path(task_dir), Path(out_dir)
    meta = {"task_id": _task_id(task_path), "group": GROUP, "seed": seed, "model": model,
            "status": "failed", "iterations": 0, "self_tests_passed": 0, "self_tests_total": 0,
            "total_tokens": 0, "total_cost": 0.0, "total_time": 0.0, "error": None}
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    _clean_run_dir(out)
    log = str(out / "log.jsonl")
    deadline.set_deadline(t0 + RUN_TIMEOUT_S)
    try:
        meta.update(_develop(_read_requirement(task_path), out, model, seed, log))
        meta["status"] = "ok"
    except QuotaExhausted:
        deadline.set_deadline(None)
        _remove_partial_run(out, task_path)
        raise
    except deadline.RunTimeout as e:
        meta["status"] = "timeout"
        meta["error"] = repr(e)
    except Exception as e:  # noqa: BLE001  任何錯誤都寫成 meta，不往外拋
        meta["status"] = "failed"
        meta["error"] = repr(e)
    finally:
        deadline.set_deadline(None)

    meta["total_tokens"], meta["total_cost"] = _totals(out / "log.jsonl")
    meta["total_time"] = round(time.time() - t0, 3)
    _write_json(out / "meta.json", meta)
    return meta


if __name__ == "__main__":
    import argparse
    import json
    import logging

    from common import config

    ap = argparse.ArgumentParser(description="g1 無 SOP：執行單一題目")
    ap.add_argument("--task", required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default=config.MAIN_MODEL)
    ap.add_argument("--out")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    out_dir = a.out or str(config.ROOT / "runs" / _task_id(Path(a.task)) / GROUP / str(a.seed))
    print(json.dumps(run_nosop(a.task, out_dir, a.model, a.seed), ensure_ascii=False, indent=2))
