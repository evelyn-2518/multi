"""SOP 執行器與修正迴圈。

依 SOP 步驟順序呼叫角色代理，輸出依副檔名寫入 workdir 的 docs/、tests/、code/；
遇到測試步驟後跑 smoke_run + run_pytest；失敗時每一輪修正：
  1. 先讓測試員檢查自己寫的測試，修正測試本身的錯誤（不可減少測試函式數量）；
  2. 若仍失敗，把錯誤與目前程式交給 on_test_fail 指向的角色修正程式。
每個測試步驟最多修正 MAX_ITER 輪（iterations 以輪計）。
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


_TEST_FUNC_RE = re.compile(r"^\s*(?:async\s+)?def\s+test_\w*\s*\(", re.MULTILINE)


def _trim_output(output: str) -> str:
    out = output.strip()
    if len(out) > FEEDBACK_OUTPUT_CHARS:   # 主模型單次輸入有上限，只留最後一段（失敗摘要在最後）
        out = "...(前略)...\n" + out[-FEEDBACK_OUTPUT_CHARS:]
    return out


def count_test_functions(src: str) -> int:
    """不重複的測試函式名稱數（同名函式重複定義時 pytest 只會收集最後一個）。"""
    return len({m.group(0).split("def", 1)[1].split("(")[0].strip() for m in _TEST_FUNC_RE.finditer(src)})


def accept_test_fixes(old: Dict[str, str], new: Dict[str, str]) -> Dict[str, str]:
    """只收下「有改動、語法正確、測試函式數量沒有減少」的測試檔，防止測試員刪測試來湊通過。"""
    accepted: Dict[str, str] = {}
    for name, content in new.items():
        before = old.get(name, "")
        if content.strip() == before.strip():
            continue
        try:
            compile(content, name, "exec")
        except SyntaxError as e:
            log.warning("測試員修正的 %s 有語法錯誤，不採用：%s", name, e)
            continue
        if count_test_functions(content) < count_test_functions(before):
            log.warning("測試員修正的 %s 測試函式數量減少（%s → %s），不採用",
                        name, count_test_functions(before), count_test_functions(content))
            continue
        accepted[name] = content
    return accepted


def _step_tests(workdir: Path, step: Step) -> Dict[str, str]:
    tests: Dict[str, str] = {}
    for o in step.output:
        if is_test_file(Path(o).name):
            p = _path_for(workdir, o)
            if p.exists():
                tests[p.name] = p.read_text(encoding="utf-8")
    return tests


def _build_feedback(workdir: Path, smoke_ok: bool, smoke_err: str, result: dict, attempt: int) -> str:
    # 標上第幾次修正：即使程式沒變，每次修正也是不同的請求，不會吃到上一次的快取
    parts: List[str] = [f"這是第 {attempt} 次修正（最多 {MAX_ITER} 次）。"]
    if not smoke_ok:
        parts.append(f"### `python -c \"import main\"` 失敗\n```\n{smoke_err.strip()}\n```")
    out = _trim_output(result["output"])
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

            # 1) 測試員先檢查自己的測試（import main 失敗時一定是程式的問題，略過）
            tests = _step_tests(workdir, step)
            if smoke_ok and tests:
                proposed = role_agent.review_tests(step, tests, _read_dir(workdir / "code"), requirement,
                                                   _trim_output(last_result["output"]), fixes, MAX_ITER,
                                                   model, seed, log_path)
                accepted = accept_test_fixes(tests, proposed)
                if accepted:
                    _write_outputs(workdir, accepted)
                    new = _run_tests(workdir)
                    log.info("步驟 %s 測試員修正測試後：通過 %s/%s", step.id, new[3]["passed"], new[3]["total"])
                    if new[3]["total"] < last_result["total"]:
                        # pytest 實際收集到的測試變少（例如參數化案例被刪）：視為刪測試，還原
                        log.warning("步驟 %s 測試員修正後測試數減少（%s → %s），還原測試檔",
                                    step.id, last_result["total"], new[3]["total"])
                        _write_outputs(workdir, {n: tests[n] for n in accepted})
                    else:
                        ok, smoke_ok, smoke_err, last_result = new
                        if ok:
                            break
                deadline.check()

            # 2) 仍失敗：交給 on_test_fail 指向的角色修正程式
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
