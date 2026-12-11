# 實作任務清單

## 1. 基礎驗證與 Puzzle 初始化
- **任務**: 實作 `Puzzle.__init__` 與常數定義 (`DIR_MAP`, `ROT_MAP`)。
- **完成條件**:
  - 驗證 `grid` 非空、列長一致、字元合法 (`#`, `.`, `S`, `G`)。
  - 驗證 `S` 與 `G` 各出現一次。
  - 失敗時拋出 `ValueError`。
  - 內部儲存 grid 副本與起點/終點座標。

## 2. 箭頭操作介面
- **任務**: 實作 `place`, `rotate`, `remove`, `arrows`。
- **完成條件**:
  - `place`: 檢查邊界、非牆/非終點、方向合法；更新內部 `_arrows`。
  - `rotate`: 順時針旋轉 (`^->>->v-><->^`)；無箭頭拋 `KeyError`。
  - `remove`: 移除箭頭並回傳 `bool`。
  - `arrows`: 回傳 `_arrows` 的深複製。

## 3. 模擬引擎 (run)
- **任務**: 實作 `run` 方法。
- **完成條件**:
  - 初始方向：起點有箭頭則依箭頭，否則 `>`。
  - 移動邏輯：依方向前進；遇箭頭轉向。
  - 失敗條件：撞牆、出界、或重複進入同一 `(pos, dir)` 狀態（迴圈）。
  - 回傳 `{"success": bool, "path": [...], "steps": int}`。
  - `path` 包含起點至當前/終點的所有格子。

## 4. 最小箭頭搜索 (min_arrows)
- **任務**: 實作 `min_arrows` 方法。
- **完成條件**:
  - 使用 BFS 或 Dijkstra (權重為箭頭數) 搜索。
  - 狀態空間：`(row, col, direction, arrow_count)`。
  - 目標：找到到達 `G` 的最小 `arrow_count`。
  - 無解回傳 `-1`。
  - 不受目前 `_arrows` 影響，從空狀態開始搜索。

## 5. 關卡定義 (LEVELS)
- **任務**: 定義 `LEVELS` 常數。
- **完成條件**:
  - 至少 3 個關卡。
  - 複雜度遞增。
  - 每個關卡都必須有解（`min_arrows > -1`）。

## 6. 進度追蹤 (Progress Tracking)
- **任務**: 實作 `record_completion` 與 `load_progress`。
- **完成條件**:
  - `load_progress`: 讀取 JSON；檔案不存在回傳 `{}`；key 轉為 `int`。
  - `record_completion`: 驗證 `level` 有效、數值非負。
  - 比較邏輯：箭頭少者佳；箭頭相同則秒數少者佳。
  - 寫入 `progress.json`，key 為字串化整數。

## 7. 整合與測試
- **任務**: 整合所有模組至 `main.py` 並進行單元測試。
- **完成條件**:
  - 所有介面函式簽名正確。
  - 測試涵蓋：有效/無效地圖、箭頭操作、模擬成功/失敗/迴圈、最小箭頭計算、進度存取與比較邏輯。
