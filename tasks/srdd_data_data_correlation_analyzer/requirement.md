# Data Correlation Analyzer

The Data Correlation Analyzer is a software application that allows users to analyze and identify correlations between different variables in a dataset. It provides users with statistical measures, such as correlation coefficients, to determine the strength and direction of the relationships between variables. Users can easily import their dataset and select the variables they want to analyze. The software generates visualizations, such as scatter plots or correlation matrices, to depict the correlations. This software helps users understand the interdependencies between variables and make data-driven decisions.

（中文）資料相關分析器讓使用者分析並找出資料集中不同變數之間的相關性。它提供相關係數等統計量，判斷變數間關係的強度與方向。使用者可以匯入資料集並選擇要分析的變數；軟體會產生散佈圖或相關矩陣等視覺化來呈現相關性，幫助使用者了解變數間的相互關係並做出以資料為依據的決策。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- `def load_csv(path: str) -> dict[str, list[float]]`：讀取第一列為欄名的 CSV（UTF-8、逗號分隔），回傳「欄名 → 該欄數值」的 dict，欄位順序與檔案相同。只保留每一格都能轉成 `float` 的欄位，其他欄位略過。檔案沒有資料列或沒有任何數值欄位時拋出 `ValueError`。
- `def pearson(x: list[float], y: list[float]) -> float`：回傳 Pearson 相關係數（介於 −1 與 1）。兩者長度不同、少於 2 筆，或任一方所有值都相同（變異數為 0）時拋出 `ValueError`。
- `def correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`：計算所選欄位（省略時為全部欄位）兩兩之間的相關係數，回傳巢狀 dict，例如 `matrix["a"]["b"]`；對角線為 `1.0`，矩陣對稱。欄名不存在時拋出 `KeyError`。
- `def strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`：回傳相關係數絕對值最大的前 n 組欄位對 `(欄名1, 欄名2, r)`（每對只出現一次，欄名1 在原欄位順序中排在欄名2 之前），依絕對值由大到小排序。變異數為 0 的欄位不參與。
- `def interpret(r: float) -> str`：描述相關的強度與方向：|r| ≥ 0.7 為 `"strong"`、0.3 ≤ |r| < 0.7 為 `"moderate"`、|r| < 0.3 為 `"weak"`，再接 `" positive"`（r > 0）或 `" negative"`（r < 0），例如 `"strong negative"`；r 等於 0 時回傳 `"none"`。
- CLI：`python main.py <csv 檔>`：印出所有數值欄位的相關矩陣（每列包含欄名）並以代碼 0 結束；檔案不存在或沒有數值欄位時在標準錯誤輸出印出錯誤訊息並以非 0 代碼結束。
