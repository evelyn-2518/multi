# 個案對照：Data Correlation Analyzer

- task_id：`srdd_data_data_correlation_analyzer`；seed：0；類型：data

## 1. 總覽

| 項目 | g2 人工 SOP | g3 AI SOP |
|---|---|---|
| 步驟數 | 5 | 5 |
| 角色 | 產品經理 → 架構師 → 專案經理 → 工程師 → 測試員 | 需求分析師 → 統計邏輯工程師 → 資料處理工程師 → CLI 與輸出工程師 → 測試員 |
| 角色類別 | 需求分析 → 架構設計 → 規劃 → 實作 → 測試 | 需求分析 → 實作 → 測試 |
| status | ok | ok |
| 修正輪數 iterations | 1 | 2 |
| 自寫測試通過 | 8/8 | 0/1 |
| 驗收測試通過 | 15/15 | 0/8 |
| pass_rate | 1.0 | 0.0 |
| executability（1–4） | 4 | 2 |
| SOP 品質 sop_avg | 4.5 | 4.5 |
| total_tokens | 25467 | 40716 |
| total_time（秒） | 215.388 | 237.751 |

## 2. 流程差異（依角色類別）

- **g3 省略的步驟**（g2 有、g3 沒有）：架構設計、規劃
- **g3 新增的步驟**（g3 有、g2 沒有）：無
- **兩者都有**：需求分析、實作、測試
- 步驟數：g2 5 步、g3 5 步（+0）
- g3 審核前初版 5 步；審核後未修改

## 3. g3 的專案特性分析（sop_analysis.json）

- **scale**：中
- **needs_ui**：False
- **needs_storage**：False
- **needs_database**：False
- **risks**：CSV 解析錯誤（非數值欄位、空檔）；Pearson 計算的邊界條件（長度不符、變異數為 0）；相關矩陣對稱性與排序邏輯錯誤；CLI 錯誤處理與回傳代碼不符
- **decisions**：不需要 GUI 或資料庫；加入「統計邏輯工程師」專門實裝 pearson 與 interpret，避免與 I/O 邏輯混在一起；加入「資料處理工程師」負責 load_csv、correlation_matrix 與 strongest_pairs；加入「CLI 與輸出工程師」負責 main.py 的入口與矩陣印出。測試步驟依硬性規定使用 pytest，next 指向最終整合步驟（CLI 工程師），由其協調跨模組修正。

## 4. g3 的審核意見（reviews.json）

| 輪 | 審核模型 | 通過 | 意見 |
|---|---|---|---|
| 1 | gemini-3.5-flash-lite | ✅ | — |
| 1 | openrouter/nvidia/nemotron-3-ultra-550b-a55b:free | ❌ | 測試步驟指定使用 pytest，但需求強調「只使用 Python 標準函式庫」，pytest 非標準庫，會導致測試環境缺少依賴而無法執行，建議改用 unittest（標準庫）或明確允許外部依賴。；測試步驟的 next 僅設定 "on_test_fail: 4"（CLI 工程師），若測試失敗原因在 stats.py（步驟 2）或 data_loader.py（步驟 3），會導致回饋給錯誤角色，延誤修復；建議改為條件式路由或統一回到「需求分析師」再分派。 |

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
| 2 | 統計邏輯工程師 | 實作 | requirement、requirements_analysis.md | stats.py |  |
| 3 | 資料處理工程師 | 實作 | requirement、requirements_analysis.md、stats.py | data_loader.py |  |
| 4 | CLI 與輸出工程師 | 實作 | requirement、requirements_analysis.md、data_loader.py、stats.py | main.py |  |
| 5 | 測試員 | 測試 | requirement、requirements_analysis.md、stats.py、data_loader.py、main.py | test_stats.py、test_data_loader.py、test_main.py | on_test_fail: 4 |
