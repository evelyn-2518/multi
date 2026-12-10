# Expense Categorizer 設計文件

## 1. 檔案結構
- `main.py`：入口檔，包含全域變數 `DEFAULT_CATEGORIES` 與類別 `Categorizer`。
- `test_main.py`：單元測試檔（僅供參考，本步驟不輸出）。

## 2. 資料結構
- **類別儲存**：`dict[str, list[str]]`
  - Key：類別名稱（str）。
  - Value：關鍵字列表（list[str]）。
  - 順序：Python 3.7+ 字典保證插入順序。先放入預設類別，再依序放入自訂類別。
- **支出記錄**：`list[dict]`
  - 每個元素：`{"description": str, "amount": float, "category": str}`。
  - 順序：依 `add_expense` 呼叫順序。

## 3. 資料庫／儲存設計
- **本質**：純記憶體應用，無持久化需求。
- **讀寫時機**：
  - 讀取：`categorize`, `expenses`, `summary`, `top_category` 直接讀取內部狀態。
  - 寫入：`__init__` (深複本), `add_category`, `add_keyword`, `add_expense` 修改內部狀態。
- **檔案處理**：無。不涉及檔案讀寫。
- **隔離機制**：`__init__` 使用 `copy.deepcopy` 確保 `DEFAULT_CATEGORIES` 與傳入參數不被內部修改影響。

## 4. 函式清單

| 函式名稱 | 參數 | 回傳值 | 例外 | 說明 |
| :--- | :--- | :--- | :--- | :--- |
| `__init__` | `self`, `categories: dict \| None = None` | `None` | - | 初始化。若 `categories` 為 `None`，深複本 `DEFAULT_CATEGORIES`；否則深複本傳入值。 |
| `categorize` | `self`, `description: str` | `str` | - | 遍歷類別（預設->自訂），檢查描述是否包含任一關鍵字（不分大小寫）。匹配回傳類別名，否則 `"other"`。 |
| `add_category` | `self`, `name: str`, `keywords: list[str]` | `None` | `ValueError` | 新增類別。驗證 `name.strip()` 非空、未存在、非 `"other"`。 |
| `add_keyword` | `self`, `category: str`, `keyword: str` | `None` | `KeyError` | 為現有類別追加關鍵字。類別不存在則拋錯。 |
| `add_expense` | `self`, `description: str`, `amount: float` | `str` | `ValueError` | 驗證 `amount > 0`。呼叫 `categorize` 取得類別，存入支出列表，回傳類別。 |
| `expenses` | `self` | `list[dict]` | - | 回傳支出列表的淺複本（避免外部修改內部狀態，雖需求未強制，但為良好慣例；若僅需讀取可回傳原列表，此處依需求「回傳所有支出」，通常指資料內容，為安全起見回傳深複本或淺複本皆可，此處採用淺複本以符合最小化原則，或依需求直傳。*註：需求僅說回傳列表，通常測試會檢查內容。為防止副作用，建議回傳深複本或至少淺複本。此處設計為回傳深複本以確保純讀取。* 修正：需求未要求不可修改回傳值，但標準做法是保護內部狀態。此處定義為回傳深複本。 |
| `summary` | `self` | `dict[str, float]` | - | 統計各類別總額。僅包含有支出的類別。金額 `round(total, 2)`。 |
| `top_category` | `self` | `str \| None` | - | 找出 `summary` 中值最大的 Key。若無支出回傳 `None`。 |

## 5. 驗收標準對照
- **函式覆蓋**：所有介面規格函式均已定義，簽名一致。
- **儲存設計**：明確說明記憶體儲存與深複本隔離策略，無檔案操作。
- **標準函式庫**：僅使用 `copy` (deepcopy), `builtins` (round, max, etc.)。
