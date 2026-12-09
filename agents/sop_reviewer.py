"""多模型交叉審核 SOP（g3）。

審核模型只看需求與 SOP（project + steps），不看 sop_analysis。
任一審核模型不通過 → 把所有 issues 交給 SOP 生成代理修正（修正後也要過驗證），最多 REVIEW_ROUNDS 輪。
"""
from __future__ import annotations

import json
from typing import List, Optional, Tuple

from agents import sop_generator
from common.config import REVIEW_ROUNDS
from common.llm import call, extract_json

ROLE_NAME = "SOP審核者"
ABSTAIN_NOTE = "[審核輸出無法解析為 JSON，本輪視為棄權]"

REVIEW_SYSTEM = """你是資深軟體開發流程審核者。你會收到一段軟體需求與一份給多個 LLM 代理執行的開發 SOP（JSON）。
請判斷這份 SOP 是否適合「這個專案」，重點檢查：
1. 角色是否符合專案特性：有沒有不需要的階段（例如沒有 UI 卻有 UI 設計師）、有沒有缺少必要的角色。
2. 步驟順序與每步的 input / output 是否合理、資訊是否足以讓下一步完成工作。
3. instruction 與 acceptance 是否具體、可檢查，且明確要求遵守需求中的「介面規格」（函式簽名、回傳值、例外、CLI、資料檔名）。
4. 是否有工程師步驟產出 main.py、測試步驟產出 test_*.py，且測試步驟的 next 為 "on_test_fail: <工程師步驟 id>"。
5. 是否只使用 Python 標準函式庫、沒有規劃需求未要求的 GUI。
只有在有「會影響產出品質」的具體問題時才不通過；措辭偏好不算問題。
只輸出一個 JSON 物件：{"approve": true 或 false, "issues": ["具體問題與修改建議", ...]}；通過時 issues 可為空 list。"""


def _review_messages(requirement: str, sop: dict) -> List[dict]:
    body = {"project": sop["project"], "steps": sop["steps"]}
    return [
        {"role": "system", "content": REVIEW_SYSTEM},
        {"role": "user", "content": f"## 需求\n\n{requirement.strip()}\n\n## SOP\n\n"
                                    f"{json.dumps(body, ensure_ascii=False, indent=2)}"},
    ]


def _parse_review(text: str) -> Optional[dict]:
    for candidate in (text, extract_json(text)):
        try:
            data = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(data, dict) and isinstance(data.get("approve"), bool):
            issues = data.get("issues") or []
            if not isinstance(issues, list):
                issues = [str(issues)]
            return {"approve": data["approve"], "issues": [str(i) for i in issues if str(i).strip()]}
    return None


def review_sop(requirement, sop, reviewer_models, seed, log_path) -> list[dict]:
    """每個審核模型 temperature=0、json_mode；回傳 [{"reviewer_model", "approve", "issues"}]。"""
    results = []
    messages = _review_messages(requirement, sop)
    for model in reviewer_models:
        text = call(model, messages, temperature=0, seed=seed, log_path=log_path,
                    step="sop_review", role=ROLE_NAME, json_mode=True)
        review = _parse_review(text)
        if review is None:
            # 無法解析：只追問一次，仍失敗就記為棄權（不阻擋，也不把空意見交給生成代理）
            retry = messages + [{"role": "assistant", "content": text},
                                {"role": "user", "content": '請只輸出 JSON：{"approve": true/false, "issues": [...]}'}]
            review = _parse_review(call(model, retry, temperature=0, seed=seed, log_path=log_path,
                                        step="sop_review_retry", role=ROLE_NAME, json_mode=True))
        if review is None:
            review = {"approve": True, "issues": [ABSTAIN_NOTE]}
        results.append({"reviewer_model": model, **review})
    return results


def _refine_messages(requirement: str, sop: dict, analysis: dict, reviews: List[dict]) -> List[dict]:
    issues = [f"- （{r['reviewer_model']}）{i}" for r in reviews if not r["approve"]
              for i in r["issues"] if i != ABSTAIN_NOTE]
    current = {"analysis": analysis, "project": sop["project"], "steps": sop["steps"]}
    return sop_generator.build_messages(requirement) + [
        {"role": "assistant", "content": json.dumps(current, ensure_ascii=False)},
        {"role": "user", "content": "審核者對這份 SOP 提出以下意見：\n" + "\n".join(issues)
         + "\n\n請依意見修正 SOP（有道理的意見要處理；若某意見與需求或硬性規定衝突，以需求與規定為準），"
           "仍須遵守所有規則，輸出修正後的完整 SOP JSON（同樣格式，只輸出 JSON）。"},
    ]


def refine_sop(requirement: str, sop: dict, analysis: dict, reviewer_models: List[str], model: str,
               seed, log_path) -> Tuple[dict, dict, List[dict]]:
    """審核 → 任一不通過就修正，最多 REVIEW_ROUNDS 輪。

    回傳 (最終 sop, 最終 analysis, reviews)；reviews 為 [{round, reviewer_model, approve, issues}]。
    """
    all_reviews: List[dict] = []
    for rnd in range(1, REVIEW_ROUNDS + 1):
        reviews = review_sop(requirement, sop, reviewer_models, seed, log_path)
        all_reviews += [{"round": rnd, **r} for r in reviews]
        if all(r["approve"] for r in reviews):
            break
        sop, new_analysis = sop_generator.run_generation_loop(
            _refine_messages(requirement, sop, analysis, reviews), model, seed, log_path,
            step=f"sop_refine_r{rnd}")
        analysis = new_analysis or analysis
    return sop, analysis, all_reviews
