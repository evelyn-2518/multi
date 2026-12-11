# Notebook Linker 需求分析

## 1. 功能清單與使用者故事
| 功能 | 使用者故事 | 對應函式 |
|------|------------|----------|
| 新增筆記 | 作為使用者，我想新增標題與內容，以便記錄想法。 | `add_note` |
| 查詢筆記 | 作為使用者，我想透過 ID 查看筆記詳情，以便確認內容。 | `get_note` |
| 刪除筆記 | 作為使用者，我想刪除筆記及其所有連結，以便整理空間。 | `delete_note` |
| 建立連結 | 作為使用者，我想依三種種類建立有向連結，以便標記關係。 | `link` |
| 移除連結 | 作為使用者，我想移除特定方向的連結，以便更正錯誤。 | `unlink` |
| 查詢連結 | 作為使用者，我想查看某筆記出發的連結，以便了解輸出關係。 | `get_links` |
| 查詢相關筆記 | 作為使用者，我想查詢直接相連的筆記（可過濾種類），以便探索關聯。 | `related` |
| 路徑搜尋 | 作為使用者，我想尋找兩筆記間最短路徑（無向），以便追蹤邏輯鏈。 | `find_path` |
| 關鍵字搜尋 | 作為使用者，我想搜尋標題或內容含關鍵字的筆記，以便快速定位。 | `search` |

## 2. 介面規格細節

### ID 規則
- **起始**：從 `1` 開始遞增。
- **唯一性**：刪除後 ID 不重複使用（需維護 `max_id` 或類似機制）。
- **型別**：`int`。

### 連結規則
- **種類**：僅限 `"relevance"`, `"dependency"`, `"association"`。
- **方向**：有向 (`src` -> `dst`)。
- **唯一性**：同一對 `(src, dst)` 最多一條連結。若重複建立，**覆蓋**為新種類。
- **無自環**：`src != dst`。

### 函式簽名、回傳值與例外

1.  **`add_note(title: str, content: str = "") -> int`**
    -   **回傳**：新筆記 `id` (`int`)。
    -   **例外**：
        -   `ValueError`：`title.strip()` 為空；或標題與既有筆記相同（**不分大小寫**）。
    -   **副作用**：寫入 `notes.json`。

2.  **`get_note(note_id: int) -> dict`**
    -   **回傳**：`{"id": int, "title": str, "content": str}`。
    -   **例外**：`KeyError`：ID 不存在。

3.  **`delete_note(note_id: int) -> bool`**
    -   **回傳**：`True` (存在並刪除) / `False` (不存在)。
    -   **副作用**：刪除該筆記及所有涉及該 ID 的連結（作為 src 或 dst）。寫入 `notes.json`。

4.  **`link(src: int, dst: int, kind: str = "relevance") -> None`**
    -   **回傳**：`None`。
    -   **例外**：
        -   `KeyError`：`src` 或 `dst` 不存在。
        -   `ValueError`：`src == dst`；或 `kind` 不在三種允許值中。
    -   **副作用**：寫入 `notes.json`。

5.  **`unlink(src: int, dst: int) -> bool`**
    -   **回傳**：`True` (存在並刪除) / `False` (不存在)。
    -   **副作用**：寫入 `notes.json`。

6.  **`get_links(note_id: int) -> list[dict]`**
    -   **回傳**：`[{"to": int, "kind": str}, ...]`，依 `to` **由小到大**排序。
    -   **例外**：`KeyError`：ID 不存在。
    -   **說明**：僅回傳 `note_id` 作為 `src` 的連結。

7.  **`related(note_id: int, kind: str | None = None) -> list[int]`**
    -   **回傳**：`[int, ...]`，**由小到大**、**不重複**。
    -   **例外**：`KeyError`：ID 不存在。
    -   **邏輯**：
        -   包含 `note_id` 作為 `src` 的 `dst`。
        -   包含 `note_id` 作為 `dst` 的 `src`。
        -   若指定 `kind`，僅計算該種類的連結。

8.  **`find_path(start: int, end: int) -> list[int]`**
    -   **回傳**：`[id1, id2, ..., idn]` 最短路徑（含頭尾）；`start == end` 回傳 `[start]`；不相通回傳 `[]`。
    -   **例外**：`KeyError`：任一 ID 不存在。
    -   **邏輯**：圖視為**無向**（雙向）。使用 BFS 尋找最少邊數路徑。

9.  **`search(keyword: str) -> list[int]`**
    -   **回傳**：`[int, ...]`，依 ID **由小到大**。
    -   **邏輯**：標題或內容包含 `keyword`（**不分大小寫**）。

## 3. 資料持久化
- **檔案**：`notes.json` (CWD)。
- **策略**：
    -   不存在時視為空。
    -   每次修改（add/delete/link/unlink）後**立即寫回**。
    -   每次讀取（get/links/related/path/search）以檔案內容為準（或內部快取同步，但規格強調以檔案為準，建議每次操作前載入或確保記憶體狀態與檔案一致。考慮到效能與簡單性，通常建議在每次 public function 進入時載入或維護一個 singleton 狀態並即時同步。鑑於「每次讀取都以檔案內容為準」，最嚴格的解釋是每次讀取操作都應重新讀取檔案，或者確保寫入是同步的且記憶體狀態是唯一的真實來源。為了符合標準函式庫且無額外狀態管理的複雜度，建議實作一個 `load_data()` 和 `save_data()` 輔助函式，並在每個 public 函式開始時 `load`，結束時若修改則 `save`。這確保了多程序或外部修改的一致性，雖然效能較低，但最符合規格文字描述。)
    -   *修正*：為了簡潔與效能，通常「以檔案為準」意味著檔案是 Source of Truth。實作時應在每個函式呼叫時從檔案載入最新狀態，執行邏輯，若有變更則寫回。

## 4. 驗收標準檢查
- [x] 每個功能都有對應的使用者故事。
- [x] 介面規格逐字列出且沒有遺漏。
- [x] ID 規則明確（遞增、不重用）。
- [x] 連結規則明確（三種、有向、唯一覆蓋、無自環）。
- [x] 例外處理明確（ValueError, KeyError）。
- [x] 排序規則明確（get_links 依 to, related 依 id, search 依 id）。
- [x] 搜尋規則明確（不分大小寫，標題或內容）。
- [x] 路徑搜尋規則明確（無向，BFS，start==end 特殊處理）。
