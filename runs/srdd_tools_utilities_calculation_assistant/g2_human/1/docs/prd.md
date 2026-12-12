# PRD: Calculation Assistant

## 1. 使用者故事 (User Stories)
- **US-01**: 作為使用者，我希望輸入兩個數字進行加減乘除，以便快速獲得結果。
- **US-02**: 作為使用者，我希望計算數字的平方根，以便處理進階數學需求。
- **US-03**: 作為使用者，我希望計算數字的次方，以便處理指數運算。
- **US-04**: 作為使用者，我希望計算某個數字的百分比，以便進行財務或統計計算。
- **US-05**: 作為使用者，當輸入非法運算子、缺少參數或除以零時，我希望看到明確的錯誤訊息，以便糾正輸入。

## 2. 功能清單 (Feature List)

### F-01: 核心計算函式 `calculate`
- **對應故事**: US-01, US-02, US-03, US-04
- **描述**: 實作 `def calculate(op: str, a: float, b: float | None = None) -> float`。
- **邏輯**:
  - `"add"`: 回傳 `a + b`
  - `"sub"`: 回傳 `a - b`
  - `"mul"`: 回傳 `a * b`
  - `"div"`: 回傳 `a / b`
  - `"pow"`: 回傳 `a ** b`
  - `"sqrt"`: 回傳 `a ** 0.5` (僅用 a)
  - `"percent"`: 回傳 `(a / 100) * b`
- **邊界與錯誤**:
  - 若 `op` 不在上述列表中：拋出 `ValueError`。
  - 若 `op` 為二元運算 (`add, sub, mul, div, pow, percent`) 但 `b` 為 `None`：拋出 `ValueError`。
  - 若 `op` 為 `"sqrt"` 且 `a < 0`：拋出 `ValueError`。
  - 若 `op` 為 `"div"` 且 `b == 0`：拋出 `ZeroDivisionError`。

### F-02: CLI 介面
- **對應故事**: US-05 (及所有計算故事的使用入口)
- **描述**: 入口檔 `main.py` 解析命令行參數並呼叫 `calculate`。
- **參數**: `<op> <a> [b]`
- **行為**:
  - 成功：將結果印出至標準輸出 (stdout)，結束代碼 0。
  - 失敗：將錯誤訊息印出至標準錯誤 (stderr)，結束代碼非 0 (例如 1)。

## 3. 介面規格摘錄 (Interface Spec)

### 入口檔
- `main.py`

### 函式簽名
- `def calculate(op: str, a: float, b: float | None = None) -> float`

### 參數與回傳值
- **op**: 運算子字串 (`"add"`, `"sub"`, `"mul"`, `"div"`, `"pow"`, `"sqrt"`, `"percent"`)。
- **a**: 浮點數。
- **b**: 可選浮點數，預設 `None`。
- **回傳**: `float` 計算結果。

### 例外處理 (Exceptions)
- `ValueError`:
  - `op` 无效。
  - 二元運算缺少 `b`。
  - `"sqrt"` 的 `a` 為負數。
- `ZeroDivisionError`:
  - `"div"` 的 `b` 為 0。

### CLI 參數
- `python main.py <op> <a> [b]`
- **成功**: stdout 印出結果，exit code 0。
- **錯誤**: stderr 印出訊息，exit code != 0。

### 資料檔
- 無外部資料檔。
