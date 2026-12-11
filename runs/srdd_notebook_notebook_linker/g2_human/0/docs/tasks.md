# Notebook Linker 實作任務清單

## 任務 1: 基礎結構與持久化 (`main.py` 基礎部分)
- **目標**：建立 `main.py`，實作 JSON 讀寫機制。
- **實作內容**：
  1. 定義預設資料結構 `_default_data()`：`{"next_id": 1, "notes": {}, "links": []}`。
  2. 實作 `_load()`：讀取 `notes.json`，若不存在或格式錯誤回傳預設結構。
  3. 實作 `_save(data)`：將資料寫入 `notes.json`。
  4. 實作 `_get_id_str(nid)`：輔助函式，將 int id 轉為 str 以便在 dict 中存取（JSON key 為 str）。
- **完成條件**：
  - `main.py` 可執行且不報錯。
  - `_load()` 在無檔案時回傳正確預設值。
  - `_save()` 能正確產生 `notes.json` 檔案。

## 任務 2: 筆記 CRUD 功能
- **目標**：實作筆記的新增、查詢、刪除。
- **實作內容**：
  1. `add_note(title, content="")`：
     - 驗證 `title.strip()` 非空，否則 `ValueError`。
     - 檢查標題唯一性（不分大小寫），若重複 `ValueError`。
     - 分配新 id (`data["next_id"]`)，更新 `next_id`。
     - 寫入 `data["notes"][str(id)]`。
     - `_save(data)` 並回傳 id。
  2. `get_note(note_id)`：
     - 檢查 id 存在，否則 `KeyError`。
     - 回傳 `{"id": int, "title": str, "content": str}`。
  3. `delete_note(note_id)`：
     - 檢查 id 存在，否則回傳 `False`。
     - 從 `notes` 移除該 id。
     - 從 `links` 移除所有 `src` 或 `dst` 等於該 id 的連結。
     - `_save(data)` 並回傳 `True`。
- **完成條件**：
  - 新增筆記回傳正確遞增 id。
  - 重複標題或空標題拋出 `ValueError`。
  - 刪除筆記後，`get_note` 拋出 `KeyError`，且相關連結被清除。
  - ID 刪除後不重用。

## 任務 3: 連結管理功能
- **目標**：實作連結的建立、移除與查詢。
- **實作內容**：
  1. `link(src, dst, kind="relevance")`：
     - 驗證 `src != dst` 且 `kind` 在 `["relevance", "dependency", "association"]`，否則 `ValueError`。
     - 驗證 `src` 和 `dst` 存在，否則 `KeyError`。
     - 檢查 `links` 中是否已有 `(src, dst)`，若有則更新 `kind`，否則新增。
     - `_save(data)`。
  2. `unlink(src, dst)`：
     - 在 `links` 中尋找 `(src, dst)`，若存在則移除並 `_save(data)`，回傳 `True`；否則回傳 `False`。
  3. `get_links(note_id)`：
     - 驗證 id 存在，否則 `KeyError`。
     - 篩選 `links` 中 `src == note_id` 的項目。
     - 回傳 `[{"to": dst, "kind": kind}]`，依 `to` 升序排序。
- **完成條件**：
  - 建立連結成功，重複建立同對 src/dst 時覆蓋 kind。
  - 無效參數（自環、非法 kind、不存在 id）拋出正確例外。
  - `unlink` 正確移除連結並回傳布林值。
  - `get_links` 回傳排序後的出邊列表。

## 任務 4: 進階查詢與路徑搜尋
- **目標**：實作相關筆記查詢、路徑搜尋與關鍵字搜尋。
- **實作內容**：
  1. `related(note_id, kind=None)`：
     - 驗證 id 存在，否則 `KeyError`。
     - 收集所有與 `note_id` 相連（src 或 dst）的連結。
     - 若指定 `kind`，過濾該種類。
     - 收集相對端的 id，去重並升序排序回傳。
  2. `find_path(start, end)`：
     - 驗證 `start` 和 `end` 存在，否則 `KeyError`。
     - 若 `start == end`，回傳 `[start]`。
     - 構建無向圖鄰接表（從 `links` 產生，src->dst 和 dst->src）。
     - 使用 BFS (`collections.deque`) 尋找最短路徑。
     - 若找到路徑，回傳 id 列表；否則回傳 `[]`。
  3. `search(keyword)`：
     - 遍歷所有筆記。
     - 檢查 `title.lower()` 或 `content.lower()` 是否包含 `keyword.lower()`。
     - 收集匹配的 id，升序排序回傳。
- **完成條件**：
  - `related` 正確回傳雙向相連且去重排序的 id 列表，支持 kind 過濾。
  - `find_path` 正確回傳最短路徑，處理起點等於終點及不通的情況。
  - `search` 正確回傳不分大小寫匹配的 id 列表。

## 任務 5: 整合測試與驗證
- **目標**：確保所有功能協同運作，符合 PRD 驗收標準。
- **實作內容**：
  1. 執行完整流程：新增筆記 -> 建立連結 -> 查詢 -> 修改連結 -> 刪除 -> 搜尋 -> 路徑。
  2. 驗證 `notes.json` 持久化正確性（重新載入後狀態一致）。
  3. 檢查邊界條件：空標題、重複標題、無效連結種類、自環連結、不存在的 id 操作。
- **完成條件**：
  - 所有 PRD 中列出的函式介面行為符合規格。
  - 例外處理正確（`ValueError`, `KeyError`）。
  - 資料結構在多次操作後保持正確，ID 不重用。
  - 無 GUI 依賴，僅使用 Python 標準函式庫。
