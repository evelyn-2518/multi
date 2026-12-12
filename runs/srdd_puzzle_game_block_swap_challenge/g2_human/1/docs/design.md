# Block Swap Challenge 設計文件

## 1. 檔案結構
- `main.py`: 入口檔，包含 `find_matches` 函式與 `Game` 類別。無外部依賴，僅使用 Python 標準函式庫。

## 2. 資料結構
- **Board**: `list[str]`。每個字串代表一行，長度相等。字元限 `A-Z` 或 `.`。
- **Coordinates**: `tuple[int, int]`，格式 `(row, col)`，0-based。
- **Game State**:
  - `_board`: `list[str]` (內部副本，避免外部修改影響)。
  - `_moves`: `int` (剩餘步數)。
  - `_target`: `int` (過關目標消除數)。
  - `_score`: `int` (累計分數)。
  - `_cleared`: `int` (累計消除方塊數)。

## 3. 儲存設計
- **無外部檔案**: 所有狀態存於記憶體中。
- **初始化**: `Game.__init__` 接收 `board`，驗證後存入 `_board` (深拷貝/重新構建)。
- **讀寫時機**:
  - `board()`: 回傳 `_board` 的深拷貝 (`[row[:] for row in self._board]`)。
  - `swap()`: 內部修改 `_board`，更新計分與狀態。
- **檔案不存在處理**: 不適用，無檔案 I/O。

## 4. 函式清單

### 4.1 `find_matches`
- **簽名**: `def find_matches(board: list[str]) -> set[tuple[int, int]]`
- **參數**: `board` - 盤面字串清單。
- **回傳**: 所有屬於連續 3 個以上相同字母（水平或垂直）的座標集合。
- **例外**: 無。
- **邏輯**:
  1. 掃描水平：檢查每行連續相同非 `.` 字元長度 >= 3。
  2. 掃描垂直：檢查每列連續相同非 `.` 字元長度 >= 3。
  3. 合併結果並去重。

### 4.2 `class Game`

#### 4.2.1 `__init__`
- **簽名**: `def __init__(self, board: list[str], moves: int, target: int)`
- **參數**: `board`, `moves`, `target`。
- **回傳**: `None`。
- **例外**: `ValueError`。
- **驗證規則**:
  1. `moves < 1` 或 `target < 1`。
  2. `board` 為空。
  3. `board` 各行長度不等。
  4. 含非法字元 (非 `A-Z` 或 `.`)。
  5. `find_matches(board)` 非空 (初始即有配對)。
- **邏輯**: 初始化內部狀態變數。

#### 4.2.2 `swap`
- **簽名**: `def swap(self, r1: int, c1: int, r2: int, c2: int) -> int`
- **參數**: 兩個座標。
- **回傳**: 本步（含連鎖）消除的方塊總數。
- **例外**:
  - `RuntimeError`: 遊戲已結束 (`status` 非 `"playing"`)。
  - `ValueError`: 座標越界、不相鄰、任一格為 `.`、交換後無配對。
- **邏輯**:
  1. 檢查遊戲狀態，若結束拋 `RuntimeError`。
  2. 驗證座標有效性與相鄰性，若無效拋 `ValueError`。
  3. 執行交換。
  4. 檢查是否有配對，若無則恢復原狀並拋 `ValueError`。
  5. 進入循環：
     - 呼叫 `find_matches`。
     - 若無匹配，結束循環。
     - 計算消除數 `n`，更新 `_score` (公式: `n * 10 * wave`)。
     - 將匹配座標設為 `.`。
     - 執行重力：每列非 `.` 方塊下移，上方補 `.`。
     - `wave += 1`。
  6. 更新 `_moves -= 1`, `_cleared += total_cleared`。
  7. 回傳 `total_cleared`。

#### 4.2.3 `board`
- **簽名**: `def board(self) -> list[str]`
- **回傳**: 當前盤面的深拷貝。
- **例外**: 無。

#### 4.2.4 `score`
- **屬性**: `int`，目前總分。

#### 4.2.5 `moves_left`
- **屬性**: `int`，剩餘步數。

#### 4.2.6 `cleared`
- **屬性**: `int`，累計消除方塊數。

#### 4.2.7 `status`
- **簽名**: `def status(self) -> str`
- **回傳**: `"won"` (若 `_cleared >= _target`)，`"lost"` (若 `_moves == 0` 且未過關)，`"playing"` (其他)。
- **例外**: 無。
