# 實作任務清單：Expense Categorizer

## 任務 1：核心常數與類別初始化
**目標**：建立 `main.py` 基礎結構，定義 `DEFAULT_CATEGORIES` 與 `Categorizer` 類別的 `__init__`。
**完成條件**：
1. 定義 `DEFAULT_CATEGORIES` 字典，包含 food, transportation, entertainment, utilities 及其對應關鍵字，順序正確。
2. `Categorizer.__init__` 接受可選 `categories` 參數。
3. 若未提供參數，深複製 `DEFAULT_CATEGORIES`；若提供，深複製輸入字典至 `_categories`。
4. 初始化 `_expenses` 為空列表。
5. 驗證：修改外部傳入的字典或 `DEFAULT_CATEGORIES` 不影響 `Categorizer` 內部狀態。

## 任務 2：分類邏輯 (categorize)
**目標**：實作自動分類功能。
**完成條件**：
1. 實作 `categorize(description)` 方法。
2. 依 `_categories` 的插入順序遍歷（預設類別在前，自訂在後）。
3. 比對時不分大小寫（`description.lower()` 包含 `keyword.lower()`）。
4. 回傳第一個匹配的類別名稱；若無匹配，回傳 `"other"`。

## 任務 3：類別與關鍵字管理
**目標**：實作動態新增類別與關鍵字的功能。
**完成條件**：
1. 實作 `add_category(name, keywords)`：
   - 若 `name.strip()` 為空、`name` 已存在、或 `name == "other"`，拋出 `ValueError`。
   - 否則將新類別加入 `_categories`。
2. 實作 `add_keyword(category, keyword)`：
   - 若 `category` 不存在於 `_categories`，拋出 `KeyError`。
   - 否則將 `keyword` 追加至該類別的關鍵字列表。

## 任務 4：支出記錄與查詢
**目標**：實作支出記錄、列表查詢與統計功能。
**完成條件**：
1. 實作 `add_expense(description, amount)`：
   - 若 `amount <= 0`，拋出 `ValueError`。
   - 呼叫 `categorize` 取得類別，將 `{"description", "amount", "category"}` 加入 `_expenses`。
   - 回傳類別名稱。
2. 實作 `expenses()`：
   - 回傳 `_expenses` 的深複製列表，確保外部修改不影響內部狀態。
3. 實作 `summary()`：
   - 累加 `_expenses` 中各類別的金額。
   - 回傳字典，僅包含至少有一筆支出的類別，金額四捨五入至小數第 2 位。
4. 實作 `top_category()`：
   - 若無支出，回傳 `None`。
   - 否則回傳 `summary()` 中金額最高的類別名稱。

## 任務 5：整合測試與驗收
**目標**：確保所有介面行為符合規格。
**完成條件**：
1. 撰寫測試腳本（或 mental check）驗證以下場景：
   - 預設分類正確（如 "Lunch at McDonald's" -> "food"）。
   - 自訂類別優先順序（自訂類別在後，但預設類別無匹配時才檢查自訂）。
   - 錯誤處理：`ValueError` (空名稱、重複名稱、"other"、金額<=0) 與 `KeyError` (不存在的類別)。
   - 統計正確性：`summary` 與 `top_category` 計算準確。
   - 狀態隔離：外部修改不影響內部。
2. 確認僅使用 Python 標準函式庫。
