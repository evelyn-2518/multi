# Notebook Linker 實作任務

## 任務 1：基礎儲存與筆記管理
- **目標**：實作資料讀寫與筆記 CRUD。
- **範圍**：
  - `_load_data()`：讀取 `notes.json`，處理不存在/無效情況，回傳預設結構。
  - `_save_data(data)`：寫入 `notes.json`。
  - `add_note(title, content)`：驗證標題（非空、不重複不分大小寫），分配 ID，儲存。
  - `get_note(note_id)`：回傳筆記字典，不存在拋 `KeyError`。
  - `delete_note(note_id)`：刪除筆記及相關連結，回傳 `bool`。
- **完成條件**：
  - `notes.json` 格式符合設計（`next_id`, `notes`, `links`）。
  - `add_note` 正確處理 `ValueError` 並回傳遞增 ID。
  - `delete_note` 正確移除相關連結並回傳正確布林值。
  - 每次修改後立即寫檔，讀取以檔案為準。

## 任務 2：連結管理
- **目標**：實作連結的建立、刪除與查詢。
- **範圍**：
  - `link(src, dst, kind)`：驗證 ID、`src!=dst`、`kind` 合法性；處理重複連結（更新 kind）。
  - `unlink(src, dst)`：刪除特定方向連結，回傳 `bool`。
  - `get_links(note_id)`：回傳出發連結列表，依 `to` 排序。
- **完成條件**：
  - `link` 正確拋出 `KeyError` 和 `ValueError`。
  - 重複 `link` 同一對 `src/dst` 時更新 `kind` 而非新增。
  - `get_links` 回傳格式正確且排序正確。
  - `unlink` 正確回傳布林值並更新檔案。

## 任務 3：圖演算法與搜尋
- **目標**：實作基於圖的查詢功能。
- **範圍**：
  - `_build_adjacency(data)`：從 `links` 建構雙向鄰接表。
  - `related(note_id, kind)`：回傳直接相連 ID（雙向），可選 `kind` 過濾，排序去重。
  - `find_path(start, end)`：BFS 最短路徑（雙向圖），處理 `start==end` 與不相通情況。
  - `search(keyword)`：關鍵字搜尋標題/內容（不分大小寫），回傳排序 ID。
- **完成條件**：
  - `related` 正確處理雙向連結與 `kind` 過濾。
  - `find_path` 正確使用 BFS 回傳最短路徑，邊界情況處理正確。
  - `search` 正確進行不分大小寫搜尋並回傳排序結果。
  - 所有函式在 ID 不存在時正確拋出 `KeyError`。

## 任務 4：整合測試與驗收
- **目標**：確保所有功能符合介面規格。
- **範圍**：
  - 測試所有函式的正常與異常路徑。
  - 驗證 `notes.json` 持久化正確性。
  - 確認 ID 不重複使用。
- **完成條件**：
  - 所有介面函式行為符合 PRD 與設計文件。
  - 錯誤處理符合規格（`ValueError`, `KeyError`）。
  - 資料持久化正確，重新讀取後狀態一致。
