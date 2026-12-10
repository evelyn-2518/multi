# Calculation Assistant

An intuitive software application that assists users in performing various calculations quickly and accurately. It supports basic arithmetic operations as well as more advanced functions like square root, exponentiation, and percentage calculation.

（中文）一個直覺的軟體，協助使用者快速且準確地完成各種計算。支援基本四則運算，以及平方根、次方與百分比計算等進階功能。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- `def calculate(op: str, a: float, b: float | None = None) -> float`
  - 依 `op` 計算並回傳 `float`：
    - `"add"`：a + b；`"sub"`：a − b；`"mul"`：a × b；`"div"`：a ÷ b
    - `"pow"`：a 的 b 次方
    - `"sqrt"`：a 的平方根（只用 a，b 省略）
    - `"percent"`：a% × b，即 b 的 a 百分比（例：`calculate("percent", 15, 200)` 回傳 `30.0`）
  - `op` 不是上列之一、二元運算缺少 `b`、`"sqrt"` 的 a 為負數時，拋出 `ValueError`。
  - `"div"` 的 b 為 0 時拋出 `ZeroDivisionError`。
- CLI：`python main.py <op> <a> [b]`，例如 `python main.py pow 2 10`：在標準輸出印出結果並以代碼 0 結束；參數不合法或計算錯誤時在標準錯誤輸出印出錯誤訊息並以非 0 代碼結束。
