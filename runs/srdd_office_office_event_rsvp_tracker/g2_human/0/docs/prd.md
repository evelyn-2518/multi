# PRD: Office Event RSVP Tracker

## 1. 使用者故事 (User Stories)
1. **建立活動**：作為主辦人，我想建立活動（名稱、日期），以便開始邀請賓客。
2. **邀請賓客**：作為主辦人，我想邀請賓客（Email），以便追蹤其回覆狀態。
3. **記錄回覆**：作為主辦人/賓客，我想記錄賓客的回覆（Yes/No/Maybe），以便更新出席狀況。
4. **移除賓客**：作為主辦人，我想從名單移除賓客，以便管理錯誤邀請。
5. **查詢名單**：作為主辦人，我想查詢活動的賓客名單與狀態，以便掌握進度。
6. **發送提醒**：作為主辦人，我想取得未回覆（Pending/Maybe）的賓客名單，以便發送提醒。
7. **產生報表**：作為主辦人，我想查看出席報表（人數統計與回覆率），以便評估活動規模。
8. **查詢 upcoming 活動**：作為使用者，我想查詢從今天開始的未來活動，以便規劃行程。
9. **CLI 報表**：作為開發者/自動化腳本，我想透過 CLI 輸出 JSON 報表，以便整合到其他系統。

## 2. 功能清單 (Functional Requirements)

### 2.1 資料持久化
- **檔案**：`events.json` (CWD)。
- **行為**：不存在視為空；每次修改立即寫回；每次讀取以檔案為準。
- **Email 規範**：去首尾空白、轉小寫；必須含一個 `@` 且前後非空；否則 `ValueError`。

### 2.2 核心功能
1. **`create_event(name: str, date: str) -> int`**
   - **Input**: `name` (去空白非空), `date` (YYYY-MM-DD 有效日期)。
   - **Output**: 新活動 ID (int, 從 1 遞增)。
   - **Error**: `ValueError` (name 空或 date 格式/日期無效)。
2. **`invite(event_id: int, email: str) -> bool`**
   - **Input**: 有效 event_id, 合法 email。
   - **Output**: `True` (新增), `False` (已存在)。
   - **Error**: `KeyError` (event 不存在), `ValueError` (email 非法)。
   - **State**: 狀態設為 `"pending"`。
3. **`respond(event_id: int, email: str, response: str) -> None`**
   - **Input**: 有效 event_id, 合法 email, response (`yes`/`no`/`maybe`, 不分大小寫)。
   - **Output**: `None`。
   - **Error**: `KeyError` (event 不存在), `ValueError` (email 非法, response 非法, 賓客不在名單)。
   - **State**: 覆蓋原有狀態。
4. **`remove_guest(event_id: int, email: str) -> bool`**
   - **Input**: 有效 event_id, 合法 email。
   - **Output**: `True` (移除成功), `False` (不存在)。
   - **Error**: `KeyError` (event 不存在)。
5. **`get_guests(event_id: int) -> list[dict]`**
   - **Output**: `[{ "email": str, "status": str }]`，依 email 排序。
   - **Error**: `KeyError` (event 不存在)。
6. **`pending_reminders(event_id: int) -> list[str]`**
   - **Output**: 狀態為 `pending` 或 `maybe` 的 email 列表，依 email 排序。
   - **Error**: `KeyError` (event 不存在)。
7. **`attendance_report(event_id: int) -> dict`**
   - **Output**: `{"invited": int, "yes": int, "no": int, "maybe": int, "pending": int, "response_rate": float}`。
   - **Logic**: `response_rate` = (yes+no+maybe) / invited (invited=0 時為 0.0)。
   - **Error**: `KeyError` (event 不存在)。
8. **`upcoming_events(today: str) -> list[dict]`**
   - **Input**: `today` (YYYY-MM-DD 有效日期)。
   - **Output**: `[{ "id": int, "name": str, "date": str }]`，日期 >= today，依 date 再依 id 排序。
   - **Error**: `ValueError` (today 格式/日期無效)。

### 2.3 CLI 介面
- **命令**: `python main.py report <event_id>`
- **Success**: 輸出 `attendance_report` 的 JSON 字串至 stdout，exit code 0。
- **Error**: 活動不存在或參數不合法 (非整數等)，輸出錯誤訊息至 stderr，exit code != 0。

## 3. 介面規格摘要 (Interface Spec)
- **Entry**: `main.py`
- **Data**: `events.json`
- **Functions**:
  - `create_event(name: str, date: str) -> int`
  - `invite(event_id: int, email: str) -> bool`
  - `respond(event_id: int, email: str, response: str) -> None`
  - `remove_guest(event_id: int, email: str) -> bool`
  - `get_guests(event_id: int) -> list[dict]`
  - `pending_reminders(event_id: int) -> list[str]`
  - `attendance_report(event_id: int) -> dict`
  - `upcoming_events(today: str) -> list[dict]`
- **Exceptions**: `ValueError`, `KeyError`
- **CLI**: `report <event_id>`
