# PRD: Block Swap Challenge

## 1. 使用者故事 (User Stories)
1. **作為玩家**，我希望初始化一個有效盤面，以便開始遊戲。
   - *驗收*：`Game` 建構時驗證盤面格式（等長、僅含 A-Z/`.`）、無初始配對、參數合法，否則拋 `ValueError`。
2. **作為玩家**，我希望交換相鄰方塊以消除配對，以便得分並推進關卡。
   - *驗收*：`swap` 執行交換、消除、重力掉落與連鎖。回傳本步消除總數。
3. **作為玩家**，我希望知道目前狀態，以便決策。
   - *驗收*：`board()` 回傳快照；`score`/`moves_left`/`cleared` 即時更新；`status()` 回傳 `"won"`/`"lost"`/`"playing"`。
4. **作為系統**，我需要精確的消除與計分邏輯。
   - *驗收*：`find_matches` 識別水平/垂直 3+ 連線；計分公式 `blocks * 10 * wave`；重力僅向下補空格。

## 2. 功能清單與邊界/錯誤處理

### F1: 盤面驗證 (Game.__init__)
- **輸入**：`board: list[str]`, `moves: int`, `target: int`
- **規則**：
  - `moves` 或 `target` < 1 → `ValueError`。
  - 盤面為空、各列長度不等 → `ValueError`。
  - 含非 `A-Z` 或 `.` 字元 → `ValueError`。
  - 初始盤面存在配對 (`find_matches` 非空) → `ValueError`。
  - **不可修改**傳入的 `board` 清單。

### F2: 匹配偵測 (find_matches)
- **輸入**：`board: list[str]`
- **輸出**：`set[tuple[int, int]]` (座標集合)
- **規則**：
  - 水平或垂直連續 3 個以上相同字母。
  - `.` 不參與匹配。
  - 重複座標去重。

### F3: 交換與消除 (Game.swap)
- **輸入**：`r1, c1, r2, c2`
- **錯誤處理** (拋 `ValueError`，狀態不變)：
  - 座標超出盤面範圍。
  - 兩格非上下或左右相鄰。
  - 任一格為 `.`。
  - 交換後未形成任何配對。
- **錯誤處理** (拋 `RuntimeError`)：
  - 遊戲已結束 (`status` 為 `"won"` 或 `"lost"`)。
- **邏輯**：
  1. 執行交換。
  2. 進入循環：
     - 呼叫 `find_matches` 取得消除座標。
     - 若無消除，結束循環。
     - 計算本波消除數量 `n`，累加 `score += n * 10 * wave` (wave 從 1 開始遞增)。
     - 將匹配座標設為 `.`。
     - **重力**：每列中，非 `.` 方塊向下沉底，上方補 `.`。
     - `wave += 1`。
  3. `moves_left -= 1`。
  4. `cleared += total_cleared_in_this_swap`。
  5. 回傳 `total_cleared_in_this_swap`。

### F4: 狀態查詢
- `board()`: 回傳深拷貝的 `list[str]`。
- `score`: 目前總分。
- `moves_left`: 剩餘步數。
- `cleared`: 累計消除方塊數。
- `status()`:
  - `cleared >= target` → `"won"`
  - `moves_left == 0` 且未過關 → `"lost"`
  - 其他 → `"playing"`

## 3. 介面規格摘錄 (Interface Specification)

- **入口檔**：`main.py`
- **資料結構**：
  - 盤面：`list[str]`，每字串為一列，等長。
  - 方塊：大寫英文 `A`–`Z`，空格 `.`。
  - 座標：`(row, col)`，0-based，row 0 為頂端。
- **函式**：
  - `find_matches(board: list[str]) -> set[tuple[int, int]]`
- **類別**：`Game`
  - `__init__(self, board: list[str], moves: int, target: int)`
    - 例外：`ValueError` (盤面無效、初始有配對、參數 < 1)
  - `swap(self, r1: int, c1: int, r2: int, c2: int) -> int`
    - 回傳值：本步消除方塊總數
    - 例外：`ValueError` (座標錯、不相鄰、含空格、無配對)、`RuntimeError` (遊戲結束)
  - `board(self) -> list[str]`
  - `score`: 屬性 (int)
  - `moves_left`: 屬性 (int)
  - `cleared`: 屬性 (int)
  - `status(self) -> str`
    - 回傳值：`"won"` | `"lost"` | `"playing"`
- **資料檔**：無 (純邏輯，無外部檔案讀取)
- **CLI 參數**：無 (僅提供函式介面，`main.py` 可為簡單演示或空)
