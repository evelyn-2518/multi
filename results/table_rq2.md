# RQ2：SOP 品質與程式品質的相關

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0，另對 4 題補 seed 1，共 36 個 run），所有檢定結論以「趨勢」表述；檢定以題目為單位，同題的多個 seed 先平均。
>
> **seed 1 的 4 題是刻意挑 seed 0 有組別失分的題目**（Data Correlation、Puzzle Path Finder、Block Swap、Calculation Assistant），因此 seed 1 的平均較高有一部分來自回歸平均，**不要單獨拿 seed 1 的平均和 seed 0 比**。


樣本：g2 + g3 中已有 SOP 評分的 run，共 24 個（以 run 為單位）。

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| SOP 總平均 `sop_avg` | 驗收通過率 | 24 | -0.078 | 0.7187 |
| SOP 總平均 `sop_avg` | 可執行性 | 24 | -0.079 | 0.7137 |
| 完整性 `sop_completeness` | 驗收通過率 | 24 | 0.067 | 0.7569 |
| 合理性 `sop_reasonableness` | 驗收通過率 | 24 | -0.103 | 0.6334 |
| 可執行性 `sop_executability` | 驗收通過率 | 24 | 0.027 | 0.9009 |
| 精簡度 `sop_conciseness` | 驗收通過率 | 24 | -0.192 | 0.3697 |

## 穩健性檢查

排除預測力最差的評審 `ollama/phi4-mini-8k` 後，只用其餘 2 個評審重算：

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 驗收通過率 | 24 | -0.078 | 0.7187 |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 可執行性 | 24 | -0.079 | 0.7137 |

> 註：`sop_avg` 是跨評審的平均；題數少，ρ 的信賴區間很寬，結論以趨勢表述。
