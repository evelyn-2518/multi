"""彙整所有 run 的指標成 results/results.csv（步驟 B6.3）。

掃描 `runs/{task_id}/{group}/{seed}/`，對每個已完成的 run（有 `meta.json`）：
  * 跑題目的隱藏驗收測試（eval.acceptance）
  * 算可執行性 1–4 分（eval.executability）
  * 讀 `meta.json` 的狀態、輪數、自寫測試結果、token、等價成本、時間
  * 讀 `sop.json` 的步驟數與角色（g1 無 SOP，留空）

略過的資料夾（README 第 5 節第 2、21 點）：
  * `_` 開頭的 task 資料夾（例如 `runs/_preview/`，A 的開發預覽）
  * `dev_*`（A 的開發測試題，不可放進統計）
  * 還沒有 `meta.json` 的資料夾（正在執行中的 run，第 27 點）

增量執行（第 27 點）：每個 run 的輸入（meta.json、code/、題目的 acceptance/）
會算出一個指紋存在 `results/.collect_cache.json`；指紋沒變就直接用上次的結果，
不重跑 pytest。`--force` 可強制全部重算。

用法：
    python -m eval.collect                  # 增量
    python -m eval.collect --force          # 全部重算
    python -m eval.collect --tasks a,b      # 只處理指定題目
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from common.roles import role_category
from eval.acceptance import run_acceptance
from eval.executability import executability_from_acceptance

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
TASKS_DIR = ROOT / "tasks"
RESULTS_DIR = ROOT / "results"
OUT_CSV = RESULTS_DIR / "results.csv"
CACHE_JSON = RESULTS_DIR / ".collect_cache.json"

FIELDS = [
    "task_id", "type", "group", "seed", "status",
    "executability", "pass_rate", "passed", "total",
    "iterations", "self_tests_passed", "self_tests_total",
    "total_tokens", "total_cost", "total_time",
    "n_steps", "roles", "role_categories", "model", "collect_error", "error",
]

GROUPS = ("g1_nosop", "g2_human", "g3_ai")


def is_excluded_task(task_id: str) -> bool:
    """`_` 開頭（A 的預覽）與 dev_*（A 的開發題）不列入統計。"""
    return task_id.startswith("_") or task_id.startswith("dev_")


def _fingerprint(paths: list[Path]) -> str:
    """以檔案的相對路徑、大小與 mtime 算指紋，用來判斷 run 是否變動。"""
    h = hashlib.sha256()
    for p in sorted(paths):
        try:
            st = p.stat()
        except OSError:
            continue
        h.update(str(p).encode("utf-8"))
        h.update(f"{st.st_size}:{int(st.st_mtime)}".encode("ascii"))
    return h.hexdigest()


def run_fingerprint(run_dir: Path, task_dir: Path) -> str:
    paths = [run_dir / "meta.json", run_dir / "sop.json"]
    paths += sorted((run_dir / "code").rglob("*.py")) if (run_dir / "code").is_dir() else []
    paths += sorted((task_dir / "acceptance").glob("test_*.py")) if (task_dir / "acceptance").is_dir() else []
    return _fingerprint(paths)


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def sop_info(run_dir: Path) -> tuple[str, str, str]:
    """回傳 (n_steps, roles, role_categories)；沒有 sop.json 時全為空字串。"""
    sop = read_json(run_dir / "sop.json")
    if not sop or not isinstance(sop.get("steps"), list):
        return "", "", ""
    steps = sop["steps"]
    roles = [str(s.get("role", "")).strip() for s in steps if isinstance(s, dict)]
    cats = [role_category(r) for r in roles if r]
    return str(len(steps)), "|".join(roles), "|".join(cats)


def discover_runs(only_tasks: set[str] | None) -> list[tuple[str, str, str, Path]]:
    """回傳 [(task_id, group, seed, run_dir)]，依題目與組別排序。"""
    found = []
    if not RUNS_DIR.is_dir():
        return found
    for task_dir in sorted(p for p in RUNS_DIR.iterdir() if p.is_dir()):
        task_id = task_dir.name
        if is_excluded_task(task_id) or task_id == ".locks":
            continue
        if only_tasks and task_id not in only_tasks:
            continue
        for group_dir in sorted(p for p in task_dir.iterdir() if p.is_dir()):
            if group_dir.name not in GROUPS:
                continue
            for seed_dir in sorted(p for p in group_dir.iterdir() if p.is_dir()):
                if not (seed_dir / "meta.json").exists():
                    continue  # 正在執行中的 run
                found.append((task_id, group_dir.name, seed_dir.name, seed_dir))
    return found


def collect(force: bool = False, only_tasks: set[str] | None = None) -> list[dict[str, Any]]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    cache: dict[str, Any] = read_json(CACHE_JSON) or {} if not force else {}

    runs = discover_runs(only_tasks)
    rows: list[dict[str, Any]] = []
    n_cached = n_eval = n_skip = 0

    for task_id, group, seed, run_dir in runs:
        task_dir = TASKS_DIR / task_id
        meta = read_json(run_dir / "meta.json")
        if meta is None:
            print(f"  [略過] {task_id}/{group}/{seed}：meta.json 無法解析")
            n_skip += 1
            continue
        if not task_dir.is_dir():
            print(f"  [略過] {task_id}/{group}/{seed}：找不到題目 {task_dir}")
            n_skip += 1
            continue

        key = f"{task_id}/{group}/{seed}"
        fp = run_fingerprint(run_dir, task_dir)
        entry = cache.get(key)
        if entry and entry.get("fingerprint") == fp:
            acc = entry["acceptance"]
            n_cached += 1
        else:
            print(f"  [評估] {key} …", flush=True)
            acc = run_acceptance(run_dir, task_dir)
            cache[key] = {"fingerprint": fp, "acceptance": acc}
            n_eval += 1

        task_meta = read_json(task_dir / "meta.json") or {}
        n_steps, roles, role_cats = sop_info(run_dir)
        rows.append({
            "task_id": task_id,
            "type": task_meta.get("type", ""),
            "group": group,
            "seed": seed,
            "status": meta.get("status", ""),
            "executability": executability_from_acceptance(acc),
            "pass_rate": round(float(acc.get("pass_rate") or 0.0), 4),
            "passed": acc.get("passed", 0),
            "total": acc.get("total", 0),
            "iterations": meta.get("iterations", ""),
            "self_tests_passed": meta.get("self_tests_passed", ""),
            "self_tests_total": meta.get("self_tests_total", ""),
            "total_tokens": meta.get("total_tokens", ""),
            "total_cost": meta.get("total_cost", ""),
            "total_time": meta.get("total_time", ""),
            "n_steps": n_steps,
            "roles": roles,
            "role_categories": role_cats,
            "model": meta.get("model", ""),
            "collect_error": int(bool(acc.get("collect_error"))),
            "error": (acc.get("error") or meta.get("error") or "") or "",
        })

    CACHE_JSON.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    rows.sort(key=lambda r: (r["task_id"], GROUPS.index(r["group"]) if r["group"] in GROUPS else 9, r["seed"]))
    print(f"\n共 {len(rows)} 個 run（新評估 {n_eval}、沿用快取 {n_cached}、略過 {n_skip}）")
    return rows


def write_csv(rows: list[dict[str, Any]], out: Path = OUT_CSV) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"已寫出 {out}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="彙整 run 指標成 results/results.csv")
    ap.add_argument("--force", action="store_true", help="忽略快取，全部重算")
    ap.add_argument("--tasks", default="", help="只處理這些 task_id（逗號分隔）")
    ap.add_argument("--out", default=str(OUT_CSV))
    args = ap.parse_args(argv)

    only = {t.strip() for t in args.tasks.split(",") if t.strip()} or None
    rows = collect(force=args.force, only_tasks=only)
    if not rows:
        print("沒有可彙整的 run。")
        return 0
    write_csv(rows, Path(args.out))

    print()
    print(f"{'group':<10}{'n':>3}{'exec':>7}{'pass_rate':>11}{'ok':>5}")
    for g in GROUPS:
        v = [r for r in rows if r["group"] == g]
        if not v:
            continue
        ex = sum(r["executability"] for r in v) / len(v)
        pr = sum(r["pass_rate"] for r in v) / len(v)
        ok = sum(1 for r in v if r["status"] == "ok")
        print(f"{g:<10}{len(v):>3}{ex:>7.2f}{pr:>11.3f}{ok:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
