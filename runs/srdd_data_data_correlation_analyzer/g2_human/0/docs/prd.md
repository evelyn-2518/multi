# PRD: Data Correlation Analyzer

## 1. 使用者故事 (User Stories)
- **US-01 (資料匯入)**: 作為使用者，我希望能透過 CLI 指定 CSV 檔路徑，以便載入我的資料集進行分析。
- **US-02 (相關性計算)**: 作為使用者，我希望能計算選定變數間的 Pearson 相關係數，以便量化變數間的關係強度。
- **US-03 (矩陣生成)**: 作為使用者，我希望看到所有數值欄位的相關矩陣，以便整體檢視變數間的相互關係。
- **US-04 (強相關識別)**: 作為使用者，我希望系統能自動找出相關性最強的前 N 組變數對，以便快速聚焦關鍵變數。
- **US-05 (結果解讀)**: 作為使用者，我希望系統能將相關係數轉譯為文字描述（強/中/弱、正/負），以便直覺理解結果。

## 2. 功能清單 (Functional Requirements)

### F1: CSV 資料載入 (`load_csv`)
- **描述**: 讀取 UTF-8 CSV，第一列為欄名。
- **邏輯**:
  - 僅保留「所有數據格皆能轉為 float」的欄位。
  - 回傳 `dict[str, list[float]]`，鍵為欄名，值為數值列表。
  - **邊界/錯誤**:
    - 檔案不存在：由 CLI 處理，此函式假設路徑有效或拋出檔案錯誤（依標準庫行為）。
    - 無資料列 或 無任何數值欄位：拋出 `ValueError`。
    - 非數值欄位：略過。

### F2: Pearson 相關係數 (`pearson`)
- **描述**: 計算兩個列表的 Pearson 相關係數。
- **邏輯**:
  - 回傳 float，範圍 [-1, 1]。
  - **邊界/錯誤**:
    - 長度不同：拋出 `ValueError`。
    - 長度 < 2：拋出 `ValueError`。
    - 任一列表變異數為 0（所有值相同）：拋出 `ValueError`。

### F3: 相關矩陣 (`correlation_matrix`)
- **描述**: 計算指定欄位（或全部）兩兩間的相關係數。
- **邏輯**:
  - 參數 `columns` 為 `None` 時使用所有欄位。
  - 回傳巢狀 dict `matrix[i][j]`。
  - 對角線 `matrix[i][i]` 固定為 `1.0`。
  - 矩陣對稱 `matrix[i][j] == matrix[j][i]`。
  - **邊界/錯誤**:
    - 欄名不存在於 `data` 中：拋出 `KeyError`。

### F4: 最強相關對 (`strongest_pairs`)
- **描述**: 找出相關係數絕對值最大的前 N 組變數對。
- **邏輯**:
  - 預設 `n=3`。
  - 排除變異數為 0 的欄位。
  - 每對只出現一次，且 `col1` 在原資料順序中先於 `col2`。
  - 依 `|r|` 由大到小排序。
  - 回傳 `list[tuple[str, str, float]]`。

### F5: 相關性解讀 (`interpret`)
- **描述**: 將相關係數轉為文字描述。
- **邏輯**:
  - `r == 0`: 回傳 `"none"`。
  - `|r| >= 0.7`: `"strong"`
  - `0.3 <= |r| < 0.7`: `"moderate"`
  - `|r| < 0.3`: `"weak"`
  - 方向：`r > 0` 接 `" positive"`，`r < 0` 接 `" negative"`。
  - 範例：`-0.8` -> `"strong negative"`。

### F6: CLI 執行 (`main.py`)
- **描述**: 命令列介面入口。
- **參數**: `<csv_path>`
- **行為**:
  - 成功：印出相關矩陣（每列含欄名），Exit Code 0。
  - 失敗（檔案不存在、無數值欄位等）：在 `stderr` 印出錯誤訊息，Exit Code 非 0。

## 3. 介面規格摘錄 (Interface Specification)

### 入口檔
- `main.py`

### 函式簽名與行為

1. **`load_csv`**
   - 簽名: `def load_csv(path: str) -> dict[str, list[float]]`
   - 回傳: 欄名 → 數值列表的字典。
   - 例外: `ValueError` (無資料列或無數值欄位)。

2. **`pearson`**
   - 簽名: `def pearson(x: list[float], y: list[float]) -> float`
   - 回傳: Pearson 相關係數 (float)。
   - 例外: `ValueError` (長度不等、長度<2、變異數為0)。

3. **`correlation_matrix`**
   - 簽名: `def correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`
   - 回傳: 巢狀字典 `matrix[col1][col2]`。
   - 例外: `KeyError` (欄名不存在)。

4. **`strongest_pairs`**
   - 簽名: `def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`
   - 回傳: 前 N 組 `(col1, col2, r)` 列表，依 |r| 降冪排序。

5. **`interpret`**
   - 簽名: `def interpret(r: float) -> str`
   - 回傳: 描述字串 (e.g., "strong positive", "none")。

### CLI 參數
- 命令: `python main.py <csv_file>`
- 輸出:
  - 成功: `stdout` 印出矩陣，`exit 0`。
  - 失敗: `stderr` 印出錯誤，`exit != 0`。

### 資料檔
- 輸入: CSV 檔案 (UTF-8, 逗號分隔, 首列為欄名)。
