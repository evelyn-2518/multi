# SOP：Office Event RSVP Tracker

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 資料模型設計師 | requirement, requirements_analysis.md | data_model.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, data_model.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理使用者故事與功能清單，並逐條列出介面規格中的函式簽名、回傳值、CLI 參數與資料檔案名稱。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個功能都有對應的使用者故事；介面規格逐字列出且沒有遺漏。

## 步驟 2：資料模型設計師

- **指示**：設計 events.json 的 JSON 結構：events 表包含 id, name, date；attendees 表包含 event_id, email, status。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：data_model.md
- **驗收標準**：資料模型符合需求；可以使用 Python 标准库 json 模組。

## 步驟 3：工程師

- **指示**：直接讀寫 events.json，使用 Python 標準函式庫 json 模組實作所有函式：create_event、invite、respond、remove_guest、get_guests、pending_reminders、attendance_report、upcoming_events；CLI：`python main.py report <event_id>`。
- **輸入**：requirement, requirements_analysis.md, data_model.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名與回傳值完全符合介面規格；import main 不會啟動伺服器；只用標準函式庫；CLI 行為符合介面規格；email 正規化規則、回覆狀態限定值、日期格式驗證等。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試所有核心函式（create_event、invite、respond、remove_guest、get_guests、pending_reminders、attendance_report、upcoming_events）及其 CLI 行為。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式；測試不依賴網路；全部通過。
- **next**：on_test_fail: 3
