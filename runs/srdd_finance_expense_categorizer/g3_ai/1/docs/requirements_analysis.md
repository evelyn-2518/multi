# Expense Categorizer 需求分析

## 1. 介面規格與常數定義
*   **`DEFAULT_CATEGORIES`**: `dict[str, list[str]]`
    *   `"food"`: `["restaurant", "lunch", "dinner", "coffee", "grocery"]`
    *   `"transportation"`: `["bus", "taxi", "train", "fuel", "parking"]`
    *   `"entertainment"`: `["movie", "concert", "game", "netflix"]`
    *   `"utilities"`: `["electricity", "water", "internet", "phone"]`
    *   *注意*: 順序固定，影響 `categorize` 優先級。

## 2. 類別與方法簽名 (class Categorizer)
*   `__init__(self, categories: dict[str, list[str]] | None = None)`
    *   初始化分類器。若未傳入，使用 `DEFAULT_CATEGORIES` 的深淺複本（確保修改不影響原始資料）。
*   `categorize(self, description: str) -> str`
    *   依類別順序檢查（預設在前，自訂依加入順序在後）。
    *   不分大小寫匹配關鍵字。
    *   回傳第一個符合的類別名稱；無匹配回傳 `"other"`。
*   `add_category(self, name: str, keywords: list[str]) -> None`
    *   新增自訂類別。
    *   驗證：名稱去空白後為空、已存在、或為 `"other"` 時拋出 `ValueError`。
*   `add_keyword(self, category: str, keyword: str) -> None`
    *   在既有類別加入關鍵字。
    *   驗證：類別不存在時拋出 `KeyError`。
*   `add_expense(self, description: str, amount: float) -> str`
    *   記錄支出並回傳分類結果。
    *   驗證：`amount` 必須 > 0，否則拋出 `ValueError`。
*   `expenses(self) -> list[dict]`
    *   依加入順序回傳所有支出。
    *   格式：`[{"description": str, "amount": float, "category": str}, ...]`
*   `summary(self) -> dict[str, float]`
    *   回傳各類別總額。
    *   僅包含至少有一筆支出的類別。
    *   金額四捨五入至小數第 2 位 (`round(x, 2)`)。
*   `top_category(self) -> str | None`
    *   回傳總額最高的類別名稱。
    *   無支出時回傳 `None`。

## 3. 例外處理規格 (Exceptions)
| 方法 | 例外類型 | 觸發條件 |
| :--- | :--- | :--- |
| `add_category` | `ValueError` | 1. `name.strip() == ""`<br>2. `name` 已存在於類別中<br>3. `name == "other"` |
| `add_keyword` | `KeyError` | 1. `category` 不存在於分類器中 |
| `add_expense` | `ValueError` | 1. `amount <= 0` |

## 4. 實作重點
*   **資料隔離**: `__init__` 必須深複製傳入的 dict 或 `DEFAULT_CATEGORIES`，避免外部修改影響內部狀態。
*   **匹配邏輯**: `categorize` 需將 `description` 轉為小寫，並檢查該類別的所有關鍵字是否包含在描述中。
*   **順序維護**: 內部需維護類別的插入順序（Python 3.7+ dict 保持插入順序），以確保 `categorize` 和 `top_category` 的邏輯正確。
*   **標準函式庫**: 僅使用 `math` (若需)、`copy` 或原生 dict 操作，不需第三方套件。
