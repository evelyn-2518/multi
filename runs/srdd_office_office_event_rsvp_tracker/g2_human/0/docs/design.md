# Design: Office Event RSVP Tracker

## 1. 檔案結構
- `main.py`: 唯一入口檔，包含所有邏輯與 CLI 處理。
- `events.json`: 資料檔（CWD）。不存在時視為 `[]`。

## 2. 資料庫／儲存設計
- **格式**: JSON Array of Objects。
  ```json
  [
    {
      "id": 1,
      "name": "Party",
      "date": "2023-10-01",
      "guests": [
        {"email": "a@b.c", "status": "pending"},
        {"email": "d@e.f", "status": "yes"}
      ]
    }
  ]
  ```
- **讀寫時機**:
  - **讀取**: 每次呼叫 API 函式前，執行 `_load_data()`。若檔案不存在或 JSON 解析失敗，回傳 `[]`。
  - **寫入**: 每次修改狀態（create, invite, respond, remove）後，執行 `_save_data(data)` 立即寫回。
- **ID 生成**: 取現有資料中最大 `id` + 1。若無資料則為 1。

## 3. 資料結構與驗證
- **Email 驗證**: `email.strip().lower()`。必須含一個 `@`，且 `@` 前後非空。否則 `ValueError`。
- **Date 驗證**: `YYYY-MM-DD`。使用 `datetime.strptime` 驗證有效性。否則 `ValueError`。
- **Status**: `"pending"`, `"yes"`, `"no"`, `"maybe"`。

## 4. 函式清單

| 函式名稱 | 參數 | 回傳值 | 例外 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `_load_data` | - | `list[dict]` | - | 讀取 events.json，不存在回傳 []。 |
| `_save_data` | `data: list[dict]` | `None` | - | 寫入 events.json。 |
| `_get_event` | `data, event_id` | `dict` | `KeyError` | 從 data 找 event，找不到丟 KeyError。 |
| `_validate_email` | `email: str` | `str` | `ValueError` | 清理並驗證 email，回傳正規化後的 email。 |
| `_validate_date` | `date_str: str` | `None` | `ValueError` | 驗證日期格式與有效性。 |
| `create_event` | `name: str, date: str` | `int` | `ValueError` | 建立活動，回傳新 id。name 去空白後非空。 |
| `invite` | `event_id: int, email: str` | `bool` | `KeyError, ValueError` | 新增賓客 (pending)。已存在回傳 False。 |
| `respond` | `event_id: int, email: str, response: str` | `None` | `KeyError, ValueError` | 更新賓客狀態。response 轉小寫驗證。 |
| `remove_guest` | `event_id: int, email: str` | `bool` | `KeyError` | 移除賓客。存在回傳 True。 |
| `get_guests` | `event_id: int` | `list[dict]` | `KeyError` | 回傳排序後的賓客列表 `[{email, status}]`。 |
| `pending_reminders` | `event_id: int` | `list[str]` | `KeyError` | 回傳 pending/maybe 的 email 列表 (排序)。 |
| `attendance_report` | `event_id: int` | `dict` | `KeyError` | 統計 invited, yes, no, maybe, pending, response_rate。 |
| `upcoming_events` | `today: str` | `list[dict]` | `ValueError` | 回傳 date >= today 的活動，依 date, id 排序。 |
| `main` | - | `None` | - | CLI 入口。解析 `report <id>`，輸出 JSON 或錯誤。 |

## 5. CLI 規格
- `python main.py report <event_id>`
- 成功: `stdout` 輸出 `attendance_report` 的 JSON, `exit 0`。
- 失敗: `stderr` 輸出錯誤訊息, `exit 1` (或非 0)。
- 參數驗證: `event_id` 必須為整數。
