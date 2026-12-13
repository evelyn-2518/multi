# 需求分析：Office Event RSVP Tracker

## 1. 核心資料結構與持久化
- **檔案**：`events.json`（當前目錄）。不存在時視為空。每次寫入立即持久化，每次讀取以檔案為準。
- **Email 正規化**：`strip().lower()`。驗證：剛好一個 `@`，前後非空。
- **狀態**：`"pending"`, `"yes"`, `"no"`, `"maybe"`。

## 2. 函式介面規格 (Function Signatures)

### `create_event(name: str, date: str) -> int`
- **參數**：`name` (str), `date` (str, `YYYY-MM-DD`)。
- **行為**：建立活動，回傳遞增 `id` (從 1 開始)。
- **例外**：
  - `ValueError`：`name` strip 後為空；`date` 格式錯誤或非真實日期。

### `invite(event_id: int, email: str) -> bool`
- **參數**：`event_id` (int), `email` (str)。
- **行為**：加入賓客，狀態設為 `"pending"`。
- **回傳**：`True` (新加入), `False` (已存在，狀態不變)。
- **例外**：
  - `KeyError`：`event_id` 不存在。
  - `ValueError`：`email` 不合法。

### `respond(event_id: int, email: str, response: str) -> None`
- **參數**：`event_id` (int), `email` (str), `response` (str)。
- **行為**：更新賓客狀態。`response` 轉小寫後必須是 `yes/no/maybe`。
- **例外**：
  - `KeyError`：`event_id` 不存在。
  - `ValueError`：`response` 不合法；`email` 不在該活動名單中。

### `remove_guest(event_id: int, email: str) -> bool`
- **參數**：`event_id` (int), `email` (str)。
- **行為**：移除賓客。
- **回傳**：`True` (移除成功), `False` (不存在)。
- **例外**：
  - `KeyError`：`event_id` 不存在。

### `get_guests(event_id: int) -> list[dict]`
- **參數**：`event_id` (int)。
- **回傳**：`[{"email": str, "status": str}, ...]`，依 `email` 升冪排序。
- **例外**：
  - `KeyError`：`event_id` 不存在。

### `pending_reminders(event_id: int) -> list[str]`
- **參數**：`event_id` (int)。
- **回傳**：狀態為 `"pending"` 或 `"maybe"` 的 `email` 列表，依 `email` 升冪排序。
- **例外**：
  - `KeyError`：`event_id` 不存在。

### `attendance_report(event_id: int) -> dict`
- **參數**：`event_id` (int)。
- **回傳**：
  ```python
  {
      "invited": int, "yes": int, "no": int, "maybe": int, "pending": int,
      "response_rate": float
  }
  ```
  - `response_rate` = `(yes + no + maybe) / invited`。若 `invited == 0`，則為 `0.0`。
- **例外**：
  - `KeyError`：`event_id` 不存在。

### `upcoming_events(today: str) -> list[dict]`
- **參數**：`today` (str, `YYYY-MM-DD`)。
- **回傳**：日期 `>= today` 的活動列表 `[{"id": int, "name": str, "date": str}, ...]`。
  - 排序：先依 `date`，再依 `id`。
- **例外**：
  - `ValueError`：`today` 格式錯誤或非真實日期。

## 3. CLI 行為 (`main.py`)
- **指令**：`python main.py report <event_id>`
- **成功**：
  - 輸出：`attendance_report(event_id)` 的 JSON 格式至 stdout。
  - 退出碼：`0`。
- **失敗**：
  - 條件：`event_id` 不存在 (`KeyError`) 或參數不合法 (非整數等)。
  - 輸出：錯誤訊息至 stderr。
  - 退出碼：`非 0` (例如 1)。

## 4. 技術限制
- 僅使用 Python 標準函式庫 (`json`, `datetime`, `sys`, `os`)。
- 無 GUI。
