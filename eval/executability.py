"""可執行性評分（步驟 B6.2）。

MetaGPT 以人工 1–4 分評「可執行性」；本研究改為**可自動判定的版本**，
定義如下（報告會引用這段定義，請勿擅改）：

    1 分  smoke 失敗：找不到 main.py、語法錯誤、import 時即拋例外或卡住
          （`python -c "import main"` 非 0 結束）。等同「無法執行」。
    2 分  smoke 通過，但隱藏驗收測試通過率 < 0.5。等同「能啟動但主要功能不對」。
    3 分  0.5 ≤ 通過率 < 1。等同「大部分功能可用，仍有缺陷」。
    4 分  通過率 = 1。等同「完全符合需求」。

與 MetaGPT 的差異：MetaGPT 的 1–4 分由人工判讀「是否能執行／是否符合需求」，
本研究以「能否 import」取代人工判讀「能否執行」，以「隱藏驗收測試通過率」
取代人工判讀「符合需求的程度」，使三組在同一套測試下可重複比較。
驗收測試由 Claude 撰寫、B 審核（README 第 5 節第 23 點），每題至少 15 項。
"""
from __future__ import annotations

SCORE_DEFINITION = {
    1: "smoke 失敗（無法 import／語法錯／啟動即崩潰）",
    2: "smoke 通過但驗收通過率 < 0.5",
    3: "0.5 ≤ 驗收通過率 < 1",
    4: "驗收通過率 = 1",
}


def executability(smoke_ok: bool, pass_rate: float, total: int = 1) -> int:
    """依 smoke 結果與驗收通過率回傳 1–4 分。

    total 為收集到的測試數；為 0（測試無法收集）時視為無法評估，給 1 分。
    """
    if not smoke_ok or total <= 0:
        return 1
    if pass_rate >= 1.0:
        return 4
    if pass_rate >= 0.5:
        return 3
    return 2


def executability_from_acceptance(acc: dict) -> int:
    """直接吃 eval.acceptance.run_acceptance 的回傳值。"""
    return executability(bool(acc.get("smoke_ok")), float(acc.get("pass_rate") or 0.0),
                         int(acc.get("total") or 0))
