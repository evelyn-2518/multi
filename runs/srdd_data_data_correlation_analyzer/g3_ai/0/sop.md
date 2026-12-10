# SOP：Data Correlation Analyzer

共 5 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 統計邏輯工程師 | requirement, requirements_analysis.md | stats.py |  |
| 3 | 資料處理工程師 | requirement, requirements_analysis.md, stats.py | data_loader.py |  |
| 4 | CLI 與輸出工程師 | requirement, requirements_analysis.md, data_loader.py, stats.py | main.py |  |
| 5 | 測試員 | requirement, requirements_analysis.md, stats.py, data_loader.py, main.py | test_stats.py, test_data_loader.py, test_main.py | on_test_fail: 4 |

## 步驟 1：需求分析師

- **指示**：整理功能清單與介面規格：逐字列出 load_csv、pearson、correlation_matrix、strongest_pairs、interpret 的簽名、回傳值與例外，以及 CLI 的行為與回傳代碼。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個函式的簽名、回傳值、例外與 CLI 行為都逐字列出，沒有遺漏。

## 步驟 2：統計邏輯工程師

- **指示**：實作 stats.py：pearson(x, y) 計算 Pearson 相關係數，長度不同、少於 2 筆或任一方變異數為 0 時拋 ValueError；interpret(r) 依 |r| 回傳 strong/moderate/weak positive/negative 或 none。只用標準函式庫。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：stats.py
- **驗收標準**：pearson 與 interpret 的簽名、回傳值與例外完全符合介面規格；只用標準函式庫。

## 步驟 3：資料處理工程師

- **指示**：實作 data_loader.py：load_csv(path) 用 csv 模組讀取 UTF-8 CSV，回傳「欄名 → 數值 list」的 dict，只保留整欄都能轉 float 的欄位；空檔或無數值欄位時拋 ValueError。再用 stats.pearson 實作 correlation_matrix 與 strongest_pairs（對角線 1.0、對稱、欄名不存在拋 KeyError、每對只出現一次且依原欄位順序排列、依絕對值排序）。
- **輸入**：requirement, requirements_analysis.md, stats.py
- **輸出**：data_loader.py
- **驗收標準**：load_csv、correlation_matrix、strongest_pairs 的簽名、回傳值與例外完全符合介面規格；只用標準函式庫。

## 步驟 4：CLI 與輸出工程師

- **指示**：實作 main.py：import data_loader 與 stats；CLI 接收一個 csv 檔參數，印出所有數值欄位的相關矩陣（每列包含欄名），成功時回傳 0；檔案不存在或無數值欄位時在 stderr 印出錯誤訊息並回傳非 0。
- **輸入**：requirement, requirements_analysis.md, data_loader.py, stats.py
- **輸出**：main.py
- **驗收標準**：CLI 行為完全符合介面規格；import main 不會執行 CLI；只用標準函式庫。

## 步驟 5：測試員

- **指示**：用 pytest 撰寫 test_stats.py 與 test_data_loader.py 與 test_main.py：測試 pearson 的正常與邊界（長度不符、少於 2 筆、變異數 0）、interpret 的各区間、load_csv 的解析與例外、correlation_matrix 的對稱性與 KeyError、strongest_pairs 的排序與去重、CLI 的成功與失敗回傳代碼。
- **輸入**：requirement, requirements_analysis.md, stats.py, data_loader.py, main.py
- **輸出**：test_stats.py, test_data_loader.py, test_main.py
- **驗收標準**：每個函式與 CLI 都有對應測試；測試不依賴網路；全部通過。
- **next**：on_test_fail: 4
