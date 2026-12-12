# 介面規格分析

## 1. 資料結構與常數
- **地圖格式**: `list[str]`，等長矩陣。
- **座標系統**: `(row, col)`，0-based，Row 0 在頂端。
- **字元定義**:
  - `#`: 牆 (不可進入)
  - `.`: 空地 (可放置箭頭)
  - `S`: 起點 (唯一，可放置箭頭)
  - `G`: 終點 (唯一，不可放置箭頭)
- **箭頭方向**: `^`(上), `v`(下), `<`(左), `>`(右)。
- **旋轉順序**: `^` -> `>` -> `v` -> `<` -> `^`。

## 2. 類別: `Puzzle`
- **`__init__(self, grid: list[str])`**
  - **參數**: `grid` (不可變引用)。
  - **驗證**: 非空、等長、合法字元、`S`/`G` 各恰一個。
  - **例外**: `ValueError`。
- **`place(self, row: int, col: int, direction: str) -> None`**
  - **參數**: 座標與方向。
  - **限制**: 不可在牆/終點/地圖外；方向必須合法；覆蓋現有箭頭。
  - **例外**: `ValueError`。
- **`rotate(self, row: int, col: int) -> str`**
  - **參數**: 座標。
  - **回傳**: 旋轉後的新方向字串。
  - **例外**: `KeyError` (無箭頭)。
- **`remove(self, row: int, col: int) -> bool`**
  - **參數**: 座標。
  - **回傳**: `True` (移除成功), `False` (無箭頭)。
- **`arrows(self) -> dict[tuple[int, int], str]`**
  - **回傳**: 箭頭副本 `{(r,c): direction}`。
- **`run(self) -> dict`**
  - **回傳**: `{"success": bool, "path": list[tuple[int,int]], "steps": int}`。
  - **邏輯**:
    - 初始方向: 起點箭頭方向，否則 `>`。
    - 移動: 每步前進一格。
    - 轉向: 進入有箭頭格時，方向改為該箭頭方向。
    - 成功: 進入 `G`。
    - 失敗: 撞牆、越界、或 `(pos, dir)` 重複出現 (迴圈)。
- **`min_arrows(self) -> int`**
  - **回傳**: 最少箭頭數 (從空狀態搜尋) 或 `-1` (無解)。

## 3. 全域變數與函式
- **`LEVELS: list[list[str]]`**
  - 至少 3 個關卡，依難度遞增，皆有解。
- **`record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`**
  - **參數**: 關卡索引、箭頭數、時間、檔案路徑。
  - **驗證**: `level` 有效、數值非負。
  - **例外**: `ValueError`。
  - **邏輯**: 寫入 JSON，每關保留最佳紀錄 (箭頭少 > 秒數少)。
- **`load_progress(path: str = "progress.json") -> dict[int, dict]`**
  - **回傳**: `{level: {"arrows": int, "seconds": float}}`。
  - **例外**: 檔案不存在回傳 `{}`。

## 4. 關鍵規則摘要
- 箭頭僅可置於 `.` 或 `S`。
- `run()` 的 `path` 包含起點；失敗時最後一格為失敗前位置。
- `min_arrows()` 獨立於目前 `arrows` 狀態。
- 僅使用標準函式庫 (`json`, `collections`, `itertools` 等)。
