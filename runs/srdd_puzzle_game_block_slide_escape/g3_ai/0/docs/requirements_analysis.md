# Requirements Analysis: Block Slide Escape

## 1. 移動與滑動規則 (Movement & Sliding)
- **玩家移動**：
  - 方向：`up`, `down`, `left`, `right`。
  - 目標格為 `.` 或 `E`：玩家直接移動至該格。
  - 目標格為 `#` 或越界：移動失敗。
  - 目標格為 `B`：觸發推方塊邏輯。
- **方塊滑動 (Sokoban-style)**：
  - 方塊沿玩家推動方向持續滑動。
  - **終止條件**：前方為 `#` (牆)、`B` (其他方塊)、`E` (出口) 或地圖邊界。
  - **例外**：方塊**不可**進入 `E` 格。若下一格是 `E`，方塊停在 `E` 的前一格。
  - 若方塊無法移動（下一格即為終止條件且無空間），則本次玩家移動失敗。
  - 成功時：玩家移至方塊原位，方塊移至滑動終點。
- **狀態變更**：
  - 移動失敗：地圖與步數不變。
  - 玩家踏上 `E`：過關 (`is_won` 為 True)。
  - 過關後：任何移動皆失敗。

## 2. 介面規格 (Interface Specs)

### `LEVELS: list[list[str]]`
- 至少 3 個關卡，難度遞增，皆可解。
- 字元：`#` (牆), `.` (空), `P` (玩家), `E` (出口), `B` (方塊)。

### `class Game`
- `__init__(self, level: list[str])`
  - 驗證：非空、列長一致、字元合法、`P`/`E` 各恰好 1 個。
  - 異常：`ValueError`。
  - 內部狀態：深拷貝地圖，記錄初始狀態。
- `move(self, direction: str) -> bool`
  - 驗證 `direction`，否則 `ValueError`。
  - 執行移動邏輯，回傳 `True` (成功) / `False` (失敗)。
  - 成功則 `moves += 1`。
- `player_position(self) -> tuple[int, int]`
  - 回傳 `(row, col)`。
- `grid(self) -> list[str]`
  - 回傳當前地圖字串清單。
  - 若玩家在 `E`，該格顯示 `P` (覆蓋 `E`)。
- `moves` (Property)
  - 成功移動次數 (int)。
- `is_won(self) -> bool`
  - 玩家是否在出口。
- `reset(self) -> None`
  - 恢復初始地圖與步數 (0)。

### 進度存檔
- `save_progress(completed: int, path: str = "progress.json") -> None`
  - 驗證 `0 <= completed <= len(LEVELS)`，否則 `ValueError`。
  - 寫入 JSON `{"completed": int}`。
- `load_progress(path: str = "progress.json") -> int`
  - 讀取 JSON。
  - 檔案不存在或格式錯誤回傳 `0`。

## 3. 驗收重點
- 滑動終止條件包含「出口」且方塊不入出口。
- `Game` 初始化不可修改傳入參數。
- 過關後 `move` 恆為 `False`。
- `grid()` 在過關時顯示 `P` 而非 `E`。
