# Notebook Linker 設計文件

## 1. 檔案結構
- `main.py`：唯一入口檔，包含所有邏輯與資料存取。

## 2. 資料庫／儲存設計
- **檔案**：`notes.json`（目前工作目錄）。
- **格式**：JSON 物件，包含 `next_id` (int), `notes` (dict: id -> {title, content}), `links` (list: {src, dst, kind})。
  ```json
  {
    "next_id": 3,
    "notes": {
      "1": {"title": "A", "content": "a"},
      "2": {"title": "B", "content": "b"}
    },
    "links": [
      {"src": 1, "dst": 2, "kind": "relevance"}
    ]
  }
  ```
- **讀寫時機**：
  - **讀取**：每個函式執行前呼叫 `_load_data()`。若檔案不存在或內容無效，回傳預設空結構 `{"next_id": 1, "notes": {}, "links": []}`。
  - **寫入**：僅在資料發生變更的函式（`add_note`, `delete_note`, `link`, `unlink`）結束前呼叫 `_save_data(data)` 立即寫回。
  - **並行/一致性**：無鎖設計，假設單執行緒執行。

## 3. 資料結構
- **Note**: `dict` with keys `id`, `title`, `content`.
- **Link**: `dict` with keys `src`, `dst`, `kind`.
- **Graph**: Implicitly built from `links` list for BFS and adjacency checks.

## 4. 函式清單

### 內部輔助函式
- `_load_data() -> dict`
  - 讀取 `notes.json`，處理檔案不存在。
- `_save_data(data: dict) -> None`
  - 將資料寫入 `notes.json`。
- `_build_adjacency(data: dict) -> dict[int, list[int]]`
  - 從 `links` 建構雙向鄰接表供 BFS 使用。

### 介面函式
1. `add_note(title: str, content: str = "") -> int`
   - 驗證 `title` 非空且唯一（不分大小寫）。
   - 分配 `next_id`，新增筆記，更新 `next_id`。
   - 回傳新 `id`。
   - 例外：`ValueError` (標題空白或重複)。

2. `get_note(note_id: int) -> dict`
   - 回傳 `{"id": note_id, "title": ..., "content": ...}`。
   - 例外：`KeyError` (ID 不存在)。

3. `delete_note(note_id: int) -> bool`
   - 移除筆記及所有 `src` 或 `dst` 為該 ID 的連結。
   - 回傳 `True` (存在) 或 `False` (不存在)。

4. `link(src: int, dst: int, kind: str = "relevance") -> None`
   - 驗證 ID 存在、`src != dst`、`kind` 合法。
   - 若 `(src, dst)` 連結已存在，更新 `kind`；否則新增。
   - 例外：`KeyError` (ID 不存在), `ValueError` (參數非法)。

5. `unlink(src: int, dst: int) -> bool`
   - 移除 `src -> dst` 連結。
   - 回傳 `True` (移除成功) 或 `False` (不存在)。

6. `get_links(note_id: int) -> list[dict]`
   - 回傳 `src == note_id` 的連結，格式 `[{"to": dst, "kind": kind}]`，依 `to` 排序。
   - 例外：`KeyError` (ID 不存在)。

7. `related(note_id: int, kind: str | None = None) -> list[int]`
   - 回傳與 `note_id` 直接相連的 ID（雙向），排序去重。
   - 若 `kind` 提供，僅計算該種類的連結。
   - 例外：`KeyError` (ID 不存在)。

8. `find_path(start: int, end: int) -> list[int]`
   - BFS 搜尋最短路徑（雙向圖）。
   - `start == end` 回傳 `[start]`。
   - 不相通回傳 `[]`。
   - 例外：`KeyError` (ID 不存在)。

9. `search(keyword: str) -> list[int]`
   - 回傳標題或內容包含 `keyword`（不分大小寫）的 ID，排序。
