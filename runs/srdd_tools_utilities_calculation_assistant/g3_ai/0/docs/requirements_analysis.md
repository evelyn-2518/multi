# 需求分析：Calculation Assistant

## 1. 核心函式介面
- **簽名**：`def calculate(op: str, a: float, b: float | None = None) -> float`
- **標準函式庫**：僅使用 `math`、`sys`、`argparse`。

## 2. `op` 對照表
| op | 運算邏輯 | 參數需求 | 範例 |
| :--- | :--- | :--- | :--- |
| `add` | a + b | a, b | calculate("add", 1, 2) -> 3.0 |
| `sub` | a - b | a, b | calculate("sub", 5, 3) -> 2.0 |
| `mul` | a * b | a, b | calculate("mul", 2, 3) -> 6.0 |
| `div` | a / b | a, b | calculate("div", 6, 2) -> 3.0 |
| `pow` | a ** b | a, b | calculate("pow", 2, 10) -> 1024.0 |
| `sqrt` | math.sqrt(a) | a (b 忽略) | calculate("sqrt", 9) -> 3.0 |
| `percent`| b * (a / 100) | a, b | calculate("percent", 15, 200) -> 30.0 |

## 3. 例外規則（逐字一致）
1. **未知 op**：`op` 不是上列之一 → 拋出 `ValueError`。
2. **二元運算缺 b**：`op` 為二元運算（add/sub/mul/div/pow/percent）且 `b is None` → 拋出 `ValueError`。
3. **sqrt 負數**：`op == "sqrt"` 且 `a < 0` → 拋出 `ValueError`。
4. **div 零除**：`op == "div"` 且 `b == 0` → 拋出 `ZeroDivisionError`。

## 4. CLI 規格 (`main.py`)
- **指令格式**：`python main.py <op> <a> [b]`
- **成功行為**：
  - 計算成功 → 將結果（float）印出至 **標準輸出 (stdout)**。
  - 結束代碼：**0**。
- **失敗行為**：
  - 參數不合法（如缺少必要參數、非數字）或計算拋出例外。
  - 將錯誤訊息印出至 **標準錯誤 (stderr)**。
  - 結束代碼：**非 0** (建議 1)。

## 5. 驗收重點
- `calculate` 回傳值必須為 `float`。
- `percent` 邏輯為 `b * (a / 100)`，非 `a * b / 100`（雖結果相同，但語意為 b 的 a%）。
- `sqrt` 不需要 `b`，若傳入 `b` 應忽略。
- 所有例外訊息內容未指定，但型別必須正確。
