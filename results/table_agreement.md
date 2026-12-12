# 評審一致性（Krippendorff ordinal α）

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0，另對 4 題補 seed 1，共 36 個 run），所有檢定結論以「趨勢」表述；檢定以題目為單位，同題的多個 seed 先平均。
>
> **seed 1 的 4 題是刻意挑 seed 0 有組別失分的題目**（Data Correlation、Puzzle Path Finder、Block Swap、Calculation Assistant），因此 seed 1 的平均較高有一部分來自回歸平均，**不要單獨拿 seed 1 的平均和 seed 0 比**。


| 面向 | α (ordinal) | 評審數 | SOP 份數 |
| --- | --- | --- | --- |
| 完整性 | 0.0933 | 3 | 24 |
| 合理性 | -0.2247 | 3 | 24 |
| 可執行性 | -0.1174 | 3 | 24 |
| 精簡度 | -0.1795 | 3 | 24 |

判讀慣例：α ≥ 0.8 為高一致、0.667–0.8 可接受、< 0.667 偏低。
α 偏低時，`sop_avg` 的跨評審平均仍可用，但單一面向的解讀要保守。
