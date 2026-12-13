"""步驟 B10（RQ3，選用）：本機小模型能否取代雲端主模型。

只跑 g3 × 3 題（工具、資料、遊戲各一）× seed 0。SOP 生成、SOP 修正與所有角色都換成本機模型；
兩個審核者仍是雲端模型（與正式實驗相同），所以唯一改變的是主模型。

- 輸出放 `runs_local/{task_id}/g3_ai/0/`，**不放 `runs/`**：後者是正式實驗，
  `run_all` 與 `eval.collect` 都不會讀到這裡，正式的表不受影響。
- 用與正式實驗相同的 `run_acceptance`、`executability` 評估，再和同題的雲端 g3 seed 0 並列，
  寫出 `results/local_rq3.csv` 與 `results/table_rq3.md`。
- 已有結果的題目會跳過（失敗也算結果，不重跑挑好的）；`--force` 才重跑。

用法：python -m experiments.run_local [--model ollama/qwen2.5-coder-16k] [--report-only]
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import shutil
from pathlib import Path

from common import config
from eval.acceptance import run_acceptance
from eval.executability import executability_from_acceptance
from executor.run import run_task

ROOT = Path(config.ROOT)
LOCAL_DIR = ROOT / "runs_local"
TASKS = ["srdd_office_office_event_rsvp_tracker", "srdd_finance_expense_categorizer",
         "srdd_puzzle_game_block_swap_challenge"]
MODEL = "ollama/qwen2.5-coder-16k"
FIELDS = ["task_id", "type", "source", "model", "status", "executability", "pass_rate", "passed", "total",
          "iterations", "self_tests_passed", "self_tests_total", "n_steps", "total_tokens", "total_cost",
          "total_time", "error"]


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def row(task_id: str, source: str, run_dir: Path) -> dict:
    """評估一個 run，回傳一列結果。"""
    meta, task_dir = _read(run_dir / "meta.json"), ROOT / "tasks" / task_id
    acc = run_acceptance(run_dir, task_dir)
    err = meta.get("error") or acc.get("error") or ""
    return {**{k: meta.get(k) for k in FIELDS}, "task_id": task_id, "source": source,
            "type": _read(task_dir / "meta.json").get("type"),
            "executability": executability_from_acceptance(acc),
            "pass_rate": round(acc["pass_rate"], 4), "passed": acc["passed"], "total": acc["total"],
            "n_steps": len(_read(run_dir / "sop.json").get("steps", [])) or "",
            "error": " ".join(str(err).split())[:300]}


def cell(r: dict) -> str:
    """隱藏驗收欄：SOP 階段就失敗時沒有程式可測，不寫成 0/0。"""
    return f"{r['passed']}/{r['total']}" if r["total"] else "未產生可測的程式"


def report(rows: list[dict]) -> None:
    out = ROOT / "results"
    with open(out / "local_rq3.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows(rows)
    lines = ["# RQ3（延伸）：本機小模型 vs 雲端主模型", "",
             "> 由 `python -m experiments.run_local` 產生。只有 g3、3 題、seed 0，屬初步觀察，不做檢定。",
             "> 兩邊的審核者相同，只換主模型。時間受硬體、限流等待影響，只能看量級。", "",
             "| 題目 | 類型 | 主模型 | status | 可執行性 (1–4) | 隱藏驗收 | 修正輪數 | SOP 步數 | tokens | 等價成本 (USD) | 時間 (s) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        lines.append(f"| {r['task_id'][5:]} "
                     f"| {r['type']} | {'本機' if r['source'] == 'local' else '雲端'} `{r['model']}` | {r['status']} "
                     f"| {r['executability']} | {cell(r)} | {r['iterations']} | {r['n_steps'] or '—'} "
                     f"| {r['total_tokens']} | {float(r['total_cost'] or 0):.4f} | {float(r['total_time'] or 0):.0f} |")
    errors = [r for r in rows if r["error"]]
    if errors:
        lines += ["", "## 錯誤訊息（節錄）", ""]
        lines += [f"- {r['task_id']}（{r['source']}）：{r['error']}" for r in errors]
    (out / "table_rq3.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="RQ3：本機主模型跑 g3 並與雲端比較")
    ap.add_argument("--tasks", nargs="*", default=TASKS)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--force", action="store_true", help="已有結果也重跑")
    ap.add_argument("--report-only", action="store_true", help="不跑模型，只重新評估並產生表")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    logging.getLogger("httpx").setLevel(logging.WARNING)

    rows = []
    for i, task in enumerate(args.tasks, 1):
        out = LOCAL_DIR / task / "g3_ai" / "0"
        if not args.report_only and (args.force or not (out / "meta.json").exists()):
            shutil.rmtree(out, ignore_errors=True)
            meta = run_task(str(ROOT / "tasks" / task), "g3_ai", str(out), args.model, 0)
            print(f"[{i}/{len(args.tasks)}] {task} → {meta['status']}（tokens {meta['total_tokens']}，"
                  f"{meta['total_time']:.0f}s）{meta.get('error') or ''}", flush=True)
        if (out / "meta.json").exists():
            rows.append(row(task, "local", out))
            print(f"    隱藏驗收 {rows[-1]['passed']}/{rows[-1]['total']}，可執行性 {rows[-1]['executability']}", flush=True)
        rows.append(row(task, "cloud", ROOT / "runs" / task / "g3_ai" / "0"))
    report(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
