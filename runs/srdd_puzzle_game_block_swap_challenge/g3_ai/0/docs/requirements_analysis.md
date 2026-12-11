# 需求分析：Block Swap Challenge

## 1. 盤面驗證規則
- **格式**：`list[str]`，每列等長。
- **字元**：僅允許 `A-Z` 與 `.`。
- **例外**：
  - 盤面為空、列長不一、含非法字元 → `ValueError`。
  - 初始盤面已有配對（`find_matches` 非空）→ `ValueError`。
  - `moves < 1` 或 `target < 1` → `ValueError`。
  - **不可修改傳入的清單**（需深拷贝）。

## 2. 消除與連鎖規則
- **配對偵測**：
  - 橫向或縱向連續 $\ge 3$ 個相同字母。
  - 座標集合去重（同時屬於多組配對只算一次）。
  - `.` 不參與配對。
- **消除與重力**：
  - 交換後立即消除所有配對方塊。
  - 重力：每列獨立處理，剩餘方塊下移，上方補 `.`（不補新方塊）。
  - 連鎖：掉落後若產生新配對，重複「消除→重力」直到無配對。
- **計分公式**：
  - 第 $k$ 波消除（$k=1, 2, \dots$）：$Score += \text{count} \times 10 \times k$。
  - `cleared` 累計所有波次消除總數。

## 3. 介面規格 (API)

### `find_matches(board: list[str]) -> set[tuple[int, int]]`
- **輸入**：盤面。
- **輸出**：所有配對方塊座標 `(row, col)` 的集合。

### `class Game`
- **`__init__(self, board: list[str], moves: int, target: int)`**
  - 執行盤面驗證（見上）。
  - 初始化 `score=0`, `cleared=0`, `moves_left=moves`。
  - 內部複製盤面。

- **`swap(self, r1: int, c1: int, r2: int, c2: int) -> int`**
  - **前置檢查**：
    - 遊戲結束 (`status() != "playing"`) → `RuntimeError`。
    - 座標越界、非相鄰（曼哈頓距離 $\neq 1$）、任一格為 `.` → `ValueError`（狀態不變）。
  - **執行**：
    - 交換兩格。
    - 若無配對 → 還原交換，拋出 `ValueError`（狀態不變）。
    - 若有配對：
      - 執行消除與連鎖循環。
      - `moves_left -= 1`。
      - 更新 `score` 與 `cleared`。
      - 回傳此步總消除方塊數。

- **`board(self) -> list[str]`**
  - 回傳當前盤面的**淺/深複製**（修改回傳值不影響遊戲）。

- **屬性**：
  - `score`: `int`，目前分數。
  - `moves_left`: `int`，剩餘步數。
  - `cleared`: `int`，累計消除方塊數。

- **`status(self) -> str`**
  - `"won"`: `cleared >= target`。
  - `"lost"`: `cleared < target` 且 `moves_left == 0`。
  - `"playing"`: 其他情況。

## 4. 驗收重點
- 交換失敗時，盤面與 `moves_left` 必須保持不變。
- 連鎖計分需正確累積 $k$ 倍率。
- 重力掉落僅在垂直方向，不補新方塊。
- `find_matches` 必須能處理 L 型、T 型等多重交疊配對。
