"""單題單組執行入口：run_task(task_dir, group, out_dir, model, seed) -> meta。

只讀題目的 requirement.md 與 meta.json；絕不讀 acceptance/ 與 _reference/。
任何例外都寫成 meta.json（status=failed / timeout），不往外拋；
唯一例外是 QuotaExhausted：刪掉該 run 的半成品資料夾後重新拋出，讓批次腳本停止、隔天重做這一題。

CLI：python -m executor.run --task tasks/_dev/dev_todo --group g3_ai --seed 0
"""
from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Optional

from agents import sop_generator, sop_reviewer
from common import config
from common.llm import QuotaExhausted
from common.sop_schema import SOP, sop_to_markdown, validate_sop
from executor import deadline
from executor.sop_runner import execute_sop

GROUPS = ("g1_nosop", "g2_human", "g3_ai")
RUN_TIMEOUT_S = 45 * 60
HUMAN_SOP = config.ROOT / "baseline" / "human_sop.json"
FALLBACK_HUMAN_SOP = Path(__file__).resolve().parent / "fallback_human_sop.json"

# run 資料夾中由本程式產生的項目（重跑前只清這些，不會刪到其他東西）
_RUN_ARTIFACTS = ("docs", "code", "tests", "sop.json", "sop.md", "sop_draft.json", "sop_analysis.json",
                  "reviews.json", "log.jsonl", "meta.json")


def _task_id(task_dir: Path) -> str:
    """task_id 取自題目的 meta.json（題目資料，非驗收內容）；沒有就用資料夾名稱。"""
    try:
        return json.loads((task_dir / "meta.json").read_text(encoding="utf-8"))["task_id"]
    except Exception:
        return task_dir.name


def _is_dev_task(task_dir: Path) -> bool:
    """開發用題目（tasks/_dev/ 底下，或 meta.json 的 source 為 "dev"）。"""
    if any(part == "_dev" for part in task_dir.resolve().parts):
        return True
    try:
        return json.loads((task_dir / "meta.json").read_text(encoding="utf-8")).get("source") == "dev"
    except Exception:
        return False


def _read_requirement(task_dir: Path) -> str:
    return (task_dir / "requirement.md").read_text(encoding="utf-8")


def _project_name(requirement: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+?)\s*$", requirement, re.MULTILINE)
    return m.group(1) if m else fallback


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_sop(out: Path, sop: dict) -> None:
    _write_json(out / "sop.json", sop)
    (out / "sop.md").write_text(sop_to_markdown(SOP.model_validate(sop)), encoding="utf-8")


def _clean_run_dir(out: Path) -> None:
    for name in _RUN_ARTIFACTS:
        p = out / name
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def _remove_partial_run(out: Path, task_dir: Path) -> None:
    """QuotaExhausted 時刪除半成品 run 資料夾（保護：不刪題目資料夾、repo 根目錄或其上層）。"""
    out_r, task_r, root = out.resolve(), task_dir.resolve(), config.ROOT.resolve()
    # 不可是 repo 根目錄或其上層，也不可是題目資料夾本身或包含題目資料夾
    unsafe = out_r == root or out_r in root.parents or out_r == task_r or out_r in task_r.parents
    if unsafe:
        _clean_run_dir(out)   # 位置可疑時只清自己產生的項目
        return
    shutil.rmtree(out_r, ignore_errors=True)


def load_human_sop(project: str, allow_fallback: bool = True) -> dict:
    """g2 的人工 SOP：baseline/human_sop.json（B3）。

    備用版 executor/fallback_human_sop.json 只給開發用題目（allow_fallback=True）使用；
    正式題目找不到 B 的版本就報錯（該 run 記為 failed），避免備用版混進實驗資料。
    """
    if HUMAN_SOP.exists():
        path = HUMAN_SOP
    elif allow_fallback:
        path = FALLBACK_HUMAN_SOP
    else:
        raise FileNotFoundError(f"找不到人工 SOP {HUMAN_SOP}（B3）；正式題目不使用備用版")
    sop = json.loads(path.read_text(encoding="utf-8"))
    sop["project"] = str(sop.get("project", "{{PROJECT}}")).replace("{{PROJECT}}", project)
    errors = validate_sop(sop)
    if errors:
        raise ValueError(f"人工 SOP（{path.name}）未通過 validate_sop：{errors}")
    return sop


def _totals(log_path: Path):
    tokens, cost = 0, 0.0
    if log_path.exists():
        for line in log_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            tokens += int(e.get("tokens_in") or 0) + int(e.get("tokens_out") or 0)
            cost += float(e.get("cost_usd") or 0.0)
    return tokens, round(cost, 6)


def _run_g3(task_dir: Path, out: Path, requirement: str, model: str, seed: int, log: str) -> dict:
    sop, analysis = sop_generator.generate_sop_with_analysis(requirement, model, seed, log)
    _write_json(out / "sop_draft.json", sop)
    deadline.check()
    if not config.REVIEWER_MODELS:
        raise ValueError("REVIEWER_MODELS 未設定，g3 無法審核")
    sop, analysis, reviews = sop_reviewer.refine_sop(requirement, sop, analysis, config.REVIEWER_MODELS,
                                                     model, seed, log)
    _write_json(out / "reviews.json", reviews)
    _write_json(out / "sop_analysis.json", analysis)
    _write_sop(out, sop)
    deadline.check()
    return execute_sop(sop, requirement, out, model, seed, log)


def _run_g2(task_dir: Path, out: Path, requirement: str, model: str, seed: int, log: str) -> dict:
    sop = load_human_sop(_project_name(requirement, _task_id(task_dir)), allow_fallback=_is_dev_task(task_dir))
    _write_sop(out, sop)
    return execute_sop(sop, requirement, out, model, seed, log)


def run_task(task_dir: str, group: str, out_dir: str, model: str, seed: int) -> dict:
    if group == "g1_nosop":
        raise NotImplementedError("g1 由 B 的 baseline/no_sop.py 負責")

    task_path, out = Path(task_dir), Path(out_dir)
    meta = {"task_id": _task_id(task_path), "group": group, "seed": seed, "model": model,
            "status": "failed", "iterations": 0, "self_tests_passed": 0, "self_tests_total": 0,
            "total_tokens": 0, "total_cost": 0.0, "total_time": 0.0, "error": None}
    t0 = time.time()
    out.mkdir(parents=True, exist_ok=True)
    _clean_run_dir(out)
    log = str(out / "log.jsonl")
    deadline.set_deadline(t0 + RUN_TIMEOUT_S)
    try:
        if group not in GROUPS:
            raise ValueError(f"未知的 group：{group!r}（應為 {GROUPS}）")
        requirement = _read_requirement(task_path)
        runner = _run_g3 if group == "g3_ai" else _run_g2
        result = runner(task_path, out, requirement, model, seed, log)
        meta.update(result)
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


def _main(argv: Optional[list] = None) -> int:
    import argparse
    import logging

    ap = argparse.ArgumentParser(description="執行單一題目的單一組別")
    ap.add_argument("--task", required=True, help="題目資料夾，例如 tasks/_dev/dev_todo")
    ap.add_argument("--group", required=True, choices=["g2_human", "g3_ai"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default=config.MAIN_MODEL)
    ap.add_argument("--out", help="輸出資料夾（預設 runs/{task_id}/{group}/{seed}）")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    out = args.out or str(config.ROOT / "runs" / _task_id(Path(args.task)) / args.group / str(args.seed))
    meta = run_task(args.task, args.group, out, args.model, args.seed)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0 if meta["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(_main())
