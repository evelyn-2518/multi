# Block Swap Challenge 演算法規格

## 1. find_matches(board)
- **輸入**：`list[str]`，每列等長。
- **輸出**：`set[tuple[int, int]]`，所有屬於「連續 ≥3 相同非 `.` 字元」的座標。
- **演算法**：
  1. 初始化 `matches = set()`。
  2. **掃描行 (Rows)**：
     - 對每一列 `r`，從 `c=0` 掃描至 `cols-1`。
     - 若 `board[r][c] != '.'`，記錄起始位置 `start=c`。
     - 繼續向右掃描直到字元改變或到達邊界。
     - 若當前連續長度 `len >= 3`，將 `(r, c_start) ... (r, c_end)` 加入 `matches`。
  3. **掃描列 (Columns)**：
     - 對每一列 `c`，從 `r=0` 掃描至 `rows-1`。
     - 邏輯同上，垂直方向連續 ≥3 相同非 `.` 字元加入 `matches`。
  4. 回傳 `matches`。
- **注意**：同一座標可能同時屬於橫向與縱向配對，Set 自動去重。

## 2. swap(r1, c1, r2, c2)
- **前置檢查**（失敗拋出 `ValueError`，狀態不變）：
  1. 遊戲狀態非 `"playing"` → `RuntimeError`。
  2. 座標超出範圍。
  3. 曼哈頓距離 `abs(r1-r2) + abs(c1-c2) != 1`。
  4. `board[r1][c1] == '.'` 或 `board[r2][c2] == '.'`。
  5. **預演交換**：建立盤面副本，交換兩格，若 `find_matches` 為空 → `ValueError`。
- **執行邏輯**：
  1. 執行交換（修改內部 `_board`）。
  2. `moves_left -= 1`。
  3. **消除循環**：
     - `k = 1`, `total_cleared_this_move = 0`。
     - `while True`:
       - `matches = find_matches(_board)`。
       - 若 `matches` 為空，跳出循環。
       - `count = len(matches)`。
       - `total_cleared_this_move += count`。
       - `self._cleared += count`。
       - `self._score += count * 10 * k`。
       - **消除**：將 `matches` 中所有座標改為 `.`。
       - **掉落**：對每一列 `c`：
         - 收集該列所有非 `.` 字元（從下往上讀取，或從上往下讀取後反轉）。
         - 將這些字元填回該列底部，上方補 `.`。
       - `k += 1`。
  4. 回傳 `total_cleared_this_move`。

## 3. 邊界範例
1. **無配對 (Invalid Swap)**：
   - 盤面：`["AB", "CD"]`
   - 嘗試 swap(0,0) 與 (0,1) → 交換後 `["BA", "CD"]`，無 ≥3 配對 → `ValueError`，盤面不變。
2. **連鎖 (Combo)**：
   - 盤面：
     ```
     .A.
     A.A
     AAA
     ```
   - 初始有配對（第 2 列 `AAA`），但 `__init__` 會驗證初始無配對，故此例需調整為合法初始狀態後觸發。
   - 假設合法初始後，一次消除產生掉落，掉落後形成新配對。
   - 計分：第 1 波消除 3 個 → `3*10*1 = 30`；第 2 波消除 3 個 → `3*10*2 = 60`。總分 90。
3. **不合法座標**：
   - 盤面 3x3，swap(0,0) 與 (2,2) → 曼哈頓距離 4 → `ValueError`。
   - swap(0,0) 與 (0,1) 但 (0,0) 為 `.` → `ValueError`。

## 4. 驗證與狀態
- `__init__` 驗證：空盤、不等長、非法字元、初始有配對、`moves<1`、`target<1` → `ValueError`。
- `status()`：
  - `cleared >= target` → `"won"`。
  - `moves_left == 0` → `"lost"`。
  - 其他 → `"playing"`。
- `board()`：回傳深複製，避免外部修改。
