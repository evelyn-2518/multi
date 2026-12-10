# SOP：Data Correlation Analyzer

共 5 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 產品經理 | requirement | prd.md |  |
| 2 | 架構師 | requirement, prd.md | design.md |  |
| 3 | 專案經理 | prd.md, design.md | tasks.md |  |
| 4 | 工程師 | requirement, design.md, tasks.md | main.py |  |
| 5 | 測試員 | requirement, prd.md, main.py | test_main.py | on_test_fail: 4 |

## 步驟 1：產品經理

- **指示**：閱讀需求，撰寫 PRD：使用者故事、功能清單（含邊界與錯誤情況），並逐條摘錄需求「介面規格」中的入口檔、函式簽名、回傳值、例外、CLI 參數與資料檔名稱。
- **輸入**：requirement
- **輸出**：prd.md
- **驗收標準**：每個功能都有對應的使用者故事；介面規格逐條列出且與需求一致、沒有遺漏。

## 步驟 2：架構師

- **指示**：依需求與 PRD 撰寫設計文件：檔案結構（入口檔 main.py）、資料結構、資料庫／儲存設計（含資料檔格式）、函式清單（名稱、參數、回傳值、例外），只使用 Python 標準函式庫。
- **輸入**：requirement, prd.md
- **輸出**：design.md
- **驗收標準**：函式清單涵蓋介面規格中的所有函式且簽名一致；儲存設計說明讀寫時機與檔案不存在時的處理。

## 步驟 3：專案經理

- **指示**：依 PRD 與設計文件拆分實作任務，排出實作順序，並為每個任務列出完成條件。
- **輸入**：prd.md, design.md
- **輸出**：tasks.md
- **驗收標準**：任務涵蓋設計文件中的所有函式與 CLI 行為；順序合理、每個任務都有可檢查的完成條件。

## 步驟 4：工程師

- **指示**：依設計文件與任務清單，用 Python 標準函式庫實作 main.py，完整提供需求「介面規格」中的函式與 CLI；import main 時不可自動執行 CLI。
- **輸入**：requirement, design.md, tasks.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；`python -c "import main"` 不出錯；只用標準函式庫。

## 步驟 5：測試員

- **指示**：用 pytest 撰寫 test_main.py，測試介面規格中每個函式與 CLI 的正常與邊界情況；需要讀寫檔案時使用 tmp_path，不可依賴網路。
- **輸入**：requirement, prd.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中的每個函式與 CLI 指令；測試彼此獨立；全部通過。
- **next**：on_test_fail: 4
