# Data Correlation Analyzer 設計文件

## 1. 檔案結構
- `main.py`: 單一入口檔，包含所有邏輯與 CLI 執行區塊。
- 無外部依賴，僅使用 Python 標準函式庫 (`csv`, `sys`, `math`)。

## 2. 資料庫／儲存設計
- **格式**: CSV (UTF-8, 逗號分隔)。
- **結構**: 第一列為欄名，後續列為資料。
- **讀取時機**: `load_csv` 被呼叫時。
- **寫入**: 無（唯讀分析工具）。
- **例外處理**: 
  - 檔案不存在：CLI 層級捕獲 `FileNotFoundError`，輸出至 stderr，Exit Code 1。
  - 無資料列或無數值欄位：`load_csv` 拋出 `ValueError`，CLI 捕獲後輸出至 stderr，Exit Code 1。
  - 非數值欄位：`load_csv` 自動過濾，僅保留可轉為 `float` 的欄位。

## 3. 資料結構
- `dict[str, list[float]]`: 儲存載入的資料，鍵為欄名，值為該欄位的數值列表（保持原始順序）。
- `dict[str, dict[str, float]]`: 儲存相關矩陣，鍵為欄名，值為該欄與其他欄的相關係數字典。
- `list[tuple[str, str, float]]`: 儲存最強相關對，格式為 `(欄名1, 欄名2, 相關係數)`。

## 4. 函式清單

| 函式名稱 | 參數 | 回傳值 | 例外 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `load_csv` | `path: str` | `dict[str, list[float]]` | `ValueError` | 讀取 CSV，過濾非數值欄位。無資料或無數值欄位時拋錯。 |
| `pearson` | `x: list[float], y: list[float]` | `float` | `ValueError` | 計算 Pearson 相關係數。長度不等、<2、變異數為 0 時拋錯。 |
| `correlation_matrix` | `data: dict[str, list[float]], columns: list[str] \| None = None` | `dict[str, dict[str, float]]` | `KeyError` | 計算兩兩相關係數。對角線為 1.0。欄名不存在時拋錯。 |
| `strongest_pairs` | `data: dict[str, list[float]], n: int = 3` | `list[tuple[str, str, float]]` | 無 | 回傳 \|r\| 最大的前 n 組。排除變異數為 0 的欄位。依 \|r\| 降冪排序。 |
| `interpret` | `r: float` | `str` | 無 | 將 r 轉為文字描述（strong/moderate/weak + positive/negative/none）。 |
| `main` | `args: list[str]` | `None` | 無 | CLI 入口。解析參數，呼叫函式，輸出結果或錯誤。 |

## 5. 驗收標準
- 函式簽名與介面規格完全一致。
- `load_csv` 正確處理檔案不存在、無資料、無數值欄位的情況。
- `pearson` 正確處理長度不等、長度 < 2、變異數為 0 的情況。
- `correlation_matrix` 正確處理欄名不存在的情況，並確保對角線為 1.0 且矩陣對稱。
- `strongest_pairs` 正確排除變異數為 0 的欄位，並依 \|r\| 降冪排序。
- `interpret` 正確分類相關性強度與方向。
- CLI 正確輸出矩陣或錯誤訊息，並返回適當的 Exit Code。
