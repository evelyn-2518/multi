# events.json 結構與規則

## 1. JSON 結構
根為陣列，每個元素代表一個活動：
```json
[
  {
    "id": 1,
    "name": "Team Lunch",
    "date": "2023-10-01",
    "guests": [
      {"email": "a@b.com", "status": "pending"},
      {"email": "c@d.com", "status": "yes"}
    ]
  }
]
```
- **id**: `int`，從 1 開始遞增。新活動 id 為現有最大 id + 1。
- **name**: `str`，已去除前後空白。
- **date**: `str`，格式 `YYYY-MM-DD`。
- **guests**: `list[dict]`，每個 dict 含 `email` (str) 和 `status` (str)。

## 2. 規則
- **Email 正規化**：`strip().lower()`。驗證：含且僅含一個 `@`，且 `@` 前後字串長度 > 0。
- **狀態**：僅允許 `"pending"`, `"yes"`, `"no"`, `"maybe"`。
- **持久化**：
  - 讀取：檔案不存在或損壞視為 `[]`。
  - 寫入：每次修改後立即 `json.dump` 寫回。

## 3. 函式讀寫與例外行為

| 函式 | 讀取 | 寫入 | 例外行為 |
|------|------|------|----------|
| `create_event` | 是 (取 max id) | 是 | `ValueError`: name 為空或 date 非法 |
| `invite` | 是 | 是 | `KeyError`: event 不存在; `ValueError`: email 非法 |
| `respond` | 是 | 是 | `KeyError`: event 不存在; `ValueError`: response 非法或 email 不在名單 |
| `remove_guest` | 是 | 是 | `KeyError`: event 不存在 |
| `get_guests` | 是 | 否 | `KeyError`: event 不存在 |
| `pending_reminders` | 是 | 否 | `KeyError`: event 不存在 |
| `attendance_report` | 是 | 否 | `KeyError`: event 不存在 |
| `upcoming_events` | 是 | 否 | `ValueError`: today 格式非法 |

## 4. 驗證細節
- **日期驗證**：使用 `datetime.strptime(date, "%Y-%m-%d")`，失敗則非法。
- **Email 驗證**：
  ```python
  def is_valid_email(e):
      e = e.strip().lower()
      if e.count('@') != 1: return False
      local, domain = e.split('@')
      return len(local) > 0 and len(domain) > 0
  ```
- **排序**：
  - `get_guests`, `pending_reminders`: 依 `email` 升冪。
  - `upcoming_events`: 依 `date` 升冪，同日期依 `id` 升冪。

## 5. CLI 規格
- `python main.py report <event_id>`
- **成功**：stdout 輸出 `attendance_report` 的 JSON，exit code 0。
- **失敗**：stderr 輸出錯誤訊息，exit code 1。
  - 參數非整數、event 不存在均視為失敗。
