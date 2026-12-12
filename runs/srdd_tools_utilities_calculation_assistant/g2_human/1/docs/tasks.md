# 實作任務清單

## 任務 1：實作核心計算函式 `calculate`
- **檔案**: `main.py`
- **描述**: 定義 `VALID_OPS` 與 `BINARY_OPS` 集合。實作 `calculate(op, a, b)` 函式，處理所有運算邏輯與例外檢查。
- **完成條件**:
  - `add`, `sub`, `mul`, `div`, `pow`, `percent` 回傳正確 `float` 結果。
  - `sqrt` 僅使用 `a`，回傳正確結果。
  - 無效 `op` 拋出 `ValueError`。
  - 二元運算缺少 `b` 拋出 `ValueError`。
  - `sqrt` 負數拋出 `ValueError`。
  - `div` 除以 0 拋出 `ZeroDivisionError`。

## 任務 2：實作 CLI 入口邏輯
- **檔案**: `main.py`
- **描述**: 實作 `main()` 函式與 `if __name__ == "__main__"` 區塊。解析 `sys.argv`，轉換類型，呼叫 `calculate`，並處理輸出與結束代碼。
- **完成條件**:
  - 成功執行時，結果印出至 `stdout`，結束代碼為 0。
  - 參數數量錯誤或類型轉換失敗（如非數字），錯誤訊息印出至 `stderr`，結束代碼非 0。
  - 計算拋出 `ValueError` 或 `ZeroDivisionError` 時，錯誤訊息印出至 `stderr`，結束代碼非 0。

## 任務 3：撰寫單元測試
- **檔案**: `test_main.py`
- **描述**: 使用 `unittest` 標準函式庫測試 `calculate` 函式與 CLI 行為（透過 `subprocess` 或直接呼叫 `main` 模擬）。
- **完成條件**:
  - 測試所有運算子正常路徑。
  - 測試所有例外路徑（無效 op、缺參、負數根、除零）。
  - 測試 CLI 成功與失敗情境的輸出與退出碼。
  - 測試全部通過。
