# Calculation Assistant 設計文件

## 1. 檔案結構
- `main.py`: 入口檔，包含 `calculate` 函式與 CLI 執行邏輯。

## 2. 資料結構
- 無複雜資料結構，僅使用基本型別 (`str`, `float`)。
- 運算子集合 `VALID_OPS = {"add", "sub", "mul", "div", "pow", "sqrt", "percent"}`。
- 二元運算集合 `BINARY_OPS = {"add", "sub", "mul", "div", "pow", "percent"}`。

## 3. 資料庫／儲存設計
- **無外部儲存**。
- **讀寫時機**: 無。
- **檔案不存在處理**: 不適用。

## 4. 函式清單

### `calculate(op: str, a: float, b: float | None = None) -> float`
- **參數**:
  - `op`: 運算子字串。
  - `a`: 第一個操作數。
  - `b`: 第二個操作數（可選）。
- **回傳值**: 計算結果 (`float`)。
- **例外**:
  - `ValueError`: 
    - `op` 不在 `VALID_OPS` 中。
    - `op` 在 `BINARY_OPS` 中但 `b` 為 `None`。
    - `op == "sqrt"` 且 `a < 0`。
  - `ZeroDivisionError`:
    - `op == "div"` 且 `b == 0`。

### `main() -> None` (CLI 入口)
- **參數**: 無（從 `sys.argv` 讀取）。
- **回傳值**: 無。
- **邏輯**:
  1. 解析 `sys.argv` 獲取 `op`, `a`, `b`。
  2. 將 `a`, `b` 轉為 `float`。
  3. 呼叫 `calculate`。
  4. 成功：`print(result)`，`sys.exit(0)`。
  5. 失敗：`print(error_msg, file=sys.stderr)`，`sys.exit(1)`。
- **例外處理**:
  - 捕獲 `ValueError`, `ZeroDivisionError`, `SystemExit` (由 `float()` 轉換失敗引發的 `ValueError`)。
