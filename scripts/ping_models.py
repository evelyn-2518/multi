"""確認 .env 設定的每個模型都能回應（A1 驗收用）。

用法：
    python scripts/ping_models.py                 # 測 MAIN / FALLBACK / REVIEWER / JUDGE 全部模型
    python scripts/ping_models.py --json          # 另外測 json_mode
    python scripts/ping_models.py --models gemini-xxx groq/yyy
    python scripts/ping_models.py --cached        # 允許吃快取（預設每次都打 API 以確認連線）

每個模型只送 1～2 個極短請求；結果寫到 --log（預設 .cache/ping_log.jsonl）。
有任何模型失敗時 exit code = 1；每日額度用盡時 exit code = 2。
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common import config  # noqa: E402
from common.llm import QuotaExhausted, call, provider_of  # noqa: E402


def configured_models() -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if config.MAIN_MODEL:
        items.append(("MAIN_MODEL", config.MAIN_MODEL))
    if config.FALLBACK_MAIN_MODEL:
        items.append(("FALLBACK_MAIN_MODEL", config.FALLBACK_MAIN_MODEL))
    items += [("REVIEWER_MODELS", m) for m in config.REVIEWER_MODELS]
    items += [("JUDGE_MODELS", m) for m in config.JUDGE_MODELS]
    return items


def check_config() -> list[str]:
    """只檢查設定是否齊全（不印出任何金鑰）。"""
    warnings = []
    if not config.MAIN_MODEL:
        warnings.append("MAIN_MODEL 未設定")
    if len(config.REVIEWER_MODELS) != 2:
        warnings.append(f"REVIEWER_MODELS 應為 2 個，目前 {len(config.REVIEWER_MODELS)} 個")
    if len(config.JUDGE_MODELS) != 3:
        warnings.append(f"JUDGE_MODELS 應為 3 個，目前 {len(config.JUDGE_MODELS)} 個")
    fam = config.family_of
    all_models = [m for m in [config.MAIN_MODEL, config.FALLBACK_MAIN_MODEL]
                  + config.REVIEWER_MODELS + config.JUDGE_MODELS if m]
    for m in dict.fromkeys(all_models):
        if fam(m) is None:
            warnings.append(f"無法從名稱判斷 {m} 的家族，請人工確認")
    main_fam = fam(config.MAIN_MODEL) if config.MAIN_MODEL else None
    if main_fam:
        for kind, models in (("審核", config.REVIEWER_MODELS), ("評分", config.JUDGE_MODELS)):
            for m in models:
                if fam(m) == main_fam:
                    warnings.append(f"{kind}模型 {m} 與主模型 {config.MAIN_MODEL} 同家族（{main_fam}）")
    overlap = set(config.REVIEWER_MODELS) & set(config.JUDGE_MODELS)
    if overlap:
        warnings.append(f"審核模型與評分模型重疊：{', '.join(sorted(overlap))}")
    rev_fams = [fam(m) for m in config.REVIEWER_MODELS]
    if len(rev_fams) == 2 and rev_fams[0] and rev_fams[0] == rev_fams[1]:
        warnings.append(f"兩個審核模型同家族（{rev_fams[0]}），建議改用不同家族")
    for m in config.REVIEWER_MODELS + config.JUDGE_MODELS + [config.MAIN_MODEL]:
        if m and m.startswith("openrouter/") and not m.endswith(":free"):
            warnings.append(f"{m} 不是 :free 模型（違反全免費規則）")
    return warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Ping 已設定的 LLM 模型")
    ap.add_argument("--models", nargs="*", help="只測這些模型（預設：.env 中所有模型）")
    ap.add_argument("--json", action="store_true", help="另外測試 json_mode")
    ap.add_argument("--cached", action="store_true", help="允許使用快取（預設每次換 seed 強制打 API）")
    ap.add_argument("--log", default=str(ROOT / ".cache" / "ping_log.jsonl"))
    args = ap.parse_args()

    targets = [("--models", m) for m in args.models] if args.models else configured_models()
    if not args.models:
        for w in check_config():
            print(f"[設定警告] {w}")
    if not targets:
        print("沒有可測試的模型：請先在 .env 設定 MAIN_MODEL / REVIEWER_MODELS / JUDGE_MODELS")
        return 1

    seen, failed, quota = set(), 0, 0
    seed = 0 if args.cached else int(time.time())
    for source, model in targets:
        if model in seen:
            continue
        seen.add(model)
        try:
            provider = provider_of(model)
        except ValueError as e:
            print(f"FAIL  {model:<55} [{source}] {e}")
            failed += 1
            continue

        checks = [("text", False)] + ([("json", True)] if args.json else [])
        for kind, json_mode in checks:
            content = ('回傳 JSON：{"greeting": "hi"}' if json_mode else "say hi")
            t0 = time.time()
            try:
                out = call(model, [{"role": "user", "content": content}], temperature=0, seed=seed,
                           log_path=args.log, step="ping", role=source, json_mode=json_mode)
                if "<think>" in out.lower():
                    raise ValueError("回應中仍有 <think>")
                if json_mode:
                    json.loads(out)
                snippet = " ".join(out.split())[:60]
                print(f"OK    {model:<55} [{provider}/{kind}] {time.time() - t0:5.1f}s  {snippet}")
            except QuotaExhausted as e:
                print(f"QUOTA {model:<55} [{provider}/{kind}] {e}")
                quota += 1
                break
            except Exception as e:  # noqa: BLE001
                msg = " ".join(str(e).split())[:300]
                print(f"FAIL  {model:<55} [{provider}/{kind}] {type(e).__name__}: {msg}")
                failed += 1

    print(f"\n完成：{len(seen)} 個模型，失敗 {failed}，額度用盡 {quota}。log：{args.log}")
    if quota:
        return 2
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
