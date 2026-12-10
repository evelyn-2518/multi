"""通用角色代理：依 SOP 的一個步驟扮演該角色，產出該步驟的 output 檔。"""
from __future__ import annotations

from typing import Dict, List, Optional

from common.llm import call
from common.parse import parse_files
from common.sop_schema import Step, is_code_file, is_test_file

SYSTEM_TEMPLATE = ("你是{role}。任務：{instruction}。驗收標準：{acceptance}。"
                   "只用 Python 標準函式庫。必須遵守需求的介面規格。")

FORMAT_RULES = """輸出格式（必須遵守）：依下列格式輸出每一個檔案的「完整內容」，不要省略、不要只給片段或差異：
### FILE: <檔名>
```<語言>
<完整內容>
```
本步驟必須輸出的檔案：{outputs}。檔名照抄，不要加路徑。除了這些檔案區塊之外不要輸出其他說明。
篇幅限制（主模型免費方案每次的輸入／輸出 token 都很有限）：文件（.md）只寫後續步驟真正需要的重點，條列為主、不超過約 400 字，不要重複貼上需求原文；程式與測試不要寫冗長的註解或 docstring；測試檔精簡，以約 10 個以內、涵蓋介面規格重點的測試函式為原則。"""


def _basename(name: str) -> str:
    return name.replace("\\", "/").rsplit("/", 1)[-1]


def build_messages(step: Step, inputs: Dict[str, str], requirement: str,
                   feedback: Optional[str] = None) -> List[dict]:
    system = SYSTEM_TEMPLATE.format(role=step.role, instruction=step.instruction, acceptance=step.acceptance)
    system += "\n\n" + FORMAT_RULES.format(outputs="、".join(step.output))
    parts = [f"## 需求全文\n\n{requirement.strip()}"]
    for name, content in inputs.items():
        parts.append(f"## 輸入檔案：{name}\n\n{content.rstrip()}")
    if feedback:
        parts.append("## 回饋（上一版的測試錯誤與目前程式碼）\n\n" + feedback.rstrip()
                     + "\n\n請找出錯誤原因並修正，重新輸出修正後的完整檔案。")
    parts.append(f"請完成你的任務，並依格式輸出：{'、'.join(step.output)}。")
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n\n".join(parts)}]


def _collect(parsed: Dict[str, str], step: Step, files: Dict[str, str]) -> None:
    """把解析結果依「檔名（不含路徑）」對應到本步驟的 output。

    多給的檔案只在本步驟本來就產出程式時，才收下額外的程式檔（例如工程師拆出的 utils.py）；
    其他多給的檔案一律丟棄，避免例如測試員順手覆寫 main.py。
    """
    expected = {_basename(o): o for o in step.output}
    allow_extra_code = any(is_code_file(o) for o in step.output)
    for name, content in parsed.items():
        base = _basename(name)
        if base in expected:
            files[expected[base]] = content
        elif allow_extra_code and is_code_file(base):
            files[base] = content


def run_role(step: Step, inputs: dict[str, str], requirement: str, model, seed, log_path,
             feedback: str | None = None) -> dict[str, str]:
    messages = build_messages(step, inputs, requirement, feedback)
    step_name = f"step{step.id}" + ("_fix" if feedback else "")
    text = call(model, messages, seed=seed, log_path=log_path, step=step_name, role=step.role)
    files: Dict[str, str] = {}
    _collect(parse_files(text), step, files)

    missing = [o for o in step.output if o not in files]
    if missing:
        # 缺檔就追問一次（README A4）
        messages += [
            {"role": "assistant", "content": text},
            {"role": "user", "content": f"你漏了這些檔案：{'、'.join(missing)}。"
             "請依同樣的 ### FILE: 格式，只輸出缺少的檔案的完整內容。"},
        ]
        text2 = call(model, messages, seed=seed, log_path=log_path, step=step_name + "_missing", role=step.role)
        parsed2 = parse_files(text2)
        if len(missing) == 1 and missing[0] not in parsed2 and list(parsed2) == ["main.py"] \
                and missing[0] != "main.py":
            # 沒寫 ### FILE: 標頭時 parse_files 會把第一個 code block 當 main.py；此時其實是缺的那個檔
            parsed2 = {missing[0]: parsed2["main.py"]}
        _collect({k: v for k, v in parsed2.items() if _basename(k) in {_basename(m) for m in missing}}, step, files)
    return files


# ------------------------------------------------------------------ 測試員自我修正
TESTS_OK = "TESTS_OK"

TEST_REVIEW_RULES = f"""現在測試沒有全部通過。請先判斷每個失敗是「測試本身寫錯」還是「程式寫錯」：
- 測試本身寫錯的例子：期望值違反需求或介面規格、算錯預期結果、錯誤的檔案路徑或工作目錄假設（例如切換目錄後用相對路徑找不到 main.py）、測試之間互相依賴或殘留資料、錯誤的 import。
- 只修正測試本身的錯誤；程式的錯誤會交給工程師修，你不要為了讓測試通過而遷就錯誤的程式。
- 不可刪除測試函式、不可刪除或放寬符合需求的斷言；測試函式數量不得減少。
- 若有需要修正，依格式輸出修正後的「完整」測試檔：{{outputs}}。
- 若所有測試都正確（失敗都是程式的問題），不要輸出任何檔案，只輸出一行：{TESTS_OK}"""


def build_test_review_messages(step: Step, tests: Dict[str, str], code: Dict[str, str],
                               requirement: str, pytest_output: str, attempt: int, max_iter: int) -> List[dict]:
    test_outputs = list(tests)
    system = SYSTEM_TEMPLATE.format(role=step.role, instruction=step.instruction, acceptance=step.acceptance)
    system += "\n\n" + FORMAT_RULES.format(outputs="、".join(test_outputs))
    system += "\n\n" + TEST_REVIEW_RULES.format(outputs="、".join(test_outputs))
    parts = [f"## 需求全文\n\n{requirement.strip()}",
             f"## 這是第 {attempt} 次修正（最多 {max_iter} 次）"]
    for name, content in code.items():
        parts.append(f"## 目前程式碼：{name}\n```python\n{content.rstrip()}\n```")
    for name, content in tests.items():
        parts.append(f"## 你寫的測試檔：{name}\n```python\n{content.rstrip()}\n```")
    parts.append(f"## pytest 結果\n```\n{pytest_output.strip()}\n```")
    parts.append(f"請判斷並修正測試本身的錯誤；若測試都正確，只輸出 {TESTS_OK}。")
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n\n".join(parts)}]


def review_tests(step: Step, tests: Dict[str, str], code: Dict[str, str], requirement: str,
                 pytest_output: str, attempt: int, max_iter: int, model, seed, log_path) -> Dict[str, str]:
    """測試員檢查自己寫的測試；回傳修正後的測試檔（只限本步驟的測試檔），測試都正確時回傳 {}。"""
    messages = build_test_review_messages(step, tests, code, requirement, pytest_output, attempt, max_iter)
    text = call(model, messages, seed=seed, log_path=log_path, step=f"step{step.id}_testfix", role=step.role)
    parsed = parse_files(text)
    allowed = {_basename(o) for o in step.output if is_test_file(_basename(o))}
    if list(parsed) == ["main.py"] and len(allowed) == 1:
        # 沒寫 ### FILE: 標頭時 parse_files 會把第一個 code block 當 main.py；只有內容像測試才當成測試檔
        if "def test_" not in parsed["main.py"]:
            return {}
        parsed = {next(iter(allowed)): parsed["main.py"]}
    return {_basename(k): v for k, v in parsed.items() if _basename(k) in allowed}
