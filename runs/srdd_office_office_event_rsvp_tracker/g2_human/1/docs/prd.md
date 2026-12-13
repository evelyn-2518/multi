# Office Event RSVP Tracker PRD

## 使用者故事
1. **建立活動**：作為主辦人，我要建立活動（名稱、日期），以便開始邀請賓客。
2. **邀請賓客**：作為主辦人，我要邀請賓客（Email），以便追蹤其出席意向。
3. **記錄回覆**：作為系統，我要記錄賓客的回覆（Yes/No/Maybe），以便更新出席狀態。
4. **管理名單**：作為主辦人，我要移除賓客，以便修正錯誤的邀請。
5. **查看名單**：作為主辦人，我要查看特定活動的所有賓客及其狀態。
6. **發送提醒**：作為主辦人，我要獲取需要提醒的賓客列表（Pending/Maybe），以便發送提醒郵件。
7. **生成報表**：作為主辦人，我要查看活動的出席統計報表，以便評估活動規模。
8. **查看行事曆**：作為主辦人，我要查看今日及之後的 upcoming 活動，以便規劃行程。
9. **CLI 查詢**：作為開發者/使用者，我要透過 CLI 查詢特定活動的報表。

## 功能清單與邊界/錯誤處理
1. **資料持久化**
   - 使用 `events.json`。不存在時視為空。
   - 每次修改立即寫回。讀取時以檔案為準。
2. **Email 規範化**
   - 去除前後空白，轉小寫。
   - 驗證：必須含一個 `@`，且 `@` 前後非空。否則 `ValueError`。
3. **`create_event(name, date)`**
   - 回傳 `int` id (1-based)。
   - `name` 去空白後為空或 `date` 格式/真實性錯誤 -> `ValueError`。
   - 初始狀態：無賓客。
4. **`invite(event_id, email)`**
   - 回傳 `bool`。新加入 `True`，已存在 `False`。
   - 活動不存在 -> `KeyError`。Email 非法 -> `ValueError`。
   - 初始狀態：`"pending"`。
5. **`respond(event_id, email, response)`**
   - 回傳 `None`。可覆蓋。
   - `response` 須為 `yes/no/maybe` (case-insensitive)。
   - 非法 response 或賓客不存在 -> `ValueError`。活動不存在 -> `KeyError`。
6. **`remove_guest(event_id, email)`**
   - 回傳 `bool`。移除成功 `True`，否則 `False`。
   - 活動不存在 -> `KeyError`。
7. **`get_guests(event_id)`**
   - 回傳 `list[dict]` (`{"email", "status"}`)，依 email 排序。
   - 活動不存在 -> `KeyError`。
8. **`pending_reminders(event_id)`**
   - 回傳 `list[str]` (email)，狀態為 `pending` 或 `maybe`，依 email 排序。
   - 活動不存在 -> `KeyError`。
9. **`attendance_report(event_id)`**
   - 回傳 `dict`：`invited, yes, no, maybe, pending, response_rate`。
   - `response_rate` = (yes+no+maybe)/invited，無賓客時 `0.0`。
   - 活動不存在 -> `KeyError`。
10. **`upcoming_events(today)`**
    - 回傳 `list[dict]` (`{"id", "name", "date"}`)，日期 >= today，依 date 再依 id 排序。
    - `today` 格式錯誤 -> `ValueError`。
11. **CLI `python main.py report <event_id>`**
    - 成功：JSON 輸出 report，exit 0。
    - 失敗（活動不存在、參數錯誤）：stderr 輸出錯誤，exit != 0。

## 介面規格摘錄
- **入口檔**: `main.py`
- **資料檔**: `events.json` (CWD)
- **Email 規則**: strip, lower, exactly one '@', non-empty sides.
- **狀態**: `pending`, `yes`, `no`, `maybe`.
- **`create_event(name: str, date: str) -> int`**: ValueError if name empty/invalid date.
- **`invite(event_id: int, email: str) -> bool`**: KeyError if event missing, ValueError if email invalid.
- **`respond(event_id: int, email: str, response: str) -> None`**: ValueError if invalid response/guest, KeyError if event missing.
- **`remove_guest(event_id: int, email: str) -> bool`**: KeyError if event missing.
- **`get_guests(event_id: int) -> list[dict]`**: KeyError if event missing.
- **`pending_reminders(event_id: int) -> list[str]`**: KeyError if event missing.
- **`attendance_report(event_id: int) -> dict`**: KeyError if event missing.
- **`upcoming_events(today: str) -> list[dict]`**: ValueError if invalid date.
- **CLI**: `python main.py report <event_id>`.
