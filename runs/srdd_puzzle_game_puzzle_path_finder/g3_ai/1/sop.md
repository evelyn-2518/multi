# SOP：Puzzle Path Finder

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 演算法設計師 | requirement, requirements_analysis.md | algorithm_design.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, algorithm_design.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理介面規格中的每個函式與類別方法：Puzzle 的 __init__、place、rotate、remove、arrows、run、min_arrows，以及 LEVELS、record_completion、load_progress；逐字列出參數、回傳值、例外與資料檔名稱，並明確列出地圖字元、箭頭方向、座標與移動規則。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個介面項目都有對應的參數、回傳值與例外說明；地圖字元、箭頭方向與移動規則完整列出且與需求一致。

## 步驟 2：演算法設計師

- **指示**：設計 min_arrows 的搜尋演算法（例如 BFS 狀態空間：位置×方向，狀態數有限，可用標準函式庫 queue 實作），並定義 progress 最佳紀錄的比較規則（箭頭較少者較佳，相同則秒數較少者較佳）與 record_completion、load_progress 的資料結構。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：algorithm_design.md
- **驗收標準**：min_arrows 演算法有明確的狀態定義、過渡規則與終止條件；progress 比較規則與資料結構明確；只用標準函式庫可實作。

## 步驟 3：工程師

- **指示**：實作 main.py：Puzzle 類別（__init__、place、rotate、remove、arrows、run、min_arrows）、LEVELS（至少 3 個有解關卡，由易到難）、record_completion、load_progress；只用 Python 標準函式庫；資料存 progress.json。
- **輸入**：requirement, requirements_analysis.md, algorithm_design.md
- **輸出**：main.py
- **驗收標準**：函式與類別方法名稱、簽名、回傳值、例外完全符合介面規格；import main 不產生副作用；LEVELS 每關 min_arrows 回傳非負值。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試地圖驗證（空、不等長、非法字元、S/G 數量錯誤）、place/rotate/remove 的正常與邊界（越界、牆、終點、無箭頭）、run 的移動規則（起點箭頭、迴圈、失敗、成功）、min_arrows 的已知小地圖答案、record_completion/load_progress 的最佳紀錄與例外。
- **輸入**：requirement, requirements_analysis.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與例外；測試不依賴 GUI 或網路；全部通過。
- **next**：on_test_fail: 3
