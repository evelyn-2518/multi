# SOP：Expense Categorizer

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 資料結構與例外規格設計師 | requirement, requirements_analysis.md | spec.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, spec.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, spec.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能（自動分類、自訂類別、加入關鍵字、記錄支出、統計、最高類別）與介面規格中每個常數、類別、方法的簽名與回傳值。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：介面規格逐字列出；列出所有可能拋出的例外與觸發條件。

## 步驟 2：資料結構與例外規格設計師

- **指示**：設計內部資料結構（類別順序、關鍵字、支出清單）與每個方法的行為規格：categorize 的大小寫與順序、add_category 的 ValueError 條件、add_keyword 的 KeyError、add_expense 的 amount 檢查、summary 的四捨五入、top_category 的 None 條件。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：spec.md
- **驗收標準**：每個方法都有明確的輸入、輸出、例外與邊界條件；分類順序與 DEFAULT_CATEGORIES 不可被修改的規則寫清楚。

## 步驟 3：工程師

- **指示**：依 spec.md 實作 main.py：DEFAULT_CATEGORIES、Categorizer 類別與全部方法，只用 Python 標準函式庫；__init__ 要深拷貝類別避免外部修改。
- **輸入**：requirement, requirements_analysis.md, spec.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；import main 沒有副作用。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 categorize 的大小寫、順序、other 回傳；add_category 的三種 ValueError；add_keyword 的 KeyError；add_expense 的 amount 檢查；expenses 順序與內容；summary 四捨五入；top_category 的 None 與最高值；DEFAULT_CATEGORIES 不被修改。
- **輸入**：requirement, requirements_analysis.md, spec.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個方法的正常與例外路徑；測試全部通過。
- **next**：on_test_fail: 3
