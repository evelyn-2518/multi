# Puzzle Path Finder

Puzzle Path Finder is a puzzle game where players navigate through a grid by creating a path from the starting point to the goal. Players strategically place directional arrows to guide the character, and each arrow can be rotated. The objective is to find the optimal path with the fewest number of arrows. The game includes multiple levels with increasing complexity and provides progress tracking and completion time.

（中文）Puzzle Path Finder 是一款解謎遊戲，玩家要在格子地圖上建立一條從起點到終點的路徑。玩家有策略地放置方向箭頭來引導角色，每個箭頭都可以旋轉。目標是用最少的箭頭找到最佳路徑。遊戲有多個複雜度遞增的關卡，並提供進度追蹤與完成時間記錄。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 地圖以字串清單表示，每個字串是一列，所有列等長。字元意義：`#` 牆、`.` 空地、`S` 起點（剛好一個）、`G` 終點（剛好一個）。座標為 `(列, 行)`，從 0 開始，第 0 列在最上方。
- 箭頭方向以字元表示：`^` 上、`v` 下、`<` 左、`>` 右。箭頭可以放在空地或起點，不能放在牆或終點；每格最多一個箭頭。
- 角色移動規則：
  - 角色從起點出發，初始方向為 `>`（向右）；若起點上有箭頭，初始方向改為該箭頭方向。
  - 每一步往目前方向前進一格；進入有箭頭的格子時，方向改為該箭頭的方向。
  - 進入終點即成功；前方是牆或超出地圖即失敗；若以相同方向第二次經過同一格（陷入迴圈）也算失敗。
- `class Puzzle`：
  - `__init__(self, grid: list[str])`：載入地圖（不可修改傳入的清單）。地圖為空、各列不等長、含上述以外的字元，或 `S`、`G` 不是剛好各一個時，拋出 `ValueError`。
  - `place(self, row: int, col: int, direction: str) -> None`：在該格放置箭頭（已有箭頭則取代）。超出地圖、該格是牆或終點，或方向不是四者之一時，拋出 `ValueError`。
  - `rotate(self, row: int, col: int) -> str`：把該格箭頭順時針旋轉 90 度（`^` → `>` → `v` → `<` → `^`），回傳新方向；該格沒有箭頭時拋出 `KeyError`。
  - `remove(self, row: int, col: int) -> bool`：移除該格箭頭；有箭頭回傳 `True`，否則 `False`。
  - `arrows(self) -> dict[tuple[int, int], str]`：目前所有箭頭（修改回傳值不可影響謎題）。
  - `run(self) -> dict`：依目前箭頭模擬角色移動，回傳 `{"success": bool, "path": list[tuple[int, int]], "steps": int}`。`path` 依序列出角色經過的格子（第一個是起點；成功時最後一個是終點；失敗時最後一個是失敗前所在的格子），`steps` 為前進的步數。
  - `min_arrows(self) -> int`：從沒有任何箭頭開始，至少要放幾個箭頭才能讓角色到達終點；無論如何都無法到達時回傳 `-1`。不受目前已放置的箭頭影響。
- `LEVELS: list[list[str]]`：至少 3 個關卡，依複雜度由低到高排列，每關都必須有解。
- 進度追蹤：
  - `def record_completion(level: int, arrows_used: int, seconds: float, path: str = "progress.json") -> None`：記錄某關（`LEVELS` 的索引）完成一次所用的箭頭數與秒數。每關只保留最佳紀錄：箭頭較少者較佳，箭頭相同時秒數較少者較佳。`level` 不是有效索引，或 `arrows_used`、`seconds` 為負數時拋出 `ValueError`。
  - `def load_progress(path: str = "progress.json") -> dict[int, dict]`：回傳「關卡索引 → `{"arrows": int, "seconds": float}`」；檔案不存在時回傳空 dict。
