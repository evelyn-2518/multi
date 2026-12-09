"""通用角色代理：依 SOP 的一個步驟扮演該角色，產出該步驟的 output 檔。"""
from __future__ import annotations

from typing import Dict, List, Optional

from common.llm import call
from common.parse import parse_files
from common.sop_schema import Step, is_code_file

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
