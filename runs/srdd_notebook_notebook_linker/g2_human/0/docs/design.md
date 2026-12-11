# Notebook Linker 設計文件

## 1. 檔案結構
- `main.py`：核心邏輯實作與入口。
- `notes.json`：資料持久化檔案（位於目前工作目錄）。

## 2. 資料結構與儲存設計
### JSON 格式 (`notes.json`)
```json
{
  "next_id": 1,
  "notes": {
    "1": {"title": "Title", "content": "Content"}
  },
  "links": [
    {"src": 1, "dst": 2, "kind": "relevance"}
  ]
}
```
- `next_id`：下一個可用 ID，刪除後不重用。
- `notes`：字典，Key 為 ID (str/int)，Value 為 `{"title": str, "content": str}`。
- `links`：列表，每筆為 `{"src": int, "dst": int, "kind": str}`。

### 讀寫時機
- **讀取**：程式啟動或每次操作前呼叫 `_load()`。若檔案不存在，回傳預設空結構 `{"next_id": 1, "notes": {}, "links": []}`。
- **寫入**：任何修改 `notes` 或 `links` 的操作（add, delete, link, unlink）後，立即呼叫 `_save()` 寫回檔案。

## 3. 函式清單
| 函式名稱 | 參數 | 回傳值 | 例外 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `add_note` | `title: str, content: str = ""` | `int` | `ValueError` | 新增筆記。檢查標題非空且唯一（不分大小寫）。 |
| `get_note` | `note_id: int` | `dict` | `KeyError` | 回傳 `{"id", "title", "content"}`。 |
| `delete_note` | `note_id: int` | `bool` | - | 刪除筆記及相關連結。回傳是否成功。 |
| `link` | `src: int, dst: int, kind: str = "relevance"` | `None` | `KeyError`, `ValueError` | 建立/更新連結。驗證 ID 存在、src!=dst、kind 合法。 |
| `unlink` | `src: int, dst: int` | `bool` | - | 刪除指定方向的連結。 |
| `get_links` | `note_id: int` | `list[dict]` | `KeyError` | 回傳由 `note_id` 出發的連結，依 `to` 排序。 |
| `related` | `note_id: int, kind: str \| None = None` | `list[int]` | `KeyError` | 回傳直接相連（雙向）的 ID，升序去重。可過濾 kind。 |
| `find_path` | `start: int, end: int` | `list[int]` | `KeyError` | BFS 最短路徑（雙向）。start==end 回傳 `[start]`，不通回傳 `[]`。 |
| `search` | `keyword: str` | `list[int]` | - | 回傳標題或內容包含 keyword（不分大小寫）的 ID，升序。 |

## 4. 實作要點
- **ID 管理**：使用 `next_id` 遞增，刪除時不減。
- **連結唯一性**：`link` 時檢查 `(src, dst)` 是否存在，存在則更新 `kind`，否則新增。
- **搜尋**：使用 `str.lower()` 進行不區分大小寫比對。
- **路徑搜尋**：構建無向圖鄰接表，使用 `collections.deque` 進行 BFS。
