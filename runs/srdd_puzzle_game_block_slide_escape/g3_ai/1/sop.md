# SOP：Block Slide Escape

共 4 個步驟。

| # | 角色 | 輸入 | 輸出 | next |
| --- | --- | --- | --- | --- |
| 1 | 需求分析師 | requirement | requirements_analysis.md |  |
| 2 | 解謎設計師 | requirement, requirements_analysis.md | levels_design.md |  |
| 3 | 工程師 | requirement, requirements_analysis.md, levels_design.md | main.py |  |
| 4 | 測試員 | requirement, requirements_analysis.md, levels_design.md, main.py | test_main.py | on_test_fail: 3 |

## 步驟 1：需求分析師

- **指示**：整理遊戲規則：玩家移動、推方塊滑動、過關條件、關卡格式、存檔格式；逐條列出介面規格中的函式、class、屬性、例外與回傳值。
- **輸入**：requirement
- **輸出**：requirements_analysis.md
- **驗收標準**：每個規則與介面規格都逐字列出，沒有遺漏；明確標出例外條件。

## 步驟 2：解謎設計師

- **指示**：設計 LEVELS：至少 3 個關卡，依難度由易到難，每關都必須能過關；用字串清單格式，並為每關附上簡短解法說明。
- **輸入**：requirement, requirements_analysis.md
- **輸出**：levels_design.md
- **驗收標準**：至少 3 個關卡；格式符合字串清單規則；每關都有解法說明且能推導出過關。

## 步驟 3：工程師

- **指示**：以 Python 標準函式庫實作 main.py：LEVELS、class Game（__init__、move、player_position、grid、moves、is_won、reset）、save_progress、load_progress；完全遵守介面規格與滑動規則。
- **輸入**：requirement, requirements_analysis.md, levels_design.md
- **輸出**：main.py
- **驗收標準**：函式名稱、簽名、回傳值與例外完全符合介面規格；LEVELS 至少 3 個且依 levels_design.md 可解；import main 不會執行副作用；只用標準函式庫。

## 步驟 4：測試員

- **指示**：用 pytest 撰寫 test_main.py：測試 Game 初始化例外、move 成功/失敗、推方塊滑動（含碰到出口、方塊、牆、邊界）、過關後移動失敗、reset、save/load_progress 正常與例外、LEVELS 每關可解。
- **輸入**：requirement, requirements_analysis.md, levels_design.md, main.py
- **輸出**：test_main.py
- **驗收標準**：涵蓋介面規格中每個函式與例外；測試不依賴 GUI；全部通過。
- **next**：on_test_fail: 3
