# Block Slide Escape 需求分析

## 1. 遊戲規則
- **座標系統**：`(row, col)`，從 0 開始。
- **地圖字元**：`#`(牆), `.`(空地), `P`(玩家), `E`(出口), `B`(方塊)。
- **玩家移動**：
  - 每次移動一格。
  - 目標為 `.` 或 `E`：直接移動。
  - 目標為 `#` 或越界：移動失敗。
  - 目標為 `B`：推動方塊。
    - 方塊沿同方向滑動，直到遇到 `#`、`B`、`E` 或邊界。
    - **關鍵限制**：方塊不能進入 `E` 格（若前方緊鄰 `E` 或邊界/牆/方塊導致無法移動，則推動失敗）。
    - 玩家移至方塊原位置。
    - 若方塊無法移動，整體移動失敗。
- **過關條件**：玩家位置 == 出口位置。過關後所有移動皆失敗。
- **步數統計**：僅成功移動才增加 `moves`。

## 2. 介面規格 (Python 標準函式庫)

### 常數
- `LEVELS: list[list[str]]`：至少 3 關，難度遞增，皆可解。

### 類別 `Game`
- `__init__(self, level: list[str])`
  - 驗證：非空、矩形、合法字元、`P`/`E` 各一個。
  - 例外：`ValueError`。
  - 注意：不可修改傳入的 `level`。
- `move(self, direction: str) -> bool`
  - `direction` ∈ {"up", "down", "left", "right"}。
  - 例外：`ValueError` (方向錯誤)。
  - 回傳：成功 `True`，失敗 `False`。
- `player_position(self) -> tuple[int, int]`
- `grid(self) -> list[str]`
  - 回傳目前地圖字串列表。
  - 玩家若在出口，該格顯示 `P`。
- `moves`：屬性，int，成功移動次數。
- `is_won(self) -> bool`
- `reset(self) -> None`：重設為初始狀態，`moves` 歸零。

### 存檔函式
- `save_progress(completed: int, path: str = "progress.json") -> None`
  - 例外：`ValueError` (若 `not 0 <= completed <= len(LEVELS)`)。
- `load_progress(path: str = "progress.json") -> int`
  - 檔案不存在或 JSON 解析錯誤時回傳 `0`。

## 3. 驗收重點
- 方塊滑動邏輯需嚴格處理邊界與出口阻擋。
- `grid()` 必須反映玩家狀態（覆蓋出口時顯示 P）。
- 存檔需容錯處理。
- 所有驗證錯誤必須拋出 `ValueError`。
