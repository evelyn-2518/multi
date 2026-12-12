# 多模型審核有沒有用：g3 初版 vs 最終版 SOP

> 本檔由 `python -m experiments.analyze` 產生。題數受免費 API 額度限制（方案 C：8 題 × 3 組 × seed 0），所有檢定結論以「趨勢」表述。


同一份 SOP 的審核前初版（`sop_draft.json`）與審核後最終版（`sop.json`）由同一批評審評分，
分數差就是多模型審核的效果，不需要額外跑實驗。

| 面向 | 初版平均 | 最終版平均 | 差值 | n（題） | W | p |
| --- | --- | --- | --- | --- | --- | --- |
| 完整性 | 5.000 | 5.000 | 0.000 | 7 | — | — |
| 合理性 | 4.643 | 4.643 | 0.000 | 7 | — | — |
| 可執行性 | 5.000 | 5.000 | 0.000 | 7 | — | — |
| 精簡度 | 4.857 | 4.857 | 0.000 | 7 | — | — |
| **總平均 sop_avg** | 4.875 | 4.875 | 0.000 | 7 | — | — |

## SOP 實際有沒有被改動

| 題目 | 初版 vs 最終版 | 審核結果 |
| --- | --- | --- |
| data_data_correlation_analyzer | 完全相同 | 通過(0 項), 不通過(2 項) |
| finance_expense_categorizer | 完全相同 | 通過(0 項), 通過(0 項) |
| notebook_notebook_linker | 有改動 | 通過(0 項), 不通過(1 項) |
| office_office_event_rsvp_tracker | 完全相同 | 通過(0 項), 通過(0 項) |
| puzzle_game_block_swap_challenge | 完全相同 | 通過(0 項), 通過(0 項) |
| puzzle_game_puzzle_path_finder | 完全相同 | 通過(0 項), 通過(0 項) |
| tools_utilities_calculation_assistant | 完全相同 | 通過(0 項), 通過(0 項) |

有實際改動的題目：1 / 7。

> 若多數題目「完全相同」，代表在 `REVIEW_ROUNDS=1` 下審核意見沒有被採納，
> 初版與最終版的分數差自然為 0；這本身就是一個可報告的結果。
