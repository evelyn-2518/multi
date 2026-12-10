# 需求分析：Data Correlation Analyzer

## 1. 函式介面規格 (Interface Specs)

### `load_csv(path: str) -> dict[str, list[float]]`
- **行為**：讀取 UTF-8 CSV，第一列為欄名。
- **過濾**：僅保留「每一格」都能轉為 `float` 的欄位。
- **回傳**：`{欄名: [數值...]}`，順序同檔案。
- **例外**：無資料列或無任何數值欄位時拋出 `ValueError`。

### `pearson(x: list[float], y: list[float]) -> float`
- **回傳**：Pearson 相關係數 ([-1.0, 1.0])。
- **例外**：長度不等、長度 < 2、或任一變異數為 0 時拋出 `ValueError`。

### `correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`
- **行為**：計算 `columns`（預設全部）兩兩相關係數。
- **回傳**：巢狀 dict，對角線為 `1.0`，矩陣對稱。
- **例外**：`columns` 含不存在欄名時拋出 `KeyError`。

### `strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`
- **行為**：找出 |r| 最大的前 `n` 對。
- **過濾**：排除變異數為 0 的欄位。
- **排序**：依 |r| 降冪。
- **格式**：`(col1, col2, r)`，`col1` 在原始順序中排在 `col2` 之前。

### `interpret(r: float) -> str`
- **邏輯**：
  - `r == 0`: `"none"`
  - `|r| >= 0.7`: `"strong"`
  - `0.3 <= |r| < 0.7`: `"moderate"`
  - `|r| < 0.3`: `"weak"`
- **方向**：`r > 0` 接 `" positive"`，`r < 0` 接 `" negative"`。

## 2. CLI 行為 (`main.py`)
- **命令**：`python main.py <csv_path>`
- **成功 (Exit 0)**：
  - 呼叫 `load_csv`。
  - 呼叫 `correlation_matrix`。
  - 印出矩陣（每列包含欄名）。
- **失敗 (Exit Non-0)**：
  - 檔案不存在或 `load_csv` 拋出 `ValueError`。
  - 在 `stderr` 印出錯誤訊息。

## 3. 實作約束
- 僅使用 Python 標準函式庫 (`csv`, `math`, `sys`, `os`)。
- 無 GUI。
