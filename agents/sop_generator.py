"""SOP 生成代理（g3）：依需求的專案特性自動產生 SOP。

專案特性分析（analysis）與 SOP 分開：sop.json 只有 project 與 steps，analysis 另存 sop_analysis.json，
不放進 sop.json / sop.md（評審看 sop.md，g3 不能比 g2 多一段說明）。

用法（只讀 requirement.md，不碰 acceptance/、_reference/）：
    python -m agents.sop_generator tasks/_dev/dev_todo --seed 0 --out runs/_preview/dev_todo
"""
from __future__ import annotations

import json
import re
from typing import Dict, List, Optional, Tuple

from common.llm import call, extract_json
from common.sop_schema import SOP, is_code_file, is_test_file, validate_sop

MAX_FIX_ATTEMPTS = 3     # 驗證失敗後最多重產 3 次
SOP_TEMPERATURE = 0.7
ROLE_NAME = "SOP生成代理"


class SOPGenerationError(Exception):
    def __init__(self, message: str, errors: Optional[List[str]] = None, last_output: str = ""):
        super().__init__(message)
        self.errors = errors or []
        self.last_output = last_output


SYSTEM_PROMPT = """你是軟體開發流程設計專家（SOP 生成代理）。你會收到一段軟體需求，請為「這個專案」設計一份多代理開發 SOP：之後會有多個 LLM 代理依序扮演 SOP 中的角色，逐步產出文件與程式。

請依下列順序思考並輸出：
1. 先分析專案特性：規模（小／中／大）、是否需要使用者介面（UI）、是否需要資料儲存、是否需要資料庫、主要風險（例如解析錯誤、邊界條件、資料毀損、介面不符）。
2. 依特性決定需要哪些角色與順序：不需要的階段要省略（例如沒有 UI 就不要 UI 設計師；小專案不需要獨立的架構師或專案經理），需要的特殊角色要新增（例如需要檔案持久化時可加入「資料儲存設計師」、解析複雜時可加入「演算法設計師」）。步驟數依專案規模決定，不要為了湊數加入沒有實際產出價值的步驟。
3. 每個步驟填寫：
   - id：整數，由 1 開始遞增
   - role：角色名稱（中文）
   - instruction：具體要做什麼（要提到本專案的實際功能，不要寫空泛的套話）
   - input：要讀的檔名清單；可用特殊值 "requirement" 代表需求原文；其他檔名必須是「更前面步驟」的 output
   - output：要產出的檔名清單；*.md 為文件、test_*.py 為測試、其他 .py 為程式
   - acceptance：可檢查的驗收標準
   - next：一般步驟填 null；測試步驟填 "on_test_fail: <負責修正的工程師步驟 id>"
4. 硬性規定：
   - 必須有「工程師類」步驟產出程式，且入口檔 main.py 必須出現在某個工程師步驟的 output。
   - 必須有「測試類」步驟產出 test_*.py（pytest），其 input 要包含它所測試的程式檔，next 填 "on_test_fail: <工程師步驟 id>"。
   - 必須遵守需求中「## 介面規格」：入口檔、函式名稱與簽名、回傳值、例外、CLI 參數、資料檔名都不可更改；請在工程師與測試步驟的 instruction 與 acceptance 中明確寫出要遵守的介面。
   - 程式只能使用 Python 標準函式庫（測試可用 pytest）；介面規格說不需要 GUI 時，不可規劃 GUI。
   - 檔名只用英文、數字、底線與副檔名，不含路徑。
5. 只輸出一個 JSON 物件，不要任何其他文字，格式：
{"analysis": {"scale": "小|中|大", "needs_ui": bool, "needs_storage": bool, "needs_database": bool, "risks": [str], "decisions": "省略或新增了哪些階段、為什麼"},
 "project": "專案名稱",
 "steps": [{"id": 1, "role": "...", "instruction": "...", "input": ["requirement"], "output": ["..."], "acceptance": "...", "next": null}]}

下面的範例只示範格式與思考方式；請依實際需求的特性決定角色，不要照抄範例的角色組合。"""

FEW_SHOT_REQUIREMENT = """# Todo List Web Page

Build a small todo list web page. Users can add todos, mark them done and remove them in the browser. Todos must survive a server restart.

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面。

- 入口檔：`main.py`
- `python main.py --port 8000` 啟動網頁伺服器，`GET /` 回傳 HTML 頁面
- `def add_todo(text: str) -> int`、`def remove_todo(id: int) -> bool`、`def toggle_todo(id: int) -> bool`、`def get_todos() -> list[dict]`
- 資料存 `todos.json`"""

FEW_SHOT_SOP = {
    "analysis": {
        "scale": "小",
        "needs_ui": True,
        "needs_storage": True,
        "needs_database": False,
        "risks": ["網頁畫面與後端函式介面不一致", "todos.json 讀寫錯誤導致資料遺失", "id 處理錯誤"],
        "decisions": "有網頁 UI，所以加入 UI 設計師；資料量小，用 JSON 檔即可，不需要資料庫設計師；"
                     "專案小，省略架構師與專案經理，由需求分析師直接整理功能與介面。",
    },
    "project": "Todo List Web Page",
    "steps": [
        {"id": 1, "role": "需求分析師", "instruction": "整理使用者故事與功能清單（新增、完成切換、刪除、重啟後仍保留），"
         "並逐條列出介面規格中的函式簽名、回傳值、CLI 參數與資料檔名稱。",
         "input": ["requirement"], "output": ["requirements_analysis.md"],
         "acceptance": "每個功能都有對應的使用者故事；介面規格逐字列出且沒有遺漏。", "next": None},
        {"id": 2, "role": "UI 設計師", "instruction": "設計單頁 HTML 的版面：輸入框與新增按鈕、待辦列表（勾選完成、刪除按鈕），"
         "並定義前端呼叫的 HTTP 路徑與對應的後端函式。",
         "input": ["requirement", "requirements_analysis.md"], "output": ["ui_design.md"],
         "acceptance": "每個功能都有對應的畫面元素與 HTTP 路徑；只用純 HTML 與標準函式庫 http.server 可實作。", "next": None},
        {"id": 3, "role": "工程師", "instruction": "以 http.server 與 json 實作 main.py：提供 add_todo、remove_todo、toggle_todo、get_todos，"
         "資料存 todos.json；`python main.py --port 8000` 啟動伺服器並依 ui_design.md 回傳頁面。",
         "input": ["requirement", "requirements_analysis.md", "ui_design.md"], "output": ["main.py"],
         "acceptance": "函式名稱、簽名與回傳值完全符合介面規格；import main 不會啟動伺服器；只用標準函式庫。", "next": None},
        {"id": 4, "role": "測試員", "instruction": "用 pytest 撰寫 test_main.py：在 tmp_path 中測試四個函式的正常與邊界情況"
         "（不存在的 id、重新載入後資料仍在），並測試 todos.json 的持久化。",
         "input": ["requirement", "requirements_analysis.md", "main.py"], "output": ["test_main.py"],
         "acceptance": "涵蓋介面規格中每個函式；測試不依賴網路；全部通過。", "next": "on_test_fail: 3"},
    ],
}


def _parse_ids(next_value: Optional[str]) -> List[int]:
    return [int(x) for x in re.findall(r"-?\d+", next_value or "")]


def check_generated(sop: dict) -> List[str]:
    """validate_sop 之外、生成代理額外要求的規則（README A3 第 4、5 點）。"""
    errors = validate_sop(sop)
    if errors:
        return errors
    model = SOP.model_validate(sop)
    by_id: Dict[int, object] = {s.id: s for s in model.steps}
    outputs = [o for s in model.steps for o in s.output]
    if "main.py" not in outputs:
        errors.append("入口檔 main.py 必須出現在某個工程師步驟的 output")
    for s in model.steps:
        if not any(is_test_file(o) for o in s.output):
            continue
        targets = _parse_ids(s.next)
        if not s.next or not s.next.strip().lower().startswith("on_test_fail") or len(targets) != 1:
            errors.append(f"測試步驟 {s.id} 的 next 必須是 \"on_test_fail: <工程師步驟 id>\"，目前是 {s.next!r}")
            continue
        target = by_id.get(targets[0])
        if target is not None and not any(is_code_file(o) for o in target.output):
            errors.append(f"測試步驟 {s.id} 的 on_test_fail 指向步驟 {targets[0]}，但該步驟沒有產出程式檔（.py）")
        if not any(is_code_file(i) for i in s.input):
            errors.append(f"測試步驟 {s.id} 的 input 應包含它所測試的程式檔（例如 main.py）")
    return errors


def _split(data: dict) -> Tuple[dict, dict]:
    """拆成 (sop, analysis)：sop 只保留 project 與 steps（去掉模型多給的雜項欄位）。"""
    sop = SOP.model_validate(data).model_dump()
    analysis = data.get("analysis") if isinstance(data.get("analysis"), dict) else {}
    return {"project": sop["project"], "steps": sop["steps"]}, analysis


def _parse_json(text: str):
    try:
        return json.loads(text), None
    except ValueError:
        pass
    try:
        return json.loads(extract_json(text)), None
    except ValueError as e:
        return None, f"輸出不是合法的 JSON：{e}"


def run_generation_loop(messages: List[dict], model: str, seed: Optional[int], log_path: Optional[str],
                        step: str = "sop_generate") -> Tuple[dict, dict]:
    """呼叫模型 → 驗證 → 失敗時把錯誤附回對話重產（最多 MAX_FIX_ATTEMPTS 次）。A7 修正 SOP 時也共用。

    回傳 (sop, analysis)。
    """
    messages = list(messages)
    errors: List[str] = []
    text = ""
    for attempt in range(MAX_FIX_ATTEMPTS + 1):
        text = call(model, messages, temperature=SOP_TEMPERATURE, seed=seed, log_path=log_path,
                    step=step if attempt == 0 else f"{step}_fix{attempt}", role=ROLE_NAME, json_mode=True)
        data, parse_err = _parse_json(text)
        if parse_err:
            errors = [parse_err]
        elif not isinstance(data, dict):
            errors = ["輸出必須是 JSON 物件（含 project 與 steps）"]
        else:
            errors = check_generated(data)
            if not errors:
                return _split(data)
        messages += [
            {"role": "assistant", "content": text},
            {"role": "user", "content": "這份 SOP 沒有通過驗證，錯誤如下：\n"
             + "\n".join(f"- {e}" for e in errors)
             + "\n請修正所有錯誤，重新輸出完整的 SOP JSON（同樣格式，只輸出 JSON）。"},
        ]
    raise SOPGenerationError(f"SOP 經 {MAX_FIX_ATTEMPTS} 次修正仍未通過驗證：{errors}", errors, text)


def build_messages(requirement: str) -> List[dict]:
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"需求：\n\n{FEW_SHOT_REQUIREMENT}"},
        {"role": "assistant", "content": json.dumps(FEW_SHOT_SOP, ensure_ascii=False)},
        {"role": "user", "content": f"需求：\n\n{requirement.strip()}"},
    ]


def generate_sop_with_analysis(requirement: str, model: str, seed: Optional[int],
                               log_path: Optional[str]) -> Tuple[dict, dict]:
    """回傳 (sop, analysis)；run_task 用它把 analysis 另存 sop_analysis.json。"""
    return run_generation_loop(build_messages(requirement), model, seed, log_path)


def generate_sop(requirement: str, model: str, seed: Optional[int], log_path: Optional[str]) -> dict:
    """回傳只含 project 與 steps 的 SOP。"""
    return generate_sop_with_analysis(requirement, model, seed, log_path)[0]


def _main() -> int:
    import argparse
    import sys
    from pathlib import Path

    from common.config import MAIN_MODEL
    from common.sop_schema import sop_to_markdown

    ap = argparse.ArgumentParser(description="對單一題目產生 SOP（只讀 requirement.md）")
    ap.add_argument("task_dir")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default=MAIN_MODEL)
    ap.add_argument("--out", required=True, help="輸出資料夾（寫入 sop.json、sop.md、sop_analysis.json、log.jsonl）")
    args = ap.parse_args()

    requirement = (Path(args.task_dir) / "requirement.md").read_text(encoding="utf-8")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sop, analysis = generate_sop_with_analysis(requirement, args.model, args.seed, str(out / "log.jsonl"))
    (out / "sop.json").write_text(json.dumps(sop, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "sop.md").write_text(sop_to_markdown(SOP.model_validate(sop)), encoding="utf-8")
    (out / "sop_analysis.json").write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已寫入 {out / 'sop.json'}、{out / 'sop.md'}、{out / 'sop_analysis.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
