# SRDD 題目清單

## 挑選方式

1. 資料來源：ChatDev 的 SRDD（`chatdev1.0` 分支 `SRDD/data/check.csv`），共 1,200 題、40 類，授權 CC BY-NC 4.0（非商業研究用途）。
2. 自動篩選（`tasks/_srdd/sample_srdd.py`）：只保留 SRDD 5 條撰寫規則全部為 ✅ 的題目（1,142 題）；排除描述含 3D、multiplayer、online、camera、video、real-time graphics、AR、VR 的題目（剩 1,044 題）；從 12 個優先類別（Board Game、Puzzle Game、Strategy Game、Tools & Utilities、Notebook、Schedule、Office、Budgeting、Finance、Data、Science、Language）以 `random.seed(42)` 各抽 5 題，得到 60 題候選（`tasks/_srdd/candidates.csv`）。
3. 依下列條件從候選中挑題（全部符合才收）：核心功能可用 Python 標準函式庫完成；可用函式呼叫測試（遊戲只測規則）；預估 1–3 個檔案能完成；類型配比為遊戲 3、工具 3、資料處理 2；刻意混合小、中、大三種規模。
4. 主要排除理由：需要非標準函式庫（例如 Batch Image Resizer 需要影像處理套件）；描述不完整（例如 Office Meeting Room Scheduler 的描述被截斷）；範圍過大或開放（Strategy Game 類的軍隊、艦隊、帝國經營）；以繪圖或畫面為主（Notebook Sketcher、Board Game Art Designer）；需要真實資料或語音（翻譯、發音評估）。

## 入選題目（8 題）

| task_id | SRDD Name | Category | 類型 | 規模 | 一句話描述 | 挑選理由 |
| --- | --- | --- | --- | --- | --- | --- |
| `srdd_puzzle_game_block_swap_challenge` | Block Swap Challenge | Puzzle_Game | game | 大 | 三消遊戲：交換相鄰方塊、三個以上相同就消除、連鎖計分、步數限制與過關判定 | 規則多（交換合法性、消除、掉落補位、連鎖、計分），最能看出流程複雜度 |
| `srdd_puzzle_game_block_slide_escape` | Block Slide Escape | Puzzle_Game | game | 中 | 滑塊迷宮：方塊只能水平或垂直滑動，把角色移到出口，含關卡進度存檔 | 移動合法性與勝利條件明確；有存檔需求，測試 SOP 是否加入儲存設計 |
| `srdd_puzzle_game_puzzle_path_finder` | Puzzle Path Finder | Puzzle_Game | game | 中 | 箭頭解謎：在格子地圖放置與旋轉方向箭頭，引導角色從起點到終點；計算最少箭頭數，記錄各關最佳成績與完成時間 | 規則明確可測（移動、迴圈判定、最少箭頭）；有進度存檔。B2 時替換 Dice Tower Simulator |
| `srdd_tools_utilities_calculation_assistant` | Calculation Assistant | Tools_Utilities | tool | 小 | 計算機：四則運算、平方根、次方、百分比，含錯誤輸入處理 | 最小型題目，固定 SOP 的五個角色明顯過多，是 RQ1 的對照點 |
| `srdd_notebook_notebook_linker` | Notebook Linker | Notebook | tool | 中 | 筆記連結：建立筆記、在筆記間建立有類型的連結、查詢相關筆記與路徑 | 需要資料結構（圖）與儲存，屬於中等規模 |
| `srdd_office_office_event_rsvp_tracker` | Office Event RSVP Tracker | Office | tool | 大 | 活動回覆追蹤：建立活動、邀請名單、記錄回覆、提醒對象、出席統計報表 | 多個實體與狀態、報表，需要資料儲存與多個模組，屬於大型題目 |
| `srdd_finance_expense_categorizer` | Expense Categorizer | Finance | data | 小 | 支出分類：依關鍵字規則把支出自動分類，可自訂類別，產生各類別統計 | 規則明確、輸出可驗證，屬於小型資料處理 |
| `srdd_data_data_correlation_analyzer` | Data Correlation Analyzer | Data | data | 中 | 相關分析：讀 CSV、計算變數間的 Pearson 相關係數與相關矩陣 | 數值結果可精確測試；不需要畫圖，只測計算 |

規模分布：小 2 題、中 4 題、大 2 題。

> 原挑 11 題；因主模型（Groq）免費方案每日 token 上限，實驗規模縮小為「方案 C」（8 題 × 3 組 × seed 0，見 README_B 第 5 節第 14 點），刪去 3 題並移到備用題目。

## 備用題目（入選題在 B2 做不出可靠的驗收測試時替換）

- `srdd_board_game_board_game_dice_tower_simulator`：Board Game Dice Tower Simulator（Board_Game）。原入選，B2 時換成 Puzzle Path Finder：SRDD 描述主要是外觀與音效，可測的只有擲骰，驗收測試難以區分各組程式品質

- `srdd_tools_utilities_directory_size_analyzer`：Directory Size Analyzer（Tools_Utilities）。原入選，方案 C 刪去：與 Calculation Assistant 同為小型工具，保留一題即可
- `srdd_data_data_anomaly_detector`：Data Anomaly Detector（Data）。原入選，方案 C 刪去：與 Data Correlation Analyzer 同為讀 CSV 的統計計算，流程相近
- `srdd_budgeting_budgetmonitor`：BudgetMonitor（Budgeting）。原入選，方案 C 刪去：大型題目已有 Block Swap Challenge（遊戲）與 Office Event RSVP Tracker（工具）
- `srdd_tools_utilities_directory_organizer`：Directory Organizer（Tools_Utilities）
