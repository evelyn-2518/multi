# 需求分析：Office Event RSVP Tracker

## 1. 功能清單與使用者故事
1. **建立活動 (create_event)**
   - *故事*：作為主辦人，我要輸入名稱與日期建立活動，以便開始邀請賓客。
   - *規格*：回傳自增 `id`。`date` 須為 `YYYY-MM-DD` 真實日期；`name` 去空白後非空。異常：`ValueError`。
2. **邀請賓客 (invite)**
   - *故事*：作為主辦人，我要邀請特定 email 的賓客，以便追蹤其意向。
   - *規格*：新增為 `pending`。新加入回傳 `True`，重複回傳 `False`。異常：`KeyError` (活動), `ValueError` (email)。
3. **記錄回覆 (respond)**
   - *故事*：作為賓客，我要更新我的出席狀態，以便主辦人掌握情況。
   - *規格*：覆蓋舊狀態。狀態限 `yes/no/maybe` (不區分大小寫)。異常：`KeyError` (活動), `ValueError` (狀態/賓客)。
4. **移除賓客 (remove_guest)**
   - *故事*：作為主辦人，我要移除誤加的賓客，以維持名單準確。
   - *規格*：存在回傳 `True`，否則 `False`。異常：`KeyError` (活動)。
5. **查詢賓客 (get_guests)**
   - *故事*：作為主辦人，我要查看完整賓客名單及狀態，以便管理。
   - *規格*：回傳 `list[dict]` (email, status)，依 email 排序。異常：`KeyError` (活動)。
6. **提醒名單 (pending_reminders)**
   - *故事*：作為主辦人，我要取得未確定的人員，以便發送提醒郵件。
   - *規格*：回傳 `pending` 或 `maybe` 的 email 列表，依 email 排序。異常：`KeyError` (活動)。
7. **出席報表 (attendance_report)**
   - *故事*：作為主辦人，我要檢視出席統計，以便評估活動規模。
   - *規格*：回傳 dict 含各狀態計數及 `response_rate` (已回覆/總邀請，0.0 if 空)。異常：`KeyError` (活動)。
8. **即將到來活動 (upcoming_events)**
   - *故事*：作為使用者，我要查看近期活動，以便安排行程。
   - *規格*：回傳 `today` 當天及之後的活動，依日期、id 排序。異常：`ValueError` (date)。

## 2. 介面規格與技術細節
- **資料持久化**：`events.json` (CWD)。不存在視為空。讀取以檔案為準，修改後立即寫回。
- **Email 正規化**：
  - 規則：`strip()` -> `lower()`。
  - 驗證：必須含且僅含一個 `@`，且 `@` 前後字串長度 > 0。
  - 異常：不合規拋出 `ValueError`。
- **Date 格式**：`YYYY-MM-DD`。
  - 驗證：使用 `datetime.strptime` 檢查真實存在性。
  - 異常：不合規拋出 `ValueError`。
- **狀態枚舉**：`"pending"`, `"yes"`, `"no"`, `"maybe"`。
- **ID 產生**：從 1 開始遞增，基於目前資料中的最大 ID + 1。

## 3. CLI 行為 (`main.py`)
- **命令**：`python main.py report <event_id>`
- **成功**：
  - 呼叫 `attendance_report(event_id)`。
  - 輸出：`json.dumps(result)` 至 `stdout`。
  - 退出碼：`0`。
- **失敗**：
  - 條件：`event_id` 非整數、活動不存在 (`KeyError`)、其他異常。
  - 輸出：錯誤訊息至 `stderr`。
  - 退出碼：非 0 (建議 `1`)。

## 4. 驗收標準
- 所有功能對應上述使用者故事。
- 函式簽名、回傳型別、例外類型與需求逐字一致。
- 僅使用 Python 標準函式庫 (`json`, `datetime`, `sys`, `os` 等)。
- 測試需涵蓋：正常流程、邊界條件（空名單、重複邀請）、異常處理（非法 email/date/id）。
