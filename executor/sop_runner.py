"""SOP 執行器與修正迴圈。

依 SOP 步驟順序呼叫角色代理，輸出依副檔名寫入 workdir 的 docs/、tests/、code/；
遇到測試步驟後跑 smoke_run + run_pytest，失敗就把錯誤與目前程式交給 on_test_fail 指向的角色修正，
每個測試步驟最多修正 MAX_ITER 次。
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Dict, List, Optional

from agents import role_agent
from common.config import MAX_ITER
from common.sop_schema import SOP, Step, is_code_file, is_test_file
from executor import deadline, sandbox

log = logging.getLogger(__name__)

FEEDBACK_OUTPUT_CHARS = 2500
MISSING_PLACEHOLDER = "（此檔案不存在：前面的步驟沒有成功產出）"


def subdir_for(name: str) -> str:
    """*.md → docs/，test_*.py → tests/，其他 → code/。"""
    base = Path(name.replace("\\", "/")).name
    if base.endswith(".md"):
        return "docs"
    if is_test_file(base):
        return "tests"
    return "code"


def _path_for(workdir: Path, name: str) -> Path:
    base = Path(name.replace("\\", "/")).name   # 一律攤平成檔名，不允許寫到 workdir 外
    return workdir / subdir_for(base) / base


def _write_outputs(workdir: Path, files: Dict[str, str]) -> None:
    for name, content in files.items():
        p = _path_for(workdir, name)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")


def _collect_inputs(workdir: Path, step: Step) -> Dict[str, str]:
    inputs: Dict[str, str] = {}
    for name in step.input:
        if name == "requirement":
            continue  # 需求全文另外傳給角色代理
        p = _path_for(workdir, name)
        inputs[name] = p.read_text(encoding="utf-8") if p.exists() else MISSING_PLACEHOLDER
    return inputs


def _read_dir(d: Path, pattern: str = "*.py") -> Dict[str, str]:
    if not d.is_dir():
        return {}
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(d.glob(pattern)) if p.is_file()}


def _fix_target(sop: SOP, test_step: Step) -> Optional[Step]:
    """on_test_fail: N 指向的步驟；沒寫就用測試步驟之前最後一個產出程式的步驟。"""
    by_id = {s.id: s for s in sop.steps}
    if test_step.next and test_step.next.strip().lower().startswith("on_test_fail"):
        ids = [int(x) for x in re.findall(r"-?\d+", test_step.next)]
        if ids and ids[0] in by_id:
            return by_id[ids[0]]
    idx = sop.steps.index(test_step)
    for s in reversed(sop.steps[:idx]):
        if any(is_code_file(o) for o in s.output):
            return s
    for s in reversed(sop.steps):
        if any(is_code_file(o) for o in s.output):
            return s
    return None


def _build_feedback(workdir: Path, smoke_ok: bool, smoke_err: str, result: dict, attempt: int) -> str:
    # 標上第幾次修正：即使程式沒變，每次修正也是不同的請求，不會吃到上一次的快取
    parts: List[str] = [f"這是第 {attempt} 次修正（最多 {MAX_ITER} 次）。"]
    if not smoke_ok:
        parts.append(f"### `python -c \"import main\"` 失敗\n```\n{smoke_err.strip()}\n```")
    out = result["output"].strip()
    if len(out) > FEEDBACK_OUTPUT_CHARS:   # 主模型單次輸入有上限，只留最後一段（失敗摘要在最後）
        out = "...(前略)...\n" + out[-FEEDBACK_OUTPUT_CHARS:]
    parts.append(f"### pytest 結果：通過 {result['passed']} / {result['total']}\n```\n{out}\n```")
    for name, content in _read_dir(workdir / "code").items():
        parts.append(f"### 目前程式碼：{name}\n```python\n{content.rstrip()}\n```")
    # 不附整份測試檔（主模型單次輸入有上限）；失敗的斷言與行號已在 pytest 輸出中
    return "\n\n".join(parts)


def _run_tests(workdir: Path):
    smoke_ok, smoke_err = sandbox.smoke_run(workdir / "code")
    result = sandbox.run_pytest(workdir / "code", workdir / "tests")
    ok = smoke_ok and result["total"] > 0 and result["passed"] == result["total"]
    return ok, smoke_ok, smoke_err, result


def execute_sop(sop, requirement, workdir, model, seed, log_path) -> dict:
    sop = sop if isinstance(sop, SOP) else SOP.model_validate(sop)
    workdir = Path(workdir)
    for d in ("docs", "tests", "code"):
        (workdir / d).mkdir(parents=True, exist_ok=True)

    iterations = 0
    last_result: Optional[dict] = None
    dirty = True   # 上次跑測試之後是否又有步驟改了檔案

    for step in sop.steps:
        deadline.check()
        files = role_agent.run_role(step, _collect_inputs(workdir, step), requirement, model, seed, log_path)
        missing = [o for o in step.output if o not in files]
        if missing:
            log.warning("步驟 %s（%s）缺少輸出：%s", step.id, step.role, missing)
        _write_outputs(workdir, files)
        dirty = True

        if not any(is_test_file(o) for o in step.output):
            continue

        # 測試步驟之後：跑測試，失敗就交給 on_test_fail 指向的角色修正，最多 MAX_ITER 次
        target = _fix_target(sop, step)
        fixes = 0
        while True:
            ok, smoke_ok, smoke_err, last_result = _run_tests(workdir)
            dirty = False
            log.info("步驟 %s 測試：smoke=%s 通過 %s/%s（已修正 %s 次）",
                     step.id, smoke_ok, last_result["passed"], last_result["total"], fixes)
            if ok or target is None or fixes >= MAX_ITER:
                break
            deadline.check()
            fixes += 1
            iterations += 1
            feedback = _build_feedback(workdir, smoke_ok, smoke_err, last_result, fixes)
            fixed = role_agent.run_role(target, _collect_inputs(workdir, target), requirement,
                                        model, seed, log_path, feedback=feedback)
            _write_outputs(workdir, fixed)

    if dirty or last_result is None:
        _, _, _, last_result = _run_tests(workdir)

    return {
        "iterations": iterations,
        "self_tests_passed": last_result["passed"],
        "self_tests_total": last_result["total"],
    }
