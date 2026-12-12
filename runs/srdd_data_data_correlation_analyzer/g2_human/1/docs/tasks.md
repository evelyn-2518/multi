# Data Correlation Analyzer 實作任務

## 任務 1: 基礎工具函式 `interpret` 與 `pearson`
**檔案**: `main.py`
**內容**:
- 實作 `interpret(r)`: 依 |r| 區間回傳 "strong/moderate/weak" + " positive/negative" 或 "none"。
- 實作 `pearson(x, y)`:
  - 檢查長度相等且 >= 2，否則 `ValueError`。
  - 計算均值、協方差、標準差。
  - 若任一方變異數為 0 (std=0)，拋出 `ValueError`。
  - 回傳 r (clip 到 [-1, 1] 以防浮點誤差)。

**完成條件**:
- [ ] `interpret(0.8)` 回傳 `"strong positive"`
- [ ] `interpret(-0.5)` 回傳 `"moderate negative"`
- [ ] `interpret(0)` 回傳 `"none"`
- [ ] `pearson([1,2,3], [1,2,3])` 回傳 `1.0`
- [ ] `pearson([1,1,1], [1,2,3])` 拋出 `ValueError`

## 任務 2: 資料載入 `load_csv`
**檔案**: `main.py`
**內容**:
- 實作 `load_csv(path)`:
  - 使用 `csv` 模組讀取 UTF-8 CSV。
  - 第一列為欄名。
  - 遍歷所有欄位，嘗試將該欄所有值轉為 `float`。
  - 若某欄所有值都能轉 `float`，保留該欄；否則略過。
  - 若無資料列或最終無數值欄位，拋出 `ValueError`。
  - 回傳 `dict[str, list[float]]`，保持原始欄位順序。

**完成條件**:
- [ ] 正常 CSV 讀取正確，非數值欄位被過濾。
- [ ] 空檔案或僅有標頭拋出 `ValueError`。
- [ ] 所有欄位皆非數值拋出 `ValueError`。

## 任務 3: 相關矩陣 `correlation_matrix`
**檔案**: `main.py`
**內容**:
- 實作 `correlation_matrix(data, columns=None)`:
  - 若 `columns` 為 None，使用 `data` 的所有鍵。
  - 檢查所有 requested columns 是否存在於 `data`，否則 `KeyError`。
  - 初始化巢狀 dict。
  - 對角線設為 `1.0`。
  - 雙層迴圈計算 `pearson(data[i], data[j])`，填充矩陣。
  - 確保對稱性 (可只算上三角再複製，或雙向計算)。

**完成條件**:
- [ ] 回傳結構正確 `matrix[a][b]`。
- [ ] 對角線皆為 `1.0`。
- [ ] 不存在的欄名拋出 `KeyError`。
- [ ] 矩陣對稱 `matrix[a][b] == matrix[b][a]`。

## 任務 4: 最強相關對 `strongest_pairs`
**檔案**: `main.py`
**內容**:
- 實作 `strongest_pairs(data, n=3)`:
  - 取得所有欄位名稱。
  - 篩選掉變異數為 0 的欄位 (可用 `pearson` 拋錯或預先計算 std 檢查)。
  - 生成所有唯一組合 `(i, j)` 其中 i < j (依原始順序)。
  - 計算每對的 `pearson`。
  - 依 `abs(r)` 降冪排序。
  - 取前 n 組，回傳 `[(name1, name2, r), ...]`。

**完成條件**:
- [ ] 回傳數量不超過 n。
- [ ] 每對只出現一次，且 name1 順序在 name2 之前。
- [ ] 依 |r| 降冪排序。
- [ ] 變異數為 0 的欄位不出現在結果中。

## 任務 5: CLI 入口 `main`
**檔案**: `main.py`
**內容**:
- 實作 `main(args)`:
  - 解析 `sys.argv`，需有一個 CSV 路徑參數。
  - 嘗試 `load_csv`。
  - 若 `FileNotFoundError` 或 `ValueError`，輸出至 `stderr`，`sys.exit(1)`。
  - 成功則呼叫 `correlation_matrix`。
  - 格式化輸出矩陣：每列包含欄名，後接該欄與其他欄的相關係數 (建議用固定寬度對齊)。
  - `sys.exit(0)`。
- 添加 `if __name__ == "__main__": main(sys.argv[1:])`。

**完成條件**:
- [ ] `python main.py valid.csv` 輸出矩陣，Exit Code 0。
- [ ] `python main.py missing.csv` 輸出錯誤至 stderr，Exit Code 1。
- [ ] `python main.py empty.csv` (無數值欄位) 輸出錯誤至 stderr，Exit Code 1。

## 任務 6: 整合測試與驗證
**檔案**: `main.py` (確保所有函式在同一檔案)
**內容**:
- 確認所有函式簽名符合規格。
- 確認僅使用標準函式庫 (`csv`, `sys`, `math` 或純計算)。
- 執行所有完成條件檢查。

**完成條件**:
- [ ] 所有任務 1-5 的完成條件均通過。
- [ ] 無外部依賴。
- [ ] 程式碼結構清晰，無冗長註解。
