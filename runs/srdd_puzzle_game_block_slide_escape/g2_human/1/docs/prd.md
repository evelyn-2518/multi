# Block Slide Escape PRD

## 使用者故事
1. **核心玩法**：作為玩家，我想推動方塊並移動到出口，以解開迷宮。
2. **方塊滑動**：作為玩家，我想讓方塊沿直線滑動直到受阻，以清出通道。
3. **關卡進度**：作為玩家，我想挑戰至少 3 個難度遞增且可解的關卡。
4. **狀態查詢**：作為玩家，我想即時查看玩家座標、目前地圖與已走步數。
5. **重試機制**：作為玩家，我想重設關卡回到初始狀態並清除步數。
6. **進度存檔**：作為玩家，我想儲存與載入已完成關卡數，以便續玩。

## 功能清單與邊界/錯誤處理

### 1. 關卡驗證 (Game.__init__)
- **輸入**：`level: list[str]`。
- **驗證**：
  - 空清單、各列長度不等、含非法字元（非 `#.PEB`）、`P` 或 `E` 數量不等於 1 時，拋出 `ValueError`。
  - 內部複製資料，不修改傳入清單。

### 2. 移動邏輯 (Game.move)
- **輸入**：`direction: str` (`"up", "down", "left", "right"`)。
- **錯誤**：方向非法拋出 `ValueError`。
- **規則**：
  - **過關狀態**：`is_won()` 為 `True` 時，任何移動回傳 `False`。
  - **直接移動**：目標為 `.` 或 `E` 時，玩家移動一格。若移動到 `E`，設定 `is_won` 為 `True`。
  - **推動方塊**：目標為 `B` 時：
    - 方塊沿同方向滑動，直到遇到 `#`、`B`、`E` 或邊界。
    - **注意**：方塊不能進入 `E` 格。
    - 若方塊無法移動（前方立即受阻），回傳 `False`，狀態不變。
    - 若方塊移動成功，玩家移到方塊原位置。
  - **失敗**：目標為 `#` 或越界，回傳 `False`。
- **回傳**：`bool` (成功 `True`，失敗 `False`)。
- **副作用**：成功時 `moves` 加 1，更新內部地圖。

### 3. 狀態存取
- `player_position()`: 回傳 `(row, col)`。
- `grid()`: 回傳 `list[str]`。玩家所在格顯示 `P`（即使該格原為 `E`）。
- `moves`: 成功移動次數。
- `is_won()`: 回傳 `bool`。
- `reset()`: 恢復初始關卡狀態，`moves` 歸零，`is_won` 歸 `False`。

### 4. 關卡資料 (LEVELS)
- `LEVELS`: `list[list[str]]`，長度 >= 3。
- 確保每關皆可解。

### 5. 進度管理
- `save_progress(completed: int, path: str = "progress.json")`:
  - 驗證 `0 <= completed <= len(LEVELS)`，否則拋出 `ValueError`。
  - 寫入 JSON 檔案。
- `load_progress(path: str = "progress.json") -> int`:
  - 檔案不存在或 JSON 解析失敗時回傳 `0`。
  - 成功時回傳整數。

## 介面規格摘要 (Implementation Checklist)

| 項目 | 規格細節 |
| :--- | :--- |
| **入口檔** | `main.py` |
| **資料結構** | `LEVELS: list[list[str]]` |
| **類別** | `class Game` |
| **方法** | `__init__(self, level: list[str])` -> `None` (Raises `ValueError`) |
| | `move(self, direction: str) -> bool` (Raises `ValueError` if invalid dir) |
| | `player_position(self) -> tuple[int, int]` |
| | `grid(self) -> list[str]` |
| | `moves` (Property/Attr, int) |
| | `is_won(self) -> bool` |
| | `reset(self) -> None` |
| **函式** | `save_progress(completed: int, path: str = "progress.json") -> None` (Raises `ValueError`) |
| | `load_progress(path: str = "progress.json") -> int` |
| **字元定義** | `#`: Wall, `.`: Empty, `P`: Player, `E`: Exit, `B`: Block |
| **座標系統** | `(row, col)`, 0-indexed |
| **方塊規則** | 滑動至 `#`, `B`, `E` 或邊界；不可進 `E`。 |
| **過關規則** | 玩家踩 `E` 即過關；過關後移動皆失敗。 |
| **存檔格式** | JSON, 內容為已完成關卡數 (int)。 |
