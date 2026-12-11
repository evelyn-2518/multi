# 個案對照：Block Swap Challenge

- task_id：`srdd_puzzle_game_block_swap_challenge`；seed：0；類型：game

## 1. 總覽

| 項目 | g2 人工 SOP | g3 AI SOP |
|---|---|---|
| 步驟數 | 5 | 4 |
| 角色 | 產品經理 → 架構師 → 專案經理 → 工程師 → 測試員 | 需求分析師 → 核心邏輯工程師 → 入口檔工程師 → 測試員 |
| 角色類別 | 需求分析 → 架構設計 → 規劃 → 實作 → 測試 | 需求分析 → 實作 → 測試 |
| status | ok | ok |
| 修正輪數 iterations | 2 | 2 |
| 自寫測試通過 | 7/7 | 6/11 |
| 驗收測試通過 | — | — |
| pass_rate | — | — |
| executability（1–4） | — | — |
| SOP 品質 sop_avg | — | — |
| total_tokens | 42532 | 55358 |
| total_time（秒） | 473.571 | 569.697 |

> 驗收測試與 SOP 品質欄位來自 `results/results.csv`，目前尚未產生（請先跑 B 的 `eval/collect.py`）。

## 2. 流程差異（依角色類別）

- **g3 省略的步驟**（g2 有、g3 沒有）：架構設計、規劃
- **g3 新增的步驟**（g3 有、g2 沒有）：無
- **兩者都有**：需求分析、實作、測試
- 步驟數：g2 5 步、g3 4 步（-1）
- g3 審核前初版 4 步；審核後未修改

## 3. g3 的專案特性分析（sop_analysis.json）

- **scale**：中
- **needs_ui**：False
- **needs_storage**：False
- **needs_database**：False
- **risks**：連鎖與重力掉落邏輯錯誤；配對偵測與去重錯誤；計分公式錯誤；狀態與例外處理不符；修改傳入盤面
- **decisions**：不需要 GUI、儲存或資料庫，因此省略 UI 設計師、資料工程師與資料庫工程師；加入「核心邏輯工程師」負責 Game 與 find_matches，並加入「入口檔工程師」負責 main.py 的 CLI 與整合，確保入口檔與核心邏輯分離且符合介面。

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
| 2 | 核心邏輯工程師 | 實作 | requirement、requirements_analysis.md | game_core.py |  |
| 3 | 入口檔工程師 | 實作 | requirement、requirements_analysis.md、game_core.py | main.py |  |
| 4 | 測試員 | 測試 | requirement、requirements_analysis.md、game_core.py、main.py | test_game_core.py、test_main.py | on_test_fail: 2 |
