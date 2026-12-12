# Block Swap Challenge 實作任務

## 任務 1: 實作 `find_matches`
- **目標**: 偵測水平/垂直連續 3+ 相同方塊。
- **完成條件**:
  - 回傳 `set[tuple[int, int]]`。
  - 正確識別水平與垂直匹配。
  - 忽略 `.`。
  - 重複座標去重。

## 任務 2: 實作 `Game.__init__` 與驗證
- **目標**: 初始化遊戲狀態與參數驗證。
- **完成條件**:
  - 驗證 `moves`, `target` >= 1。
  - 驗證盤面非空、列長相等、字元合法 (A-Z, .)。
  - 驗證初始無匹配。
  - 深拷貝盤面，不修改傳入清單。
  - 初始化 `_score=0`, `_cleared=0`。

## 任務 3: 實作狀態查詢 (`board`, `score`, `moves_left`, `cleared`, `status`)
- **目標**: 提供遊戲狀態讀取介面。
- **完成條件**:
  - `board()` 回傳深拷貝。
  - `score`, `moves_left`, `cleared` 正確反映內部狀態。
  - `status()` 正確回傳 "won", "lost", "playing"。

## 任務 4: 實作 `Game.swap` 與消除邏輯
- **目標**: 處理交換、消除、重力、連鎖與計分。
- **完成條件**:
  - 檢查遊戲結束狀態 (RuntimeError)。
  - 驗證座標、相鄰性、非空格 (ValueError)。
  - 交換後無匹配則恢復原狀並拋 ValueError。
  - 循環處理消除：計算分數 (n * 10 * wave)、置空、重力掉落。
  - 更新 `moves_left` 與 `cleared`。
  - 回傳本步消除總數。
