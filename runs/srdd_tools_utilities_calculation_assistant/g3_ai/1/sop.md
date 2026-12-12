# SOP：Calculation Assistant

共 3 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 工程師 | requirement, requirements_analysis.md | main.py |  |
| 3 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：整理 calculate 函式與 CLI 的輸入/輸出/例外行為，逐條列出 op 對應的運算、參數要求與例外（ValueError、ZeroDivisionError），並列出 CLI 的成功與失敗情境。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個 op 都有明確的運算式與參數要求；所有例外情境都有對應的錯誤類型與訊息描述。

## 步驟 2：工程師

- **指示**：以 Python 標準函式庫實作 main.py：提供 calculate(op, a, b=None) 與 CLI 解析（argparse 或 sys.argv），嚴格遵守介面規格中的函式簽名、回傳值與例外；import main 不應執行 CLI。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：main.py
- **驗收標準**：calculate 的 op、參數與例外行為完全符合介面規格；CLI 參數解析正確且錯誤時以非 0 結束。

## 步驟 3：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 calculate 的所有 op（含 percent 例）、所有例外情境，並用 subprocess 測試 CLI 的成功與失敗。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個 op 與每個例外；CLI 測試涵蓋正常與錯誤參數；全部通過。
- **next**：on_test_fail: 2
