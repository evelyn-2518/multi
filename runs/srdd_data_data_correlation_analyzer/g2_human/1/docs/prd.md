# PRD: Data Correlation Analyzer

## 1. 使用者故事 (User Stories)
- **US1**: 作為分析師，我希望能匯入 CSV 檔案，以便開始分析資料。
- **US2**: 作為分析師，我希望能計算特定變數間的 Pearson 相關係數，以便量化關係強度。
- **US3**: 作為分析師，我希望能生成相關矩陣，以便一覽所有變數間的相互關係。
- **US4**: 作為分析師，我希望能找出相關性最強的前 N 組變數對，以便快速識別關鍵變數。
- **US5**: 作為分析師，我希望系統能自動解釋相關係數的強度與方向，以便直觀理解結果。
- **US6**: 作為使用者，我希望能透過 CLI 執行分析並輸出矩陣，以便整合到自動化流程中。

## 2. 功能清單 (Feature List)

### F1: 資料載入 (load_csv)
- **描述**: 讀取 UTF-8 CSV，過濾僅含數值的欄位。
- **邊界/錯誤**:
  - 無資料列或無數值欄位 → `ValueError`。
  - 非數值欄位自動略過。
  - 保留原始欄位順序。

### F2: Pearson 相關係數 (pearson)
- **描述**: 計算兩組數列的 Pearson r。
- **邊界/錯誤**:
  - 長度不同、長度 < 2、任一變異數為 0 → `ValueError`。
  - 回傳值範圍 [-1, 1]。

### F3: 相關矩陣 (correlation_matrix)
- **描述**: 計算指定（或全部）欄位的兩兩相關係數。
- **邊界/錯誤**:
  - 欄名不存在 → `KeyError`。
  - 對角線為 1.0，矩陣對稱。
  - 預設使用所有數值欄位。

### F4: 最強相關對 (strongest_pairs)
- **描述**: 回傳 |r| 最大的前 n 組變數對。
- **邊界/錯誤**:
  - 排除變異數為 0 的欄位。
  - 每對只出現一次，且欄名1在原順序中先於欄名2。
  - 依 |r| 降冪排序。
  - 回傳格式: `[(name1, name2, r), ...]`。

### F5: 相關性解釋 (interpret)
- **描述**: 將 r 轉為文字描述。
- **邏輯**:
  - |r| >= 0.7: "strong"
  - 0.3 <= |r| < 0.7: "moderate"
  - |r| < 0.3: "weak"
  - r > 0: " positive"
  - r < 0: " negative"
  - r == 0: "none"

### F6: CLI 執行 (main.py)
- **描述**: 執行 `python main.py <csv_path>`。
- **行為**:
  - 成功: 印出相關矩陣（每列含欄名），Exit Code 0。
  - 失敗 (檔案不存在/無數值欄位): 標準錯誤輸出訊息，Exit Code != 0。

## 3. 介面規格摘錄 (Interface Spec)

- **入口檔**: `main.py`
- **函式簽名**:
  1. `load_csv(path: str) -> dict[str, list[float]]`
     - 回傳: 欄名 -> 數值列表 (dict)
     - 例外: `ValueError` (無資料/無數值欄位)
  2. `pearson(x: list[float], y: list[float]) -> float`
     - 回傳: Pearson 係數
     - 例外: `ValueError` (長度不等/<2/變異數為0)
  3. `correlation_matrix(data: dict[str, list[float]], columns: list[str] | None = None) -> dict[str, dict[str, float]]`
     - 回傳: 巢狀 dict (matrix[a][b])
     - 例外: `KeyError` (欄名不存在)
  4. `strongest_pairs(data: dict[str, list[float]], n: int = 3) -> list[tuple[str, str, float]]`
     - 回傳: 前 n 組 (name1, name2, r)
     - 例外: 無 (內部處理變異數為0之欄位)
  5. `interpret(r: float) -> str`
     - 回傳: 強度+方向字串 (e.g., "strong positive")
     - 例外: 無
- **CLI 參數**:
  - `<csv 檔>`: 輸入 CSV 檔案路徑
- **資料檔名稱**:
  - 無固定名稱，由使用者指定
- **其他**:
  - 僅使用 Python 標準函式庫
  - 無 GUI
