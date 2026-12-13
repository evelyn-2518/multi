# Expense Categorizer 內部設計與行為規格

## 1. 內部資料結構
- **類別儲存**: `self._categories: dict[str, list[str]]`。
  - 順序：預設類別 (`DEFAULT_CATEGORIES` 順序) -> 自訂類別 (依 `add_category` 呼叫順序)。
  - 不可變性：`__init__` 必須對輸入 dict 進行深複製 (deep copy) 或重建，確保後續修改不影響 `DEFAULT_CATEGORIES` 或傳入參數。
- **支出清單**: `self._expenses: list[dict]`。
  - 結構：`[{"description": str, "amount": float, "category": str}, ...]`。
  - 順序：依 `add_expense` 呼叫順序。

## 2. 方法行為規格

### `__init__(self, categories: dict[str, list[str]] | None = None)`
- **輸入**: 可選類別字典。
- **行為**: 
  - 若為 `None`，使用 `DEFAULT_CATEGORIES` 的深複製。
  - 若提供，深複製該字典。
  - 初始化 `self._expenses` 為空清單。
- **邊界**: 確保 `DEFAULT_CATEGORIES` 常數本身不被修改。

### `categorize(self, description: str) -> str`
- **輸入**: 支出描述字串。
- **邏輯**:
  1. 將 `description` 轉為小寫 (`desc_lower`)。
  2. 依 `self._categories` 的插入順序遍歷類別。
  3. 對每個類別，檢查其關鍵字清單 (轉小寫後) 是否有任何一個是 `desc_lower` 的子串。
  4. 回傳**第一個**符合的類別名稱。
  5. 若無任何符合，回傳 `"other"`。
- **例外**: 無。

### `add_category(self, name: str, keywords: list[str]) -> None`
- **輸入**: 類別名稱、關鍵字清單。
- **驗證 (拋出 `ValueError`)**:
  1. `name.strip() == ""` (名稱去除前後空白後為空)。
  2. `name in self._categories` (類別已存在)。
  3. `name == "other"` (保留名稱)。
- **行為**: 將 `name` 和 `keywords` 的複製加入 `self._categories`。

### `add_keyword(self, category: str, keyword: str) -> None`
- **輸入**: 類別名稱、關鍵字。
- **驗證 (拋出 `KeyError`)**:
  1. `category not in self._categories`。
- **行為**: 將 `keyword` 加入該類別的關鍵字清單。

### `add_expense(self, description: str, amount: float) -> str`
- **輸入**: 描述、金額。
- **驗證 (拋出 `ValueError`)**:
  1. `amount <= 0`。
- **行為**:
  1. 呼叫 `categorize(description)` 取得類別。
  2. 建立支出字典並附加到 `self._expenses`。
  3. 回傳類別名稱。

### `expenses(self) -> list[dict]`
- **輸出**: `self._expenses` 的淺複製或原始清單 (依題意「回傳所有支出」，通常回傳副本以防外部修改，但若僅讀取可回傳原物件。為安全起見，建議回傳深複製或至少確保外部修改不影響內部，但規格僅要求回傳清單，此處定義為回傳內部清單的副本以符合封裝原則，或依簡單實作回傳原清單。*註：通常測試會檢查內容，回傳原清單也可，但深複製更安全。此處規範為：回傳與內部狀態一致的清單，元素為字典。*)
- **邊界**: 無支出時回傳 `[]`。

### `summary(self) -> dict[str, float]`
- **輸出**: `dict[str, float]`。
- **邏輯**:
  1. 初始化空字典 `totals`。
  2. 遍歷 `self._expenses`，累加每個類別的金額。
  3. 對每個類別的金額執行 `round(total, 2)`。
  4. 僅包含金額 > 0 或有記錄的類別 (即 `self._expenses` 中出現過的類別)。
- **邊界**: 無支出時回傳 `{}`。

### `top_category(self) -> str | None`
- **輸出**: 類別名稱字串 或 `None`。
- **邏輯**:
  1. 若 `self._expenses` 為空，回傳 `None`。
  2. 計算 `summary()` 結果。
  3. 回傳 `summary` 中值最大的類別名稱。
  4. 若有多個類別並列最高，回傳**第一個**出現的最高值類別 (依 `summary` 字典的插入順序，即支出中該類別首次出現的順序，或依類別定義順序？*規格未明確，通常取遍歷順序的第一個最大值。由於 `summary` 是 dict，Python 3.7+ 保持插入順序，即支出中該類別第一次被累加的順序。*)
- **邊界**: 無支出時回傳 `None`。

## 3. 關鍵約束
- 僅使用 Python 標準函式庫。
- `DEFAULT_CATEGORIES` 順序不可變動。
- 大小寫不敏感匹配。
- 金額四捨五入至小數第 2 位。
