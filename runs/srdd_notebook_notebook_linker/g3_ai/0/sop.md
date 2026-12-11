# SOP：Notebook Linker

共 3 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md | 2 |
| 2 | 工程師 | requirement, requirements_analysis.md | main.py | 3 |
| 3 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：整理功能清單（新增、查詢、刪除筆記，建立/移除連結，查詢連結與相關筆記，路徑搜尋，關鍵字搜尋），並逐條列出介面規格中的函式簽名、回傳值、例外、id 規則與連結規則。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個功能都有對應的使用者故事；介面規格逐字列出且沒有遺漏；id 與連結規則明確。
- **next**：2

## 步驟 2：工程師

- **指示**：以 Python 標準函式庫實作 main.py：提供 add_note、get_note、delete_note、link、unlink、get_links、related、find_path、search；資料存 notes.json（不存在視為空，每次修改立即寫回，每次讀取以檔案為準）。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；import main 不產生副作用；只用標準函式庫。
- **next**：3

## 步驟 3：測試員

- **指示**：用 pytest 撰寫 test_main.py：在 tmp_path 中測試每個函式的正常與邊界情況（標題空白/重複、id 不存在、src==dst、kind 錯誤、連結重複、刪除後 id 不重複、find_path 最短路徑與不相通、search 不分大小寫），並測試 notes.json 持久化。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與例外；測試不依賴網路；全部通過。
- **next**：on_test_fail: 2
