# PRD: Notebook Linker

## 1. 介面規格摘要 (Interface Spec)
**檔案**：`main.py` (入口), `notes.json` (資料)
**ID 規則**：int, 從 1 遞增，刪除後不重用。
**連結規則**：`src` -> `dst`，種類限 `relevance`, `dependency`, `association`。同對 src/dst 僅存一條（覆蓋）。

**函式簽名與行為**：
1. `add_note(title: str, content: str = "") -> int`
   - 回傳新 id。
   - 例外：`ValueError` (標題去空白後為空, 或標題重複-不分大小寫)。
2. `get_note(note_id: int) -> dict`
   - 回傳 `{"id", "title", "content"}`。
   - 例外：`KeyError` (id 不存在)。
3. `delete_note(note_id: int) -> bool`
   - 刪除筆記及相關連結。回傳 `True`/`False`。
4. `link(src: int, dst: int, kind: str = "relevance") -> None`
   - 建立/更新連結。
   - 例外：`KeyError` (id 不存在), `ValueError` (src==dst 或 kind 無效)。
5. `unlink(src: int, dst: int) -> bool`
   - 刪除連結。回傳 `True`/`False`。
6. `get_links(note_id: int) -> list[dict]`
   - 回傳出邊連結 `[{"to": int, "kind": str}]`，依 `to` 升序。
   - 例外：`KeyError`。
7. `related(note_id: int, kind: str | None = None) -> list[int]`
   - 回傳直接相連（雙向）的 id，升序、去重。`kind` 可選。
   - 例外：`KeyError`。
8. `find_path(start: int, end: int) -> list[int]`
   - BFS 最短路徑（雙向圖）。`start==end` 回傳 `[start]`，不相通回傳 `[]`。
   - 例外：`KeyError`。
9. `search(keyword: str) -> list[int]`
   - 標題或內容包含 keyword（不分大小寫）的 id，升序。

## 2. 使用者故事 (User Stories)
| ID | 角色 | 故事 | 驗收標準 (AC) |
|----|------|------|---------------|
| US1 | 使用者 | 我想新增筆記，以便記錄想法。 | 1. 成功回傳 id。<br>2. 空標題或重複標題拋出 `ValueError`。<br>3. ID 唯一且不重用。 |
| US2 | 使用者 | 我想查看特定筆記內容。 | 1. 回傳正確字典。<br>2. 不存在拋出 `KeyError`。 |
| US3 | 使用者 | 我想刪除筆記以清理空間。 | 1. 刪除後筆記及其連結消失。<br>2. 回傳布林值。<br>3. ID 不再重用。 |
| US4 | 使用者 | 我想在筆記間建立連結（關聯/相依/聯想）。 | 1. 成功建立連結。<br>2. 同對 src/dst 重複建立時更新種類。<br>3. 無效參數拋出 `ValueError`/`KeyError`。 |
| US5 | 使用者 | 我想移除兩筆記間的連結。 | 1. 成功移除。<br>2. 不存在時回傳 `False`。 |
| US6 | 使用者 | 我想查看某筆記指向了哪些筆記。 | 1. 回傳出邊列表，依 `to` 排序。<br>2. 不存在拋出 `KeyError`。 |
| US7 | 使用者 | 我想找出與某筆記直接相關的筆記。 | 1. 回傳雙向相連 id，升序去重。<br>2. 可依種類過濾。<br>3. 不存在拋出 `KeyError`。 |
| US8 | 使用者 | 我想探索兩筆記之間的最短路徑。 | 1. 回傳最短路徑 id 列表（雙向）。<br>2. 同點回傳 `[id]`。<br>3. 不通回傳 `[]`。<br>4. 不存在拋出 `KeyError`。 |
| US9 | 使用者 | 我想搜尋包含關鍵字的筆記。 | 1. 標題或內容匹配（不分大小寫）。<br>2. 回傳 id 列表，升序。 |

## 3. 功能清單與邊界 (Features & Edge Cases)
1. **資料持久化**
   - 每次操作後立即寫入 `notes.json`。
   - 讀取時若檔案不存在，視為空數據結構。
   - 結構建議：`{"next_id": int, "notes": {id: {title, content}}, "links": [{src, dst, kind}]}` 或類似結構以確保 ID 不重用。
2. **ID 管理**
   - 維護 `next_id` 計數器。
   - 刪除筆記時不遞減 `next_id`。
3. **連結唯一性**
   - `link()` 實現時需檢查是否已存在 `(src, dst)` 對，若存在則更新 `kind`，否則新增。
4. **搜尋與排序**
   - `search` 使用 `lower()` 進行不區分大小寫比較。
   - 所有回傳列表需確保升序排列。
5. **路徑搜尋 (BFS)**
   - 構建無向圖鄰接表進行 BFS。
   - 處理 `start == end` 的特殊情況。
