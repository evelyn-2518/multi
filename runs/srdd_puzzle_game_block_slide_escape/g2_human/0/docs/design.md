# Block Slide Escape 設計文件

## 1. 檔案結構
- `main.py`: 唯一入口檔，包含 `LEVELS`、`Game` 類別及進度函式。

## 2. 資料結構
- `LEVELS`: `list[list[str]]`，至少 3 個關卡，難度遞增且可解。
- `Game` 內部狀態：
  - `_grid`: `list[list[str]]`，2D 陣列，方便修改。初始化時從 `level` 複製，避免修改原清單。
  - `_player`: `tuple[int, int]`，玩家座標 `(row, col)`。
  - `_exit`: `tuple[int, int]`，出口座標。
  - `_moves`: `int`，成功移動次數。
  - `_won`: `bool`，是否過關。

## 3. 儲存設計
- **檔案**: `progress.json` (預設路徑可透過 `path` 參數覆蓋)。
- **格式**: JSON 物件 `{"completed": int}`。
- **讀寫時機**:
  - `save_progress`: 驗證 `completed` 範圍後，使用 `json.dump` 寫入。
  - `load_progress`: 嘗試讀取並解析 JSON。
- **異常處理**:
  - 檔案不存在 (`FileNotFoundError`)、JSON 解析錯誤 (`json.JSONDecodeError`)、類型錯誤 (`TypeError`) 或值非整數時，`load_progress` 回傳 `0`。

## 4. 函式清單

### 全域函式
1. `save_progress(completed: int, path: str = "progress.json") -> None`
   - 參數: `completed` (int), `path` (str)
   - 回傳: None
   - 例外: `ValueError` (若 `completed` 不在 `[0, len(LEVELS)]`)
2. `load_progress(path: str = "progress.json") -> int`
   - 參數: `path` (str)
   - 回傳: int (已完成關卡數，錯誤時為 0)
   - 例外: 無 (內部處理所有 IO 及解析錯誤)

### Game 類別
1. `__init__(self, level: list[str])`
   - 參數: `level` (list[str])
   - 回傳: None
   - 例外: `ValueError` (格式錯誤、字元非法、P/E 數量不對)
2. `move(self, direction: str) -> bool`
   - 參數: `direction` ("up", "down", "left", "right")
   - 回傳: bool (成功 True, 失敗 False)
   - 例外: `ValueError` (方向非法)
3. `player_position(self) -> tuple[int, int]`
   - 參數: 無
   - 回傳: tuple[int, int]
4. `grid(self) -> list[str]`
   - 參數: 無
   - 回傳: list[str] (目前地圖，玩家位置顯示為 'P')
5. `is_won(self) -> bool`
   - 參數: 無
   - 回傳: bool
6. `reset(self) -> None`
   - 參數: 無
   - 回傳: None
   - 效果: 重置狀態，`_moves` 歸零。

### 屬性
- `moves`: 只讀屬性，回傳 `_moves`。
