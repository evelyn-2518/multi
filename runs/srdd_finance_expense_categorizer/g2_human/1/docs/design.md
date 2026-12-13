# Expense Categorizer 設計文件

## 1. 檔案結構
- `main.py`：唯一入口檔，包含所有邏輯。
- `data.json`（選配/內部使用）：若需持久化，儲存格式為 `{"categories": {...}, "expenses": [...]}`。
  - 註：本需求僅要求核心邏輯，未強制要求檔案持久化，故設計以記憶體為主，`data.json` 僅作為擴充預留，讀寫時機為 `save()`/`load()`（此處未定義介面，故僅說明結構）。若無此需求，則不產生檔案。
  - **修正**：依需求「只使用標準函式庫」且未提及持久化介面，故**不實作檔案讀寫**，僅在記憶體中維護狀態。此處移除 `data.json` 設計，專注於記憶體結構。

## 2. 資料結構
- `DEFAULT_CATEGORIES`: `dict[str, list[str]]`，不可變常數（邏輯上視為只讀，初始化時複製）。
- `Categorizer` 內部狀態：
  - `_categories`: `dict[str, list[str]]`，深複製自輸入或預設值，維持插入順序（Python 3.7+ dict 有序）。
  - `_expenses`: `list[dict]`，每筆為 `{"description": str, "amount": float, "category": str}`。

## 3. 函式清單
- `__init__(self, categories: dict[str, list[str]] | None = None)`
  - 參數：`categories` 可為 `None` 或字典。
  - 回傳：`None`。
  - 例外：無。
  - 說明：深複製輸入或 `DEFAULT_CATEGORIES` 至 `_categories`；初始化 `_expenses = []`。
- `categorize(self, description: str) -> str`
  - 參數：`description` 字串。
  - 回傳：類別名稱 `str` 或 `"other"`。
  - 例外：無。
  - 說明：遍歷 `_categories` 項目，檢查 `description.lower()` 是否包含任一 `keyword.lower()`；第一符合者回傳類別名；皆不符回傳 `"other"`。
- `add_category(self, name: str, keywords: list[str]) -> None`
  - 參數：`name` 類別名，`keywords` 關鍵字列表。
  - 回傳：`None`。
  - 例外：`ValueError` 若 `name.strip()` 為空、`name` 已存在、或 `name == "other"`。
  - 說明：驗證後將 `name: keywords` 加入 `_categories`。
- `add_keyword(self, category: str, keyword: str) -> None`
  - 參數：`category` 類別名，`keyword` 關鍵字。
  - 回傳：`None`。
  - 例外：`KeyError` 若 `category` 不在 `_categories` 中。
  - 說明：將 `keyword` 加入 `_categories[category]`。
- `add_expense(self, description: str, amount: float) -> str`
  - 參數：`description` 描述，`amount` 金額。
  - 回傳：分類結果 `str`。
  - 例外：`ValueError` 若 `amount <= 0`。
  - 說明：驗證金額，呼叫 `categorize` 取得類別，將支出字典加入 `_expenses`，回傳類別。
- `expenses(self) -> list[dict]`
  - 參數：無。
  - 回傳：`list[dict]`，依加入順序。
  - 例外：無。
  - 說明：回傳 `_expenses` 的副本（避免外部修改影響內部狀態，建議回傳深複製或淺複製視需求，通常回傳副本較安全，但需求未明確，為簡單起見回傳 `_expenses` 本身或副本。依常規，回傳副本較佳，但需考慮效能。此處回傳 `_expenses` 的深複製以確保隔離）。
- `summary(self) -> dict[str, float]`
  - 參數：無。
  - 回傳：`dict[str, float]`，類別總額。
  - 例外：無。
  - 說明：累加 `_expenses` 中各類別金額，四捨五入至小數第 2 位，僅包含金額 > 0 的類別。
- `top_category(self) -> str | None`
  - 參數：無。
  - 回傳：`str` 或 `None`。
  - 例外：無。
  - 說明：若 `_expenses` 為空回傳 `None`；否則回傳 `summary` 中金額最高的類別名稱。

## 4. 儲存設計
- 無檔案儲存。所有狀態維持在 `Categorizer` 實例中。
- 檔案不存在處理：不適用，因無檔案操作。
