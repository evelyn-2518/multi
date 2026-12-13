# Notebook Linker 需求分析

## 1. 功能清單與使用者故事
| 功能 | 使用者故事 |
| :--- | :--- |
| 新增筆記 | 作為使用者，我想新增標題與內容，以便記錄想法。 |
| 查詢筆記 | 作為使用者，我想依 ID 查詢筆記詳情，以便檢視內容。 |
| 刪除筆記 | 作為使用者，我想刪除筆記及其相關連結，以便整理資料。 |
| 建立連結 | 作為使用者，我想在兩則筆記間建立特定類型連結，以便建立關係。 |
| 刪除連結 | 作為使用者，我想移除特定連結，以便更新關係。 |
| 查詢連結 | 作為使用者，我想查詢某筆記出發的連結，以便了解直接關聯。 |
| 查詢相關筆記 | 作為使用者，我想查詢與某筆記直接相連的筆記（可過濾類型），以便探索想法。 |
| 最短路徑 | 作為使用者，我想查詢兩筆記間的最短路徑，以便理解間接關係。 |
| 搜尋 | 作為使用者，我想依關鍵字搜尋標題或內容，以便快速找到筆記。 |

## 2. 介面規格細節
- **資料檔**: `notes.json` (不存在視為空，讀寫即時同步)。
- **連結種類**: `"relevance"`, `"dependency"`, `"association"`。方向性 `src -> dst`，唯一鍵 `(src, dst)`。

### 函式簽名與規格
1. **`add_note(title: str, content: str = "") -> int`**
   - **回傳**: 新筆記 ID (int, 從 1 遞增，刪除不重用)。
   - **例外**: `ValueError` (標題去空白後為空，或標題重複-不分大小寫)。
2. **`get_note(note_id: int) -> dict`**
   - **回傳**: `{"id": int, "title": str, "content": str}`。
   - **例外**: `KeyError` (ID 不存在)。
3. **`delete_note(note_id: int) -> bool`**
   - **回傳**: `True` (成功), `False` (不存在)。
   - **副作用**: 刪除該筆記及所有相關連結。
4. **`link(src: int, dst: int, kind: str = "relevance") -> None`**
   - **例外**: `KeyError` (ID 不存在), `ValueError` (`src==dst` 或 `kind` 非法)。
   - **行為**: 建立連結；若 `(src, dst)` 已存在，則更新 `kind`。
5. **`unlink(src: int, dst: int) -> bool`**
   - **回傳**: `True` (成功), `False` (不存在)。
6. **`get_links(note_id: int) -> list[dict]`**
   - **回傳**: 出發連結列表，依 `to` 升冪排序。格式: `[{"to": int, "kind": str}, ...]`。
   - **例外**: `KeyError` (ID 不存在)。
7. **`related(note_id: int, kind: str | None = None) -> list[int]`**
   - **回傳**: 直接相連筆記 ID (不分方向)，升冪、去重。
   - **例外**: `KeyError` (ID 不存在)。
8. **`find_path(start: int, end: int) -> list[int]`**
   - **回傳**: 最短路徑 ID 列表 (含頭尾)。`start==end` 回傳 `[start]`；不通回傳 `[]`。
   - **例外**: `KeyError` (ID 不存在)。
   - **邏輯**: 連結視為雙向圖，BFS 求最短路。
9. **`search(keyword: str) -> list[int]`**
   - **回傳**: 標題或內容包含 `keyword` (不分大小寫) 的筆記 ID，升冪排序。

## 3. 資料結構建議 (內部)
- `notes`: `{id: {"title": str, "content": str}}`
- `links`: `{(src, dst): kind}` 或 `[{src, dst, kind}]`
- `next_id`: int (記錄下一個可用 ID，確保刪除後不重用)
