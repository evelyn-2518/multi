# SOP：Puzzle Path Finder

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 演算法設計師 | requirement, requirements_analysis.md | algorithm_design.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, algorithm_design.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能清單與介面規格：逐字列出 Puzzle 類別的所有方法簽名、回傳值與例外、LEVELS 的格式、record_completion 與 load_progress 的參數與行為，並特別標註移動規則（初始方向、箭頭轉向、迴圈偵測）與 path/steps 的精確定義。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：介面規格逐字列出且無遺漏；移動規則與失敗條件（牆、越界、相同方向二次經過同格）有明確描述。

## 步驟 2：演算法設計師

- **指示**：設計 min_arrows 的搜尋策略：定義狀態空間（位置、方向、已放箭頭集合），規劃用 BFS 或最佳優先搜尋找出最少箭頭數，並說明如何避免狀態爆炸與處理無解情況。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：algorithm_design.md
- **驗收標準**：狀態定義明確；搜尋策略能保證找到最少箭頭數；有處理無解回傳 -1 的邏輯。

## 步驟 3：工程師

- **指示**：以 Python 標準函式庫實作 main.py：Puzzle 類別（__init__、place、rotate、remove、arrows、run、min_arrows）、LEVELS（至少 3 關，由易到難，每關有解）、record_completion 與 load_progress（資料存 progress.json）。
- **輸入**：requirement, requirements_analysis.md, algorithm_design.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；只用標準函式庫；Puzzle 內部狀態不被外部修改影響；LEVELS 每關 min_arrows() 回傳非負整數。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 Puzzle 各方法的正常與邊界情況（無效輸入、越界、無箭頭旋轉、迴圈偵測、path/steps 正確性）、min_arrows 在簡單與較複雜關卡的正確性、LEVELS 至少 3 關且每關有解、record_completion 與 load_progress 的最佳紀錄邏輯與例外處理。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與例外；測試不依賴網路；全部通過。
- **next**：on_test_fail: 3
