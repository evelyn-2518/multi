# RQ3（延伸）：本機小模型 vs 雲端主模型

> 由 `python -m experiments.run_local` 產生。只有 g3、3 題、seed 0，屬初步觀察，不做檢定。
> 兩邊的審核者相同，只換主模型。時間受硬體、限流等待影響，只能看量級。

| 題目 | 類型 | 主模型 | status | 可執行性 (1–4) | 隱藏驗收 | 修正輪數 | SOP 步數 | tokens | 等價成本 (USD) | 時間 (s) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| office_office_event_rsvp_tracker | tool | 本機 `ollama/qwen2.5-coder-16k` | ok | 3 | 11/15 | 2 | 4 | 56156 | 0.0072 | 566 |
| office_office_event_rsvp_tracker | tool | 雲端 `cloudflare/@cf/qwen/qwen3.8-27b` | ok | 4 | 15/15 | 0 | 4 | 26577 | 0.0399 | 326 |
| finance_expense_categorizer | data | 本機 `ollama/qwen2.5-coder-16k` | failed | 1 | 未產生可測的程式 | 0 | — | 38935 | 0.0100 | 361 |
| finance_expense_categorizer | data | 雲端 `cloudflare/@cf/qwen/qwen3.8-27b` | ok | 4 | 15/15 | 2 | 3 | 26498 | 0.0382 | 205 |
| puzzle_game_block_swap_challenge | game | 本機 `ollama/qwen2.5-coder-16k` | failed | 1 | 未產生可測的程式 | 0 | — | 37528 | 0.0102 | 306 |
| puzzle_game_block_swap_challenge | game | 雲端 `cloudflare/@cf/qwen/qwen3.8-27b` | ok | 3 | 13/15 | 2 | 4 | 55358 | 0.0889 | 570 |

## 錯誤訊息（節錄）

- srdd_finance_expense_categorizer（local）：SOPGenerationError('SOP 經 3 次修正仍未通過驗證：[\'測試步驟 4 的 next 必須是 "on_test_fail: <工程師步驟 id>"，目前是 None\']')
- srdd_puzzle_game_block_swap_challenge（local）：SOPGenerationError("SOP 經 3 次修正仍未通過驗證：['測試步驟 4 的 on_test_fail 指向步驟 4，但該步驟沒有產出程式檔（.py）']")
