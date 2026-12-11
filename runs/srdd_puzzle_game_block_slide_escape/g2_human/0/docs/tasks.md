# Block Slide Escape 實作任務

## 任務 1: 建立 LEVELS 與 Game 初始化
- **內容**: 定義 `LEVELS` (3+ 關卡，可解，難度遞增)。實作 `Game.__init__`，驗證關卡格式（非空、等長、合法字元 `#.PEB`、唯一 P/E），初始化 `_grid` (2D list), `_player`, `_exit`, `_moves=0`, `_won=False`。
- **完成條件**:
  - `LEVELS` 存在且長度 >= 3。
  - `Game(level)` 對合法關卡初始化成功，`_grid` 為 2D 陣列，`_player`/`_exit` 座標正確。
  - 非法輸入（空、不等長、非法字元、多 P/E）拋出 `ValueError`。
  - 不修改傳入的 `level` 清單。

## 任務 2: 實作移動邏輯與狀態查詢
- **內容**: 實作 `Game.move(direction)`、`player_position()`、`grid()`、`moves` 屬性、`is_won()`。
  - `move`: 驗證方向（否則 `ValueError`）。若已過關回傳 `False`。計算目標格：
    - 越界/牆 -> `False`。
    - 空地/出口 -> 玩家移動，若為出口則 `_won=True`，`_moves++`，回傳 `True`。
    - 方塊 `B` -> 計算滑動距離（撞牆/方塊/出口/邊界停止）。若距離 0 -> `False`。否則移動方塊與玩家，`_moves++`，回傳 `True`。
  - `grid()`: 回傳 `list[str]`，玩家位置顯示 `P`。
- **完成條件**:
  - 四方向移動正確，失敗時狀態不變。
  - 推方塊邏輯正確（滑動至停止，玩家填補原方塊位）。
  - 到達出口後 `is_won()` 為 `True`，後續 `move` 回傳 `False`。
  - `grid()` 格式正確，`moves` 計數正確。

## 任務 3: 實作重置與進度存檔
- **內容**: 實作 `Game.reset()`、`save_progress(completed, path)`、`load_progress(path)`。
  - `reset`: 恢復 `_grid`, `_player`, `_exit` 至初始狀態，`_moves=0`, `_won=False`。
  - `save_progress`: 驗證 `0 <= completed <= len(LEVELS)`（否則 `ValueError`），寫入 JSON `{"completed": int}`。
  - `load_progress`: 讀取 JSON，回傳 `completed` 整數。檔案不存在、解析錯誤、類型錯誤時回傳 `0`。
- **完成條件**:
  - `reset()` 後狀態與初始一致，`moves` 歸零。
  - `save_progress` 正確寫入檔案，非法值拋 `ValueError`。
  - `load_progress` 正確讀取，異常情況回傳 `0`。

## 任務 4: 整合測試與驗收
- **內容**: 確保所有介面符合規格，測試邊界情況。
- **完成條件**:
  - 所有函式簽名、回傳值、例外類型與需求一致。
  - 測試涵蓋：合法/非法關卡、四方向移動、推方塊、過關後移動、存檔/載入異常。
  - 僅使用 Python 標準函式庫。
