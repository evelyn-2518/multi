# Block Slide Escape

Block Slide Escape is a puzzle game where players have to escape from a maze by strategically sliding blocks horizontally or vertically. Navigate the player character to the exit tile by clearing a path with sliding blocks. The game includes multiple levels with increasing difficulty and obstacles to overcome. Save your progress and challenge your problem-solving skills in this addictive block sliding puzzle game.

（中文）Block Slide Escape 是一款解謎遊戲，玩家要有策略地水平或垂直滑動方塊，從迷宮中逃脫。藉由滑動方塊清出通道，把角色帶到出口格。遊戲有多個難度遞增、帶有障礙的關卡，並可以儲存進度。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 關卡以字串清單表示，每個字串是一列，所有列等長。字元意義：`#` 牆、`.` 空地、`P` 玩家（剛好一個）、`E` 出口（剛好一個）、`B` 可滑動的方塊。座標為 `(列, 行)`，從 0 開始。
- 移動規則（方向為 `"up"`、`"down"`、`"left"`、`"right"`）：
  - 玩家每次往該方向移動一格。目標格是空地或出口時直接移動；目標格是牆或超出地圖時移動失敗。
  - 目標格是方塊時，玩家推動它：方塊往同方向一直滑動，直到前方是牆、另一個方塊、出口或地圖邊界為止（方塊不能進入出口格）；玩家移到方塊原本的位置。若方塊連一格都無法滑動，移動失敗。
  - 移動失敗時地圖與步數都不變。玩家站上出口即過關，過關後任何移動都失敗。
- `LEVELS: list[list[str]]`：至少 3 個關卡，依難度由易到難排列，每關都必須能過關。
- `class Game`：
  - `__init__(self, level: list[str])`：載入關卡（不可修改傳入的清單）。關卡為空、各列不等長、含上述以外的字元，或 `P`、`E` 不是剛好各一個時，拋出 `ValueError`。
  - `move(self, direction: str) -> bool`：依規則移動，成功回傳 `True`，失敗回傳 `False`；方向不是四者之一時拋出 `ValueError`。
  - `player_position(self) -> tuple[int, int]`：玩家目前座標。
  - `grid(self) -> list[str]`：目前地圖，格式同關卡；玩家站在出口上時該格顯示 `P`。
  - `moves`：屬性，成功移動的次數。
  - `is_won(self) -> bool`：是否已過關。
  - `reset(self) -> None`：回到關卡初始狀態（步數歸零）。
- 進度存檔：
  - `def save_progress(completed: int, path: str = "progress.json") -> None`：儲存已完成的關卡數；`completed` 不在 0 到 `len(LEVELS)` 之間時拋出 `ValueError`。
  - `def load_progress(path: str = "progress.json") -> int`：讀取已完成的關卡數；檔案不存在或內容無法解讀時回傳 `0`。
