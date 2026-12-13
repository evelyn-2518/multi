# PRD: Notebook Linker

## 1. 使用者故事 (User Stories)
- **US1 建立筆記**: 身為使用者，我想新增標題與內容的筆記，以便儲存想法。
- **US2 查詢筆記**: 身為使用者，我想透過 ID 檢視特定筆記詳情，以便確認內容。
- **US3 刪除筆記**: 身為使用者，我想刪除筆記及其相關連結，以便整理空間。
- **US4 建立連結**: 身為使用者，我想建立筆記間的有向連結（relevance/dependency/association），以便表達關係。
- **US5 移除連結**: 身為使用者，我想移除特定方向的連結，以便修正關係。
- **US6 檢視連結**: 身為使用者，我想列出某筆記出發的所有連結，以便探索直接影響。
- **US7 探索相關**: 身為使用者，我想找出與某筆記直接相連（雙向）的其他筆記，以便發散思考。
- **US8 路徑搜尋**: 身為使用者，我想找出兩筆記間的最短路徑，以便理解概念間的橋樑。
- **US9 關鍵字搜尋**: 身為使用者，我想透過關鍵字搜尋筆記，以便快速定位內容。

## 2. 功能清單與邊界/錯誤處理
| 功能 | 說明 | 邊界與錯誤情況 |
| :--- | :--- | :--- |
| `add_note` | 新增筆記，回傳自增 ID。 | `title` 空白或重複（不分大小寫）→ `ValueError`。 |
| `get_note` | 回傳筆記字典。 | ID 不存在 → `KeyError`。 |
| `delete_note` | 刪除筆記及相關連結。 | 不存在回傳 `False`；存在回傳 `True`。ID 不重複使用。 |
| `link` | 建立有向連結。 | ID 不存在 → `KeyError`；`src==dst` 或 `kind` 非法 → `ValueError`。同對 src/dst 僅一連結，重複建立則更新 kind。 |
| `unlink` | 刪除特定方向連結。 | 存在回傳 `True`，否則 `False`。 |
| `get_links` | 回傳出發連結列表（依 to 排序）。 | ID 不存在 → `KeyError`。 |
| `related` | 回傳直接相連 ID（雙向，排序去重）。 | ID 不存在 → `KeyError`；可選 `kind` 過濾。 |
| `find_path` | BFS 最短路徑（雙向圖）。 | `start==end` 回傳 `[start]`；不通回傳 `[]`；ID 不存在 → `KeyError`。 |
| `search` | 關鍵字搜尋標題/內容。 | 不分大小寫，回傳排序 ID 列表。 |

## 3. 介面規格摘錄 (Interface Specs)
- **入口檔**: `main.py`
- **資料檔**: `notes.json` (CWD)。不存在視為空；每次修改立即寫回；每次讀取以檔案為準。
- **連結種類**: `"relevance"`, `"dependency"`, `"association"`。有方向 (src→dst)。
- **函式簽名**:
  - `def add_note(title: str, content: str = "") -> int`
  - `def get_note(note_id: int) -> dict`
  - `def delete_note(note_id: int) -> bool`
  - `def link(src: int, dst: int, kind: str = "relevance") -> None`
  - `def unlink(src: int, dst: int) -> bool`
  - `def get_links(note_id: int) -> list[dict]`
  - `def related(note_id: int, kind: str | None = None) -> list[int]`
  - `def find_path(start: int, end: int) -> list[int]`
  - `def search(keyword: str) -> list[int]`
- **回傳值結構**:
  - `get_note`: `{"id": int, "title": str, "content": str}`
  - `get_links`: `list[{"to": int, "kind": str}]`
- **例外**: `ValueError`, `KeyError` (詳見功能清單)。
- **CLI 參數**: 無（純函式介面）。
