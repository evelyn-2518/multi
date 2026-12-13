# Office Event RSVP Tracker 設計文件

## 1. 檔案結構
- `main.py`: 單一入口檔，包含所有邏輯與 CLI 處理。
- `events.json`: 資料儲存檔（位於 CWD）。

## 2. 資料結構與資料庫設計
### JSON 格式
```json
{
  "events": [
    {
      "id": 1,
      "name": "Party",
      "date": "2023-10-01",
      "guests": [
        {"email": "a@b.com", "status": "pending"}
      ]
    }
  ]
}
```
- **讀取 (`load_data`)**: 若檔案不存在或 JSON 解析錯誤，回傳 `{"events": []}`。
- **寫入 (`save_data`)**: 每次狀態變更後立即寫入檔案，使用 `json.dump` 確保格式正確。

## 3. 函式清單
| 函式名稱 | 參數 | 回傳值 | 例外 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `load_data` | - | `dict` | - | 讀取 `events.json`，不存在則回傳空結構。 |
| `save_data` | `data: dict` | `None` | - | 將資料寫入 `events.json`。 |
| `normalize_email` | `email: str` | `str` | `ValueError` | Strip, lower, 驗證含一個 `@` 且前後非空。 |
| `validate_date` | `date: str` | `None` | `ValueError` | 驗證 `YYYY-MM-DD` 格式與真實日期。 |
| `get_event` | `data: dict, event_id: int` | `dict` | `KeyError` | 從資料中取得指定 ID 的活動，找不到則拋錯。 |
| `create_event` | `name: str, date: str` | `int` | `ValueError` | 建立活動，回傳新 ID (max_id + 1)。 |
| `invite` | `event_id: int, email: str` | `bool` | `KeyError`, `ValueError` | 加入賓客 (pending)。新加入 True，重複 False。 |
| `respond` | `event_id: int, email: str, response: str` | `None` | `KeyError`, `ValueError` | 更新賓客狀態。 |
| `remove_guest` | `event_id: int, email: str` | `bool` | `KeyError` | 移除賓客。成功 True，失敗 False。 |
| `get_guests` | `event_id: int` | `list[dict]` | `KeyError` | 回傳依 email 排序的賓客列表。 |
| `pending_reminders` | `event_id: int` | `list[str]` | `KeyError` | 回傳 pending/maybe 的 email 列表 (排序)。 |
| `attendance_report` | `event_id: int` | `dict` | `KeyError` | 回傳出席統計與 response_rate。 |
| `upcoming_events` | `today: str` | `list[dict]` | `ValueError` | 回傳 today 及之後的活動 (依 date, id 排序)。 |
| `main` | - | `int` | - | CLI 入口，處理 `report` 指令。 |

## 4. 關鍵邏輯說明
- **Email 驗證**: `email.strip().lower()`，檢查 `email.count('@') == 1`，分割後兩部分皆非空。
- **日期驗證**: 使用 `datetime.datetime.strptime(date, "%Y-%m-%d")`。
- **ID 生成**: 掃描所有現有事件 ID，取最大值加 1；若無事件則為 1。
- **CLI 錯誤處理**: 捕捉 `KeyError`, `ValueError`, `IndexError`，輸出至 `stderr` 並 `sys.exit(1)`。
