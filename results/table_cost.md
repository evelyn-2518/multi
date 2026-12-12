# 成本與用量

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0，另對 4 題補 seed 1，共 36 個 run），所有檢定結論以「趨勢」表述；檢定以題目為單位，同題的多個 seed 先平均。
>
> **seed 1 的 4 題是刻意挑 seed 0 有組別失分的題目**（Data Correlation、Puzzle Path Finder、Block Swap、Calculation Assistant），因此 seed 1 的平均較高有一部分來自回歸平均，**不要單獨拿 seed 1 的平均和 seed 0 比**。


**實際花費為 0**（全部使用免費方案）。下表的成本是「若改用付費方案的等價成本」，
依 `common/llm.py` 的 `PRICES` 表計算（查詢日期見該檔的 `PRICE_DATE`）。

| 組別 | n | 平均 tokens | 加總 tokens | 平均 API 呼叫 | 加總 API 呼叫 | 平均等價成本 | 加總等價成本 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| g1 無 SOP | 12 | 15358 | 184299 | 3.0 | 36 | $0.0304 | $0.3650 |
| g2 人工 SOP | 12 | 32249 | 386987 | 6.8 | 82 | $0.0538 | $0.6459 |
| g3 AI SOP | 12 | 41969 | 503624 | 9.3 | 112 | $0.0644 | $0.7723 |

全部 36 個 run 合計：1074910 tokens、230 次 API 呼叫、等價成本 $1.7832（實際 $0）。

> API 呼叫次數取自各 run 的 `log.jsonl` 行數，含快取命中（快取命中的 `latency_s` 為 0）。
