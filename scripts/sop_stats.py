"""g3 SOP 統計（A10）：所有 g3 SOP 的角色出現次數、步驟數分布，輸出 Markdown 表，
用來展示「不同題目產生不同流程」。

用法：
    python scripts/sop_stats.py                       # 掃 runs/*/g3_ai/*/sop.json，輸出 results/sop_stats.md
    python scripts/sop_stats.py --include-dev --out -  # 含 _dev 題目、只印到螢幕

預設略過 runs/ 底下 "_" 開頭的資料夾（A 的預覽）與 dev_ 題目（tasks/_dev）；--include-dev 才納入 dev 題目。
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.roles import role_category  # noqa: E402


def _load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _task_type(tasks_root: Path, task_id: str) -> str:
    for d in (tasks_root / task_id, tasks_root / "_dev" / task_id):
        meta = _load_json(d / "meta.json")
        if isinstance(meta, dict) and meta.get("type"):
            return str(meta["type"])
    return "—"


def collect(runs_dir: Path, tasks_root: Path, include_dev: bool = False, group: str = "g3_ai") -> List[Dict]:
    """回傳每份 SOP 的摘要：task_id、seed、type、n_steps、roles、categories、draft_n_steps。"""
    items: List[Dict] = []
    if not runs_dir.is_dir():
        return items
    for task_dir in sorted(p for p in runs_dir.iterdir() if p.is_dir()):
        tid = task_dir.name
        if tid.startswith("_"):
            continue
        if not include_dev and (tasks_root / "_dev" / tid).is_dir() and not (tasks_root / tid).is_dir():
            continue
        gdir = task_dir / group
        if not gdir.is_dir():
            continue
        for seed_dir in sorted((p for p in gdir.iterdir() if p.is_dir()), key=lambda p: p.name):
            sop = _load_json(seed_dir / "sop.json")
            if not isinstance(sop, dict) or not sop.get("steps"):
                continue
            roles = [str(s.get("role", "")).strip() for s in sop["steps"]]
            draft = _load_json(seed_dir / "sop_draft.json")
            items.append({
                "task_id": tid,
                "seed": seed_dir.name,
                "type": _task_type(tasks_root, tid),
                "n_steps": len(roles),
                "roles": roles,
                "categories": [role_category(r) for r in roles],
                "draft_n_steps": len(draft["steps"]) if isinstance(draft, dict) and draft.get("steps") else None,
            })
    return items


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _pct(n: int, total: int) -> str:
    return f"{100 * n / total:.0f}%" if total else "—"


def build_stats(items: List[Dict], human_sop: Optional[dict] = None) -> str:
    L: List[str] = ["# g3 AI SOP 統計", ""]
    n = len(items)
    if not n:
        return "\n".join(L + ["（找不到任何 g3 的 sop.json）", ""])

    tasks = sorted({it["task_id"] for it in items})
    steps = [it["n_steps"] for it in items]
    flows = Counter(" → ".join(it["categories"]) for it in items)
    L += [f"- SOP 數：{n}（{len(tasks)} 題）",
          f"- 步驟數：最少 {min(steps)}、最多 {max(steps)}、平均 {statistics.mean(steps):.2f}、"
          f"中位數 {statistics.median(steps):g}" + (f"、標準差 {statistics.stdev(steps):.2f}" if n > 1 else ""),
          f"- 不同的流程（角色類別序列）：**{len(flows)}** 種 / {n} 份 SOP"]
    if human_sop and human_sop.get("steps"):
        hs = human_sop["steps"]
        L.append(f"- 對照：g2 人工 SOP 固定 {len(hs)} 步（{' → '.join(str(s.get('role', '')) for s in hs)}），所有題目都相同")
    L.append("")

    # 步驟數分布
    L += ["## 1. 步驟數分布", "", "| 步驟數 | SOP 數 | 比例 |", "|---|---|---|"]
    for k, c in sorted(Counter(steps).items()):
        L.append(f"| {k} | {c} | {_pct(c, n)} |")
    L.append("")

    # 依題型
    by_type: Dict[str, List[int]] = {}
    for it in items:
        by_type.setdefault(it["type"], []).append(it["n_steps"])
    if len(by_type) > 1 or "—" not in by_type:
        L += ["### 依題型", "", "| 題型 | SOP 數 | 平均步驟數 | 範圍 |", "|---|---|---|---|"]
        for t, v in sorted(by_type.items()):
            L.append(f"| {t} | {len(v)} | {statistics.mean(v):.2f} | {min(v)}–{max(v)} |")
        L.append("")

    # 角色類別
    cat_docs = Counter(c for it in items for c in set(it["categories"]))
    L += ["## 2. 角色類別出現次數", "", "（出現於幾份 SOP；同一份 SOP 出現多次只算一次）", "",
          "| 角色類別 | SOP 數 | 比例 |", "|---|---|---|"]
    for c, k in cat_docs.most_common():
        L.append(f"| {c} | {k} | {_pct(k, n)} |")
    L.append("")

    # 原始角色名稱
    role_docs = Counter(r for it in items for r in set(it["roles"]))
    role_total = Counter(r for it in items for r in it["roles"])
    L += ["## 3. 角色名稱出現次數", "", "| 角色 | 類別 | SOP 數 | 比例 | 總出現次數 |", "|---|---|---|---|---|"]
    for r, k in sorted(role_docs.items(), key=lambda x: (-x[1], x[0])):
        L.append(f"| {_cell(r)} | {role_category(r)} | {k} | {_pct(k, n)} | {role_total[r]} |")
    L.append("")

    # 流程種類
    L += ["## 4. 流程種類（角色類別序列）", "", "| 流程 | SOP 數 |", "|---|---|"]
    for f, k in flows.most_common():
        L.append(f"| {_cell(f)} | {k} |")
    L.append("")

    # 每題明細
    L += ["## 5. 每題明細", "", "| task_id | seed | 題型 | 步驟數 | 初版步驟數 | 角色 |", "|---|---|---|---|---|---|"]
    for it in items:
        d = it["draft_n_steps"]
        L.append(f"| {it['task_id']} | {it['seed']} | {it['type']} | {it['n_steps']} | "
                 f"{d if d is not None else '—'} | {_cell(' → '.join(it['roles']))} |")
    L.append("")
    return "\n".join(L)


def _load_human_sop() -> Optional[dict]:
    for p in (ROOT / "baseline" / "human_sop.json", ROOT / "executor" / "fallback_human_sop.json"):
        d = _load_json(p)
        if isinstance(d, dict):
            return d
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="統計所有 g3 SOP 的角色與步驟數")
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    ap.add_argument("--tasks-root", default=str(ROOT / "tasks"))
    ap.add_argument("--include-dev", action="store_true", help="納入 tasks/_dev 的題目")
    ap.add_argument("--out", default=None, help="預設 results/sop_stats.md；用 - 表示只印到螢幕")
    args = ap.parse_args(argv)

    items = collect(Path(args.runs), Path(args.tasks_root), args.include_dev)
    md = build_stats(items, _load_human_sop())
    if args.out == "-":
        sys.stdout.write(md)
        return 0
    out = Path(args.out) if args.out else ROOT / "results" / "sop_stats.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"已輸出：{out}（{len(items)} 份 SOP）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
