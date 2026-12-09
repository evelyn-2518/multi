"""SOP 資料結構與驗證（pydantic v2）。"""
from __future__ import annotations

import re
from typing import List, Optional

from pydantic import BaseModel, ValidationError


class Step(BaseModel):
    id: int
    role: str
    instruction: str
    input: List[str]        # 檔名，或特殊值 "requirement"
    output: List[str]       # 檔名：*.md → docs/，test_*.py → tests/，其他 → code/
    acceptance: str
    next: Optional[str] = None  # 例："on_test_fail: 4"


class SOP(BaseModel):
    project: str
    steps: List[Step]


def _basename(name: str) -> str:
    return name.replace("\\", "/").rsplit("/", 1)[-1]


def is_test_file(name: str) -> bool:
    b = _basename(name)
    return b.startswith("test_") and b.endswith(".py")


def is_code_file(name: str) -> bool:
    return name.endswith(".py") and not is_test_file(name)


def validate_sop(sop: dict) -> list[str]:
    """回傳錯誤訊息；空 list 代表通過。"""
    try:
        model = SOP.model_validate(sop)
    except ValidationError as e:
        return [f"結構錯誤：{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]

    errors: List[str] = []
    if not model.steps:
        return ["steps 不可為空"]

    ids = [s.id for s in model.steps]
    seen = set()
    for i in ids:
        if i in seen:
            errors.append(f"step id 重複：{i}")
        seen.add(i)

    produced: set = set()
    for s in model.steps:
        for inp in s.input:
            if inp != "requirement" and inp not in produced:
                errors.append(f"步驟 {s.id} 的 input {inp!r} 不是 \"requirement\"，也不是更前面步驟的 output")
        if not s.output:
            errors.append(f"步驟 {s.id} 沒有 output")
        produced.update(s.output)

        if s.next is not None and s.next.strip():
            targets = [int(x) for x in re.findall(r"-?\d+", s.next)]
            if not targets:
                errors.append(f"步驟 {s.id} 的 next {s.next!r} 沒有指向任何步驟 id（格式例：\"on_test_fail: 4\"）")
            for t in targets:
                if t not in seen:
                    errors.append(f"步驟 {s.id} 的 next 指向不存在的步驟 id：{t}")

    if not any(is_code_file(o) for s in model.steps for o in s.output):
        errors.append("至少要有一個步驟的 output 含程式檔（.py，且不是 test_*.py）")
    if not any(is_test_file(o) for s in model.steps for o in s.output):
        errors.append("至少要有一個步驟的 output 含測試檔（test_*.py），否則修正迴圈沒有測試可跑")
    return errors


def sop_to_markdown(sop: SOP) -> str:
    if isinstance(sop, dict):
        sop = SOP.model_validate(sop)
    lines = [f"# SOP：{sop.project}", "", f"共 {len(sop.steps)} 個步驟。", ""]
    lines += ["| # | 角色 | 輸入 | 輸出 | next |", "| --- | --- | --- | --- | --- |"]
    for s in sop.steps:
        lines.append(f"| {s.id} | {s.role} | {', '.join(s.input)} | {', '.join(s.output)} | {s.next or ''} |")
    lines.append("")
    for s in sop.steps:
        lines += [
            f"## 步驟 {s.id}：{s.role}",
            "",
            f"- **指示**：{s.instruction}",
            f"- **輸入**：{', '.join(s.input) or '（無）'}",
            f"- **輸出**：{', '.join(s.output) or '（無）'}",
            f"- **驗收標準**：{s.acceptance}",
        ]
        if s.next:
            lines.append(f"- **next**：{s.next}")
        lines.append("")
    return "\n".join(lines)
