# RUN_PLAN：實驗執行記錄與排程（步驟 B7／§26-5）

> 最後更新：2026-12-13。由 B 維護。

## 實驗規模

方案 C：**8 題 × 3 組 × seed 0 = 24 個 run**，`MAX_ITER=2`、`REVIEW_ROUNDS=1`。
縮小原因是主模型的免費每日額度（README_B 第 5 節第 12、14 點）。

## 主模型來源：為什麼全部走 Cloudflare（重要）

同一個模型 Qwen3.8 27B 有兩個免費來源，**實測只有 Cloudflare 可用**：

| 來源 | 結果 |
| --- | --- |
| Groq 免費方案 | **不可用**。每分鐘輸出 token 上限（OTPM）只有 1000，而任何「產生程式」的呼叫預估輸出都超過：g1 要一次寫出 `main.py` 與 `test_main.py`（實測單次需 3,816 token），g2／g3 的工程師步驟也需 1,400 以上，請求在預檢階段就被退回 429。改用單次 900 token 加接續則輸入量累加到 7,089，撞上每分鐘輸入上限（ITPM 7000）。Block Swap Challenge 與 Block Slide Escape 在 Groq 上三組全部 `failed`（記錄已清除，不列入統計）。 |
| Cloudflare Workers AI | **可用**。無單次輸出上限；實測一把金鑰每天約 **166,000 tokens**（2026-12-10 用掉 165,912、12-11 用掉 167,730 後被切斷）。 |

因此所有正式 run 的主模型都是 `cloudflare/@cf/qwen/qwen3.8-27b`，三組一致。

## 哪些題目在哪台電腦跑（§24）

| 題目 | 已完成組別 | 執行者 | 主模型 |
| --- | --- | --- | --- |
| `srdd_data_data_correlation_analyzer` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |
| `srdd_finance_expense_categorizer` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |
| `srdd_notebook_notebook_linker` | 3/3（g1_nosop, g2_human, g3_ai） | A, B | cloudflare |
| `srdd_office_office_event_rsvp_tracker` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |
| `srdd_puzzle_game_block_slide_escape` | 3/3（g1_nosop, g2_human, g3_ai） | B | cloudflare |
| `srdd_puzzle_game_block_swap_challenge` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |
| `srdd_puzzle_game_puzzle_path_finder` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |
| `srdd_tools_utilities_calculation_assistant` | 3/3（g1_nosop, g2_human, g3_ai） | A | cloudflare |

**8 題 × 3 組 × 2 個 seed（0、1）全部完成，合計 48 個 run，全部 `status=ok`。**（2026-12-13 補完剩下 4 題的 seed 1，選擇偏誤因此消除。）
seed 1 的 4 題是刻意挑 seed 0 有組別失分的題目（Data Correlation、Puzzle Path Finder、Block Swap、Calculation Assistant），
因此 **seed 1 的平均較高有一部分來自回歸平均，不可以單獨拿 seed 1 和 seed 0 的平均比較**（§5 第 38 點）。
Block Swap Challenge 先前在 A 電腦用 Groq 舊設定跑的 g1、g2 條件不一致，沒有採用、整題已用 Cloudflare 重跑（§5 第 29、32 點）。

## 各模型的呼叫次數與用量

| 角色／模型 | 呼叫次數 | tokens | 等價成本 (USD) |
| --- | --- | --- | --- |
| 主模型 `cloudflare/@cf/qwen/qwen3.8-27b` | 104 | 456,825 | $0.7456 |
| 評分 `groq/openai/gpt-oss-120b` | 16 | — | — |

審核模型（`gemini-3.5-flash-lite`、`openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`）的呼叫
次數併入各 g3 run 的 `log.jsonl`；每個 g3 run 約 2 次（`REVIEW_ROUNDS=1`、2 個審核模型）。

**實際花費為 0**；上表成本為「若改用付費方案的等價成本」，依 `common/llm.py` 的 `PRICES` 計算。

## 每日額度與瓶頸

| 資源 | 每日上限 | 用途 | 是否為瓶頸 |
| --- | --- | --- | --- |
| Cloudflare Workers AI（每把金鑰） | 約 166,000 tokens | 主模型 | **是，唯一瓶頸** |
| Groq Qwen3.8 27B | 200,000 tokens／天，但 OTPM 1000 | 主模型 | 不可用（見上） |
| Groq GPT-OSS 120B | 與主模型分開計算 | 評分 1 | 否 |
| Google AI Studio Gemini | RPM 8 | 審核 1 | 否 |
| OpenRouter 免費模型 | 約 50 次／天（共用） | 審核 2 + 評分 3 | 評分階段要注意 |
| Ollama 本機 CPU | 無額度，速度慢 | 評分 2 | 否（夜間執行） |

## 實際執行天數

| 日期 | 執行者 | 內容 |
| --- | --- | --- |
| 2026-12-10 | A | Expense Categorizer、Calculation Assistant、Data Correlation Analyzer 三題共 9 個 run（165,912 tokens 後額度用盡） |
| 2026-12-11 | A | Puzzle Path Finder 三組、Notebook Linker g1（167,730 tokens 後額度用盡） |
| 2026-12-11 | B | Notebook Linker g2、g3；Block Slide Escape g1、g2 |
| 2026-12-12 | A | Block Swap Challenge 三組、Office Event RSVP Tracker 三組（§5 第 32 點）；Phi-4-mini 評完 23 份 SOP；開始跑 seed 1 的 4 題 |
| 2026-12-12 | B | 彙整 A 的 6 個新 run 與 seed 1（`eval.collect`，數字與 A 的隱藏驗收完全一致）；GPT-OSS 補評 9 份、Muse Ember 評完 28 份 SOP；重跑 `analyze` |
| 2026-12-12 晚 | B | **Block Slide Escape g3 跑完（63,009 tokens、597 秒、隱藏驗收 15/15）→ 24/24 齊全。** 08:17 那次因 Cloudflare 額度失敗、半成品自動刪除；21:33 重跑成功 |
| 2026-12-12 晚 | A | seed 1 剩下 3 題跑完（Data Correlation、Puzzle Path Finder、Calculation Assistant），共 12 個 seed 1 run；Phi-4-mini 補評到 36 份 |
| 2026-12-12 深夜 | B | 彙整 36 個 run（每一格都和 A 的試算一致）；GPT-OSS 與 Muse Ember 補評 seed 1 的 18 筆 → 評分共 109 筆；修 `analyze.py` 的每題明細／檢定不一致並新增逐 seed 對照表；照 A 第 38 點改完 `report/結果分析.md` 四處 |
| 2026-12-13 | B | 照 A 第 39 點撤回站不住腳的隔離證據（`log.jsonl` 沒有對話內容）、改寫報告 1.3 節、補 `tests_b/test_g1_isolation.py`；`analyze.py` 新增「以題目為單位的平均」表 |
| 2026-12-13 16:18–17:17 | A | **剩下 4 題的 seed 1 全部跑完**（Expense Categorizer、Office RSVP、Notebook Linker、Block Slide Escape × 3 組），共 12 個 run → **8 題全部有 2 個 seed，總計 48 個 run**；Phi-4-mini 補評 12 筆（仍全部 5.00） |
| 2026-12-13 | A | **B10（RQ3 本機模型）**：`qwen2.5-coder:7b` 跑 g3 × 3 題，1 題產出程式（11/15）、2 題在「依審核意見修正 SOP」失敗；輸出另存 `runs_local/`，不併入 RQ1、RQ2 |
| 2026-12-13 晚 | B | 彙整 48 個 run（與 A 的預查完全一致）；GPT-OSS 與 Muse Ember 各補評 12 筆 → 評分共 **145 筆**；`analyze.py` 的表頭改為依資料自動產生；報告全章更新、併入 RQ3 一節 |

## 中斷與續跑規則（§24、§27）

1. 開跑前先 `git pull`，再 `python -m experiments.run_all --dry-run` 確認哪些是 `[待跑]`。
2. 兩台電腦不要同時跑同一題：兩把金鑰各自用 `--tasks` 指定不同題目（`runs/.locks/` 只防同一台）。
3. **不要加 `--force`**：已有 `meta.json` 的組合會自動跳過，加了會整批重跑、燒光額度。
4. 額度用完時 `run_task` 會刪掉該 run 的半成品資料夾，所以推上 GitHub 的都是完整的 run；
   同一題只完成部分組別時，下一次會從缺的組別接著跑。
5. 任何時候中斷都要 `git add runs/srdd_* results` → commit → `git pull --rebase` → `git push`。

## 兩台電腦的環境差異

同一個 commit、同一份 `requirements.txt`、`.env` 的模型設定相同（只有金鑰不同）。
差異：B 的 Python 是 **3.13**（README §24 寫 3.9；3.9 無法執行 pydantic v2 的 `X | None` 註解）。
程式行為一致（`pytest tests_internal` 39 項全過），只有 `total_time` 會有機器差異；
依 §24，時間指標以加總與平均並列、不做機器校正，報告註明「實驗在兩台電腦上執行」。

