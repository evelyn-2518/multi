# SOP：Block Swap Challenge

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 核心邏輯工程師 | requirement, requirements_analysis.md | game_core.py |  |
| 3 | 入口檔工程師 | requirement, requirements_analysis.md, game_core.py | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, game_core.py, main.py | test_game_core.py, test_main.py | on_test_fail: 2 |

## 步驟 1：需求分析師

- **指示**：整理消除規則（配對偵測、同時消除、重力掉落、連鎖）、計分公式（第 k 波 ×10×k）、Game 的狀態與例外（ValueError、RuntimeError）、以及盤面驗證規則；逐條列出介面規格中的函式簽名、屬性與回傳值。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個規則都有明確的範例或邊界說明；介面規格逐字列出且沒有遺漏。

## 步驟 2：核心邏輯工程師

- **指示**：實作 game_core.py：提供 find_matches(board) 與 Game 類別，完全符合介面規格；盤面以字串清單表示，使用 copy 避免修改傳入清單；swap 要處理相鄰驗證、消除、掉落、連鎖與計分；status 依 cleared 與 moves_left 判斷。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：game_core.py
- **驗收標準**：函式與類別名稱、簽名、屬性完全符合介面規格；import 不會產生副作用；只用標準函式庫；不修改傳入的 board。

## 步驟 3：入口檔工程師

- **指示**：實作 main.py：從 game_core 匯入 Game 與 find_matches，提供 CLI 讓玩家輸入盤面、moves、target 並執行 swap；`python main.py` 可執行並顯示盤面、分數、狀態；不可重新定義介面規格中的函式。
- **輸入**：requirement, requirements_analysis.md, game_core.py
- **輸出**：main.py
- **驗收標準**：main.py 可執行；CLI 參數與輸出清楚；不修改 game_core 的介面；只用標準函式庫。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_game_core.py 與 test_main.py：測試 find_matches 的各種配對與邊界、Game 的初始化驗證、swap 的正常與例外（不相鄰、越界、空格、無配對、遊戲結束）、連鎖計分、status 與屬性；測試 main.py 可執行且 CLI 正確。
- **輸入**：requirement, requirements_analysis.md, game_core.py, main.py
- **輸出**：test_game_core.py, test_main.py
- **驗收標準**：涵蓋介面規格中每個函式、屬性與例外；測試不依賴網路；全部通過。
- **next**：on_test_fail: 2
