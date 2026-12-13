# SOP：Notebook Linker

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 架構師 | requirement, requirements_analysis.md | architecture.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, architecture.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能清單：新增/查詢/刪除筆記、建立/刪除連結、查詢連結與相關筆記、最短路徑、搜尋；逐條列出介面規格中的函式簽名、例外、回傳值與資料檔名稱。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個功能都有對應的使用者故事；介面規格逐字列出且沒有遺漏。

## 步驟 2：架構師

- **指示**：設計 notes.json 的資料結構（notes 與 links 的欄位）、id 分配機制（刪除後不重複使用）、連結唯一性規則（同一 src/dst 只有一筆，重複時改 kind）、find_path 的雙向最短路徑演算法（BFS），以及每次修改立即寫回檔案的規則。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：architecture.md
- **驗收標準**：notes.json 結構明確；id 分配與連結唯一性規則完整；find_path 演算法可實作且符合最少連結。

## 步驟 3：工程師

- **指示**：依 architecture.md 與介面規格實作 main.py：實作 add_note、get_note、delete_note、link、unlink、get_links、related、find_path、search；資料存 notes.json，檔案不存在時視為空；只用 Python 標準函式庫。
- **輸入**：requirement, requirements_analysis.md, architecture.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；import main 不會修改檔案；只用標準函式庫。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：在 tmp_path 中測試所有函式的正常與邊界情況（標題重複、空標題、不存在的 id、src==dst、非法 kind、連結重複改 kind、刪除後 id 不重複、find_path 不相通與 start==end、search 不分大小寫），並測試 notes.json 的持久化與讀取以檔案為準。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與例外；測試不依賴網路；全部通過。
- **next**：on_test_fail: 3
