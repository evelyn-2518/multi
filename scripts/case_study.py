"""個案對照（A10）：對指定題目輸出 g2（人工 SOP）與 g3（AI SOP）的對照 Markdown。

內容：角色與步驟數、被省略／新增的步驟（依角色類別比對，見 common/roles.py）、
g3 的專案特性分析與審核意見摘要、雙方最終測試結果。

用法：
    python scripts/case_study.py --task dev_todo                  # 預設 seed 0
    python scripts/case_study.py --task srdd_xxx --seed 1 --out results/case_srdd_xxx.md

驗收測試結果（pass_rate、executability、sop_avg）讀 B 的 results/results.csv；
還沒跑 eval/collect.py 時只列自寫測試結果。本腳本不讀 tasks/*/acceptance/ 與 _reference/。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.roles import role_category  # noqa: E402

GROUPS = (("g2_human", "g2 人工 SOP"), ("g3_ai", "g3 AI SOP"))


def _load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_run(runs_dir: Path, task_id: str, group: str, seed: int) -> Dict:
    d = runs_dir / task_id / group / str(seed)
    return {
        "dir": d,
        "exists": d.is_dir(),
        "sop": _load_json(d / "sop.json"),
        "draft": _load_json(d / "sop_draft.json"),
        "meta": _load_json(d / "meta.json"),
        "reviews": _load_json(d / "reviews.json"),
        "analysis": _load_json(d / "sop_analysis.json"),
    }


def load_results(results_csv: Path, task_id: str, seed: int) -> Dict[str, Dict[str, str]]:
    """results/results.csv（B6/B8 產出）中這題這個 seed 的列，依 group 分。"""
    if not results_csv.is_file():
        return {}
    out: Dict[str, Dict[str, str]] = {}
    with results_csv.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("task_id") == task_id and str(row.get("seed")) == str(seed):
                out[row.get("group", "")] = row
    return out


def _steps(sop: Optional[dict]) -> List[dict]:
    return list((sop or {}).get("steps") or [])


def _cell(text) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def _categories(sop: Optional[dict]) -> List[str]:
    seen: List[str] = []
    for s in _steps(sop):
        c = role_category(str(s.get("role", "")))
        if c not in seen:
            seen.append(c)
    return seen


def compare_steps(g2_sop: Optional[dict], g3_sop: Optional[dict]) -> Dict[str, List[str]]:
    """依角色類別比較：g3 省略了 g2 的哪些類別、新增了哪些類別、共同的有哪些。"""
    c2, c3 = _categories(g2_sop), _categories(g3_sop)
    return {
        "omitted": [c for c in c2 if c not in c3],
        "added": [c for c in c3 if c not in c2],
        "common": [c for c in c2 if c in c3],
    }


def _step_table(sop: Optional[dict]) -> List[str]:
    steps = _steps(sop)
    if not steps:
        return ["（沒有 sop.json）"]
    lines = ["| # | 角色 | 類別 | 輸入 | 輸出 | next |", "|---|---|---|---|---|---|"]
    for s in steps:
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            s.get("id"), _cell(s.get("role", "")), role_category(str(s.get("role", ""))),
            _cell("、".join(s.get("input") or [])), _cell("、".join(s.get("output") or [])),
            _cell(s.get("next") or "")))
    return lines


def _fmt_ratio(passed, total) -> str:
    try:
        return f"{int(passed)}/{int(total)}"
    except (TypeError, ValueError):
        return "—"


def _get(d: Optional[dict], key: str, default="—"):
    if not d:
        return default
    v = d.get(key)
    return default if v in (None, "") else v


def build_case_study(task_id: str, seed: int, runs_dir: Path, results_csv: Path, tasks_dir: Path) -> str:
    runs = {g: load_run(runs_dir, task_id, g, seed) for g, _ in GROUPS}
    results = load_results(results_csv, task_id, seed)
    g2, g3 = runs["g2_human"], runs["g3_ai"]

    task_meta = _load_json(tasks_dir / task_id / "meta.json") or {}
    title = task_id
    req = tasks_dir / task_id / "requirement.md"
    if req.is_file():
        for line in req.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break

    L: List[str] = [f"# 個案對照：{title}", ""]
    L.append(f"- task_id：`{task_id}`；seed：{seed}；類型：{task_meta.get('type', '—')}")
    for g, label in GROUPS:
        if not runs[g]["exists"]:
            L.append(f"- ⚠ 找不到 {label} 的結果：`{runs[g]['dir'].as_posix()}`")
    L.append("")

    # ---- 總覽
    L += ["## 1. 總覽", "", "| 項目 | g2 人工 SOP | g3 AI SOP |", "|---|---|---|"]

    def row(name, f):
        L.append(f"| {name} | {f(g2, results.get('g2_human'))} | {f(g3, results.get('g3_ai'))} |")

    row("步驟數", lambda r, _: len(_steps(r["sop"])) if r["sop"] else "—")
    row("角色", lambda r, _: _cell(" → ".join(str(s.get("role", "")) for s in _steps(r["sop"]))) or "—")
    row("角色類別", lambda r, _: " → ".join(_categories(r["sop"])) or "—")
    row("status", lambda r, _: _get(r["meta"], "status"))
    row("修正輪數 iterations", lambda r, _: _get(r["meta"], "iterations"))
    row("自寫測試通過", lambda r, _: _fmt_ratio(_get(r["meta"], "self_tests_passed", None),
                                             _get(r["meta"], "self_tests_total", None)))
    row("驗收測試通過", lambda _, res: _fmt_ratio(_get(res, "passed", None), _get(res, "total", None)))
    row("pass_rate", lambda _, res: _get(res, "pass_rate"))
    row("executability（1–4）", lambda _, res: _get(res, "executability"))
    row("SOP 品質 sop_avg", lambda _, res: _get(res, "sop_avg"))
    row("total_tokens", lambda r, _: _get(r["meta"], "total_tokens"))
    row("total_time（秒）", lambda r, _: _get(r["meta"], "total_time"))
    if not results:
        L += ["", "> 驗收測試與 SOP 品質欄位來自 `results/results.csv`，目前尚未產生（請先跑 B 的 `eval/collect.py`）。"]
    L.append("")

    # ---- 流程差異
    diff = compare_steps(g2["sop"], g3["sop"])
    L += ["## 2. 流程差異（依角色類別）", ""]
    if g2["sop"] and g3["sop"]:
        L.append(f"- **g3 省略的步驟**（g2 有、g3 沒有）：{'、'.join(diff['omitted']) or '無'}")
        L.append(f"- **g3 新增的步驟**（g3 有、g2 沒有）：{'、'.join(diff['added']) or '無'}")
        L.append(f"- **兩者都有**：{'、'.join(diff['common']) or '無'}")
    else:
        L.append("- 缺少其中一組的 sop.json，無法比較省略／新增的步驟。")
    n2, n3 = len(_steps(g2["sop"])), len(_steps(g3["sop"]))
    if g2["sop"] and g3["sop"]:
        L.append(f"- 步驟數：g2 {n2} 步、g3 {n3} 步（{'+' if n3 >= n2 else ''}{n3 - n2}）")
    if g3["draft"] and g3["sop"]:
        nd = len(_steps(g3["draft"]))
        same = _steps(g3["draft"]) == _steps(g3["sop"])
        L.append(f"- g3 審核前初版 {nd} 步；審核後{'未修改' if same else f'修改為 {n3} 步'}")
    L.append("")

    # ---- g3 的依據
    an = g3["analysis"]
    if isinstance(an, dict) and an:
        L += ["## 3. g3 的專案特性分析（sop_analysis.json）", ""]
        for k, v in an.items():
            if isinstance(v, (list, tuple)):
                v = "；".join(str(x) for x in v)
            elif isinstance(v, dict):
                v = "；".join(f"{a}: {b}" for a, b in v.items())
            L.append(f"- **{k}**：{_cell(v)}")
        L.append("")

    revs = g3["reviews"]
    if isinstance(revs, list) and revs:
        L += ["## 4. g3 的審核意見（reviews.json）", "",
              "| 輪 | 審核模型 | 通過 | 意見 |", "|---|---|---|---|"]
        for r in revs:
            issues = "；".join(str(i) for i in (r.get("issues") or [])) or "—"
            L.append(f"| {r.get('round', '—')} | {_cell(r.get('reviewer_model', ''))} | "
                     f"{'✅' if r.get('approve') else '❌'} | {_cell(issues)} |")
        L.append("")

    # ---- 步驟明細
    L += ["## 5. 步驟明細", "", "### g2 人工 SOP", ""] + _step_table(g2["sop"])
    L += ["", "### g3 AI SOP", ""] + _step_table(g3["sop"]) + [""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="輸出 g2 與 g3 的 SOP 對照 Markdown")
    ap.add_argument("--task", required=True, help="task_id，例如 dev_todo")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--runs", default=str(ROOT / "runs"))
    ap.add_argument("--results", default=str(ROOT / "results" / "results.csv"))
    ap.add_argument("--tasks-dir", default=None, help="預設自動在 tasks/ 與 tasks/_dev/ 找")
    ap.add_argument("--out", default=None, help="預設 results/case_{task}_s{seed}.md；用 - 表示只印到螢幕")
    args = ap.parse_args(argv)

    if args.tasks_dir:
        tasks_dir = Path(args.tasks_dir)
    else:
        tasks_dir = ROOT / "tasks"
        if not (tasks_dir / args.task).is_dir() and (tasks_dir / "_dev" / args.task).is_dir():
            tasks_dir = tasks_dir / "_dev"

    md = build_case_study(args.task, args.seed, Path(args.runs), Path(args.results), tasks_dir)
    if args.out == "-":
        sys.stdout.write(md)
        return 0
    out = Path(args.out) if args.out else ROOT / "results" / f"case_{args.task}_s{args.seed}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    print(f"已輸出：{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
