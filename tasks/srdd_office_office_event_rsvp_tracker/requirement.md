# Office Event RSVP Tracker

The Office Event RSVP Tracker is a software designed to help event organizers efficiently track and manage RSVPs for office events. It provides a user-friendly interface for creating event invitations, tracking attendee responses, and managing event logistics. Users can easily send invitations, track RSVPs, and send event reminders. The software also includes features such as event calendar integration, guest list management, and generating reports on event attendance.

（中文）辦公室活動回覆追蹤器協助活動主辦人有效率地追蹤和管理辦公室活動的出席回覆。它提供易用的介面來建立活動邀請、追蹤與會者回覆、管理活動事務。使用者可以寄送邀請、追蹤回覆、寄送活動提醒。軟體也包含活動行事曆整合、賓客名單管理，以及產生出席報表等功能。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 資料檔：目前工作目錄下的 `events.json`（不存在時視為沒有任何活動；每次修改後立即寫回，每次讀取都以檔案內容為準）。
- email 一律去掉前後空白並轉小寫後儲存與比對；必須剛好含一個 `@`，且 `@` 前後都不為空，否則視為不合法。
- 回覆狀態只有 `"pending"`（已邀請未回覆）、`"yes"`、`"no"`、`"maybe"`。
- `def create_event(name: str, date: str) -> int`：建立活動並回傳 id（從 1 開始遞增）。`date` 格式為 `YYYY-MM-DD` 且必須是真實存在的日期；`name` 去掉前後空白後為空或日期不合法時拋出 `ValueError`。
- `def invite(event_id: int, email: str) -> bool`：把賓客加入邀請名單，狀態為 `"pending"`；新加入回傳 `True`，已在名單中回傳 `False`（狀態不變）。活動不存在時拋出 `KeyError`；email 不合法時拋出 `ValueError`。
- `def respond(event_id: int, email: str, response: str) -> None`：記錄賓客回覆，可重複回覆覆蓋前一次。`response` 只能是 `"yes"`、`"no"`、`"maybe"`（不分大小寫）；不合法或賓客不在邀請名單時拋出 `ValueError`；活動不存在時拋出 `KeyError`。
- `def remove_guest(event_id: int, email: str) -> bool`：從名單移除賓客；存在回傳 `True`，否則 `False`。活動不存在時拋出 `KeyError`。
- `def get_guests(event_id: int) -> list[dict]`：依 email 排序回傳 `{"email": str, "status": str}`；活動不存在時拋出 `KeyError`。
- `def pending_reminders(event_id: int) -> list[str]`：需要寄提醒的賓客 email（狀態為 `"pending"` 或 `"maybe"`），依 email 排序；活動不存在時拋出 `KeyError`。
- `def attendance_report(event_id: int) -> dict`：回傳 `{"invited": int, "yes": int, "no": int, "maybe": int, "pending": int, "response_rate": float}`，`response_rate` 為已回覆人數（yes + no + maybe）除以邀請人數，沒有邀請任何人時為 `0.0`。活動不存在時拋出 `KeyError`。
- `def upcoming_events(today: str) -> list[dict]`：回傳日期在 `today`（`YYYY-MM-DD`）當天或之後的活動，依日期、再依 id 排序，每筆為 `{"id": int, "name": str, "date": str}`；`today` 不合法時拋出 `ValueError`。
- CLI：`python main.py report <event_id>`：以 JSON 印出該活動的 `attendance_report` 並以代碼 0 結束；活動不存在或參數不合法時在標準錯誤輸出印出錯誤訊息並以非 0 代碼結束。
