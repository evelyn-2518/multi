# Block Swap Challenge 設計文件

## 1. 檔案結構
- `main.py`: 唯一入口檔，包含所有邏輯。

## 2. 資料結構
- `board`: `list[str]`。每個字串代表一行，長度相等。
  - `A-Z`: 方塊。
  - `.`: 空格。
  - 座標 `(r, c)`，r 為行，c 為列。
- `Game` 內部狀態：
  - `_board`: `list[list[str]]` (二維陣列，方便修改)。
  - `_moves_left`: `int`。
  - `_target`: `int`。
  - `_score`: `int`。
  - `_cleared`: `int`。

## 3. 資料庫／儲存設計
- 本遊戲為即時狀態遊戲，無持久化儲存需求。
- 狀態僅存在於記憶體中。
- `Game` 初始化時深拷貝 `board`，確保外部修改不影響內部狀態。
- `board()` 方法回傳深拷貝，確保內部修改不影響外部。

## 4. 函式清單

### `find_matches(board: list[str]) -> set[tuple[int, int]]`
- **參數**: `board` (盤面字串清單)。
- **回傳**: 所有屬於配對（橫向或縱向連續 3 個以上相同字母）的座標集合。
- **邏輯**:
  1. 遍歷每一行，檢查連續相同字母長度 >= 3。
  2. 遍歷每一列，檢查連續相同字母長度 >= 3。
  3. 使用 `set` 去重。
  4. `.` 不參與檢查。

### `class Game`

#### `__init__(self, board: list[str], moves: int, target: int)`
- **參數**: `board`, `moves`, `target`。
- **例外**: `ValueError` 若盤面無效、參數 < 1、初始有配對。
- **邏輯**:
  1. 驗證 `board` 非空、各列等長、字元合法。
  2. 驗證 `moves >= 1`, `target >= 1`。
  3. 驗證 `find_matches(board)` 為空。
  4. 將 `board` 轉為 `list[list[str]]` 儲存。
  5. 初始化 `_score=0`, `_cleared=0`, `_moves_left=moves`。

#### `swap(self, r1: int, c1: int, r2: int, c2: int) -> int`
- **參數**: 兩個座標。
- **回傳**: 本步消除的方塊總數。
- **例外**:
  - `RuntimeError`: 遊戲已結束。
  - `ValueError`: 座標無效、不相鄰、含空格、交換後無配對。
- **邏輯**:
  1. 檢查 `status()` 是否為 `won` 或 `lost`，若是則拋 `RuntimeError`。
  2. 檢查座標範圍、相鄰性 (`abs(r1-r2)+abs(c1-c2)==1`)、非空格。
  3. 暫存交換後的盤面。
  4. 檢查交換後是否有配對，若無則拋 `ValueError`（不修改原盤面）。
  5. 正式交換 `_board` 中的元素。
  6. `_moves_left -= 1`。
  7. 進入連鎖循環：
     - `matches = find_matches(current_board)`。
     - 若為空，結束。
     - 計算 `count = len(matches)`。
     - `_cleared += count`。
     - `_score += count * 10 * wave_k` (k 從 1 開始)。
     - 將 `matches` 中的位置設為 `.`。
     - 執行重力掉落：每列將非 `.` 元素沉底。
     - `k += 1`。
  8. 回傳總消除數。

#### `board(self) -> list[str]`
- **回傳**: 目前盤面的 `list[str]` 深拷貝。
- **邏輯**: 將 `_board` (2D list) 轉回 `list[str]`。

#### `score` (property)
- **回傳**: `_score`。

#### `moves_left` (property)
- **回傳**: `_moves_left`。

#### `cleared` (property)
- **回傳**: `_cleared`。

#### `status(self) -> str`
- **回傳**: `"won"`, `"lost"`, 或 `"playing"`。
- **邏輯**:
  1. 若 `_cleared >= _target`，回傳 `"won"`。
  2. 若 `_moves_left == 0`，回傳 `"lost"`。
  3. 否則回傳 `"playing"`。

## 5. 儲存設計補充
- 無檔案讀寫。
- 所有狀態在 `Game` 實例生命週期內有效。
