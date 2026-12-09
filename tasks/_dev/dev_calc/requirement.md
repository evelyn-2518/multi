# Command-line Calculator

Build a command-line calculator that evaluates arithmetic expressions typed by the user. It supports addition, subtraction, multiplication and division, parentheses, decimal numbers and negative numbers, and follows the usual operator precedence. Invalid input must produce a clear error message instead of crashing.

（中文）命令列四則運算計算機：計算使用者輸入的算式，支援加減乘除、括號、小數與負數，遵守一般運算優先順序；輸入不合法時要顯示清楚的錯誤訊息而不是當掉。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- `def evaluate(expr: str) -> float`
  - 回傳算式的計算結果（`float`）。
  - 支援 `+ - * /`、括號 `( )`、小數（如 `2.5`）、一元負號（如 `-3`、`-(1+2)`），數字與運算子之間可有任意空白。
  - 優先順序：括號 > 一元負號 > `* /` > `+ -`；同級由左至右。
  - 除以零時拋出 `ZeroDivisionError`。
  - 空字串、括號不成對、未知字元或其他不合法算式拋出 `ValueError`；不可執行算式以外的任何 Python 程式碼。
- CLI：`python main.py "<expr>"` 在標準輸出印出結果並以代碼 0 結束；算式不合法或除以零時在標準錯誤輸出印出錯誤訊息並以非 0 代碼結束。
