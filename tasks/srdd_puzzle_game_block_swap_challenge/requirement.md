# Block Swap Challenge

Block Swap Challenge is a puzzle game where players strategically swap adjacent blocks to create matches of three or more. Clear the board by eliminating a certain number of blocks within a limited number of moves. Multiple levels with increasing difficulty, earn bonus points with combos or power-ups.

（中文）Block Swap Challenge 是一款解謎遊戲，玩家有策略地交換相鄰方塊，湊出三個以上相同的方塊。要在有限步數內消除指定數量的方塊來清空盤面。遊戲有多個難度遞增的關卡，連鎖或道具可獲得額外分數。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- 盤面以字串清單表示，每個字串是一列，所有列等長。大寫英文字母 `A`–`Z` 代表不同顏色的方塊，`.` 代表空格。座標為 `(列, 行)`，從 0 開始，第 0 列在最上方。
- 消除規則：
  - 同一列或同一行連續 3 個以上相同字母的方塊形成「配對」；同時屬於多個配對的方塊只算一次。`.` 不會形成配對。
  - 一次交換後，所有配對中的方塊同時消除；接著每一行中剩下的方塊往下掉，填補下方的空格，上方留下 `.`（不補新方塊）。
  - 掉落後若又形成配對，繼續消除與掉落（連鎖），直到沒有配對為止。
  - 計分：第 k 波消除（第一波 k = 1）得到「消除方塊數 × 10 × k」分。
- `def find_matches(board: list[str]) -> set[tuple[int, int]]`：回傳盤面上所有屬於配對的方塊座標。
- `class Game`：
  - `__init__(self, board: list[str], moves: int, target: int)`：`moves` 為可用步數，`target` 為過關需要消除的方塊總數。盤面為空、各列不等長、含大寫字母與 `.` 以外的字元、一開始就有配對，或 `moves`、`target` 小於 1 時，拋出 `ValueError`（不可修改傳入的清單）。
  - `swap(self, r1: int, c1: int, r2: int, c2: int) -> int`：交換兩個上下或左右相鄰的方塊並處理消除與連鎖，用掉一步，回傳這一步（含連鎖）總共消除的方塊數。座標超出盤面、兩格不相鄰、任一格為 `.`，或交換後沒有形成配對時，拋出 `ValueError`，盤面與步數都不變。遊戲已結束（過關或失敗）時拋出 `RuntimeError`。
  - `board(self) -> list[str]`：目前盤面（修改回傳值不可影響遊戲）。
  - `score`、`moves_left`、`cleared`：屬性，分別為目前分數、剩餘步數、累計消除方塊數。
  - `status(self) -> str`：`cleared` 達到 `target` 時為 `"won"`；否則剩餘步數為 0 時為 `"lost"`；其他情況為 `"playing"`。
