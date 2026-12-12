# SOP：Block Slide Escape

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 關卡設計師 | requirement, requirements_analysis.md | levels_design.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, levels_design.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, levels_design.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理移動規則（玩家移動、推方塊滑動直到牆/方塊/出口/邊界、方塊不能進出口、過關後不可再移動）與所有介面規格（LEVELS、Game 類別、save/load_progress），逐字列出函式簽名與例外條件。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個介面規格都有對應條目；滑動規則的終止條件與例外情況都被明確列出。

## 步驟 2：關卡設計師

- **指示**：設計至少 3 個由易到難的 LEVELS，用字串清單表示，並為每關寫出至少一條可行解（方向序列）以證明可過關。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：levels_design.md
- **驗收標準**：至少 3 關；每關都有一個 P 與一個 E；每關都附可行解；字元只用 #、.、P、E、B；各關等長。

## 步驟 3：工程師

- **指示**：以標準函式庫實作 main.py：LEVELS 依 levels_design.md；Game 類別與 save/load_progress 完全依介面規格；不可修改傳入 level；只用標準函式庫、無 GUI。
- **輸入**：requirement, requirements_analysis.md, levels_design.md
- **輸出**：main.py
- **驗收標準**：所有函式簽名、回傳值與例外與介面規格一致；import main 不會執行遊戲；LEVELS 每關都能過關。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試輸入驗證（空、不等長、非法字元、P/E 數量）、move 的成功/失敗/推方塊滑動/過關後失敗、player_position、grid、moves、reset、is_won、save/load_progress 的例外與預設值；並驗證 LEVELS 每關依可行解可過關。
- **輸入**：requirement, requirements_analysis.md, levels_design.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格每個函式與例外；測試不依賴 GUI 或外部檔案（progress.json 用 tmp_path）；全部通過。
- **next**：on_test_fail: 3
