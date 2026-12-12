# RQ2：SOP 品質與程式品質的相關

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0），所有檢定結論以「趨勢」表述。


樣本：g2 + g3 中已有 SOP 評分的 run，共 18 個（以 run 為單位）。

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| SOP 總平均 `sop_avg` | 驗收通過率 | 18 | -0.166 | 0.5111 |
| SOP 總平均 `sop_avg` | 可執行性 | 18 | -0.172 | 0.4962 |
| 完整性 `sop_completeness` | 驗收通過率 | 18 | -0.071 | 0.7806 |
| 合理性 `sop_reasonableness` | 驗收通過率 | 18 | -0.282 | 0.2563 |
| 可執行性 `sop_executability` | 驗收通過率 | 18 | -0.007 | 0.9786 |
| 精簡度 `sop_conciseness` | 驗收通過率 | 18 | -0.240 | 0.3368 |

## 穩健性檢查

排除預測力最差的評審 `ollama/phi4-mini-8k` 後，只用其餘 2 個評審重算：

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 驗收通過率 | 18 | -0.153 | 0.5443 |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 可執行性 | 18 | -0.158 | 0.5311 |

> 註：`sop_avg` 是跨評審的平均；題數少，ρ 的信賴區間很寬，結論以趨勢表述。
