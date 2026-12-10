# Expense Categorizer

The Expense Categorizer is a finance software application that helps users categorize their expenses into different categories based on their spending habits. Users can input their expenses and the application will automatically categorize them into predefined categories such as food, transportation, entertainment, utilities, etc. Users can also customize and create their own categories. The main function of the software is to provide users with an easy and efficient way to organize their expenses and gain insights into their spending patterns.

（中文）支出分類器是一個理財軟體，依使用者的消費習慣把支出分到不同類別。使用者輸入支出後，程式會自動分到預設類別，例如餐飲、交通、娛樂、水電等；使用者也可以自訂和新增類別。主要目的是讓使用者簡單有效率地整理支出，並了解自己的消費模式。

## 介面規格

請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。

- 入口檔：`main.py`
- `DEFAULT_CATEGORIES: dict[str, list[str]]`，預設類別與關鍵字（依此順序）：
  - `"food"`：`"restaurant"`、`"lunch"`、`"dinner"`、`"coffee"`、`"grocery"`
  - `"transportation"`：`"bus"`、`"taxi"`、`"train"`、`"fuel"`、`"parking"`
  - `"entertainment"`：`"movie"`、`"concert"`、`"game"`、`"netflix"`
  - `"utilities"`：`"electricity"`、`"water"`、`"internet"`、`"phone"`
- `class Categorizer`：
  - `__init__(self, categories: dict[str, list[str]] | None = None)`：以給定類別（省略時用 `DEFAULT_CATEGORIES` 的複本）建立分類器；之後的修改不可影響 `DEFAULT_CATEGORIES` 或傳入的 dict。
  - `categorize(self, description: str) -> str`：依類別順序（預設類別在前，自訂類別依加入順序在後）檢查，描述中包含（不分大小寫）某類別任一關鍵字時，回傳第一個符合的類別名稱；都不符合回傳 `"other"`。
  - `add_category(self, name: str, keywords: list[str]) -> None`：新增自訂類別。名稱去掉前後空白後為空、已存在或為 `"other"` 時拋出 `ValueError`。
  - `add_keyword(self, category: str, keyword: str) -> None`：在既有類別加入關鍵字；類別不存在時拋出 `KeyError`。
  - `add_expense(self, description: str, amount: float) -> str`：記錄一筆支出並回傳分到的類別；`amount` 必須大於 0，否則拋出 `ValueError`。
  - `expenses(self) -> list[dict]`：依加入順序回傳所有支出，每筆為 `{"description": str, "amount": float, "category": str}`。
  - `summary(self) -> dict[str, float]`：各類別的支出總額（只列出至少有一筆支出的類別），金額四捨五入到小數第 2 位。
  - `top_category(self) -> str | None`：總額最高的類別；沒有支出時回傳 `None`。
