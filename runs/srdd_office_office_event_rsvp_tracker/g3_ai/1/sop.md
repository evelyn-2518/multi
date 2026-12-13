# SOP：Office Event RSVP Tracker

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 資料模型設計師 | requirement, requirements_analysis.md | data_model.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, data_model.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能清單（建立活動、邀請、回覆、移除賓客、查詢賓客、提醒、出席報表、未來活動、CLI report），並逐條列出介面規格中的函式簽名、參數、回傳值、例外與 CLI 行為。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個函式的簽名、回傳值與例外（ValueError/KeyError）都逐字列出；CLI 的參數與退出代碼規則完整。

## 步驟 2：資料模型設計師

- **指示**：定義 events.json 的結構與規則：email 一律去空白轉小寫、id 從 1 遞增、回覆狀態只有 pending/yes/no/maybe、檔案不存在視為空、每次修改立即寫回；並列出每個函式對檔案的讀寫與例外行為。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：data_model.md
- **驗收標準**：JSON 結構明確；email 正規化與日期驗證規則寫出；每個函式的例外行為與介面規格一致。

## 步驟 3：工程師

- **指示**：以 Python 標準函式庫實作 main.py：提供 create_event、invite、respond、remove_guest、get_guests、pending_reminders、attendance_report、upcoming_events，資料存 events.json，並實作 `python main.py report <event_id>` CLI。
- **輸入**：requirement, requirements_analysis.md, data_model.md
- **輸出**：main.py
- **驗收標準**：所有函式名稱、簽名、回傳值與例外完全符合介面規格；import main 不會執行 CLI；只用標準函式庫。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：在 tmp_path 中測試每個函式的正常與邊界情況（email 正規化、非法 email、非法日期、不存在活動、重複邀請、覆蓋回覆、response_rate 除零、upcoming_events 排序與 today 驗證），並測試 CLI report 的 stdout/stderr 與退出代碼。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與 CLI；測試不依賴網路；全部通過。
- **next**：on_test_fail: 3
