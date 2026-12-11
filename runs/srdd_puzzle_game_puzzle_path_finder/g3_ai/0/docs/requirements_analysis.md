# Puzzle Path Finder 需求分析

## 1. 資料結構與常數
- `LEVELS`: `list[list[str]]`，至少 3 關，由易到難，皆有解。
- 地圖格：`#`(牆), `.`(空地), `S`(起點), `G`(終點)。
- 箭頭方向：`^` (上), `v` (下), `<` (左), `>` (右)。
- 座標系統：`(row, col)`，從 0 開始。

## 2. `class Puzzle` 介面規格
- `__init__(self, grid: list[str]) -> None`
  - 驗證：非空、等長、合法字元、`S`/`G` 各恰一個。
  - 例外：`ValueError`。
  - 注意：深拷貝或內部狀態獨立，不修改原始 `grid`。
- `place(self, row: int, col: int, direction: str) -> None`
  - 行為：放置/取代箭頭。
  - 驗證：座標有效、非牆/終點、方向合法。
  - 例外：`ValueError`。
- `rotate(self, row: int, col: int) -> str`
  - 行為：順時針旋轉 (`^`→`>`→`v`→`<`→`^`)。
  - 回傳：新方向字串。
  - 例外：`KeyError` (若該格無箭頭)。
- `remove(self, row: int, col: int) -> bool`
  - 行為：移除箭頭。
  - 回傳：`True` (已移除) / `False` (原本無箭頭)。
- `arrows(self) -> dict[tuple[int, int], str]`
  - 回傳：箭頭副本，修改回傳值不影響內部狀態。
- `run(self) -> dict`
  - 回傳：`{"success": bool, "path": list[tuple[int, int]], "steps": int}`。
  - `path`：依序列出經過格子。首格為 `S`。成功則末格為 `G`；失敗則末格為失敗前所在格。
  - `steps`：實際前進的步數。
- `min_arrows(self) -> int`
  - 行為：BFS/搜尋最少箭頭數。
  - 回傳：最少箭頭數，無解回傳 `-1`。
  - 注意：忽略目前已放置箭頭，從空白狀態計算。

## 3. 移動規則與失敗條件
- **初始方向**：預設 `>`。若起點有箭頭，則為該箭頭方向。
- **移動邏輯**：
  1. 朝當前方向前進一格。
  2. `steps` + 1。
  3. 檢查新位置：
     - 越界或牆 `#` → 失敗。
     - 終點 `G` → 成功。
     - 其他：檢查該格是否有箭頭，若有則更新方向。
  4. **迴圈偵測**：若以「相同方向」第二次進入同一格子 → 失敗。
     - 狀態定義：`(row, col, direction)` 不可重複出現。
     - 注意：起點初始狀態 `(S_row, S_col, initial_dir)` 視為已訪問。

## 4. 進度追蹤函式
- `record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`
  - 驗證：`level` 有效索引、`arrows_used` >= 0、`seconds` >= 0。
  - 例外：`ValueError`。
  - 行為：讀取現有進度，比較並更新最佳紀錄（箭頭少者優，同則秒數少者優），寫入 JSON。
- `load_progress(path: str = "progress.json") -> dict[int, dict]`
  - 回傳：`{level_index: {"arrows": int, "seconds": float}}`。
  - 檔案不存在時回傳 `{}`。

## 5. 驗收重點
- `Puzzle` 不可變性：`arrows()` 回傳副本。
- `run()` 的 `path` 與 `steps` 定義精確（失敗時路徑長度 = steps + 1，但最後一步未成功移動，故 path 最後一個是失敗前位置）。
- `min_arrows` 需獨立於當前狀態。
- 僅使用 Python 標準函式庫 (`json`, `copy`, `queue` 等)。
