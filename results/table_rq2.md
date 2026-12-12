# RQ2：SOP 品質與程式品質的相關

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0），所有檢定結論以「趨勢」表述。


樣本：g2 + g3 中已有 SOP 評分的 run，共 15 個（以 run 為單位）。

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| SOP 總平均 `sop_avg` | 驗收通過率 | 15 | -0.313 | 0.2556 |
| SOP 總平均 `sop_avg` | 可執行性 | 15 | -0.314 | 0.2546 |
| 完整性 `sop_completeness` | 驗收通過率 | 15 | -0.351 | 0.1996 |
| 合理性 `sop_reasonableness` | 驗收通過率 | 15 | -0.191 | 0.4949 |
| 可執行性 `sop_executability` | 驗收通過率 | 15 | -0.133 | 0.6374 |
| 精簡度 `sop_conciseness` | 驗收通過率 | 15 | -0.339 | 0.2162 |

## 穩健性檢查

排除預測力最差的評審 `ollama/phi4-mini-8k` 後，只用其餘 1 個評審重算：

| 自變數 | 因變數 | n | Spearman ρ | p |
| --- | --- | --- | --- | --- |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 驗收通過率 | 15 | -0.313 | 0.2556 |
| `sop_avg`（排除 ollama/phi4-mini-8k） | 可執行性 | 15 | -0.314 | 0.2546 |

> 註：`sop_avg` 是跨評審的平均；題數少，ρ 的信賴區間很寬，結論以趨勢表述。
