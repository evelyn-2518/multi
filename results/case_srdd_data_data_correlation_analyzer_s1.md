# 個案對照：Data Correlation Analyzer

- task_id：`srdd_data_data_correlation_analyzer`；seed：1；類型：data

## 1. 總覽

| 項目 | g2 人工 SOP | g3 AI SOP |
|---|---|---|
| 步驟數 | 5 | 3 |
| 角色 | 產品經理 → 架構師 → 專案經理 → 工程師 → 測試員 | 需求分析師 → 工程師 → 測試員 |
| 角色類別 | 需求分析 → 架構設計 → 規劃 → 實作 → 測試 | 需求分析 → 實作 → 測試 |
| status | ok | ok |
| 修正輪數 iterations | 1 | 1 |
| 自寫測試通過 | 10/10 | 7/7 |
| 驗收測試通過 | — | — |
| pass_rate | — | — |
| executability（1–4） | — | — |
| SOP 品質 sop_avg | — | — |
| total_tokens | 25698 | 30530 |
| total_time（秒） | 151.921 | 314.292 |

> 驗收測試與 SOP 品質欄位來自 `results/results.csv`，目前尚未產生（請先跑 B 的 `eval/collect.py`）。

## 2. 流程差異（依角色類別）

- **g3 省略的步驟**（g2 有、g3 沒有）：架構設計、規劃
- **g3 新增的步驟**（g3 有、g2 沒有）：無
- **兩者都有**：需求分析、實作、測試
- 步驟數：g2 5 步、g3 3 步（-2）
- g3 審核前初版 3 步；審核後修改為 3 步

## 3. g3 的專案特性分析（sop_analysis.json）

- **scale**：小
- **needs_ui**：False
- **needs_storage**：False
- **needs_database**：False
- **risks**：Pearson 計算在零變異數或長度不符時未正確拋出 ValueError；CSV 解析時非數值欄位未正確略過；相關矩陣對稱性與對角線 1.0 未保證；strongest_pairs 排序與每對只出現一次邏輯錯誤；CLI 輸出格式未包含欄名標題與列標籤導致不符介面規格
- **decisions**：不需要 GUI、資料庫或持久化，因此省略 UI 設計師與資料庫角色；專案小，省略專案經理與架構師；由需求分析師直接整理介面規格，工程師實作，測試員驗證。針對審核意見，在工程師與測試員步驟中明確要求 CLI 輸出格式必須包含欄名標題列與每列的欄名標籤。

## 4. g3 的審核意見（reviews.json）

| 輪 | 審核模型 | 通過 | 意見 |
|---|---|---|---|
| 1 | gemini-3.5-flash-lite | ✅ | — |
| 1 | openrouter/nvidia/nemotron-3-ultra-550b-a55b:free | ❌ | 工程師步驟的 acceptance 未明確要求 CLI 輸出格式必須包含欄名（每列包含欄名），僅寫「印出相關矩陣」，可能導致實作輸出不符介面規格。；測試員步驟的 instruction 與 acceptance 僅要求「測試 CLI 的結束代碼與輸出」與「全部測試通過」，未具體規定要驗證 CLI 輸出的矩陣格式（含欄名標題與列標籤），測試可能通過但實際產出不符需求。 |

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
| 2 | 工程師 | 實作 | requirement、requirements_analysis.md | main.py |  |
| 3 | 測試員 | 測試 | requirement、requirements_analysis.md、main.py | test_main.py | on_test_fail: 2 |
