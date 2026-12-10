# Expense Categorizer 需求分析

## 1. 常數定義
- **`DEFAULT_CATEGORIES`**：`dict[str, list[str]]`，順序固定：
  1. `"food"`: `["restaurant", "lunch", "dinner", "coffee", "grocery"]`
  2. `"transportation"`: `["bus", "taxi", "train", "fuel", "parking"]`
  3. `"entertainment"`: `["movie", "concert", "game", "netflix"]`
  4. `"utilities"`: `["electricity", "water", "internet", "phone"]`

## 2. 類別：`Categorizer`

### 2.1 `__init__(self, categories=None)`
- 若 `categories` 為 `None`，使用 `DEFAULT_CATEGORIES` 的深複本。
- 若提供 `categories`，使用其深複本。
- **隔離性**：後續對內部結構的修改不得影響 `DEFAULT_CATEGORIES` 或傳入的原始 dict。

### 2.2 `categorize(self, description) -> str`
- **比對規則**：
  1. 依類別順序檢查：預設類別（依 `DEFAULT_CATEGORIES` 順序）在前，自訂類別（依加入順序）在後。
  2. 檢查 `description` 是否包含該類別任一關鍵字（**不分大小寫**）。
  3. 回傳**第一個**符合的類別名稱。
  4. 若無任何關鍵字符合，回傳 `"other"`。

### 2.3 `add_category(self, name, keywords) -> None`
- **例外**：
  - `ValueError`：`name.strip()` 為空、`name` 已存在於類別中、或 `name` 為 `"other"`。
- **行為**：新增自訂類別至類別列表末尾。

### 2.4 `add_keyword(self, category, keyword) -> None`
- **例外**：
  - `KeyError`：`category` 不存在。
- **行為**：將 `keyword` 加入指定類別的關鍵字列表。

### 2.5 `add_expense(self, description, amount) -> str`
- **例外**：
  - `ValueError`：`amount <= 0`。
- **行為**：
  1. 呼叫 `categorize(description)` 取得類別。
  2. 將 `{"description": description, "amount": amount, "category": category}` 加入支出列表。
  3. 回傳分到的類別名稱。

### 2.6 `expenses(self) -> list[dict]`
- **回傳**：依加入順序的所有支出列表。
- **結構**：每個元素為 `{"description": str, "amount": float, "category": str}`。

### 2.7 `summary(self) -> dict[str, float]`
- **回傳**：字典，鍵為類別名稱，值為該類別支出總額。
- **過濾**：只包含至少有一筆支出的類別。
- **精度**：金額四捨五入到小數第 2 位（`round(total, 2)`）。

### 2.8 `top_category(self) -> str | None`
- **回傳**：`summary()` 中總額最高的類別名稱。
- **例外**：若沒有任何支出（`expenses()` 為空），回傳 `None`。
- **平局**：若有多個類別總額相同且最高，回傳其中任意一個（通常為遍歷時遇到的第一個）。

## 3. 驗收重點
- 使用標準函式庫（`copy` 模組用於深複本）。
- 確保 `DEFAULT_CATEGORIES` 不被修改。
- 確保大小寫不敏感比對。
- 確保 `amount` 驗證與四捨五入邏輯正確。
