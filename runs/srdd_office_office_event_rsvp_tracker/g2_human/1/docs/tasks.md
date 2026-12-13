# 實作任務清單

## 任務 1: 基礎工具函式
- **內容**: 實作 `load_data`, `save_data`, `normalize_email`, `validate_date`, `get_event`。
- **完成條件**:
  - `load_data` 在檔案不存在或損壞時回傳 `{"events": []}`。
  - `save_data` 正確寫入 JSON。
  - `normalize_email` 處理 strip/lower 及驗證（單一 `@`，前後非空），否則拋 `ValueError`。
  - `validate_date` 驗證 `YYYY-MM-DD` 格式與真實日期，否則拋 `ValueError`。
  - `get_event` 找不到 ID 時拋 `KeyError`。

## 任務 2: 核心 CRUD 函式
- **內容**: 實作 `create_event`, `invite`, `respond`, `remove_guest`。
- **完成條件**:
  - `create_event` 回傳遞增 ID，驗證名稱與日期，寫入檔案。
  - `invite` 新增賓客為 `pending`，重複回傳 `False`，驗證 email 與活動存在。
  - `respond` 更新狀態（`yes/no/maybe`），驗證參數與賓客存在，覆蓋舊狀態。
  - `remove_guest` 移除賓客，回傳成功狀態，驗證活動存在。

## 任務 3: 查詢與報表函式
- **內容**: 實作 `get_guests`, `pending_reminders`, `attendance_report`, `upcoming_events`。
- **完成條件**:
  - `get_guests` 回傳依 email 排序的列表。
  - `pending_reminders` 回傳 `pending`/`maybe` 的 email 列表（排序）。
  - `attendance_report` 計算各狀態數量與 `response_rate`（無賓客為 0.0）。
  - `upcoming_events` 回傳日期 >= today 的活動（依 date, id 排序），驗證 today 格式。

## 任務 4: CLI 整合
- **內容**: 實作 `main` 函式，處理 `python main.py report <event_id>`。
- **完成條件**:
  - 成功時輸出 JSON 報表至 stdout，exit code 0。
  - 失敗時（參數錯誤、活動不存在）輸出錯誤至 stderr，exit code 非 0。
  - 確保所有函式符合介面規格。
