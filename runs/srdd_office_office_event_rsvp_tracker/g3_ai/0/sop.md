# SOP：Office Event RSVP Tracker

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | UI 設計師 | requirement, requirements_analysis.md | cli_design.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, cli_design.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能清單（建立活動、邀請賓客、記錄回覆、移除賓客、查詢賓客、提醒名單、出席報表、即將到來活動）並逐條列出介面規格中的函式簽名、回傳值、例外、email 正規化規則、date 格式與 CLI 行為。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個功能都有對應的使用者故事；介面規格逐字列出且沒有遺漏。

## 步驟 2：UI 設計師

- **指示**：規劃 CLI 的輸出格式：`python main.py report <event_id>` 成功時印出的 JSON 結構與格式、失敗時標準錯誤的訊息範例與結束代碼，並說明各函式的例外訊息應如何呈現。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：cli_design.md
- **驗收標準**：成功與失敗情境都有明確的輸出範例；JSON 結構與介面規格中的 attendance_report 一致。

## 步驟 3：工程師

- **指示**：以 json、datetime、argparse 實作 main.py：提供 create_event、invite、respond、remove_guest、get_guests、pending_reminders、attendance_report、upcoming_events，資料存 events.json；實作 email 正規化、date 驗證、response_rate 計算與排序；實作 CLI `report <event_id>`。
- **輸入**：requirement, requirements_analysis.md, cli_design.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；import main 不會執行 CLI；只用標準函式庫；events.json 不存在時視為空。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：在 tmp_path 中測試每個函式的正常與邊界情況（email 正規化、不合法 email、不合法 date、不存在的 event_id、不合法 response、response_rate 分母為零、排序、CLI 成功與失敗）。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與 CLI；測試不依賴網路；全部通過。
- **next**：on_test_fail: 3
