"""分析與產表（步驟 B9）。

輸入
    results/results.csv        eval.collect + eval.sop_judge 的輸出
    results/sop_scores.jsonl   eval.sop_judge 的逐筆評分
    results/judge_agreement.csv 評審一致性（eval.sop_judge 算）
    runs/{task}/{group}/{seed}/log.jsonl   API 呼叫次數

輸出到 results/
    table_rq1.md              三組指標 ± 標準差、status=ok 比例、g2 vs g3 的 Wilcoxon
    fig_pass_rate_by_task.png 每題三組的驗收通過率
    table_rq2.md              SOP 評分與程式品質的 Spearman ρ（含穩健性檢查）
    fig_rq2_scatter.png       散佈圖
    table_agreement.md        四面向 Krippendorff ordinal α
    table_review.md           g3 初版 vs 最終版（多模型審核有沒有用）
    table_judges.md           評審品質分析：哪個模型最適合評 SOP
    fig_judges.png            每個評審的 sop_avg × pass_rate
    table_cost.md             各組 tokens、API 呼叫次數、等價付費成本

說明（報告會引用）
  * 時間指標同時給「加總」與「平均」，不做機器校正；實驗在兩台電腦上執行（README 第 5 節第 24 點）。
  * 成本為「若改用付費方案的等價成本」，實際花費為 0；價格表與查詢日期見 common/llm.py（第 19 點）。
  * 題數少，所有檢定結果以「趨勢」表述。

用法
    python -m experiments.analyze
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
RESULTS_DIR = ROOT / "results"
RESULTS_CSV = RESULTS_DIR / "results.csv"
SCORES_JSONL = RESULTS_DIR / "sop_scores.jsonl"
AGREEMENT_CSV = RESULTS_DIR / "judge_agreement.csv"

GROUPS = ["g1_nosop", "g2_human", "g3_ai"]
GROUP_ZH = {"g1_nosop": "g1 無 SOP", "g2_human": "g2 人工 SOP", "g3_ai": "g3 AI SOP"}
DIMENSIONS = ["completeness", "reasonableness", "executability", "conciseness"]
DIM_ZH = {"completeness": "完整性", "reasonableness": "合理性",
          "executability": "可執行性", "conciseness": "精簡度"}
MIN_N_FOR_TEST = 6   # Wilcoxon 在 n<6 時幾乎不可能達到 p<0.05

CJK_FONTS = ["Noto Sans CJK TC", "Microsoft JhengHei", "Noto Sans TC",
             "PingFang TC", "Microsoft YaHei", "SimHei"]


# ---------------------------------------------------------------- 基礎工具

def setup_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.font_manager as fm
    import matplotlib.pyplot as plt

    available = {f.name for f in fm.fontManager.ttflist}
    chosen = next((f for f in CJK_FONTS if f in available), None)
    if chosen:
        plt.rcParams["font.family"] = chosen
        plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 130
    plt.rcParams["savefig.bbox"] = "tight"
    return plt, chosen


def load_results() -> list[dict[str, Any]]:
    if not RESULTS_CSV.exists():
        raise SystemExit(f"找不到 {RESULTS_CSV}，請先執行 python -m eval.collect")
    with RESULTS_CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def load_scores() -> list[dict[str, Any]]:
    if not SCORES_JSONL.exists():
        return []
    out = []
    for line in SCORES_JSONL.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def num(row: dict, key: str) -> float | None:
    v = (row.get(key) or "").strip() if isinstance(row.get(key), str) else row.get(key)
    if v in (None, ""):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def mean(vals) -> float | None:
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def stdev(vals) -> float | None:
    vals = [v for v in vals if v is not None]
    if len(vals) < 2:
        return 0.0 if vals else None
    m = sum(vals) / len(vals)
    return (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5


def fmt(v, nd: int = 2, dash: str = "—") -> str:
    return dash if v is None else f"{v:.{nd}f}"


def ms(vals, nd: int = 2) -> str:
    """平均 ± 標準差"""
    m, s = mean(vals), stdev(vals)
    return "—" if m is None else f"{m:.{nd}f} ± {fmt(s, nd, '0.00')}"


def api_calls(task_id: str, group: str, seed: str) -> int:
    """log.jsonl 的行數 = 該 run 的 LLM 呼叫次數（含快取命中，latency_s 為 0）。"""
    p = RUNS_DIR / task_id / group / str(seed) / "log.jsonl"
    if not p.exists():
        return 0
    try:
        return sum(1 for line in p.read_text(encoding="utf-8").splitlines() if line.strip())
    except OSError:
        return 0


def spearman(x: list[float], y: list[float]) -> tuple[float | None, float | None]:
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 3:
        return None, None
    try:
        from scipy.stats import spearmanr
        r = spearmanr([p[0] for p in pairs], [p[1] for p in pairs])
        rho, p = float(r.statistic), float(r.pvalue)
        return (None if rho != rho else rho), (None if p != p else p)
    except Exception:
        return None, None


def wilcoxon(a: list[float], b: list[float]) -> dict[str, Any]:
    """成對 Wilcoxon signed-rank；回傳 {n, n_nonzero, stat, p, note}。"""
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    n = len(pairs)
    diffs = [x - y for x, y in pairs]
    nz = [d for d in diffs if d != 0]
    out: dict[str, Any] = {"n": n, "n_nonzero": len(nz), "stat": None, "p": None, "note": ""}
    if n == 0:
        out["note"] = "沒有成對資料"
        return out
    if not nz:
        out["note"] = "兩組每一題完全相同（差值全為 0），無法檢定"
        return out
    try:
        from scipy.stats import wilcoxon as wx
        r = wx([p[0] for p in pairs], [p[1] for p in pairs], zero_method="wilcox")
        out["stat"], out["p"] = float(r.statistic), float(r.pvalue)
    except Exception as e:
        out["note"] = f"檢定失敗：{e}"
        return out
    if n < MIN_N_FOR_TEST:
        out["note"] = f"題數 n={n} < {MIN_N_FOR_TEST}，即使有差異也難以達到 p<0.05，結論以趨勢表述"
    return out


def by_task(rows: list[dict], group: str, field: str) -> dict[str, float]:
    """以題目為單位（同題多個 seed 先平均）。"""
    acc: dict[str, list[float]] = {}
    for r in rows:
        if r["group"] != group:
            continue
        v = num(r, field)
        if v is not None:
            acc.setdefault(r["task_id"], []).append(v)
    return {t: sum(v) / len(v) for t, v in acc.items()}


def paired(rows: list[dict], g1: str, g2: str, field: str) -> tuple[list[str], list[float], list[float]]:
    a, b = by_task(rows, g1, field), by_task(rows, g2, field)
    tasks = sorted(set(a) & set(b))
    return tasks, [a[t] for t in tasks], [b[t] for t in tasks]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"  已寫出 {path.name}")


_NOTE_CACHE: str = ""


def header_note(rows: list[dict] | None = None) -> str:
    """表頭說明。規模與 seed 是否齊全都從資料算出來，不寫死 —— 寫死過一次，
    補完 seed 1 之後整段就變成錯的（README 第 41 點）。

    有些表的函式沒有 `rows`（`table_agreement`、`table_review` 只拿 scores），
    所以第一次帶 rows 呼叫時把結果快取起來，之後可以無參數取用。
    """
    global _NOTE_CACHE
    if rows is None:
        return _NOTE_CACHE
    tasks = {r["task_id"] for r in rows}
    seeds_of = {t: {r["seed"] for r in rows if r["task_id"] == t} for t in tasks}
    counts = sorted({len(v) for v in seeds_of.values()})
    n = len(rows)
    note = ("> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制"
            f"（{len(tasks)} 題 × {len(GROUPS)} 組，共 {n} 個 run），"
            "所有檢定結論以「趨勢」表述；檢定以題目為單位，同題的多個 seed 先平均。\n")
    if len(counts) == 1 and counts[0] > 1:
        note += (">\n"
                 f"> **每一題都有 {counts[0]} 個 seed**，沒有「只重跑失分題目」的選擇偏誤；"
                 "因此每題權重相同，run 平均與題目平均的平均值一致（標準差仍不同）。\n")
    elif len(counts) > 1:
        multi = sorted(t for t in tasks if len(seeds_of[t]) > 1)
        note += (">\n"
                 f"> **只有 {len(multi)}/{len(tasks)} 題有第二個 seed**"
                 f"（{', '.join(t.replace('srdd_', '') for t in multi)}）。"
                 "若這些題目是挑失分的題目補的，其平均會因回歸平均而偏高，"
                 "**不要單獨拿不同 seed 的平均互比**。\n")
    _NOTE_CACHE = note
    return note


# ---------------------------------------------------------------- RQ1

def table_rq1(rows: list[dict]) -> None:
    lines = ["# RQ1：三組的程式品質比較", "", header_note(rows), ""]
    lines += ["## 各組指標（平均 ± 標準差）", "",
              "| 組別 | n | 可執行性 (1–4) | 驗收通過率 | 修正輪數 | 等價成本 (USD) | 時間平均 (s) | 時間加總 (s) | status=ok |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for g in GROUPS:
        v = [r for r in rows if r["group"] == g]
        if not v:
            continue
        times = [num(r, "total_time") for r in v]
        tsum = sum(t for t in times if t is not None)
        ok = sum(1 for r in v if r.get("status") == "ok")
        lines.append(
            f"| {GROUP_ZH[g]} | {len(v)} | {ms([num(r, 'executability') for r in v])} "
            f"| {ms([num(r, 'pass_rate') for r in v], 3)} "
            f"| {ms([num(r, 'iterations') for r in v])} "
            f"| {ms([num(r, 'total_cost') for r in v], 4)} "
            f"| {ms(times, 0)} | {tsum:.0f} | {ok}/{len(v)} ({ok / len(v) * 100:.0f}%) |")

    lines += ["", "時間以加總與平均並列，不做機器校正；實驗在兩台電腦上執行（README 第 5 節第 24 點）。",
              "成本為「若改用付費方案的等價成本」，實際花費為 0（第 19 點）。", ""]

    # 平衡比較：只用三組都完成的題目。上表各組的 n 可能不同（某組失敗或尚未跑），
    # 分母不同會造成假差異，報告的主要數字請引用這一張。
    groups_per_task: dict[str, set] = {}
    for r in rows:
        groups_per_task.setdefault(r["task_id"], set()).add(r["group"])
    full = sorted(t for t, gs in groups_per_task.items() if set(GROUPS) <= gs)
    ns = {len([r for r in rows if r["group"] == g]) for g in GROUPS if any(r["group"] == g for r in rows)}
    balanced_needed = len(ns) > 1

    lines += [f"## 平衡比較：只用三組都完成的 {len(full)} 題"
              + ("（**報告請引用這一張**）" if balanced_needed else "（與上表相同，三組都齊）"), ""]
    if not full:
        lines += ["目前沒有任何題目三組都完成。", ""]
    else:
        if balanced_needed:
            missing = {t: sorted(set(GROUPS) - gs) for t, gs in groups_per_task.items()
                       if not set(GROUPS) <= gs}
            lines += ["上一張表各組的 n 不同（" + "、".join(
                f"{GROUP_ZH[g]} {len([r for r in rows if r['group'] == g])}" for g in GROUPS)
                + "），分母不同會造成假差異。缺少的組別："]
            for t, miss in sorted(missing.items()):
                lines.append(f"  - `{t.replace('srdd_', '')}` 缺 {', '.join(miss)}")
            lines.append("")
        lines += ["| 組別 | n | 可執行性 (1–4) | 驗收通過率 | 修正輪數 | 等價成本 (USD) | 時間平均 (s) |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for g in GROUPS:
            v = [r for r in rows if r["group"] == g and r["task_id"] in full]
            if not v:
                continue
            lines.append(
                f"| {GROUP_ZH[g]} | {len(v)} | {ms([num(r, 'executability') for r in v])} "
                f"| {ms([num(r, 'pass_rate') for r in v], 3)} "
                f"| {ms([num(r, 'iterations') for r in v])} "
                f"| {ms([num(r, 'total_cost') for r in v], 4)} "
                f"| {ms([num(r, 'total_time') for r in v], 0)} |")
        lines.append("")

    # 以題目為單位的平均：每題先平均 seed，再平均題目。
    # 為什麼需要這張：各題 seed 數不同時，補了 seed 的題目在「run 平均」裡佔的權重會高於
    # 它的題目數，而補 seed 的題目往往正是失分的那些，於是 run 平均被那幾題拉動。
    # 本表每題一票，與下面的 Wilcoxon 用同一套加權，不受「哪幾題有第二個 seed」影響。
    # seed 數齊全時兩者平均值相同（標準差仍不同），本表就只是對照用。
    seed_counts = {len({r["seed"] for r in rows if r["task_id"] == t})
                   for t in {r["task_id"] for r in rows}}
    unbalanced = len(seed_counts) > 1
    lines += ["## 以題目為單位的平均（每題先平均 seed，再平均題目）"
              + ("（**組別平均請引用這一張**）" if unbalanced else ""), ""]
    if unbalanced:
        lines += ["各題的 seed 數不同，所以「run 平均」會給補了 seed 的題目較高權重"
                  "（這些題目佔 "
                  f"{len([t for t in sorted({r['task_id'] for r in rows}) if len({r['seed'] for r in rows if r['task_id'] == t}) > 1])}"
                  f"/{len({r['task_id'] for r in rows})} 題，卻佔 "
                  f"{sum(1 for r in rows if len({x['seed'] for x in rows if x['task_id'] == r['task_id']}) > 1) // len(GROUPS)}"
                  f"/{len(rows) // len(GROUPS)} 個 run），而補 seed 的題目正好是 seed 0 失分的那些。",
                  "本表每題一票，與下面的 Wilcoxon 檢定用同一套加權，不受 seed 數不均影響。", ""]
    lines += ["| 組別 | 題數 | 可執行性 (1–4) | 驗收通過率 |", "| --- | --- | --- | --- |"]
    for g in GROUPS:
        ex, pr = by_task(rows, g, "executability"), by_task(rows, g, "pass_rate")
        if not pr:
            continue
        lines.append(f"| {GROUP_ZH[g]} | {len(pr)} | {ms(list(ex.values()))} "
                     f"| {ms(list(pr.values()), 3)} |")
    lines.append("")
    if unbalanced:
        runmean = {g: mean([num(r, "pass_rate") for r in rows if r["group"] == g]) for g in GROUPS}
        taskmean = {g: mean(list(by_task(rows, g, "pass_rate").values())) for g in GROUPS}
        diffs = [f"{GROUP_ZH[g]} {taskmean[g] - runmean[g]:+.3f}" for g in GROUPS
                 if runmean[g] is not None and taskmean[g] is not None]
        lines += ["與 run 平均的差距（題目加權 − run 加權，通過率）：" + "、".join(diffs) + "。", ""]

    # 每題明細：同一題多個 seed 先平均，和下面的 Wilcoxon 檢定用同一組數字。
    # （舊版只取 m[0]，有 seed 1 之後會默默只顯示 seed 0，和檢定不一致。）
    types = {r["task_id"]: r.get("type", "") for r in rows}
    all_tasks = sorted({r["task_id"] for r in rows})
    seeds_of = {t: sorted({str(r["seed"]) for r in rows if r["task_id"] == t}) for t in all_tasks}
    multi = [t for t in all_tasks if len(seeds_of[t]) > 1]

    lines += ["## 每題明細（驗收通過率，同題多個 seed 先平均）", "",
              "| 題目 | 類型 | seed | " + " | ".join(GROUP_ZH[g] for g in GROUPS) + " |",
              "| --- | --- | --- | " + " | ".join("---" for _ in GROUPS) + " |"]
    for t in all_tasks:
        cells = []
        for g in GROUPS:
            m = [r for r in rows if r["task_id"] == t and r["group"] == g]
            if not m:
                cells.append("—")
                continue
            pr = mean([num(r, "pass_rate") for r in m])
            ex = mean([num(r, "executability") for r in m])
            flag = " ⚠️" if any(r.get("collect_error") == "1" for r in m) else ""
            ex_s = f"{ex:.0f}" if len(m) == 1 else f"{ex:.1f}"
            cells.append(f"{fmt(pr, 2)} ({ex_s}分){flag}")
        lines.append(f"| {t.replace('srdd_', '')} | {types.get(t, '')} "
                     f"| {len(seeds_of[t])} | {' | '.join(cells)} |")
    lines += ["", "⚠️ = 該題至少有一個 seed 的 pytest 在收集階段就失敗"
              "（介面規格要求的名稱沒有在 `main.py` 提供）。", ""]

    # 逐 seed 對照：補了 seed 1 的題目，變異有多大
    if multi:
        partial = len(multi) < len(all_tasks)
        lines += [("## 補了第二個 seed 的題目：逐 seed 對照" if partial
                   else "## 逐 seed 對照（全部題目）"), ""]
        if partial:
            lines += [f"**只有 {len(multi)}/{len(all_tasks)} 題有第二個 seed**，若是挑失分題目補的，"
                      "seed 1 的數字會因回歸平均而偏高。**不要單獨拿 seed 1 的平均和 seed 0 比**；",
                      "這張表的用途是看「單一 run 的結果有多不穩定」。", ""]
        else:
            lines += ["每一題都有兩個 seed，所以這張表沒有選擇偏誤。"
                      "它的用途是看「單一 run 的結果有多不穩定」。", ""]
        lines += [
                  "| 題目 | " + " | ".join(f"{GROUP_ZH[g]} s0 → s1" for g in GROUPS) + " |",
                  "| --- | " + " | ".join("---" for _ in GROUPS) + " |"]
        for t in multi:
            cells = []
            for g in GROUPS:
                parts = []
                for sd in seeds_of[t]:
                    m = [r for r in rows if r["task_id"] == t and r["group"] == g
                         and str(r["seed"]) == sd]
                    parts.append(f"{m[0].get('passed', '?')}/{m[0].get('total', '?')}" if m else "—")
                cells.append(" → ".join(parts))
            lines.append(f"| {t.replace('srdd_', '')} | {' | '.join(cells)} |")
        flips = []
        for t in multi:
            for g in GROUPS:
                v = [num([r for r in rows if r["task_id"] == t and r["group"] == g
                          and str(r["seed"]) == sd][0], "pass_rate")
                     for sd in seeds_of[t]
                     if [r for r in rows if r["task_id"] == t and r["group"] == g
                         and str(r["seed"]) == sd]]
                if len(v) > 1 and (max(v) - min(v)) >= 0.5:
                    flips.append(f"{t.replace('srdd_', '')} 的 {GROUP_ZH[g]}"
                                 f"（{fmt(min(v), 2)} ↔ {fmt(max(v), 2)}）")
        lines += ["", f"通過率在兩個 seed 之間差距 ≥ 0.5 的組合共 {len(flips)} 個"
                  + ("：" + "、".join(flips) if flips else "") + "。",
                  "**同一題同一組只換一個 seed 就能從幾乎全掛變成滿分，"
                  "所以單一 run 的失分不能當成組別差異的證據。**", ""]

    lines += ["## g2 人工 SOP vs g3 AI SOP（Wilcoxon signed-rank，以題目為單位）", ""]
    for field, label, nd in [("pass_rate", "驗收通過率", 3), ("executability", "可執行性", 2)]:
        tasks, a, b = paired(rows, "g2_human", "g3_ai", field)
        res = wilcoxon(a, b)
        lines += [f"### {label}", "",
                  f"- 成對題數 n = {res['n']}（差值不為 0 的 {res['n_nonzero']} 題）",
                  f"- g2 平均 = {fmt(mean(a), nd)}；g3 平均 = {fmt(mean(b), nd)}",
                  f"- 統計量 W = {fmt(res['stat'], 1)}；p = {fmt(res['p'], 4)}"]
        if res["note"]:
            lines.append(f"- 註：{res['note']}")
        if res["p"] is not None:
            verdict = ("在 α=0.05 下有顯著差異" if res["p"] < 0.05
                       else "在 α=0.05 下沒有顯著差異（無法拒絕「兩組相同」）")
            better = "g2 較高" if (mean(a) or 0) > (mean(b) or 0) else "g3 較高"
            lines.append(f"- 結論：{verdict}；平均值上 {better}")
        lines.append("")

    # 也附上 g1 的對照（有 SOP 是否比沒有好）
    lines += ["## 參考：g1 無 SOP vs g2、g3（同一檢定）", "",
              "| 比較 | n | 平均（前） | 平均（後） | W | p |", "| --- | --- | --- | --- | --- | --- |"]
    for x, y in [("g1_nosop", "g2_human"), ("g1_nosop", "g3_ai")]:
        tasks, a, b = paired(rows, x, y, "pass_rate")
        res = wilcoxon(a, b)
        lines.append(f"| {GROUP_ZH[x]} vs {GROUP_ZH[y]}（驗收通過率） | {res['n']} "
                     f"| {fmt(mean(a), 3)} | {fmt(mean(b), 3)} | {fmt(res['stat'], 1)} | {fmt(res['p'], 4)} |")
    lines.append("")
    write(RESULTS_DIR / "table_rq1.md", "\n".join(lines))


def fig_pass_rate_by_task(rows: list[dict]) -> None:
    plt, _ = setup_matplotlib()
    tasks = sorted({r["task_id"] for r in rows})
    if not tasks:
        return
    labels = [t.replace("srdd_", "").replace("_", "\n") for t in tasks]
    width = 0.26
    fig, ax = plt.subplots(figsize=(max(7, len(tasks) * 1.7), 4.2))
    colors = {"g1_nosop": "#9aa5b1", "g2_human": "#2f7ed8", "g3_ai": "#e8743b"}
    # 同題多個 seed 先平均，和所有表格、Wilcoxon 檢定用同一組數字。
    # （舊版是 `num(m[0], ...)`，只畫第一個 seed：補了 seed 1 之後圖完全沒變，
    #  而且會和表格矛盾 —— 例如 Data Correlation 的 g3 圖上是 0.00、表上是 0.50。）
    # 另外畫出每題各 seed 的最小–最大範圍，因為本研究的主要發現就是離散程度。
    for i, g in enumerate(GROUPS):
        vals, xs, lo, hi = [], [], [], []
        for j, t in enumerate(tasks):
            m = [num(r, "pass_rate") for r in rows
                 if r["task_id"] == t and r["group"] == g]
            m = [v for v in m if v is not None]
            v = sum(m) / len(m) if m else 0.0
            xs.append(j + (i - 1) * width)
            vals.append(v)
            lo.append(v - min(m) if m else 0.0)
            hi.append(max(m) - v if m else 0.0)
        ax.bar(xs, vals, width, label=GROUP_ZH[g], color=colors[g])
        if any(l or h for l, h in zip(lo, hi)):
            ax.errorbar(xs, vals, yerr=[lo, hi], fmt="none", ecolor="#333333",
                        elinewidth=0.9, capsize=2.5, alpha=0.75)
    ax.set_xticks(range(len(tasks)))
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("隱藏驗收測試通過率")
    ax.set_ylim(0, 1.05)
    seeds = {len({r["seed"] for r in rows if r["task_id"] == t}) for t in tasks}
    multi = max(seeds) > 1 if seeds else False
    ax.set_title("每題三組的驗收通過率"
                 + ("（長條為各 seed 平均，細線為最小–最大範圍）" if multi else ""))
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)
    out = RESULTS_DIR / "fig_pass_rate_by_task.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"  已寫出 {out.name}")


# ---------------------------------------------------------------- RQ2

def table_rq2(rows: list[dict], scores: list[dict]) -> None:
    sop_rows = [r for r in rows if r["group"] in ("g2_human", "g3_ai") and num(r, "sop_avg") is not None]
    lines = ["# RQ2：SOP 品質與程式品質的相關", "", header_note(rows), "",
             f"樣本：g2 + g3 中已有 SOP 評分的 run，共 {len(sop_rows)} 個（以 run 為單位）。", ""]
    if len(sop_rows) < 3:
        lines += ["目前樣本不足 3 個，無法計算 Spearman ρ。等更多 run 與評分完成後重跑本程式。", ""]
        write(RESULTS_DIR / "table_rq2.md", "\n".join(lines))
        return

    lines += ["| 自變數 | 因變數 | n | Spearman ρ | p |", "| --- | --- | --- | --- | --- |"]
    xs = [num(r, "sop_avg") for r in sop_rows]
    for field, label in [("pass_rate", "驗收通過率"), ("executability", "可執行性")]:
        ys = [num(r, field) for r in sop_rows]
        rho, p = spearman(xs, ys)
        lines.append(f"| SOP 總平均 `sop_avg` | {label} | {len(sop_rows)} | {fmt(rho, 3)} | {fmt(p, 4)} |")
    for dim in DIMENSIONS:
        ys = [num(r, "pass_rate") for r in sop_rows]
        rho, p = spearman([num(r, f"sop_{dim}") for r in sop_rows], ys)
        lines.append(f"| {DIM_ZH[dim]} `sop_{dim}` | 驗收通過率 | {len(sop_rows)} | {fmt(rho, 3)} | {fmt(p, 4)} |")
    lines.append("")

    # 穩健性檢查：排除預測力最差的評審後重算
    judges = sorted({s["judge_model"] for s in scores if s.get("parse_ok")})
    if len(judges) >= 2:
        pred = judge_predictive_power(rows, scores)
        worst = min(pred, key=lambda j: (abs(pred[j]["rho_pass"]) if pred[j]["rho_pass"] is not None else -1))
        kept = [j for j in judges if j != worst]
        lines += ["## 穩健性檢查", "",
                  f"排除預測力最差的評審 `{worst}` 後，只用其餘 {len(kept)} 個評審重算：", "",
                  "| 自變數 | 因變數 | n | Spearman ρ | p |", "| --- | --- | --- | --- | --- |"]
        recomputed = recompute_sop_avg(rows, scores, kept)
        sub = [(k, v) for k, v in recomputed.items()]
        for field, label in [("pass_rate", "驗收通過率"), ("executability", "可執行性")]:
            x, y = [], []
            for key, avg in sub:
                m = [r for r in rows if (r["task_id"], r["group"], str(r["seed"])) == key]
                if m and num(m[0], field) is not None:
                    x.append(avg)
                    y.append(num(m[0], field))
            rho, p = spearman(x, y)
            lines.append(f"| `sop_avg`（排除 {worst}） | {label} | {len(x)} | {fmt(rho, 3)} | {fmt(p, 4)} |")
        lines.append("")
    else:
        lines += ["## 穩健性檢查", "",
                  f"目前只有 {len(judges)} 個評審有成功的評分，無法做「排除某評審後重算」的檢查。", ""]

    lines += ["> 註：`sop_avg` 是跨評審的平均；題數少，ρ 的信賴區間很寬，結論以趨勢表述。", ""]
    write(RESULTS_DIR / "table_rq2.md", "\n".join(lines))


def fig_rq2_scatter(rows: list[dict]) -> None:
    plt, _ = setup_matplotlib()
    sop_rows = [r for r in rows if r["group"] in ("g2_human", "g3_ai") and num(r, "sop_avg") is not None]
    if len(sop_rows) < 2:
        return
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    colors = {"g2_human": "#2f7ed8", "g3_ai": "#e8743b"}
    for ax, (field, label) in zip(axes, [("pass_rate", "驗收通過率"), ("executability", "可執行性 (1–4)")]):
        for g in ("g2_human", "g3_ai"):
            v = [r for r in sop_rows if r["group"] == g]
            ax.scatter([num(r, "sop_avg") for r in v], [num(r, field) for r in v],
                       label=GROUP_ZH[g], color=colors[g], s=48, alpha=0.85, edgecolors="white")
        rho, p = spearman([num(r, "sop_avg") for r in sop_rows], [num(r, field) for r in sop_rows])
        ax.set_xlabel("SOP 評分平均 sop_avg (1–5)")
        ax.set_ylabel(label)
        ax.set_title(f"{label}　ρ = {fmt(rho, 3)}, p = {fmt(p, 3)}", fontsize=10)
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    out = RESULTS_DIR / "fig_rq2_scatter.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"  已寫出 {out.name}")


# ---------------------------------------------------------------- 一致性

def table_agreement() -> None:
    lines = ["# 評審一致性（Krippendorff ordinal α）", "", header_note(), ""]
    if not AGREEMENT_CSV.exists():
        lines += ["尚未產生 `results/judge_agreement.csv`。需要至少 2 個評審、2 份 SOP；",
                  "請先執行 `python -m eval.sop_judge`。", ""]
    else:
        with AGREEMENT_CSV.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        lines += ["| 面向 | α (ordinal) | 評審數 | SOP 份數 |", "| --- | --- | --- | --- |"]
        for r in rows:
            lines.append(f"| {r.get('dimension_zh') or r.get('dimension')} | {r.get('alpha_ordinal') or '—'} "
                         f"| {r.get('n_judges')} | {r.get('n_sops')} |")
        lines += ["", "判讀慣例：α ≥ 0.8 為高一致、0.667–0.8 可接受、< 0.667 偏低。",
                  "α 偏低時，`sop_avg` 的跨評審平均仍可用，但單一面向的解讀要保守。", ""]
    write(RESULTS_DIR / "table_agreement.md", "\n".join(lines))


# ---------------------------------------------------------------- 審核有沒有用

def table_review(scores: list[dict]) -> None:
    lines = ["# 多模型審核有沒有用：g3 初版 vs 最終版 SOP", "", header_note(), "",
             "同一份 SOP 的審核前初版（`sop_draft.json`）與審核後最終版（`sop.json`）由同一批評審評分，",
             "分數差就是多模型審核的效果，不需要額外跑實驗。", ""]
    ok = [s for s in scores if s.get("parse_ok") and s.get("group") == "g3_ai"]
    keys = sorted({(s["task_id"], s["seed"]) for s in ok})
    if not keys:
        lines += ["尚無 g3 的評分資料。", ""]
        write(RESULTS_DIR / "table_review.md", "\n".join(lines))
        return

    def avg_of(task, seed, variant, field):
        v = [s[field] for s in ok if (s["task_id"], s["seed"]) == (task, seed)
             and s["variant"] == variant and s.get(field) is not None]
        return sum(v) / len(v) if v else None

    lines += ["| 面向 | 初版平均 | 最終版平均 | 差值 | n（題） | W | p |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for field in DIMENSIONS + ["sop_avg"]:
        drafts, finals = [], []
        for task, seed in keys:
            d, f_ = avg_of(task, seed, "draft", field), avg_of(task, seed, "final", field)
            if d is not None and f_ is not None:
                drafts.append(d)
                finals.append(f_)
        res = wilcoxon(finals, drafts)
        label = DIM_ZH.get(field, "**總平均 sop_avg**")
        delta = None if (mean(finals) is None or mean(drafts) is None) else mean(finals) - mean(drafts)
        lines.append(f"| {label} | {fmt(mean(drafts), 3)} | {fmt(mean(finals), 3)} | {fmt(delta, 3)} "
                     f"| {res['n']} | {fmt(res['stat'], 1)} | {fmt(res['p'], 4)} |")
    lines.append("")

    # SOP 是否真的被改過（位元組比較）
    lines += ["## SOP 實際有沒有被改動", "",
              "| 題目 | 初版 vs 最終版 | 審核結果 |", "| --- | --- | --- |"]
    n_changed = 0
    for task, seed in keys:
        d = RUNS_DIR / task / "g3_ai" / str(seed)
        draft, final = d / "sop_draft.json", d / "sop.json"
        same = "—"
        if draft.exists() and final.exists():
            same = "完全相同" if draft.read_bytes() == final.read_bytes() else "有改動"
            n_changed += same == "有改動"
        reviews = []
        rp = d / "reviews.json"
        if rp.exists():
            try:
                for x in json.loads(rp.read_text(encoding="utf-8")):
                    reviews.append(f"{'通過' if x.get('approve') else '不通過'}({len(x.get('issues') or [])} 項)")
            except (OSError, json.JSONDecodeError):
                pass
        lines.append(f"| {task.replace('srdd_', '')} | {same} | {', '.join(reviews) or '—'} |")
    lines += ["", f"有實際改動的題目：{n_changed} / {len(keys)}。",
              "", "> 若多數題目「完全相同」，代表在 `REVIEW_ROUNDS=1` 下審核意見沒有被採納，",
              "> 初版與最終版的分數差自然為 0；這本身就是一個可報告的結果。", ""]
    write(RESULTS_DIR / "table_review.md", "\n".join(lines))


# ---------------------------------------------------------------- 評審品質

def recompute_sop_avg(rows: list[dict], scores: list[dict], judges: list[str]) -> dict[tuple, float]:
    """只用指定評審重算每個 run（最終版）的 sop_avg。"""
    acc: dict[tuple, list[float]] = {}
    for s in scores:
        if not s.get("parse_ok") or s.get("variant") != "final" or s["judge_model"] not in judges:
            continue
        if s.get("sop_avg") is None:
            continue
        acc.setdefault((s["task_id"], s["group"], str(s["seed"])), []).append(s["sop_avg"])
    return {k: sum(v) / len(v) for k, v in acc.items()}


def judge_predictive_power(rows: list[dict], scores: list[dict]) -> dict[str, dict]:
    """每個評審：自己的分數與 pass_rate / executability 的 Spearman ρ。"""
    out: dict[str, dict] = {}
    index = {(r["task_id"], r["group"], str(r["seed"])): r for r in rows}
    for j in sorted({s["judge_model"] for s in scores}):
        mine = [s for s in scores if s["judge_model"] == j and s.get("parse_ok")
                and s.get("variant") == "final" and s.get("sop_avg") is not None]
        x = [s["sop_avg"] for s in mine]
        keys = [(s["task_id"], s["group"], str(s["seed"])) for s in mine]
        y_pass = [num(index[k], "pass_rate") if k in index else None for k in keys]
        y_exec = [num(index[k], "executability") if k in index else None for k in keys]
        rp, pp = spearman(x, y_pass)
        re_, pe = spearman(x, y_exec)
        out[j] = {"n": len(mine), "rho_pass": rp, "p_pass": pp, "rho_exec": re_, "p_exec": pe}
    return out


def table_judges(rows: list[dict], scores: list[dict]) -> None:
    lines = ["# 評審品質分析：哪個模型最適合評 SOP", "", header_note(rows), "",
             "沒有人工標準答案，改用間接指標。**預測力是主要指標**：給高分的 SOP 做出來的程式",
             "真的比較好，代表這個評審最有用（以測試結果為代理標準答案）。", ""]
    all_judges = sorted({s["judge_model"] for s in scores})
    if not all_judges:
        lines += ["尚無評分資料，請先執行 `python -m eval.sop_judge`。", ""]
        write(RESULTS_DIR / "table_judges.md", "\n".join(lines))
        return

    pred = judge_predictive_power(rows, scores)
    index = {(r["task_id"], r["group"], str(r["seed"])): r for r in rows}

    rows_out = []
    for j in all_judges:
        mine = [s for s in scores if s["judge_model"] == j]
        ok = [s for s in mine if s.get("parse_ok") and s.get("sop_avg") is not None]
        finals = [s for s in ok if s.get("variant") == "final"]
        vals = [s["sop_avg"] for s in finals]

        # 與其他評審的一致度（leave-one-out）
        others = [x for x in all_judges if x != j]
        rho_loo = None
        if others:
            other_avg = recompute_sop_avg(rows, scores, others)
            keys = [(s["task_id"], s["group"], str(s["seed"])) for s in finals]
            pairs = [(s["sop_avg"], other_avg[k]) for s, k in zip(finals, keys) if k in other_avg]
            if len(pairs) >= 3:
                rho_loo, _ = spearman([p[0] for p in pairs], [p[1] for p in pairs])

        # 長度偏誤
        rho_chars, _ = spearman(vals, [s.get("sop_chars") for s in finals])
        rho_steps, _ = spearman(vals, [s.get("n_steps") for s in finals])

        # 鑑別度
        sd = stdev(vals)
        hi = (sum(1 for v in vals if v >= 4) / len(vals)) if vals else None

        # 組別偏好
        g3 = mean([s["sop_avg"] for s in finals if s.get("group") == "g3_ai"])
        g2 = mean([s["sop_avg"] for s in finals if s.get("group") == "g2_human"])
        bias = None if (g2 is None or g3 is None) else g3 - g2

        rows_out.append({
            # n 分兩個：`n_all` 是這個評審評過的全部筆數（含 g3 初版，用於可用率與重試），
            # `n` 是算預測力時真正用到的筆數（只有最終版、parse_ok）。
            # 原本兩者都用 len(mine)，導致預測力表的 n 標成 48／49，
            # 和 ρ、p 對不起來（A 第 43 點更正 4）。
            "judge": j, "n": pred[j]["n"], "n_all": len(mine),
            "parse_ok": (sum(1 for s in mine if s.get("parse_ok")) / len(mine)) if mine else None,
            "retries": mean([s.get("retries") for s in mine]),
            "rho_pass": pred[j]["rho_pass"], "p_pass": pred[j]["p_pass"],
            "rho_exec": pred[j]["rho_exec"],
            "rho_loo": rho_loo, "rho_chars": rho_chars, "rho_steps": rho_steps,
            "sd": sd, "hi": hi, "bias": bias,
        })

    lines += ["## 主要指標：預測力", "",
              "n = 算相關時用到的 SOP 份數（只計最終版且成功解析者）；",
              "評過的總筆數（含 g3 初版）見下一張表的「評過筆數」。", "",
              "| 評審模型 | n | ρ(分數, 通過率) | p | ρ(分數, 可執行性) |",
              "| --- | --- | --- | --- | --- |"]
    for r in rows_out:
        lines.append(f"| `{r['judge']}` | {r['n']} | {fmt(r['rho_pass'], 3)} | {fmt(r['p_pass'], 4)} "
                     f"| {fmt(r['rho_exec'], 3)} |")
    lines += ["", "## 其他指標", "",
              "| 評審模型 | 評過筆數 | 與其他評審一致度 ρ | 長度偏誤 ρ(字數) | ρ(步驟數) | 分數標準差 | 給 4–5 分比例 | g3−g2 偏好 | 可用率 | 平均重試 |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows_out:
        lines.append(
            f"| `{r['judge']}` | {r['n_all']} "
            f"| {fmt(r['rho_loo'], 3)} | {fmt(r['rho_chars'], 3)} | {fmt(r['rho_steps'], 3)} "
            f"| {fmt(r['sd'], 3)} | {('—' if r['hi'] is None else f'{r

["hi"] * 100:.0f}%')} "
            f"| {fmt(r['bias'], 3)} | {('—' if r['parse_ok'] is None else f'{r["parse_ok"] * 100:.0f}%')} "
            f"| {fmt(r['retries'], 2)} |")
    lines += ["", "判讀方式：",
              "- **預測力**：ρ 越高越有用。這是主要指標。",
              "- **一致度**：該評審與「其他評審平均」的 ρ（leave-one-out）；偏低代表它看的角度和別人不同。",
              "- **長度偏誤**：絕對值高表示偏好長的／步驟多的 SOP，而非內容品質。",
              "- **鑑別度**：標準差太小、或給 4–5 分的比例太高，表示分不出好壞。",
              "- **組別偏好**：g3 平均分減 g2 平均分，和其他評審相比看是否特別偏向某一組。",
              "- **可用率**：`parse_ok` 比例與平均重試次數，反映輸出格式的穩定度。",
              "",
              "> 這些都是間接證據，「預測力」以測試結果為代理標準答案；題數少，結論以趨勢表述。", ""]
    write(RESULTS_DIR / "table_judges.md", "\n".join(lines))


def fig_judges(rows: list[dict], scores: list[dict]) -> None:
    plt, _ = setup_matplotlib()
    judges = sorted({s["judge_model"] for s in scores if s.get("parse_ok")})
    if not judges:
        return
    index = {(r["task_id"], r["group"], str(r["seed"])): r for r in rows}
    n = len(judges)
    fig, axes = plt.subplots(1, n, figsize=(4.0 * n, 3.6), squeeze=False)
    for ax, j in zip(axes[0], judges):
        mine = [s for s in scores if s["judge_model"] == j and s.get("parse_ok")
                and s.get("variant") == "final" and s.get("sop_avg") is not None]
        x, y, c = [], [], []
        for s in mine:
            r = index.get((s["task_id"], s["group"], str(s["seed"])))
            if r and num(r, "pass_rate") is not None:
                x.append(s["sop_avg"])
                y.append(num(r, "pass_rate"))
                c.append("#2f7ed8" if s["group"] == "g2_human" else "#e8743b")
        ax.scatter(x, y, color=c, s=46, alpha=0.85, edgecolors="white")
        rho, p = spearman(x, y)
        ax.set_title(f"{j.split('/')[-1]}\nρ = {fmt(rho, 3)}, p = {fmt(p, 3)}", fontsize=9)
        ax.set_xlabel("sop_avg (1–5)")
        ax.set_ylabel("驗收通過率")
        ax.set_xlim(0.8, 5.2)
        ax.set_ylim(-0.05, 1.05)
        ax.grid(alpha=0.25)
    fig.suptitle("各評審的 SOP 評分 vs 程式通過率（藍 = g2 人工、橘 = g3 AI）", fontsize=10)
    out = RESULTS_DIR / "fig_judges.png"
    fig.savefig(out)
    plt.close(fig)
    print(f"  已寫出 {out.name}")


# ---------------------------------------------------------------- 成本

def table_cost(rows: list[dict]) -> None:
    lines = ["# 成本與用量", "", header_note(rows), "",
             "**實際花費為 0**（全部使用免費方案）。下表的成本是「若改用付費方案的等價成本」，",
             "依 `common/llm.py` 的 `PRICES` 表計算（查詢日期見該檔的 `PRICE_DATE`）。", "",
             "| 組別 | n | 平均 tokens | 加總 tokens | 平均 API 呼叫 | 加總 API 呼叫 | 平均等價成本 | 加總等價成本 |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for g in GROUPS:
        v = [r for r in rows if r["group"] == g]
        if not v:
            continue
        toks = [num(r, "total_tokens") for r in v]
        costs = [num(r, "total_cost") for r in v]
        calls = [api_calls(r["task_id"], r["group"], r["seed"]) for r in v]
        lines.append(f"| {GROUP_ZH[g]} | {len(v)} | {fmt(mean(toks), 0)} | {sum(t for t in toks if t):.0f} "
                     f"| {fmt(mean(calls), 1)} | {sum(calls)} "
                     f"| ${fmt(mean(costs), 4)} | ${sum(c for c in costs if c):.4f} |")
    total_tok = sum(num(r, "total_tokens") or 0 for r in rows)
    total_cost = sum(num(r, "total_cost") or 0 for r in rows)
    total_calls = sum(api_calls(r["task_id"], r["group"], r["seed"]) for r in rows)
    lines += ["", f"全部 {len(rows)} 個 run 合計：{total_tok:.0f} tokens、{total_calls} 次 API 呼叫、"
                  f"等價成本 ${total_cost:.4f}（實際 $0）。", ""]
    lines += ["> API 呼叫次數取自各 run 的 `log.jsonl` 行數，含快取命中（快取命中的 `latency_s` 為 0）。", ""]
    write(RESULTS_DIR / "table_cost.md", "\n".join(lines))


# ---------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="產生所有分析表格與圖（B9）")
    ap.add_argument("--no-figures", action="store_true", help="只產表格，不畫圖")
    args = ap.parse_args(argv)

    rows = load_results()
    scores = load_scores()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"讀入 {len(rows)} 個 run、{len(scores)} 筆 SOP 評分\n")
    header_note(rows)   # 先算好表頭，讓沒有 rows 的表（agreement、review）也取得到

    print("RQ1：")
    table_rq1(rows)
    print("RQ2：")
    table_rq2(rows, scores)
    print("一致性、審核效果、評審品質、成本：")
    table_agreement()
    table_review(scores)
    table_judges(rows, scores)
    table_cost(rows)

    if not args.no_figures:
        print("圖：")
        fig_pass_rate_by_task(rows)
        fig_rq2_scatter(rows)
        fig_judges(rows, scores)
        _, font = setup_matplotlib()
        print(f"  中文字型：{font or '找不到 CJK 字型，圖上的中文可能顯示為方框'}")
    print("\n完成。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
