# Expense Categorizer 實作任務拆分

## 1. 實作順序與任務

### Task 1: 基礎結構與初始化
- **目標**：建立 `main.py`，定義 `DEFAULT_CATEGORIES` 與 `Categorizer.__init__`。
- **完成條件**：
  1. `DEFAULT_CATEGORIES` 符合規格順序與內容。
  2. `Categorizer()` 初始化後，修改實例類別不影響 `DEFAULT_CATEGORIES`。
  3. 傳入自訂 dict 初始化後，修改實例不影響傳入 dict。
  4. 內部使用 `copy.deepcopy` 確保隔離。

### Task 2: 核心分類邏輯
- **目標**：實作 `categorize` 與 `add_category`。
- **完成條件**：
  1. `categorize` 依類別順序（預設->自訂）檢查，不分大小寫子串匹配。
  2. 無匹配回傳 `"other"`。
  3. `add_category` 驗證名稱非空、非重複、非 `"other"`，否則拋 `ValueError`。
  4. 新增類別後，`categorize` 能識別新類別關鍵字。

### Task 3: 關鍵字管理與支出記錄
- **目標**：實作 `add_keyword` 與 `add_expense`。
- **完成條件**：
  1. `add_keyword` 類別不存在時拋 `KeyError`。
  2. `add_keyword` 成功後，`categorize` 能識別新關鍵字。
  3. `add_expense` 驗證 `amount > 0`，否則拋 `ValueError`。
  4. `add_expense` 回傳正確類別，並記錄到內部列表。

### Task 4: 查詢與統計
- **目標**：實作 `expenses`、`summary`、`top_category`。
- **完成條件**：
  1. `expenses` 回傳依加入順序的列表，元素格式正確。
  2. `summary` 回傳各類別總額（四捨五入至 2 位小數），僅含非零類別。
  3. `top_category` 回傳總額最高類別；無支出回傳 `None`。
  4. 驗證邊界情況（如金額精度、空狀態）。

## 2. 驗收標準對照
- **介面覆蓋**：所有函式簽名與行為符合 PRD 與設計文件。
- **錯誤處理**：`ValueError` (名稱/金額)、`KeyError` (類別不存在) 正確拋出。
- **狀態隔離**：深複本機制確保無副作用。
- **標準函式庫**：僅使用 `copy` 與內建函式。
