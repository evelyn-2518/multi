# 個案對照：Puzzle Path Finder

- task_id：`srdd_puzzle_game_puzzle_path_finder`；seed：0；類型：game

## 1. 總覽

| 項目 | g2 人工 SOP | g3 AI SOP |
|---|---|---|
| 步驟數 | 5 | 4 |
| 角色 | 產品經理 → 架構師 → 專案經理 → 工程師 → 測試員 | 需求分析師 → 演算法設計師 → 工程師 → 測試員 |
| 角色類別 | 需求分析 → 架構設計 → 規劃 → 實作 → 測試 | 需求分析 → 架構設計 → 實作 → 測試 |
| status | ok | ok |
| 修正輪數 iterations | 1 | 2 |
| 自寫測試通過 | 8/8 | 19/19 |
| 驗收測試通過 | 15/15 | 14/15 |
| pass_rate | 1.0 | 0.9333 |
| executability（1–4） | 4 | 3 |
| SOP 品質 sop_avg | 3.75 | 4.75 |
| total_tokens | 42860 | 64782 |
| total_time（秒） | 362.948 | 455.529 |

## 2. 流程差異（依角色類別）

- **g3 省略的步驟**（g2 有、g3 沒有）：規劃
- **g3 新增的步驟**（g3 有、g2 沒有）：無
- **兩者都有**：需求分析、架構設計、實作、測試
- 步驟數：g2 5 步、g3 4 步（-1）
- g3 審核前初版 4 步；審核後未修改

## 3. g3 的專案特性分析（sop_analysis.json）

- **scale**：中
- **needs_ui**：False
- **needs_storage**：True
- **needs_database**：False
- **risks**：迴圈偵測與 path/steps 的邊界定義錯誤；min_arrows 搜尋空間過大導致效能問題；progress.json 最佳紀錄比較邏輯錯誤；Puzzle 內部狀態被外部修改污染
- **decisions**：無 GUI，省略 UI 設計師；min_arrows 需要搜尋演算法，加入演算法設計師以規劃 BFS/狀態空間策略；資料量小，用 JSON 檔即可，不需要資料庫設計師。

## 4. g3 的審核意見（reviews.json）

| 輪 | 審核模型 | 通過 | 意見 |
|---|---|---|---|
| 1 | gemini-3.5-flash-lite | ✅ | — |
| 1 | openrouter/nvidia/nemotron-3-ultra-550b-a55b:free | ✅ | — |

## 5. 步驟明細

### g2 人工 SOP

| # | 角色 | 類別 | 輸入 | 輸出 | next |
|---|---|---|---|---|---|
| 1 | 產品經理 | 需求分析 | requirement | prd.md |  |
| 2 | 架構師 | 架構設計 | requirement、prd.md | design.md |  |
| 3 | 專案經理 | 規劃 | prd.md、design.md | tasks.md |  |
| 4 | 工程師 | 實作 | requirement、design.md、tasks.md | main.py |  |
| 5 | 測試員 | 測試 | requirement、prd.md、main.py | test_main.py | on_test_fail: 4 |

### g3 AI SOP

| # | 角色 | 類別 | 輸入 | 輸出 | next |
|---|---|---|---|---|---|
| 1 | 需求分析師 | 需求分析 | requirement | requirements_analysis.md |  |
| 2 | 演算法設計師 | 架構設計 | requirement、requirements_analysis.md | algorithm_design.md |  |
| 3 | 工程師 | 實作 | requirement、requirements_analysis.md、algorithm_design.md | main.py |  |
| 4 | 測試員 | 測試 | requirement、requirements_analysis.md、main.py | test_main.py | on_test_fail: 3 |
