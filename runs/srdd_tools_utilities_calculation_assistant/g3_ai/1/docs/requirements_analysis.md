# 需求分析：Calculation Assistant

## 1. 核心函式 `calculate(op, a, b)` 行為規格

| op | 運算式 | 參數要求 | 例外處理 (Exception) |
| :--- | :--- | :--- | :--- |
| `add` | `a + b` | `b` 必填 | 缺 `b` → `ValueError` |
| `sub` | `a - b` | `b` 必填 | 缺 `b` → `ValueError` |
| `mul` | `a * b` | `b` 必填 | 缺 `b` → `ValueError` |
| `div` | `a / b` | `b` 必填 | 缺 `b` → `ValueError`<br>`b == 0` → `ZeroDivisionError` |
| `pow` | `a ** b` | `b` 必填 | 缺 `b` → `ValueError` |
| `sqrt` | `a ** 0.5` | `b` 省略/忽略 | `a < 0` → `ValueError` |
| `percent`| `(a / 100) * b` | `b` 必填 | 缺 `b` → `ValueError` |

*   **通用例外**：`op` 不在上述列表中 → `ValueError`。
*   **回傳值**：成功時一律回傳 `float`。

## 2. CLI (`main.py`) 行為規格

*   **用法**：`python main.py <op> <a> [b]`
*   **輸入解析**：
    *   `op`: 字串。
    *   `a`: 轉換為 `float`。
    *   `b`: 若提供則轉換為 `float`，否則為 `None`。
*   **成功情境 (Exit Code 0)**：
    *   參數合法且計算無誤。
    *   **輸出**：將結果印出至 `stdout`。
*   **失敗情境 (Exit Code != 0)**：
    *   參數數量錯誤（如二元運算少 `b`）。
    *   參數無法轉換為 `float`。
    *   觸發 `ValueError` 或 `ZeroDivisionError`。
    *   **輸出**：將錯誤訊息印出至 `stderr`。

## 3. 驗收重點
1.  `sqrt` 負數輸入必須明確拋出 `ValueError`。
2.  `div` 除零必須明確拋出 `ZeroDivisionError`。
3.  CLI 必須正確區分 `stdout` (結果) 與 `stderr` (錯誤)。
4.  僅使用 Python 標準函式庫 (`math`, `sys`, `argparse` 或手動解析)。
