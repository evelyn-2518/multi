"""SOP 品質評分（步驟 B8）。

由 `config.JUDGE_MODELS` 的三個評審模型對每一份 SOP 的四個面向各給 1–5 分：
    completeness   完整性：是否涵蓋所有必要功能與步驟
    reasonableness 合理性：角色與順序是否符合專案特性
    executability  可執行性：每步輸入／輸出是否明確、可交接
    conciseness    精簡度：是否有多餘、不必要的步驟

評分對象（README B8）：
  * 所有 g3 的 `sop.json`（審核後最終版）
  * 所有 g3 的 `sop_draft.json`（審核前初版）→ 與最終版的分數差就是「多模型審核有沒有用」
  * g2 的人工 SOP，**每題各評一次**（同一份 SOP 套在不同需求上適合度不同）

重要限制
  * 評審只看需求全文與 `sop.md`；**不給 `sop_analysis.json`**（README 第 5 節第 1 點），
    否則 g3 會比 g2 多一段說明，分數不公平。
  * 評審模型不可與主模型同家族、也不可與審核模型重疊（README 2.7），
    啟動時用 `common.config.family_of` 檢查，違反就拒絕執行。
  * 額度：評分 3（OpenRouter）與 g3 的審核 2 共用每天約 50 次（第 27 點）。
    遇到 `QuotaExhausted` 就存檔停止，隔天執行同一指令續評（增量）。

輸出
  * `results/sop_scores.jsonl`：每行 = 一份 SOP × 一個評審
  * `results/judge_agreement.csv`：四面向的 Krippendorff ordinal α
  * 把四面向平均與 `sop_avg` 併回 `results/results.csv`（g3 另加 `draft_sop_avg`）

用法
    python -m eval.sop_judge                       # 增量評分 + 一致性 + 併回 results.csv
    python -m eval.sop_judge --judges groq/openai/gpt-oss-120b
    python -m eval.sop_judge --skip-judging        # 只重算一致性與併回 results.csv
    python -m eval.sop_judge --dry-run             # 只列出要評哪些
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

from common import config
from common.config import family_of
from common.llm import QuotaExhausted, call
from common.sop_schema import SOP, sop_to_markdown

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "runs"
TASKS_DIR = ROOT / "tasks"
RESULTS_DIR = ROOT / "results"
SCORES_JSONL = RESULTS_DIR / "sop_scores.jsonl"
AGREEMENT_CSV = RESULTS_DIR / "judge_agreement.csv"
RESULTS_CSV = RESULTS_DIR / "results.csv"

DIMENSIONS = ("completeness", "reasonableness", "executability", "conciseness")
DIM_ZH = {
    "completeness": "完整性",
    "reasonableness": "合理性",
    "executability": "可執行性",
    "conciseness": "精簡度",
}
MAX_RETRIES = 2
SCORE_MIN, SCORE_MAX = 1, 5

SYSTEM_PROMPT = (
    "你是軟體開發流程的評審。你會看到一份需求，以及一份為這個需求訂出的開發標準作業程序（SOP）。"
    "請只依這兩份資料評分，不要自己想像沒寫出來的內容，也不要評論需求本身的好壞。"
    "只輸出 JSON，不要加任何說明文字或程式碼區塊標記。"
)

USER_TEMPLATE = """以下是需求全文：

<需求>
{requirement}
</需求>

以下是待評分的 SOP：

<SOP>
{sop_md}
</SOP>

請就四個面向各給 1 到 5 的整數分，並各附一句中文理由（30 字以內）：

- completeness（完整性）：SOP 是否涵蓋這個需求所有必要的功能與步驟。遺漏關鍵步驟給低分。
- reasonableness（合理性）：角色分工與步驟順序是否符合這個專案的特性與規模。小專案塞進過多角色、或大專案缺少設計階段，給低分。
- executability（可執行性）：每個步驟的輸入與輸出是否明確、能交接給下一個角色。輸入來源不清或輸出沒定義，給低分。
- conciseness（精簡度）：是否有多餘、對這個需求沒有幫助的步驟。有冗餘步驟給低分；剛好夠用給高分。

只輸出這個 JSON 結構：
{{"completeness": {{"score": 1-5, "reason": "..."}}, "reasonableness": {{"score": 1-5, "reason": "..."}}, "executability": {{"score": 1-5, "reason": "..."}}, "conciseness": {{"score": 1-5, "reason": "..."}}}}"""


# ---------------------------------------------------------------- 設定檢查

def check_judges(judges: list[str]) -> list[str]:
    """回傳設定錯誤訊息；空 list 代表通過。"""
    errs: list[str] = []
    main_family = family_of(config.MAIN_MODEL)
    for j in judges:
        if main_family and family_of(j) == main_family:
            errs.append(f"評分模型 {j} 與主模型 {config.MAIN_MODEL} 同家族（{main_family}）")
        if j in config.REVIEWER_MODELS:
            errs.append(f"評分模型 {j} 同時是審核模型，g3 會先被改到滿意再打分")
    rev_families = {family_of(m) for m in config.REVIEWER_MODELS} - {None}
    for j in judges:
        if family_of(j) in rev_families:
            errs.append(f"評分模型 {j} 與某個審核模型同家族（{family_of(j)}）")
    return errs


# ---------------------------------------------------------------- 蒐集待評 SOP

def is_excluded_task(task_id: str) -> bool:
    return task_id.startswith("_") or task_id.startswith("dev_")


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _sop_markdown(run_dir: Path, sop_file: str) -> str | None:
    """最終版優先用 run 裡現成的 sop.md（評審看到的就是這份）；初版則由 sop_draft.json 轉出。"""
    if sop_file == "sop.json":
        md = run_dir / "sop.md"
        if md.exists():
            try:
                return md.read_text(encoding="utf-8")
            except OSError:
                pass
    data = _read_json(run_dir / sop_file)
    if not data:
        return None
    try:
        return sop_to_markdown(SOP.model_validate(data))
    except Exception:
        return None


def discover_targets(only_tasks: set[str] | None = None) -> list[dict[str, Any]]:
    """回傳待評 SOP 清單；每項含 key、task_id、group、seed、variant、sop_md、n_steps、sop_chars。"""
    targets: list[dict[str, Any]] = []
    if not RUNS_DIR.is_dir():
        return targets

    for task_dir in sorted(p for p in RUNS_DIR.iterdir() if p.is_dir()):
        task_id = task_dir.name
        if is_excluded_task(task_id) or task_id == ".locks":
            continue
        if only_tasks and task_id not in only_tasks:
            continue
        requirement_path = TASKS_DIR / task_id / "requirement.md"
        if not requirement_path.exists():
            continue
        requirement = requirement_path.read_text(encoding="utf-8")

        for group in ("g2_human", "g3_ai"):
            group_dir = task_dir / group
            if not group_dir.is_dir():
                continue
            for seed_dir in sorted(p for p in group_dir.iterdir() if p.is_dir()):
                if not (seed_dir / "meta.json").exists():
                    continue  # 正在執行中的 run
                variants = [("final", "sop.json")]
                if group == "g3_ai":
                    variants.append(("draft", "sop_draft.json"))
                for variant, sop_file in variants:
                    sop_md = _sop_markdown(seed_dir, sop_file)
                    if not sop_md:
                        continue
                    data = _read_json(seed_dir / sop_file) or {}
                    n_steps = len(data.get("steps", []) or [])
                    targets.append({
                        "key": f"{task_id}/{group}/{seed_dir.name}/{variant}",
                        "task_id": task_id, "group": group, "seed": seed_dir.name,
                        "variant": variant, "requirement": requirement, "sop_md": sop_md,
                        "n_steps": n_steps, "sop_chars": len(sop_md),
                    })
    return targets


# ---------------------------------------------------------------- 評分

def _parse_scores(text: str) -> dict[str, dict[str, Any]] | None:
    """解析評審輸出；缺面向或分數超出 1–5 視為失敗。"""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.split("```")[1] if len(t.split("```")) > 1 else t
        t = t[4:] if t.lower().startswith("json") else t
    start, end = t.find("{"), t.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(t[start:end + 1])
    except json.JSONDecodeError:
        return None
    out: dict[str, dict[str, Any]] = {}
    for dim in DIMENSIONS:
        v = data.get(dim)
        if isinstance(v, (int, float)):
            v = {"score": v, "reason": ""}
        if not isinstance(v, dict) or "score" not in v:
            return None
        try:
            score = int(round(float(v["score"])))
        except (TypeError, ValueError):
            return None
        if not SCORE_MIN <= score <= SCORE_MAX:
            return None
        out[dim] = {"score": score, "reason": str(v.get("reason", ""))[:200]}
    return out


def _drop_cached_response(model: str, messages: list[dict]) -> bool:
    """把這次呼叫的快取檔刪掉，讓下一次重試真的打 API。

    `common.llm.call()` 會把回應寫進 `.cache/`，**包含空的或無法解析的回應**。
    因為重試用的參數完全相同，快取鍵也相同，所以第 2、3 次重試只是重讀同一份壞快取，
    `MAX_RETRIES` 等於沒有作用（2026-12-12 實測：Muse Ember 對一份 SOP 回傳空字串，
    retries=3 卻三次都是快取命中；手動刪掉那一筆快取後重跑就正常評出 3.00 分）。

    真正的修正在 `common/llm.py`（空回應不該寫入快取），那是 A 的檔案，見 README 第 21 點。
    這裡只在 B 的範圍內讓重試恢復作用；拿不到快取路徑時就靜靜跳過，退回原本的行為。
    """
    try:
        from common.llm import CACHE_DIR, _cache_key
        key = _cache_key(model, messages, 0.0, 0, True)
        path = Path(CACHE_DIR) / f"{key}.json"
        if path.exists():
            path.unlink()
            return True
    except Exception:
        pass
    return False


def judge_one(target: dict[str, Any], judge_model: str, log_path: Path | None) -> dict[str, Any]:
    """一份 SOP × 一個評審；回傳要寫進 sop_scores.jsonl 的一行。"""
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(
            requirement=target["requirement"], sop_md=target["sop_md"])},
    ]
    retries, scores, last_err = 0, None, ""
    for attempt in range(MAX_RETRIES + 1):
        try:
            text = call(judge_model, messages, temperature=0.0, seed=0, json_mode=True,
                        log_path=str(log_path) if log_path else None,
                        step=f"sop_judge_{target['variant']}", role="judge")
        except QuotaExhausted:
            raise
        except Exception as e:  # 單次呼叫失敗也算一次重試
            last_err = f"{type(e).__name__}: {e}"
            retries = attempt + 1
            continue
        scores = _parse_scores(text)
        if scores:
            break
        last_err = f"輸出無法解析為四面向 JSON：{(text or '')[:200]}"
        retries = attempt + 1
        # 壞回應已經被寫進快取，不刪掉的話下一次重試只是重讀它（見 _drop_cached_response）
        _drop_cached_response(judge_model, messages)

    row: dict[str, Any] = {
        "key": target["key"], "task_id": target["task_id"], "group": target["group"],
        "seed": target["seed"], "variant": target["variant"],
        "judge_model": judge_model, "retries": retries, "parse_ok": bool(scores),
        "n_steps": target["n_steps"], "sop_chars": target["sop_chars"],
    }
    if scores:
        for dim in DIMENSIONS:
            row[dim] = scores[dim]["score"]
            row[f"{dim}_reason"] = scores[dim]["reason"]
        row["sop_avg"] = round(sum(scores[d]["score"] for d in DIMENSIONS) / len(DIMENSIONS), 4)
        row["error"] = None
    else:
        for dim in DIMENSIONS:
            row[dim] = None
            row[f"{dim}_reason"] = ""
        row["sop_avg"] = None
        row["error"] = last_err
    return row


def load_scores() -> list[dict[str, Any]]:
    if not SCORES_JSONL.exists():
        return []
    rows = []
    for line in SCORES_JSONL.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def append_score(row: dict[str, Any]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with SCORES_JSONL.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def judge_all(judges: list[str], only_tasks: set[str] | None = None,
              dry_run: bool = False, max_calls: int | None = None) -> bool:
    """增量評分；回傳是否因額度用盡而停止。"""
    targets = discover_targets(only_tasks)
    done = {(r["key"], r["judge_model"]) for r in load_scores() if r.get("parse_ok")}

    todo = [(t, j) for t in targets for j in judges if (t["key"], j) not in done]
    print(f"待評 SOP {len(targets)} 份 × 評審 {len(judges)} 個 = {len(targets) * len(judges)} 筆，"
          f"已完成 {len(done)}，本次要評 {len(todo)}")
    if dry_run:
        for t, j in todo:
            print(f"  [待評] {t['key']}  ←  {j}")
        return False

    log_path = RESULTS_DIR / "sop_judge_log.jsonl"
    quota_hit, n = False, 0
    for t, j in todo:
        if max_calls is not None and n >= max_calls:
            print(f"已達 --max-calls {max_calls}，停止。")
            break
        try:
            row = judge_one(t, j, log_path)
        except QuotaExhausted as e:
            print(f"\n今日額度用盡（{j}）：{e}")
            print("已評分的結果都已存檔，明天執行同一指令即可續評。")
            quota_hit = True
            break
        append_score(row)
        n += 1
        mark = "ok" if row["parse_ok"] else "解析失敗"
        avg = f"{row['sop_avg']:.2f}" if row["sop_avg"] is not None else "--"
        print(f"  [{n}/{len(todo)}] {t['key']:<60} {j:<45} avg={avg} ({mark}, retries={row['retries']})")
    return quota_hit


# ---------------------------------------------------------------- 一致性

def write_agreement(rows: list[dict[str, Any]]) -> None:
    """四面向的 Krippendorff ordinal α（只用最終版 SOP，以「一份 SOP」為單位）。"""
    try:
        import krippendorff  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415
    except ImportError:
        print("未安裝 krippendorff／numpy，跳過一致性計算（pip install krippendorff numpy）")
        return

    final = [r for r in rows if r.get("parse_ok") and r.get("variant") == "final"]
    judges = sorted({r["judge_model"] for r in final})
    keys = sorted({r["key"] for r in final})
    if len(judges) < 2 or len(keys) < 2:
        print(f"一致性需要至少 2 個評審與 2 份 SOP（目前 {len(judges)} 個評審、{len(keys)} 份），跳過")
        return

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for dim in DIMENSIONS:
        matrix = []
        for j in judges:
            by_key = {r["key"]: r.get(dim) for r in final if r["judge_model"] == j}
            matrix.append([by_key.get(k) if by_key.get(k) is not None else np.nan for k in keys])
        try:
            alpha = krippendorff.alpha(reliability_data=matrix, level_of_measurement="ordinal")
        except Exception as e:
            alpha = float("nan")
            print(f"  {dim} α 計算失敗：{e}")
        out.append({"dimension": dim, "dimension_zh": DIM_ZH[dim],
                    "alpha_ordinal": round(float(alpha), 4) if alpha == alpha else "",
                    "n_judges": len(judges), "n_sops": len(keys)})
    with AGREEMENT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["dimension", "dimension_zh", "alpha_ordinal", "n_judges", "n_sops"])
        w.writeheader()
        w.writerows(out)
    print(f"已寫出 {AGREEMENT_CSV}")
    for r in out:
        print(f"  {r['dimension_zh']:<6} α = {r['alpha_ordinal']}")


# ---------------------------------------------------------------- 併回 results.csv

def merge_into_results(rows: list[dict[str, Any]]) -> None:
    """把四面向平均（跨評審）與 sop_avg 併回 results.csv；g3 另加 draft_* 欄位。"""
    if not RESULTS_CSV.exists():
        print(f"找不到 {RESULTS_CSV}，請先執行 python -m eval.collect")
        return

    ok = [r for r in rows if r.get("parse_ok")]

    def avg(key: tuple[str, str, str], variant: str, field: str) -> float | None:
        vals = [r[field] for r in ok
                if (r["task_id"], r["group"], str(r["seed"])) == key
                and r["variant"] == variant and r.get(field) is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    with RESULTS_CSV.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        base_fields = list(reader.fieldnames or [])
        data = list(reader)

    new_fields = [f"sop_{d}" for d in DIMENSIONS] + ["sop_avg", "n_judges",
                                                     "draft_sop_avg", "sop_avg_delta"]
    fields = base_fields + [c for c in new_fields if c not in base_fields]

    for row in data:
        key = (row["task_id"], row["group"], str(row["seed"]))
        for dim in DIMENSIONS:
            v = avg(key, "final", dim)
            row[f"sop_{dim}"] = "" if v is None else v
        final_avg = avg(key, "final", "sop_avg")
        row["sop_avg"] = "" if final_avg is None else final_avg
        row["n_judges"] = len({r["judge_model"] for r in ok
                               if (r["task_id"], r["group"], str(r["seed"])) == key
                               and r["variant"] == "final"}) or ""
        draft_avg = avg(key, "draft", "sop_avg") if row["group"] == "g3_ai" else None
        row["draft_sop_avg"] = "" if draft_avg is None else draft_avg
        row["sop_avg_delta"] = ("" if (final_avg is None or draft_avg is None)
                                else round(final_avg - draft_avg, 4))

    with RESULTS_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)
    n = sum(1 for r in data if r.get("sop_avg") not in ("", None))
    print(f"已把評分併回 {RESULTS_CSV}（{n}/{len(data)} 個 run 有 sop_avg）")


# ---------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="SOP 品質評分（B8）")
    ap.add_argument("--judges", default="", help="只用這些評審模型（逗號分隔；預設為 config.JUDGE_MODELS）")
    ap.add_argument("--tasks", default="", help="只評這些 task_id（逗號分隔）")
    ap.add_argument("--dry-run", action="store_true", help="只列出要評哪些，不呼叫 API")
    ap.add_argument("--skip-judging", action="store_true", help="不評分，只重算一致性與併回 results.csv")
    ap.add_argument("--max-calls", type=int, default=None, help="本次最多評幾筆（保留額度給實驗）")
    ap.add_argument("--allow-overlap", action="store_true", help="略過家族／重疊檢查（僅供除錯，報告不可用）")
    args = ap.parse_args(argv)

    judges = [j.strip() for j in args.judges.split(",") if j.strip()] or list(config.JUDGE_MODELS)
    only = {t.strip() for t in args.tasks.split(",") if t.strip()} or None

    errs = check_judges(judges)
    if errs:
        print("評審模型設定有問題（README 2.7：評分不可與主模型同家族、不可與審核模型重疊）：")
        for e in errs:
            print("  -", e)
        if not args.allow_overlap:
            return 1
        print("  （--allow-overlap：仍繼續執行，但結果不可用於報告）")

    print(f"主模型 {config.MAIN_MODEL}（家族 {family_of(config.MAIN_MODEL)}）")
    print(f"審核   {config.REVIEWER_MODELS}")
    print(f"評審   {judges}")
    print()

    quota_hit = False
    if not args.skip_judging:
        quota_hit = judge_all(judges, only_tasks=only, dry_run=args.dry_run,
                              max_calls=args.max_calls)
        if args.dry_run:
            return 0

    rows = load_scores()
    print()
    write_agreement(rows)
    print()
    merge_into_results(rows)

    if quota_hit:
        print("\n⚠️ 因額度用盡提早結束；請把 results/ 推上 GitHub，明天執行同一指令續評（README 第 27 點）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
