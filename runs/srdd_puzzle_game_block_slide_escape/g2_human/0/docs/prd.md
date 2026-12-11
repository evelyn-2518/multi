# PRD: Block Slide Escape

## 1. 使用者故事 (User Stories)
- **US-01**: 作為玩家，我想載入關卡，以便開始遊戲。
  - 驗收：`Game` 初始化時驗證關卡格式（等長、字元合法、唯一 P/E），否則拋 `ValueError`。
- **US-02**: 作為玩家，我想移動角色或推動方塊，以便解謎。
  - 驗收：`move(dir)` 依規則執行；失敗回傳 `False` 且狀態不變；成功回傳 `True` 並增加 `moves`。
- **US-03**: 作為玩家，我想知道是否過關，以便進行下一關。
  - 驗收：玩家到達 `E` 時 `is_won()` 回傳 `True`；過關後任何 `move` 均失敗。
- **US-04**: 作為玩家，我想儲存與載入進度，以便中斷後繼續。
  - 驗收：`save_progress` 寫入 JSON；`load_progress` 讀取，檔案不存在或損毀時回傳 0。
- **US-05**: 作為開發者，我需要標準化介面，以便測試與整合。
  - 驗收：嚴格遵守下方介面規格，僅使用標準函式庫。

## 2. 功能清單與邊界/錯誤情況

### F-01: Game 類別
- **入口**: `class Game`
- **`__init__(self, level: list[str])`**:
  - 輸入：關卡字串清單。
  - 驗證：非空、各列等長、字元限 `#.PEB`、`P` 與 `E` 各恰好一個。
  - 錯誤：驗證失敗拋 `ValueError`。
  - 邊界：不修改傳入的 `level` 清單。
- **`move(self, direction: str) -> bool`**:
  - 輸入：`"up"`, `"down"`, `"left"`, `"right"`。
  - 邏輯：
    1. 若已過關，回傳 `False`。
    2. 計算目標格。若越界或為牆 `#`，回傳 `False`。
    3. 若目標為空地 `.` 或出口 `E`：玩家移動至該格。若為 `E`，標記過關。回傳 `True`。
    4. 若目標為方塊 `B`：
       - 計算方塊滑動距離（直到撞牆、方塊、出口或邊界）。
       - 若滑動距離為 0，回傳 `False`。
       - 更新地圖：方塊移至新位置，玩家移至原方塊位置。
       - 回傳 `True`。
  - 錯誤：`direction` 非法時拋 `ValueError`。
- **`player_position(self) -> tuple[int, int]`**: 回傳 `(row, col)`。
- **`grid(self) -> list[str]`**: 回傳目前地圖字串清單。玩家所在格顯示 `P`（即使該格原本是 `E`）。
- **`moves`**: 屬性，回傳成功移動次數（int）。
- **`is_won(self) -> bool`**: 回傳是否過關。
- **`reset(self) -> None`**: 重置為初始狀態，`moves` 歸零。

### F-02: 進度管理
- **`save_progress(completed: int, path: str = "progress.json") -> None`**:
  - 邏輯：將 `completed` 寫入 JSON 檔案。
  - 錯誤：若 `completed < 0` 或 `completed > len(LEVELS)`，拋 `ValueError`。
- **`load_progress(path: str = "progress.json") -> int`**:
  - 邏輯：讀取 JSON 並回傳整數。
  - 邊界：檔案不存在、JSON 解析失敗、或值非整數時，回傳 `0`。

### F-03: 關卡資料
- **`LEVELS: list[list[str]]`**:
  - 至少 3 個關卡，難度遞增。
  - 每關必須可解。

## 3. 介面規格摘錄 (Interface Specs)

| 項目 | 規格 |
| :--- | :--- |
| **入口檔** | `main.py` |
| **關卡格式** | `list[str]`，等長。字元：`#`(牆), `.`(空地), `P`(玩家), `E`(出口), `B`(方塊)。座標 `(row, col)` 從 0 開始。 |
| **LEVELS** | `list[list[str]]`，至少 3 個，依難度排列，可解。 |
| **Game.__init__** | `__init__(self, level: list[str])`。驗證失敗拋 `ValueError`。 |
| **Game.move** | `move(self, direction: str) -> bool`。方向限 `"up"`, `"down"`, `"left"`, `"right"`，否則拋 `ValueError`。失敗回傳 `False`。 |
| **Game.player_position** | `player_position(self) -> tuple[int, int]` |
| **Game.grid** | `grid(self) -> list[str]` |
| **Game.moves** | 屬性，int |
| **Game.is_won** | `is_won(self) -> bool` |
| **Game.reset** | `reset(self) -> None` |
| **save_progress** | `def save_progress(completed: int, path: str = "progress.json") -> None`。`completed` 範圍 `[0, len(LEVELS)]`，否則 `ValueError`。 |
| **load_progress** | `def load_progress(path: str = "progress.json") -> int`。錯誤時回傳 `0`。 |
| **資料檔** | `progress.json` (預設路徑) |

## 4. 驗收標準
1. 每個功能對應至少一個使用者故事。
2. 介面簽名、回傳值、例外類型與需求完全一致。
3. 僅使用 Python 標準函式庫 (`json`, `os` 等)。
4. 邊界情況（空關卡、非法字元、多 P/E、越界移動、過關後移動）均正確處理。
