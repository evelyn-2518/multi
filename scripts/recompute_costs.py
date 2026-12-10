"""依目前的價格表（common/llm.py 的 PRICES）重算既有 run 的等價成本，不必重跑實驗。

會改寫每個 run 的 log.jsonl（每行的 cost_usd）與 meta.json（total_cost）。

用法：
    python scripts/recompute_costs.py              # 全部 runs/*/*/*/
    python scripts/recompute_costs.py --dry-run    # 只列出會改變的 run
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.llm import _cost  # noqa: E402


def recompute_run(run_dir: Path, dry_run: bool = False):
    """回傳 (舊 total_cost, 新 total_cost)；沒有 log.jsonl 時回傳 None。"""
    log = run_dir / "log.jsonl"
    if not log.is_file():
        return None
    lines, total = [], 0.0
    for raw in log.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        entry = json.loads(raw)
        entry["cost_usd"] = _cost(entry.get("model", ""), int(entry.get("tokens_in") or 0),
                                  int(entry.get("tokens_out") or 0))
        total += entry["cost_usd"]
        lines.append(json.dumps(entry, ensure_ascii=False))
    total = round(total, 6)
    meta_path = run_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else None
    old = meta.get("total_cost") if meta else None
    if not dry_run:
        log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if meta is not None:
            meta["total_cost"] = total
            meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return old, total


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="依目前價格表重算 runs 的等價成本")
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    n = 0
    for run_dir in sorted(Path(args.runs).glob("*/*/*")):
        if not run_dir.is_dir() or run_dir.parts[-3].startswith("_"):
            continue
        res = recompute_run(run_dir, args.dry_run)
        if res is None:
            continue
        n += 1
        old, new = res
        print(f"{run_dir.relative_to(Path(args.runs)).as_posix()}: total_cost {old} → {new}")
    print(f"{'（試算）' if args.dry_run else ''}共 {n} 個 run")
    return 0


if __name__ == "__main__":
    sys.exit(main())
