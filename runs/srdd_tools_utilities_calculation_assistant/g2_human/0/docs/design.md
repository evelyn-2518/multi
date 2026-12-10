# 設計文件: Calculation Assistant

## 1. 檔案結構
- `main.py`: 入口檔。包含核心函式 `calculate` 與 CLI 執行邏輯。

## 2. 資料結構
- 無複雜資料結構。僅使用 Python 內建類型 (`str`, `float`, `None`)。
- 運算子映射：使用 `set` 或 `dict` 定義合法 `op` 集合。

## 3. 資料庫／儲存設計
- **無外部儲存**：純計算邏輯，不讀寫檔案。
- **讀寫時機**：N/A。
- **檔案不存在處理**：N/A（無檔案依賴）。

## 4. 函式清單

### 1. `calculate`
- **簽名**: `def calculate(op: str, a: float, b: float | None = None) -> float`
- **參數**:
  - `op` (str): 運算指令。
  - `a` (float): 第一個操作數。
  - `b` (float | None): 第二個操作數（可選）。
- **回傳值**: `float` 計算結果。
- **例外**:
  - `ValueError`: 
    - `op` 不在 `{"add", "sub", "mul", "div", "pow", "sqrt", "percent"}`。
    - 二元運算 (`add`, `sub`, `mul`, `div`, `pow`, `percent`) 中 `b` 為 `None`。
    - `op == "sqrt"` 且 `a < 0`。
  - `ZeroDivisionError`: 
    - `op == "div"` 且 `b == 0`。

### 2. `main` (CLI 入口)
- **簽名**: `def main() -> None`
- **參數**: 無（從 `sys.argv` 讀取）。
- **回傳值**: `None`。
- **例外**: 內部處理，不向外拋出。
- **邏輯**:
  1. 解析 `sys.argv`。
  2. 驗證參數數量（至少 3 個：script, op, a）。
  3. 嘗試將 `a`, `b` 轉換為 `float`。
  4. 呼叫 `calculate`。
  5. 成功：`print` 結果至 stdout，`sys.exit(0)`。
  6. 失敗（`ValueError`, `ZeroDivisionError`, `ValueError` from float conversion）：`print` 錯誤至 stderr，`sys.exit(1)`。

## 5. 驗收標準對應
- `calculate` 覆蓋所有 op 與錯誤分支。
- CLI 正確處理參數解析與錯誤輸出。
- 僅使用 `math`, `sys` 標準函式庫。
