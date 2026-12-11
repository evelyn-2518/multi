# 實作任務清單

## 任務 1：核心工具函式與資料持久化
**目標**：建立 `main.py` 基礎結構，實作內部工具函式與檔案讀寫邏輯。
**完成條件**：
- [ ] 實作 `_load_data()`：讀取 `events.json`，不存在或解析失敗回傳 `[]`。
- [ ] 實作 `_save_data(data)`：將資料寫回 `events.json`。
- [ ] 實作 `_validate_email(email)`：去除空白、轉小寫；驗證含一個 `@` 且前後非空，否則拋 `ValueError`，回傳正規化 email。
- [ ] 實作 `_validate_date(date_str)`：驗證 `YYYY-MM-DD` 格式及真實日期，否則拋 `ValueError`。
- [ ] 實作 `_get_event(data, event_id)`：在資料列表中查找活動，找不到拋 `KeyError`。

## 任務 2：活動與賓客管理
**目標**：實作建立活動、邀請、移除賓客的函式。
**完成條件**：
- [ ] 實作 `create_event(name, date)`：驗證 name（非空）與 date；生成遞增 ID（max_id + 1）；回傳新 ID。
- [ ] 實作 `invite(event_id, email)`：驗證 email；檢查活動存在；若 email 已在名單回傳 `False`，否則加入（狀態 `pending`）並回傳 `True`。
- [ ] 實作 `remove_guest(event_id, email)`：驗證 email；檢查活動存在；若賓客存在則移除並回傳 `True`，否則回傳 `False`。
- [ ] 所有修改操作後需呼叫 `_save_data`。

## 任務 3：狀態更新與查詢
**目標**：實作回覆記錄、名單查詢、提醒名單及報表功能。
**完成條件**：
- [ ] 實作 `respond(event_id, email, response)`：驗證 email 與 response（`yes/no/maybe`，不分大小寫）；若賓客不在名單拋 `ValueError`；更新狀態並存檔。
- [ ] 實作 `get_guests(event_id)`：回傳依 email 排序的 `[{"email": ..., "status": ...}]` 列表。
- [ ] 實作 `pending_reminders(event_id)`：回傳狀態為 `pending` 或 `maybe` 的 email 列表（依 email 排序）。
- [ ] 實作 `attendance_report(event_id)`：計算 invited, yes, no, maybe, pending 數量；計算 `response_rate`（已回覆數/邀請數，無邀請時為 0.0）；回傳 dict。

## 任務 4：活動查詢與 CLI 介面
**目標**：實作未來活動查詢及 command-line 介面。
**完成條件**：
- [ ] 實作 `upcoming_events(today)`：驗證 today 日期格式；回傳日期 >= today 的活動列表，依 date 再依 id 排序。
- [ ] 實作 `main()` CLI 入口：
    - 解析參數，僅支援 `report <event_id>`。
    - 若 `event_id` 非整數或活動不存在，輸出錯誤至 `stderr`，結束代碼非 0。
    - 成功時，將 `attendance_report` 結果以 JSON 格式輸出至 `stdout`，結束代碼 0。
    - 使用 `if __name__ == "__main__": main()` 啟動。

## 任務 5：整合測試與驗證
**目標**：確保所有介面規格與行為符合需求。
**完成條件**：
- [ ] 驗證 Email 正規化與驗證邏輯（大小寫、空白、非法格式）。
- [ ] 驗證 Date 驗證邏輯（格式、不存在的日期如 2023-02-30）。
- [ ] 驗證 `create_event` ID 遞增邏輯。
- [ ] 驗證 `invite` 重複邀請回傳 `False` 且狀態不變。
- [ ] 驗證 `respond` 覆蓋邏輯及非法狀態拋錯。
- [ ] 驗證 `attendance_report` 計算準確性（含 0 邀請情況）。
- [ ] 驗證 `upcoming_events` 排序與過濾邏輯。
- [ ] 驗證 CLI `report` 命令的 stdout/stderr 輸出與結束代碼。
- [ ] 確認僅使用 Python 標準函式庫（`json`, `datetime`, `sys`, `os` 等）。
