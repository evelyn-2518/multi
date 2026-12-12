# SOP：Block Swap Challenge

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 規則設計師 | requirement, requirements_analysis.md | game_rules.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, game_rules.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, game_rules.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理功能與規則：盤面格式（大寫 A–Z 與 .，列等長）、配對定義（同行或同列連續 ≥3）、消除與掉落（同行剩餘下移、上方補 .、不補新方塊）、連鎖、計分（k 波 ×10×k）、Game 的初始化驗證、swap 的合法條件與錯誤、屬性與 status 的判斷順序。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：介面規格中每個函式與屬性都逐字列出；每條規則都有明確的輸入、行為與例外。

## 步驟 2：規則設計師

- **指示**：把需求轉成可實作的演算法規格：find_matches 如何掃描同行與同列、swap 的座標與相鄰判定、消除後如何對每一列做下移、如何循環直到無配對、分數如何累加、status 的判斷順序（won 優先於 lost）。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：game_rules.md
- **驗收標準**：每個演算法步驟都有偽代碼或明確步驟；包含至少 3 個邊界範例（無配對、連鎖、不合法 swap）。

## 步驟 3：工程師

- **指示**：以 Python 標準函式庫實作 main.py：提供 find_matches 與 Game 類別，完全遵守介面規格中的函式名稱、簽名、回傳值與例外；swap 失敗時不得修改盤面與步數；board() 回傳深複製。
- **輸入**：requirement, requirements_analysis.md, game_rules.md
- **輸出**：main.py
- **驗收標準**：import main 不執行任何遊戲；函式與屬性名稱、簽名與回傳值與介面規格一致；只用標準函式庫。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 find_matches（無配對、單一配對、多配對重疊）、Game 初始化驗證（空盤、不等長、非法字元、初始有配對、moves/target < 1）、swap（正常、不相鄰、越界、含 .、交換後無配對、遊戲結束時）、連鎖與計分、status 三種狀態、board() 深複製與不可修改傳入清單。
- **輸入**：requirement, requirements_analysis.md, game_rules.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式、屬性與例外；測試不依賴外部資源；全部通過。
- **next**：on_test_fail: 3
