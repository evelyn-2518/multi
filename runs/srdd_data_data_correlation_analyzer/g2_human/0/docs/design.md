# Data Correlation Analyzer Design

## 檔案結構
- `main.py`: 唯一入口檔，包含所有邏輯與 CLI 處理。

## 資料結構
- **Input**: CSV 檔案 (UTF-8, 逗號分隔, 首列為欄名)。
- **Internal**: `dict[str, list[float]]`，鍵為欄名，值為該欄數值列表。保留原始欄位順序。
- **Matrix**: `dict[str, dict[str, float]]`，巢狀字典表示相關矩陣。

## 儲存設計
- **讀取時機**: 呼叫 `load_csv` 時讀取檔案。
- **寫入時機**: 無持久化寫入，僅計算與輸出。
- **檔案不存在處理**: `load_csv` 依賴 Python 標準行為拋出 `FileNotFoundError`；CLI 層級捕獲並輸出至 `stderr`，回傳非 0 代碼。

## 函式清單

1. `load_csv(path: str) -> dict[str, list[float]]`
   - 參數: `path` (CSV 檔案路徑)
   - 回傳: 欄名到數值列表的映射
   - 例外: `ValueError` (無資料列或無有效數值欄位), `FileNotFoundError`

2. `pearson(x: list[float], y: list[float]) -> float`
   - 參數: `x`, `y` (兩個數值列表)
   - 回傳: Pearson 相關係數
   - 例外: `ValueError` (長度不等、長度<2、變異數為0)

3. `correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`
   - 參數: `data` (資料字典), `columns` (選定欄位列表，預設為全部)
   - 回傳: 相關矩陣字典
   - 例外: `KeyError` (欄名不存在於 data 中)

4. `strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`
   - 參數: `data` (資料字典), `n` (回傳前 N 組，預設 3)
   - 回傳: 依絕對值排序的相關對列表 `[(col1, col2, r), ...]`
   - 例外: 無特定例外，但依賴 `pearson` 的驗證邏輯

5. `interpret(r: float) -> str`
   - 參數: `r` (相關係數)
   - 回傳: 描述字串 (e.g., "strong positive", "none")
   - 例外: 無

## CLI 規格
- 命令: `python main.py <csv_path>`
- 成功: 標準輸出印出矩陣，Exit Code 0
- 失敗: 標準錯誤輸出訊息，Exit Code 非 0
