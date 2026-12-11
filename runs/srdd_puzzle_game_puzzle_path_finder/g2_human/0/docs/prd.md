# PRD: Puzzle Path Finder

## 1. 使用者故事
1. **建立謎題**：作為玩家，我希望載入地圖並驗證其有效性，以便開始遊戲。
2. **放置箭頭**：作為玩家，我希望在空地或起點放置/旋轉/移除箭頭，以規劃路徑。
3. **執行模擬**：作為玩家，我希望根據當前箭頭配置執行模擬，並獲得成功/失敗狀態及路徑軌跡。
4. **尋找最佳解**：作為玩家，我希望系統計算達到終點所需的最小箭頭數，以評估我的解法效率。
5. **進度追蹤**：作為玩家，我希望系統自動記錄並保存每關的最佳成績（最少箭頭、最短時間）。

## 2. 功能清單與邊界

### F1: Puzzle 類別
- **`__init__(grid)`**: 初始化地圖。
  - *邊界/錯誤*: 空地圖、列長不一、非法字元、S/G 數量不等於 1 時拋出 `ValueError`。
- **`place(row, col, direction)`**: 放置箭頭。
  - *邊界/錯誤*: 越界、牆(`#`)、終點(`G`)、非法方向時拋出 `ValueError`。
- **`rotate(row, col)`**: 順時針旋轉箭頭。
  - *邊界/錯誤*: 該格無箭頭時拋出 `KeyError`。
- **`remove(row, col)`**: 移除箭頭。
  - *回傳*: `True` (有移除), `False` (無箭頭)。
- **`arrows()`**: 回傳箭頭字典副本。
- **`run()`**: 模擬移動。
  - *規則*: 起點初始方向 `>` (若有箭頭則依箭頭)；遇箭頭轉向；撞牆/出界/迴圈(同方向二次過同格)失敗。
  - *回傳*: `{"success": bool, "path": list[tuple[int, int]], "steps": int}`。
- **`min_arrows()`**: 計算最少箭頭數。
  - *邏輯*: 從空箭頭狀態開始搜索。
  - *回傳*: 最小箭頭數，無解回傳 `-1`。

### F2: 常數與進度
- **`LEVELS`**: 至少 3 個有解關卡，複雜度遞增。
- **`record_completion(level, arrows_used, seconds, path="progress.json")`**: 更新最佳紀錄。
  - *邊界/錯誤*: 無效 level 索引、負數 arrows/seconds 拋出 `ValueError`。
  - *邏輯*: 箭頭少者佳，同箭頭秒數少者佳。
- **`load_progress(path="progress.json")`**: 載入紀錄。
  - *回傳*: `dict[int, dict]`，檔案不存在回傳 `{}`。

## 3. 介面規格摘錄
- **入口檔**: `main.py`
- **地圖格式**: `list[str]`，`#`牆, `.`空地, `S`起點, `G`終點。座標 `(row, col)` 從 0 開始。
- **箭頭方向**: `^` (上), `v` (下), `<` (左), `>` (右)。
- **函式簽名**:
  - `class Puzzle`:
    - `__init__(self, grid: list[str])`
    - `place(self, row: int, col: int, direction: str) -> None`
    - `rotate(self, row: int, col: int) -> str`
    - `remove(self, row: int, col: int) -> bool`
    - `arrows(self) -> dict[tuple[int, int], str]`
    - `run(self) -> dict`
    - `min_arrows(self) -> int`
  - `LEVELS: list[list[str]]`
  - `record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`
  - `load_progress(path: str = "progress.json") -> dict[int, dict]`
- **資料檔**: `progress.json` (預設路徑)。
- **例外**:
  - `ValueError`: 地圖驗證失敗、放置位置/方向無效、進度參數無效。
  - `KeyError`: 旋轉無箭頭之格子。
