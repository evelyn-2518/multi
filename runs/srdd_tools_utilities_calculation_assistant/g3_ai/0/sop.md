# SOP：Calculation Assistant

共 3 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 工程師 | requirement, requirements_analysis.md | main.py |  |
| 3 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：整理 calculate 函式的 op 對照表（add/sub/mul/div/pow/sqrt/percent），並逐條列出例外規則：未知 op、二元運算缺 b、sqrt 負數要 ValueError，div b=0 要 ZeroDivisionError；同時整理 CLI 參數與成功/失敗的輸出與結束代碼。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：op 對照表完整、例外規則與介面規格逐字一致、CLI 行為明確。

## 步驟 2：工程師

- **指示**：實作 main.py：提供 calculate(op, a, b=None) 並嚴格遵守介面規格中的回傳型別與例外；CLI 用 sys.argv 解析 `python main.py <op> <a> [b]`，成功印出 float 結果並以 0 結束，參數或計算錯誤印出訊息到 stderr 並以非 0 結束；只用標準函式庫。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：main.py
- **驗收標準**：函式簽名與回傳值符合規格；各例外類型正確；import main 不會執行 CLI。

## 步驟 3：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 calculate 的所有 op 正常值（含 percent 15,200 → 30.0）、未知 op、二元運算缺 b、sqrt 負數、div b=0，並用 subprocess 測試 CLI 成功與失敗時的 stdout/stderr 與回傳代碼。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個 op 與例外；CLI 測試涵蓋成功與至少一種失敗；全部通過。
- **next**：on_test_fail: 2
