# g3 AI SOP 統計

- SOP 數：16（8 題）
- 步驟數：最少 3、最多 5、平均 3.75、中位數 4、標準差 0.58
- 不同的流程（角色類別序列）：**6** 種 / 16 份 SOP
- 對照：g2 人工 SOP 固定 5 步（產品經理 → 架構師 → 專案經理 → 工程師 → 測試員），所有題目都相同

## 1. 步驟數分布

| 步驟數 | SOP 數 | 比例 |
|---|---|---|
| 3 | 5 | 31% |
| 4 | 10 | 62% |
| 5 | 1 | 6% |

### 依題型

| 題型 | SOP 數 | 平均步驟數 | 範圍 |
|---|---|---|---|
| data | 4 | 3.75 | 3–5 |
| game | 6 | 4.00 | 4–4 |
| tool | 6 | 3.50 | 3–4 |

## 2. 角色類別出現次數

（出現於幾份 SOP；同一份 SOP 出現多次只算一次）

| 角色類別 | SOP 數 | 比例 |
|---|---|---|
| 需求分析 | 16 | 100% |
| 測試 | 16 | 100% |
| 實作 | 16 | 100% |
| 架構設計 | 7 | 44% |
| UI 設計 | 1 | 6% |
| 資料設計 | 1 | 6% |

## 3. 角色名稱出現次數

| 角色 | 類別 | SOP 數 | 比例 | 總出現次數 |
|---|---|---|---|---|
| 測試員 | 測試 | 16 | 100% | 16 |
| 需求分析師 | 需求分析 | 16 | 100% | 16 |
| 工程師 | 實作 | 14 | 88% | 14 |
| 演算法設計師 | 架構設計 | 2 | 12% | 2 |
| CLI 與輸出工程師 | 實作 | 1 | 6% | 1 |
| UI 設計師 | UI 設計 | 1 | 6% | 1 |
| 入口檔工程師 | 實作 | 1 | 6% | 1 |
| 架構師 | 架構設計 | 1 | 6% | 1 |
| 核心邏輯工程師 | 實作 | 1 | 6% | 1 |
| 統計邏輯工程師 | 實作 | 1 | 6% | 1 |
| 規則設計師 | 架構設計 | 1 | 6% | 1 |
| 解謎設計師 | 架構設計 | 1 | 6% | 1 |
| 資料模型設計師 | 資料設計 | 1 | 6% | 1 |
| 資料結構與例外規格設計師 | 架構設計 | 1 | 6% | 1 |
| 資料處理工程師 | 實作 | 1 | 6% | 1 |
| 關卡設計師 | 架構設計 | 1 | 6% | 1 |

## 4. 流程種類（角色類別序列）

| 流程 | SOP 數 |
|---|---|
| 需求分析 → 架構設計 → 實作 → 測試 | 7 |
| 需求分析 → 實作 → 測試 | 5 |
| 需求分析 → 實作 → 實作 → 實作 → 測試 | 1 |
| 需求分析 → UI 設計 → 實作 → 測試 | 1 |
| 需求分析 → 資料設計 → 實作 → 測試 | 1 |
| 需求分析 → 實作 → 實作 → 測試 | 1 |

## 5. 每題明細

| task_id | seed | 題型 | 步驟數 | 初版步驟數 | 角色 |
|---|---|---|---|---|---|
| srdd_data_data_correlation_analyzer | 0 | data | 5 | 5 | 需求分析師 → 統計邏輯工程師 → 資料處理工程師 → CLI 與輸出工程師 → 測試員 |
| srdd_data_data_correlation_analyzer | 1 | data | 3 | 3 | 需求分析師 → 工程師 → 測試員 |
| srdd_finance_expense_categorizer | 0 | data | 3 | 3 | 需求分析師 → 工程師 → 測試員 |
| srdd_finance_expense_categorizer | 1 | data | 4 | 4 | 需求分析師 → 資料結構與例外規格設計師 → 工程師 → 測試員 |
| srdd_notebook_notebook_linker | 0 | tool | 3 | 3 | 需求分析師 → 工程師 → 測試員 |
| srdd_notebook_notebook_linker | 1 | tool | 4 | 4 | 需求分析師 → 架構師 → 工程師 → 測試員 |
| srdd_office_office_event_rsvp_tracker | 0 | tool | 4 | 4 | 需求分析師 → UI 設計師 → 工程師 → 測試員 |
| srdd_office_office_event_rsvp_tracker | 1 | tool | 4 | 4 | 需求分析師 → 資料模型設計師 → 工程師 → 測試員 |
| srdd_puzzle_game_block_slide_escape | 0 | game | 4 | 4 | 需求分析師 → 關卡設計師 → 工程師 → 測試員 |
| srdd_puzzle_game_block_slide_escape | 1 | game | 4 | 4 | 需求分析師 → 解謎設計師 → 工程師 → 測試員 |
| srdd_puzzle_game_block_swap_challenge | 0 | game | 4 | 4 | 需求分析師 → 核心邏輯工程師 → 入口檔工程師 → 測試員 |
| srdd_puzzle_game_block_swap_challenge | 1 | game | 4 | 4 | 需求分析師 → 規則設計師 → 工程師 → 測試員 |
| srdd_puzzle_game_puzzle_path_finder | 0 | game | 4 | 4 | 需求分析師 → 演算法設計師 → 工程師 → 測試員 |
| srdd_puzzle_game_puzzle_path_finder | 1 | game | 4 | 4 | 需求分析師 → 演算法設計師 → 工程師 → 測試員 |
| srdd_tools_utilities_calculation_assistant | 0 | tool | 3 | 3 | 需求分析師 → 工程師 → 測試員 |
| srdd_tools_utilities_calculation_assistant | 1 | tool | 3 | 3 | 需求分析師 → 工程師 → 測試員 |
