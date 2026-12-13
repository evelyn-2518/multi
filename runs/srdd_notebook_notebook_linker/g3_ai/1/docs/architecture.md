# Notebook Linker 架構設計

## 1. 資料結構 (notes.json)
JSON 物件包含三個頂層欄位：
- `next_id`: `int`。下一個可用 ID 計數器。初始值為 1。
- `notes`: `dict`。鍵為 `id` (int)，值為 `{"title": str, "content": str}`。
- `links`: `list`。每個元素為 `{"src": int, "dst": int, "kind": str}`。
  - **唯一性**: 同一 `(src, dst)` 組合在 list 中最多只有一筆。

## 2. ID 分配機制
- `add_note` 時，取 `next_id` 作為新筆記 ID，並將 `next_id` 加 1。
- `delete_note` 時，**不**修改 `next_id`，確保 ID 永不重複使用。

## 3. 連結唯一性規則
- `link(src, dst, kind)`:
  1. 檢查 `src` 與 `dst` 是否存在於 `notes`。
  2. 檢查 `src != dst` 且 `kind` 在 `["relevance", "dependency", "association"]`。
  3. 在 `links` 列表中搜尋 `src` 與 `dst` 皆匹配的項目。
     - 若存在：更新該項目的 `kind` 為新值。
     - 若不存在：新增 `{"src": src, "dst": dst, "kind": kind}` 至 `links`。
- `unlink(src, dst)`:
  1. 在 `links` 中搜尋並移除匹配的項目。
  2. 回傳是否成功移除。

## 4. 持久化規則
- 所有修改 `notes` 或 `links` 的函式 (`add_note`, `delete_note`, `link`, `unlink`) 在修改記憶體狀態後，**立即**將完整 JSON 寫回 `notes.json`。
- 每次操作前，從 `notes.json` 重新讀取狀態（若檔案不存在則視為空狀態）。

## 5. find_path 演算法 (BFS)
- 將 `links` 視為無向圖（即 `src->dst` 也視為 `dst->src`）。
- 使用 BFS 從 `start` 搜尋至 `end`。
- 維護 `visited` 集合與 `parent` 字典以重建路徑。
- `start == end` 時直接回傳 `[start]`。
- 若 `end` 未被訪問到，回傳 `[]`。
- 路徑長度為經過的邊數最少。

## 6. 其他邏輯重點
- `get_links`: 過濾 `src == note_id`，依 `dst` 排序。
- `related`: 收集 `src == note_id` 的 `dst` 與 `dst == note_id` 的 `src`，去重、排序。若指定 `kind`，需額外過濾連結的 `kind`。
- `search`: 遍歷 `notes`，檢查 `title` 或 `content` 是否包含 `keyword` (case-insensitive)。
- 錯誤處理：嚴格遵循介面規格的 `ValueError` 與 `KeyError` 拋出條件。
