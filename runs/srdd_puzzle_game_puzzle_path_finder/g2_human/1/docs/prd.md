# Puzzle Path Finder - PRD

## 使用者故事 (User Stories)
1. **US-01 (載入地圖)**: 作為玩家，我輸入一個由 `#`, `.`, `S`, `G` 組成的 2D 字串清單，系統能正確驗證並初始化地圖，若格式錯誤（不等長、無 S/G、特殊字元）則拋出 `ValueError`。
2. **US-02 (放置箭頭)**: 作為玩家，我可以在空地或起點放置方向箭頭（`^`, `v`, `<`, `>`），系統會拒絕放置在牆壁或終點，並允許覆蓋已有箭頭。
3. **US-03 (旋轉箭頭)**: 作為玩家，我可以旋轉指定格子的箭頭（順時針 90 度），並獲得新方向；若該格無箭頭，系統回報 `KeyError`。
4. **US-04 (移除箭頭)**: 作為玩家，我可以移除指定格子的箭頭，系統回報是否成功移除（`bool`）。
5. **US-05 (模擬執行)**: 作為玩家，我執行 `run()`，系統根據箭頭引導角色移動。若進入牆壁、出界或陷入迴圈（同方向二次經過同格）則失敗；進入終點則成功。回傳路徑與步數。
6. **US-06 (最佳解計算)**: 作為玩家，我呼叫 `min_arrows()`，系統計算從無箭頭狀態開始，抵達終點所需的最少箭頭數，若無解回傳 -1。
7. **US-07 (進度記錄)**: 作為系統，我將玩家的完成紀錄（關卡、箭頭數、時間）寫入 JSON 檔案，僅保留每關最佳紀錄（箭頭少優先，其次時間少）。
8. **US-08 (進度讀取)**: 作為玩家，我讀取進度檔案，若檔案不存在則回傳空字典。

## 功能清單與邊界/錯誤處理

| 功能 | 介面/方法 | 邊界與錯誤情況 (Exceptions) |
| :--- | :--- | :--- |
| **初始化** | `Puzzle.__init__(grid)` | 1. 地圖為空、各列長度不等、含非法字元、S 或 G 數量非 1 個 → `ValueError`。<br>2. 不修改傳入的 `grid` 參數。 |
| **放置箭頭** | `Puzzle.place(row, col, dir)` | 1. 座標出界、格子為 `#` 或 `G`、方向非 `^v<>` → `ValueError`。<br>2. 允許放在 `S` 或 `.`。<br>3. 已有箭頭則覆蓋。 |
| **旋轉箭頭** | `Puzzle.rotate(row, col)` | 1. 該格無箭頭 → `KeyError`。<br>2. 順時針旋轉：`^`->`>`->`v`->`<`->`^`。 |
| **移除箭頭** | `Puzzle.remove(row, col)` | 1. 有箭頭回傳 `True`，無則 `False`。<br>2. 不檢查邊界（依 spec 僅回傳 bool，若需嚴格可考慮 ValueError，但 spec 僅說回傳 bool，通常隱含存在性檢查或僅操作字典）。*註：Spec 未明確說明 remove 對出界的行為，依常理應僅操作內部狀態，若出界應無箭頭，回傳 False 或 ValueError 需明確。依 spec "移除該格箭頭"，通常 implies valid access or safe access. 這裡假設僅操作內部字典，若 key 不存在回傳 False。* |
| **查詢箭頭** | `Puzzle.arrows()` | 回傳深複製或不可變視圖，避免外部修改影響內部狀態。 |
| **模擬執行** | `Puzzle.run()` | 1. 初始方向：起點有箭頭則用箭頭方向，否則 `>`。<br>2. 移動：每步前進一格。<br>3. 轉向：進入有箭頭格子，方向變為箭頭方向。<br>4. 失敗條件：撞牆、出界、迴圈（同方向二次經過同格）。<br>5. 成功條件：進入 `G`。<br>6. 回傳 dict: `success` (bool), `path` (list of tuples), `steps` (int)。 |
| **最少箭頭** | `Puzzle.min_arrows()` | 1. 忽略目前已放置箭頭，從空狀態開始搜尋。<br>2. 無解回傳 -1。<br>3. 需考慮狀態空間爆炸，建議使用 BFS/DFS + 剪枝或 A*。 |
| **關卡資料** | `LEVELS` | 至少 3 個關卡，由易到難，皆需有解。 |
| **記錄進度** | `record_completion(...)` | 1. `level` 超出 `LEVELS` 範圍、`arrows_used` < 0、`seconds` < 0 → `ValueError`。<br>2. 更新 JSON 檔案，比較邏輯：arrows 少者勝；arrows 相同，seconds 少者勝。 |
| **讀取進度** | `load_progress(...)` | 1. 檔案不存在回傳 `{}`。<br>2. 回傳格式：`{level_idx: {"arrows": int, "seconds": float}}`。 |

## 介面規格摘錄 (Interface Specs)

1.  **入口檔**: `main.py`
2.  **地圖表示**: `list[str]`，等長。字元：`#`(牆), `.`(空地), `S`(起點, 1個), `G`(終點, 1個)。座標 `(row, col)` 從 0 開始。
3.  **箭頭方向**: `^` (上), `v` (下), `<` (左), `>` (右)。
4.  **箭頭放置規則**: 可放空地(`.`)或起點(`S`)。不可放牆(`#`)或終點(`G`)。每格最多一個。
5.  **移動規則**:
    *   起點初始方向 `>`，若起點有箭頭則為箭頭方向。
    *   每步沿當前方向前進 1 格。
    *   進入有箭頭格子，方向更新為該箭頭方向。
    *   進入 `G` 成功。
    *   撞牆/出界/迴圈(同方向二次經過同格) 失敗。
6.  **`class Puzzle`**:
    *   `__init__(self, grid: list[str])`: 驗證地圖，拋 `ValueError` 若錯誤。
    *   `place(self, row: int, col: int, direction: str) -> None`: 放置/覆蓋箭頭，拋 `ValueError` 若非法。
    *   `rotate(self, row: int, col: int) -> str`: 順時針旋轉，回傳新方向，拋 `KeyError` 若無箭頭。
    *   `remove(self, row: int, col: int) -> bool`: 移除箭頭，回傳 `True/False`。
    *   `arrows(self) -> dict[tuple[int, int], str]`: 回傳箭頭字典（需防外部修改）。
    *   `run(self) -> dict`: 回傳 `{"success": bool, "path": list[tuple[int, int]], "steps": int}`。
    *   `min_arrows(self) -> int`: 計算最少箭頭數，無解回 -1。
7.  **`LEVELS`**: `list[list[str]]`，至少 3 個，由易到難，皆有解。
8.  **`record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`**:
    *   拋 `ValueError` 若 `level` 無效或參數為負。
    *   保留最佳紀錄（arrows 優先，其次 seconds）。
9.  **`load_progress(path: str = "progress.json") -> dict[int, dict]`**:
    *   回傳 `{level_idx: {"arrows": int, "seconds": float}}`。
    *   檔案不存在回傳 `{}`。
```
