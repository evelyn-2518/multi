# SOP：Expense Categorizer

共 3 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 工程師 | requirement, requirements_analysis.md | main.py |  |
| 3 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：將需求整理成功能清單：預設類別與關鍵字、Categorizer 各方法的行為、例外條件、回傳值格式；明確列出 DEFAULT_CATEGORIES 的順序與內容、categorize 的比對規則、add_category/add_keyword 的 ValueError/KeyError 條件、add_expense 的 amount>0 限制、expenses 的結構、summary 的四捨五入、top_category 的 None 條件。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：涵蓋介面規格中所有函式簽名、例外與回傳值；列出 DEFAULT_CATEGORIES 的完整內容與順序；無遺漏。

## 步驟 2：工程師

- **指示**：以 Python 標準函式庫實作 main.py：定義 DEFAULT_CATEGORIES（依規格順序與內容）與 Categorizer 類別，實作 __init__、categorize、add_category、add_keyword、add_expense、expenses、summary、top_category；__init__ 必須深複本傳入的 categories 或 DEFAULT_CATEGORIES，避免外部修改影響；categorize 依類別順序比對（不分大小寫），回傳第一個符合的類別或 "other"；add_category 對空名稱、已存在或 "other" 拋 ValueError；add_keyword 對不存在的類別拋 KeyError；add_expense 對 amount<=0 拋 ValueError 並記錄支出；summary 只列出有支出的類別且金額四捨五入到小數第 2 位；top_category 回傳總額最高的類別，無支出回傳 None。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：main.py
- **驗收標準**：main.py 可被 import；函式名稱與簽名完全符合介面規格；只用標準函式庫；修改 Categorizer 的類別不會影響 DEFAULT_CATEGORIES 或傳入的 dict。

## 步驟 3：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 DEFAULT_CATEGORIES 的內容與順序；測試 __init__ 不影響 DEFAULT_CATEGORIES 與傳入 dict；測試 categorize 的順序比對、不分大小寫、無符合回傳 "other"；測試 add_category 的 ValueError 條件（空名稱、已存在、"other"）與成功新增；測試 add_keyword 的 KeyError 與成功新增；測試 add_expense 的 ValueError（amount<=0）與回傳類別；測試 expenses 的順序與結構；測試 summary 的四捨五入與只列出有支出的類別；測試 top_category 的最高類別與無支出回傳 None。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個方法的正常與例外情況；測試可獨立執行；全部通過。
- **next**：on_test_fail: 2
