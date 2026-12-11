"""隱藏驗收測試（步驟 B6.1）。

把一個 run 的 `code/` 複製到臨時目錄，再放進題目的 `acceptance/test_*.py` 執行 pytest。
驗收測試屬於題目、不屬於 run：生成系統在產生程式時讀不到它（README 2.2），
所以這裡算出來的通過率是三組程式品質的主要指標。

執行一律透過 A 的 `executor.sandbox`（README 第 5 節第 9 點）：在臨時副本中跑、
`stdin=DEVNULL`、有 timeout、env 固定 UTF-8（Windows 的 cp950 問題，第 7 點），
並移除名稱含 API_KEY／TOKEN／SECRET／PASSWORD 的環境變數。
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from executor.sandbox import run_pytest, smoke_run

_TEST_DEF_RE = re.compile(r"^\s*def (test_\w+)", re.MULTILINE)


def declared_test_count(acc_dir: Path) -> int:
    """驗收測試檔裡 `def test_` 的數量。

    pytest 在收集階段就失敗時（例如 `from main import X` 的 X 不存在），junit 只會記
    1 個 error，總數變成 1，加總 passed/total 時會低估分母。這時改用這個數量當分母：
    收集失敗代表一題都沒過，pass_rate 仍是 0，但分母與其他 run 一致。
    （parametrize 展開後的實際項數可能更多，所以這是下限。）
    """
    n = 0
    for f in sorted(acc_dir.glob("test_*.py")):
        try:
            n += len(_TEST_DEF_RE.findall(f.read_text(encoding="utf-8")))
        except OSError:
            pass
    return n


def run_acceptance(run_dir, task_dir) -> dict[str, Any]:
    """對一個 run 跑題目的隱藏驗收測試。

    參數
        run_dir  : runs/{task_id}/{group}/{seed}/，需含 code/main.py
        task_dir : tasks/{task_id}/，需含 acceptance/test_*.py

    回傳 {passed, total, pass_rate, smoke_ok, collect_error, error}
        passed        通過的測試數
        total         收集到的測試數（不含 skipped）；收集階段失敗時改用檔案裡
                      `def test_` 的數量，分母才與其他 run 一致
        pass_rate     passed / total；total 為 0 時為 0.0
        smoke_ok      `python -c "import main"` 是否成功
        collect_error pytest 在收集階段就失敗（通常是介面規格的函式沒有在 main.py 提供）
        error         無法評估、smoke 失敗或收集失敗時的訊息，正常為 None
    """
    run_dir, task_dir = Path(run_dir), Path(task_dir)
    code_dir = run_dir / "code"
    acc_dir = task_dir / "acceptance"

    empty = {"passed": 0, "total": 0, "pass_rate": 0.0, "smoke_ok": False,
             "collect_error": False, "error": None}

    if not code_dir.is_dir():
        return {**empty, "error": f"找不到 {code_dir}"}
    if not (code_dir / "main.py").exists():
        return {**empty, "error": "找不到入口檔 code/main.py"}
    if not acc_dir.is_dir() or not any(acc_dir.glob("test_*.py")):
        return {**empty, "error": f"找不到驗收測試 {acc_dir}/test_*.py"}

    smoke_ok, smoke_out = smoke_run(code_dir)
    if not smoke_ok:
        # 連 import 都失敗就不必跑 pytest（可執行性 = 1）
        return {"passed": 0, "total": 0, "pass_rate": 0.0, "smoke_ok": False,
                "collect_error": False, "error": f"smoke 失敗：{smoke_out}".strip()}

    res = run_pytest(code_dir, acc_dir)
    passed, total = int(res["passed"]), int(res["total"])
    output = res.get("output", "") or ""
    declared = declared_test_count(acc_dir)

    # 收集階段失敗：junit 只記 1 個 error，實際一題都沒跑到
    collect_error = ("error during collection" in output
                     or "errors during collection" in output
                     or "ERROR collecting" in output)
    if collect_error or (total == 0 and passed == 0):
        reason = output.strip()[-800:] or "pytest 沒有產生可解析的結果"
        return {"passed": 0, "total": declared or total, "pass_rate": 0.0, "smoke_ok": True,
                "collect_error": True,
                "error": f"驗收測試收集失敗（介面規格的名稱可能沒有在 main.py 提供）：{reason}"}

    return {"passed": passed, "total": total, "pass_rate": passed / total,
            "smoke_ok": True, "collect_error": False, "error": None}
