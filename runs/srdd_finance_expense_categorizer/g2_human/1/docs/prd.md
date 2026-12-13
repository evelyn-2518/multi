# PRD: Expense Categorizer

## 1. 使用者故事 (User Stories)
- **US-1 自動分類**：作為使用者，我希望輸入支出描述後，系統能依關鍵字自動歸類到預設或自訂類別，以便快速整理帳目。
- **US-2 自訂類別**：作為使用者，我希望新增自訂類別與關鍵字，以符合個人消費習慣。
- **US-3 記錄與查詢**：作為使用者，我希望記錄支出金額並查看歷史清單，以便追蹤消費。
- **US-4 統計分析**：作為使用者，我希望查看各類別總額與最高支出類別，以洞察消費模式。

## 2. 功能清單 (含邊界與錯誤)
1. **分類邏輯 (categorize)**
   - 依類別順序檢查（預設類別優先，自訂類別依加入順序）。
   - 不分大小寫比對描述是否包含關鍵字。
   - 邊界：無匹配回傳 `"other"`。
2. **類別管理 (add_category)**
   - 新增自訂類別。
   - 錯誤：名稱去空白後為空、已存在、或名為 `"other"` 時拋出 `ValueError`。
3. **關鍵字管理 (add_keyword)**
   - 為既有類別添加關鍵字。
   - 錯誤：類別不存在時拋出 `KeyError`。
4. **支出記錄 (add_expense)**
   - 記錄描述與金額，回傳分類結果。
   - 錯誤：金額 `<= 0` 時拋出 `ValueError`。
5. **資料查詢 (expenses, summary, top_category)**
   - `expenses`：依序回傳所有支出字典。
   - `summary`：回傳各類別總額（僅含非零類別），金額四捨五入至小數第 2 位。
   - `top_category`：回傳總額最高類別；無支出回傳 `None`。
6. **狀態隔離**
   - 初始化時深複製預設或傳入的類別字典，確保外部修改不影響內部狀態或 `DEFAULT_CATEGORIES`。

## 3. 介面規格摘錄 (Interface Spec)
- **入口檔**: `main.py`
- **常數**:
  - `DEFAULT_CATEGORIES: dict[str, list[str]]`
    - `"food"`: `["restaurant", "lunch", "dinner", "coffee", "grocery"]`
    - `"transportation"`: `["bus", "taxi", "train", "fuel", "parking"]`
    - `"entertainment"`: `["movie", "concert", "game", "netflix"]`
    - `"utilities"`: `["electricity", "water", "internet", "phone"]`
- **類別**: `Categorizer`
  - `__init__(self, categories: dict[str, list[str]] | None = None)`: 初始化，複製輸入或預設值。
  - `categorize(self, description: str) -> str`: 回傳類別名稱或 `"other"`。
  - `add_category(self, name: str, keywords: list[str]) -> None`: 新增類別，違反規則拋 `ValueError`。
  - `add_keyword(self, category: str, keyword: str) -> None`: 新增關鍵字，類別不存在拋 `KeyError`。
  - `add_expense(self, description: str, amount: float) -> str`: 記錄支出，金額非正拋 `ValueError`，回傳類別。
  - `expenses(self) -> list[dict]`: 回傳支出列表 `[{"description": str, "amount": float, "category": str}]`。
  - `summary(self) -> dict[str, float]`: 回傳類別總額字典（保留 2 位小數）。
  - `top_category(self) -> str | None`: 回傳最高類別或 `None`。

## 4. 驗收標準
- 每個功能對應使用者故事。
- 介面簽名、回傳值、例外與常數定義與需求完全一致。
- 僅使用 Python 標準函式庫。
