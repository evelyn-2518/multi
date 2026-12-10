# 實作任務拆分：Calculation Assistant

## 任務 1: 實作核心函式 `calculate`
**目標**：在 `main.py` 中實作 `calculate(op, a, b)` 函式，涵蓋所有運算與錯誤處理。
**完成條件**：
1. 支援 `add`, `sub`, `mul`, `div`, `pow`, `sqrt`, `percent`。
2. `percent` 邏輯為 `b * (a / 100)`。
3. `sqrt` 僅使用 `a`，若 `a < 0` 拋出 `ValueError`。
4. 二元運算若 `b is None` 拋出 `ValueError`。
5. `div` 若 `b == 0` 拋出 `ZeroDivisionError`。
6. 未知 `op` 拋出 `ValueError`。
7. 回傳值均為 `float`。

## 任務 2: 實作 CLI 入口 `main`
**目標**：在 `main.py` 中實作 `main()` 函式與 `if __name__ == "__main__"` 區塊。
**完成條件**：
1. 從 `sys.argv` 解析參數 `<op> <a> [b]`。
2. 參數數量不足或 `a`/`b` 無法轉為 `float` 時，輸出錯誤至 `stderr` 並 `sys.exit(1)`。
3. 成功計算時，將結果輸出至 `stdout` 並 `sys.exit(0)`。
4. 捕捉 `ValueError` 與 `ZeroDivisionError`，輸出錯誤訊息至 `stderr` 並 `sys.exit(1)`。
5. 僅使用標準函式庫 (`sys`, `math`)。

## 任務 3: 撰寫測試 `test_main.py`
**目標**：驗證介面規格與錯誤處理。
**完成條件**：
1. 測試所有 7 種 `op` 的正常回傳值。
2. 測試 `percent` 特定案例 (`calculate("percent", 15, 200) == 30.0`)。
3. 測試 `sqrt` 負數拋出 `ValueError`。
4. 測試二元運算缺少 `b` 拋出 `ValueError`。
5. 測試 `div` 除以零拋出 `ZeroDivisionError`。
6. 測試未知 `op` 拋出 `ValueError`。
7. 測試 CLI 成功情境 (stdout 有輸出, exit code 0)。
8. 測試 CLI 失敗情境 (stderr 有輸出, exit code 非 0)。
