# PRD: Expense Categorizer

## 1. 介面規格 (Interface Spec)
**入口檔**: `main.py`

**全域變數**:
- `DEFAULT_CATEGORIES`: `dict[str, list[str]]`
  - `"food"`: `["restaurant", "lunch", "dinner", "coffee", "grocery"]`
  - `"transportation"`: `["bus", "taxi", "train", "fuel", "parking"]`
  - `"entertainment"`: `["movie", "concert", "game", "netflix"]`
  - `"utilities"`: `["electricity", "water", "internet", "phone"]`

**類別**: `class Categorizer`

1.  `__init__(self, categories: dict[str, list[str]] | None = None)`
    - 若為 `None`，使用 `DEFAULT_CATEGORIES` 的深複本。
    - 確保內部狀態與外部傳入的 dict 及 `DEFAULT_CATEGORIES` 隔離（修改內部不影響外部）。
2.  `categorize(self, description: str) -> str`
    - 檢查順序：預設類別（依定義順序） -> 自訂類別（依加入順序）。
    - 邏輯：`description.lower()` 包含 `keyword.lower()` 即匹配。
    - 回傳：第一個匹配的類別名稱；無匹配回傳 `"other"`。
3.  `add_category(self, name: str, keywords: list[str]) -> None`
    - 邊界：`name.strip()` 為空、`name` 已存在、`name == "other"` 時拋出 `ValueError`。
4.  `add_keyword(self, category: str, keyword: str) -> None`
    - 邊界：`category` 不存在於內部類別字典時拋出 `KeyError`。
5.  `add_expense(self, description: str, amount: float) -> str`
    - 邏輯：記錄支出，回傳 `categorize(description)` 的結果。
    - 邊界：`amount <= 0` 時拋出 `ValueError`。
6.  `expenses(self) -> list[dict]`
    - 回傳：依加入順序的列表，元素為 `{"description": str, "amount": float, "category": str}`。
7.  `summary(self) -> dict[str, float]`
    - 回傳：`{category: total_amount}`。
    - 規則：僅包含有支出的類別；金額四捨五入至小數第 2 位。
8.  `top_category(self) -> str | None`
    - 回傳：總額最高的類別名稱。
    - 邊界：無支出時回傳 `None`。

## 2. 使用者故事 (User Stories)

| ID | 角色 | 需求 | 驗收標準 |
|----|------|------|----------|
| US-1 | 使用者 | 我能輸入支出描述，系統自動分類 | 輸入 "lunch at restaurant" 回傳 "food"；輸入 "random thing" 回傳 "other" |
| US-2 | 使用者 | 我能新增自訂類別 | 新增 "travel" 含 "plane"，輸入 "plane ticket" 回傳 "travel" |
| US-3 | 使用者 | 我能為現有類別新增關鍵字 | 為 "food" 新增 "snack"，輸入 "snack" 回傳 "food" |
| US-4 | 使用者 | 我能記錄支出金額並查看清單 | 記錄後 `expenses()` 回傳正確順序與欄位的列表 |
| US-5 | 使用者 | 我能查看各類別消費總額 | `summary()` 回傳正確加總且四捨五入至 2 位小數 |
| US-6 | 使用者 | 我能知道哪一類花最多 | `top_category()` 回傳最高總額類別；無數據時回傳 `None` |
| US-7 | 系統 | 防止無效輸入 | 類別名重複/空/"other" 拋 `ValueError`；金額 <=0 拋 `ValueError`；關鍵字加到不存在類別拋 `KeyError` |

## 3. 功能清單與邊界

1.  **分類邏輯**
    - 優先序：預設類別順序 > 自訂類別加入順序。
    - 匹配：大小寫不敏感，子串包含。
2.  **狀態隔離**
    - 初始化時必須深複本類別與關鍵字列表，避免副作用。
3.  **錯誤處理**
    - `ValueError`: 類別名稱無效、金額非正數。
    - `KeyError`: 對不存在的類別操作關鍵字。
4.  **資料結構**
    - 內部使用 `dict` 儲存類別->關鍵字列表（保留順序）。
    - 內部使用 `list` 儲存支出記錄。
