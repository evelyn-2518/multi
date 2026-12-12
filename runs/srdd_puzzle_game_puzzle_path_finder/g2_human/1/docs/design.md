# Puzzle Path Finder Design

## 檔案結構
- `main.py`: 包含 `Puzzle` class, `LEVELS`, `record_completion`, `load_progress`.
- `progress.json`: 進度儲存檔 (JSON 格式)。

## 資料結構
- `Puzzle._grid`: `list[str]` (原始地圖副本)。
- `Puzzle._start`: `tuple[int, int]`。
- `Puzzle._goal`: `tuple[int, int]`。
- `Puzzle._arrows`: `dict[tuple[int, int], str]` (key: (row, col), value: direction)。

## 資料庫／儲存設計
- **格式**: JSON 字典，Key 為關卡索引 (int 字串表示於 JSON 中，讀取時轉 int)，Value 為 `{"arrows": int, "seconds": float}`。
- **讀取**: `load_progress` 檢查檔案存在性。若不存在回傳 `{}`。解析 JSON 為 dict。
- **寫入**: `record_completion` 讀取現有進度，比較新紀錄與舊紀錄 (arrows 較少優先，相同則 seconds 較少優先)。若新紀錄較佳則更新。寫回 JSON 檔案。

## 函式清單

### Class: Puzzle
1. `__init__(self, grid: list[str]) -> None`
   - 驗證 grid 合法性 (非空、等長、合法字元、S/G 各一個)。
   - 異常: `ValueError` (驗證失敗)。
   - 初始化 `_grid`, `_start`, `_goal`, `_arrows={}`。

2. `place(self, row: int, col: int, direction: str) -> None`
   - 驗證座標與方向。檢查格子非牆/終點。
   - 異常: `ValueError` (座標出界、方向錯誤、格子為 # 或 G)。
   - 更新 `_arrows[(row, col)] = direction`。

3. `rotate(self, row: int, col: int) -> str`
   - 檢查 `(row, col)` 在 `_arrows` 中。
   - 異常: `KeyError` (無箭頭)。
   - 旋轉方向 (`^`->`>`->`v`->`<`->`^`)，更新 `_arrows`，回傳新方向。

4. `remove(self, row: int, col: int) -> bool`
   - 嘗試從 `_arrows` 移除 `(row, col)`。
   - 回傳 `True` 若存在並移除，否則 `False`。

5. `arrows(self) -> dict[tuple[int, int], str]`
   - 回傳 `_arrows` 的淺層複製 (dict 本身是新的，但 key 是 tuple 不可變，value 是 str 不可變，故淺層複製足夠防止外部修改影響內部結構，但為安全起見通常回傳 copy)。
   - 註: 題目要求「修改回傳值不可影響謎題」，故回傳 `dict(self._arrows)`。

6. `run(self) -> dict`
   - 模擬移動。
   - 狀態: `pos`, `dir`, `visited` (set of (pos, dir))。
   - 初始: `pos=_start`, `dir=_arrows.get(_start, '>')`。
   - 迴圈:
     - 記錄 `path.append(pos)`。
     - 計算下一步 `next_pos`。
     - 檢查 `next_pos` 出界或為 `#` -> 失敗。
     - 檢查 `(next_pos, dir)` 是否在 `visited` -> 失敗 (迴圈)。
     - 加入 `visited`。
     - 移動到 `next_pos`。
     - 若 `next_pos == _goal` -> 成功。
     - 若 `next_pos` 有箭頭 -> 更新 `dir`。
     - `steps += 1`。
   - 回傳 `{"success": bool, "path": list, "steps": int}`。

7. `min_arrows(self) -> int`
   - BFS 搜尋。
   - 狀態: `(pos, dir, arrow_count)`。
   - 初始狀態: `(_start, '>', 0)` (若起點無箭頭) 或考慮放置箭頭。
   - 注意: `min_arrows` 是計算「至少放幾個箭頭」。這意味著我們要在搜索空間中選擇哪些格子放箭頭。
   - 策略: BFS 狀態為 `(pos, dir, arrows_placed_set)` 太複雜。
   - 替代策略: 因為箭頭數量是目標最小化，且地圖小，可用 BFS 狀態 `(pos, dir)`，但需記錄路徑上的箭頭決策？
   - 正確策略: 狀態 `(pos, dir)`，邊權重為 0 (無箭頭移動) 或 1 (放置箭頭改變方向)。
   - 但是箭頭是「放置」在格子上，一旦放置，該格永久有箭頭。
   - 這其實是一個最短路徑問題，其中「動作」包括：
     1. 移動 (成本 0，但方向由當前格箭頭決定，若無箭頭則方向不變)。
     2. 放置箭頭 (成本 1，改變當前格的方向，影響後續移動)。
   - 由於箭頭放置後永久存在，狀態必須包含「已放置箭頭的集合」或「當前所有格子的箭頭狀態」。這會導致狀態爆炸。
   - 重新思考: 題目是「從沒有任何箭頭開始，至少要放幾個箭頭」。
   - 這意味著我們是在尋找一個箭頭配置，使得路徑成功，且箭頭數最少。
   - 可以使用 BFS 在 `(pos, dir, arrows_config_hash)` 上？太慢。
   - 觀察: 箭頭只影響方向。角色在沒有箭頭的格子會直走。
   - 我們可以將問題轉化為：在哪些格子放箭頭，使得路徑從 S 到 G。
   - 由於地圖小 (LEVELS 簡單)，可以使用 BFS 狀態 `(pos, dir, frozenset_of_arrows)`。
   - 或者，更簡單地，BFS 狀態 `(pos, dir)`，距離定義為「到達此狀態所需的最少箭頭數」？
   - 不，因為箭頭是全局狀態。如果在 (1,1) 放了箭頭，之後再經過 (1,1) 方向會變。
   - 對於小地圖，可以使用 BFS 狀態 `(pos, dir, arrows_tuple)`，其中 `arrows_tuple` 是排序後的 `(pos, dir)` 元組。
   - 若地圖 <= 10x10，狀態空間可控。
   - 回傳最少箭頭數，無解 -1。

### 全域函式
8. `LEVELS: list[list[str]]`
   - 定義 3 個關卡。

9. `record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`
   - 驗證 `level` 在 `LEVELS` 範圍內，`arrows_used >= 0`, `seconds >= 0`。
   - 異常: `ValueError`。
   - 讀取 `path` 檔案 (若存在)。
   - 比較並更新最佳紀錄。
   - 寫入 `path`。

10. `load_progress(path: str = "progress.json") -> dict[int, dict]`
    - 若檔案不存在，回傳 `{}`。
    - 讀取 JSON，回傳 dict。
