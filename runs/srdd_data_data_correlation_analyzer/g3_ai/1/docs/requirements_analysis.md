# 需求分析：Data Correlation Analyzer

## 1. 函式規格與邊界條件

### `load_csv(path: str) -> dict[str, list[float]]`
- **輸入**：UTF-8 CSV 路徑，第一列為欄名。
- **輸出**：`{欄名: [float]}`，保持檔案欄位順序。
- **過濾**：僅保留「所有格皆能轉 float」的欄位。
- **例外**：
  - 檔案無資料列（僅標題）→ `ValueError`。
  - 無任何有效數值欄位 → `ValueError`。

### `pearson(x: list[float], y: list[float]) -> float`
- **輸入**：兩組數值列表。
- **輸出**：相關係數 $r \in [-1, 1]$。
- **例外**（拋出 `ValueError`）：
  - 長度不符。
  - 長度 < 2。
  - 任一方變異數為 0（所有值相同）。

### `correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`
- **輸入**：資料字典，可選欄位列表。
- **輸出**：巢狀字典 `matrix[a][b] = r`。對角線為 `1.0`，矩陣對稱。
- **例外**：
  - 指定欄位不存在於 `data` → `KeyError`。
  - 若兩欄位變異數為 0，`pearson` 會拋出 `ValueError`（需確認是否在此層級處理或讓其傳播；規格未明說此層級需捕獲，故假設直接傳播或預設輸入已過濾，但 `strongest_pairs` 明確排除零變異數，暗示 `correlation_matrix` 可能需處理或假設輸入合法。根據 `pearson` 定義，零變異數會拋錯，故 `correlation_matrix` 若遇到零變異數欄位應傳播 `ValueError` 或需特殊處理？規格說 `strongest_pairs` 排除零變異數，未說 `correlation_matrix` 排除。通常矩陣計算若遇零變異數會定義為 0 或 NaN，但 `pearson` 定義為拋錯。因此 `correlation_matrix` 應假設輸入欄位變異數 > 0，或若遇到則拋出 `ValueError`。鑑於 `pearson` 的嚴格定義，`correlation_matrix` 應直接呼叫 `pearson` 並讓 `ValueError` 傳播，除非規格隱含要求矩陣必須完整。但驗收標準強調 `pearson` 的例外，故 `correlation_matrix` 應遵循 `pearson` 的行為。)

### `strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`
- **輸入**：資料字典，前 n 組。
- **輸出**：`[(col1, col2, r), ...]`，依 $|r|$ 降冪。
- **規則**：
  - 每對只出現一次（`col1` 在原始順序中於 `col2` 之前）。
  - **排除**：變異數為 0 的欄位不參與計算。
  - 若有效對數少於 n，回傳所有有效對。

### `interpret(r: float) -> str`
- **輸入**：相關係數 $r$。
- **輸出**：
  - $r == 0$ → `"none"`
  - $|r| \ge 0.7$ → `"strong positive"` / `"strong negative"`
  - $0.3 \le |r| < 0.7$ → `"moderate positive"` / `"moderate negative"`
  - $|r| < 0.3$ → `"weak positive"` / `"weak negative"`
  - 注意：$r > 0$ 為 positive，$r < 0$ 為 negative。

## 2. CLI 行為 (`main.py`)

- **用法**：`python main.py <csv_path>`
- **成功 (Exit 0)**：
  - **stdout**：
    1. 第一列：欄名標題（逗號分隔，與 `load_csv` 回傳順序一致）。
    2. 後續每列：`欄名, r1, r2, ..., rk`（該欄與所有欄位的相關係數）。
  - 格式示例：
    ```
    a,b
    a,1.0,0.5
    b,0.5,1.0
    ```
- **失敗 (Exit != 0)**：
  - **stderr**：輸出錯誤訊息（如 `FileNotFoundError`, `ValueError` 內容）。
  - **stdout**：無輸出。
  - 情境：檔案不存在、無數值欄位、CSV 格式錯誤等。

## 3. 技術約束
- 僅使用 Python 標準函式庫 (`csv`, `sys`, `math`, `collections`)。
- 無 GUI。
