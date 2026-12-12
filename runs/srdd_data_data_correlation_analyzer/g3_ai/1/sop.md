# SOP：Data Correlation Analyzer

共 3 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 工程師 | requirement, requirements_analysis.md | main.py |  |
| 3 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：逐條列出介面規格中的函式簽名、回傳值、例外與 CLI 行為，並整理 load_csv、pearson、correlation_matrix、strongest_pairs、interpret 的邊界條件（零變異數、長度不符、非數值欄位、r=0）。特別強調 CLI 輸出格式：第一列為欄名標題，後續每列以欄名開頭，接著為該欄與所有欄位的相關係數。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個函式都有明確的輸入、輸出、例外條件；CLI 的標準輸出格式（含欄名標題與列標籤）與標準錯誤行為已寫明。

## 步驟 2：工程師

- **指示**：以 Python 標準函式庫（csv、math、sys）實作 main.py：提供 load_csv、pearson、correlation_matrix、strongest_pairs、interpret；`python main.py <csv 檔>` 印出相關矩陣，格式必須為：第一列是欄名標題（逗號分隔），後續每列以該欄名開頭，接著逗號分隔該欄與所有欄位的相關係數。檔案不存在或無數值欄位時在 stderr 印出錯誤並以非 0 代碼結束。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；import main 不會執行 CLI；只用標準函式庫；對角線為 1.0 且矩陣對稱；CLI 輸出第一列為欄名標題，每列以欄名開頭。

## 步驟 3：測試員

- **指示**：用 pytest 撰寫 test_main.py：在 tmp_path 建立 CSV 測試 load_csv（含非數值欄位、空檔案、無數值欄位）；測試 pearson 的邊界（長度不同、少於 2 筆、零變異數）；測試 correlation_matrix 的對稱性、對角線與 KeyError；測試 strongest_pairs 的排序與去重；測試 interpret 的區間與 r=0；測試 CLI 的結束代碼與輸出格式，必須驗證第一列為欄名標題且每列以欄名開頭。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：每個函式都有正常與邊界測試；CLI 測試使用 subprocess 並驗證輸出格式包含欄名標題與列標籤；全部測試通過。
- **next**：on_test_fail: 2
