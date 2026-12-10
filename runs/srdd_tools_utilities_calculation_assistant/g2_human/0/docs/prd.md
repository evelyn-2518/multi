# PRD: Calculation Assistant

## 1. 使用者故事 (User Stories)
1. **US-01 基本四則運算**: 作為使用者，我希望能執行加、減、乘、除，以便快速完成日常計算。
2. **US-02 進階計算**: 作為使用者，我希望能計算次方與平方根，以便處理數學問題。
3. **US-03 百分比計算**: 作為使用者，我希望能計算某數值的百分比，以便進行商業或統計分析。
4. **US-04 錯誤處理**: 作為使用者，當輸入錯誤（如除以零、負數開根號、參數缺失）時，我希望能收到明確的錯誤訊息，以便糾正輸入。
5. **US-05 CLI 介面**: 作為使用者，我希望能透過命令列執行計算並獲得結果，以便整合進腳本或快速操作。

## 2. 功能清單 (Functionality)

### F1: 核心計算函式 `calculate`
- **輸入**: `op` (str), `a` (float), `b` (float | None)
- **邏輯**:
  - `add`: a + b
  - `sub`: a - b
  - `mul`: a * b
  - `div`: a / b
  - `pow`: a ** b
  - `sqrt`: math.sqrt(a)
  - `percent`: (a / 100) * b
- **邊界與錯誤**:
  - `op` 非定義值 → `ValueError`
  - 二元運算 (`add, sub, mul, div, pow, percent`) 缺少 `b` → `ValueError`
  - `sqrt` 的 `a` < 0 → `ValueError`
  - `div` 的 `b` == 0 → `ZeroDivisionError`

### F2: 命令列介面 (CLI)
- **指令格式**: `python main.py <op> <a> [b]`
- **成功**: 標準輸出 (stdout) 印出結果，結束代碼 0。
- **失敗**: 標準錯誤 (stderr) 印出錯誤訊息，結束代碼非 0 (建議 1)。
- **參數解析**: 需將字串轉換為 float，處理參數數量不足或類型錯誤。

## 3. 介面規格摘錄 (Interface Spec)

| 項目 | 規格 |
| :--- | :--- |
| **入口檔** | `main.py` |
| **函式簽名** | `def calculate(op: str, a: float, b: float \| None = None) -> float` |
| **回傳值** | `float` (計算結果) |
| **例外** | `ValueError` (無效 op, 缺少 b, sqrt 負數), `ZeroDivisionError` (div b=0) |
| **CLI 參數** | `<op>`, `<a>`, `[b]` (b 為可選) |
| **資料檔名稱** | 無 (純邏輯，無外部資料檔) |
| **運算符號映射** | `"add"`, `"sub"`, `"mul"`, `"div"`, `"pow"`, `"sqrt"`, `"percent"` |
| **特殊邏輯** | `percent`: 回傳 `b * (a / 100)` |

## 4. 驗收標準
- [ ] `calculate` 函式對所有定義的 op 回傳正確 float 值。
- [ ] `calculate` 在錯誤條件下拋出指定的 Exception。
- [ ] CLI 能正確解析參數並輸出結果。
- [ ] CLI 在錯誤時輸出到 stderr 且 exit code != 0。
- [ ] 僅使用 Python 標準函式庫 (math, sys)。
