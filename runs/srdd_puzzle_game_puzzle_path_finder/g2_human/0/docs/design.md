# Puzzle Path Finder 設計文件

## 1. 檔案結構
- `main.py`: 包含 `Puzzle` class, `LEVELS`, `record_completion`, `load_progress`。
- `progress.json`: JSON 格式儲存進度，結構為 `{ "level_index": { "arrows": int, "seconds": float } }`。

## 2. 資料結構
- **Grid**: `list[str]`，內部複製以隔離外部修改。
- **Arrows**: `dict[tuple[int, int], str]`，key 為 `(row, col)`，value 為方向 `^, v, <, >`。
- **Direction Map**: `{'^': (-1, 0), 'v': (1, 0), '<': (0, -1), '>': (0, 1)}`。
- **Rotation Map**: `{'^': '>', '>': 'v', 'v': '<', '<': '^'}`。

## 3. 資料庫／儲存設計
- **讀寫時機**:
  - `record_completion`: 讀取現有檔案（若存在），比較新紀錄是否更優（箭頭少，或箭頭同秒數少），若更優則更新並寫回。
  - `load_progress`: 讀取檔案，解析 JSON。
- **檔案不存在處理**:
  - `load_progress`: 回傳 `{}`。
  - `record_completion`: 初始化為 `{}` 再進行比較與寫入。
- **格式**: JSON，key 為字串化的整數（JSON 標準），讀取時轉回 `int`。

## 4. 函式清單

### Class: Puzzle
- `__init__(self, grid: list[str])`
  - 驗證: 非空、列長一致、字元合法、`S`/`G` 各一個。
  - 例外: `ValueError`。
- `place(self, row: int, col: int, direction: str) -> None`
  - 驗證: 座標在內、非牆`#`/終點`G`、方向合法。
  - 例外: `ValueError`。
- `rotate(self, row: int, col: int) -> str`
  - 邏輯: 順時針旋轉。
  - 例外: `KeyError` (無箭頭)。
- `remove(self, row: int, col: int) -> bool`
  - 回傳: `True` (已移除), `False` (原本無)。
- `arrows(self) -> dict[tuple[int, int], str]`
  - 回傳: 箭頭字典的深複製。
- `run(self) -> dict`
  - 邏輯: 模擬移動。初始方向依起點箭頭或 `>`。
  - 迴圈檢測: 記錄 `(pos, direction)` 狀態，重複則失敗。
  - 回傳: `{"success": bool, "path": list[tuple[int, int]], "steps": int}`。
- `min_arrows(self) -> int`
  - 邏輯: BFS/DFS 搜索。狀態為 `(pos, dir, arrows_count)`。
  - 搜索空間: 位置 + 方向 + 箭頭數。
  - 回傳: 最小箭頭數，無解 `-1`。

### Functions
- `record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`
  - 驗證: `level` 有效、`arrows_used >= 0`、`seconds >= 0`。
  - 例外: `ValueError`。
- `load_progress(path: str = "progress.json") -> dict[int, dict]`
  - 回傳: `dict[int, dict]`。

### Constants
- `LEVELS: list[list[str]]`
  - 3 個有解關卡，複雜度遞增。
