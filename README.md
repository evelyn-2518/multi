# AI 自動生成 SOP 的多 LLM 代理軟體開發框架

給一份軟體需求，由 LLM 先分析專案特性、**自動產生這個專案專用的 SOP**（要哪些角色、什麼順序、每步交付什麼），
經其他家族的模型審核後，再由多個角色代理依 SOP 協作寫出程式與測試，最後用獨立的驗收測試評分。

實驗比較三組（同一個主模型，唯一差別是 SOP）：

| 組別 | 說明 | 負責程式 |
|---|---|---|
| `g1_nosop` | 不用 SOP，主模型一次寫完程式與測試 | `baseline/no_sop.py` |
| `g2_human` | 固定的人工 SOP（產品經理 → 架構師 → 專案經理 → 工程師 → 測試員） | `executor/run.py` + `baseline/human_sop.json` |
| `g3_ai` | AI 依需求產生 SOP，經多模型審核後執行 | `executor/run.py` |

三組都有相同次數的修正迴圈（`config.MAX_ITER`）：自寫測試失敗時，先由測試員修正測試本身的錯誤，仍失敗再交給工程師修程式。

> 本專案**全程免費**：只用免費 API（Google AI Studio、Groq、OpenRouter `:free`）與本機 Ollama，不綁信用卡、不儲值。

---

## 1. 安裝

需要 Python 3.9 以上。

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## 2. 設定 `.env`

```bash
cp .env.example .env      # Windows：copy .env.example .env
```

在 `.env` 填入三個**免費方案**的金鑰（不要放任何付費金鑰，`.env` 已在 `.gitignore`，不要 commit）：

| 變數 | 取得方式 |
|---|---|
| `GOOGLE_API_KEY` | Google AI Studio（免費方案） |
| `GROQ_API_KEY` | Groq Console（免費方案） |
| `OPENROUTER_API_KEY` | OpenRouter（只用 `:free` 模型，不儲值） |

模型分配（`.env.example` 已填好預設值）：

| 用途 | 變數 | 預設 |
|---|---|---|
| 主模型（三組共用） | `MAIN_MODEL` | `groq/qwen/qwen3.8-27b` |
| 審核（2 個，與主模型不同家族） | `REVIEWER_MODELS` | `gemini-3.5-flash-lite`、`openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` |
| 評分（3 個，不含主模型家族，不與審核重疊） | `JUDGE_MODELS` | `groq/openai/gpt-oss-120b`、`ollama/phi4-mini-8k`、`openrouter/meta/muse-ember-1.1:free` |

模型名稱前綴決定供應商：`gemini-` → Google、`groq/` → Groq、`openrouter/` → OpenRouter、`ollama/` → 本機 Ollama。

### 本機 Ollama（評分 2 用，CPU 即可）

安裝 Ollama（https://ollama.com/download）後：

```bash
ollama pull phi4-mini
# 建立 8K context 版本
printf "FROM phi4-mini\nPARAMETER num_ctx 8192\n" > Modelfile
ollama create phi4-mini-8k -f Modelfile
```

### 確認模型都能用

```bash
python scripts/ping_models.py           # 每個模型送一個極短請求，並檢查家族／重疊規則
python scripts/ping_models.py --json    # 另外測 JSON 模式
```

## 3. 跑單題

```bash
python -m executor.run --task tasks/<task_id> --group g3_ai --seed 0
python -m executor.run --task tasks/<task_id> --group g2_human --seed 0
```

- 開發用的範例題目：`tasks/_dev/dev_todo`、`tasks/_dev/dev_calc`。
- 結果寫到 `runs/{task_id}/{group}/{seed}/`：`sop.json`／`sop.md`（g3 另有 `sop_draft.json`、`reviews.json`、`sop_analysis.json`）、`docs/`、`code/`、`tests/`、`log.jsonl`、`meta.json`。
- 執行時只讀題目的 `requirement.md` 與 `meta.json`，**不會讀 `acceptance/` 與 `_reference/`**。
- 任何錯誤都寫進 `meta.json`（`status` 為 `failed` 或 `timeout`）；每日額度用盡時會刪掉這次的半成品並停止，隔天重跑即可。
- 只想看 AI 產生的 SOP：`python -m agents.sop_generator tasks/<task_id> --seed 0 --out <資料夾>`。

## 4. 跑完整實驗

```bash
python experiments/run_all.py --dry-run            # 先列出要跑的組合
python experiments/run_all.py                      # 預設：全部正式題目 × 3 組 × seed 0
```

- 已有 `meta.json` 的組合會跳過，可中斷後用同一指令續跑；`--force` 才重跑。
- 主模型（Groq）免費方案每天約 20 萬 tokens，一個 g3 run 約用 5–6 萬，因此正式實驗採**方案 C**：8 題 × 3 組 × seed 0、`MAX_ITER=2`、`REVIEW_ROUNDS=1`，約 4 天跑完。額度用完時腳本會自動停止，隔天再執行同一指令。

## 5. 評估與分析

```bash
python eval/collect.py              # 驗收測試、executability（1–4）→ results/results.csv
python eval/sop_judge.py            # 3 個評審模型為 SOP 打分 → results/sop_scores.jsonl
python experiments/analyze.py       # RQ1／RQ2 表格與圖 → results/
```

個案與流程統計（A10）：

```bash
python scripts/case_study.py --task <task_id> --seed 0   # g2 與 g3 的 SOP 對照 → results/case_<task_id>_s0.md
python scripts/sop_stats.py                              # 所有 g3 SOP 的角色與步驟數統計 → results/sop_stats.md
```

等價成本：`common/llm.py` 的 `PRICES` 為各模型付費方案的標準價格（附來源與查詢日期；實際花費為 0）。價格更新後，用 `python scripts/recompute_costs.py` 重算既有 run 的 `total_cost`，不必重跑。

兩個腳本都加 `--out -` 可只印到螢幕；`sop_stats.py --include-dev` 會納入 `_dev` 題目。
比較角色時會先把不同稱呼歸到同一類（例如「產品經理」「需求分析師」都算需求分析），規則在 `common/roles.py`。

## 6. 專案結構

```
common/       設定（config）、LLM 呼叫（llm：節流、重試、快取、截斷接續）、SOP schema、輸出解析、角色歸類
agents/       sop_generator（產生 SOP）、sop_reviewer（多模型審核）、role_agent（依步驟扮演角色）
executor/     sop_runner（依 SOP 執行與修正迴圈）、sandbox（隔離執行測試）、run（run_task 與 CLI）
baseline/     g1 無 SOP 版本、g2 人工 SOP
eval/         驗收、executability、SOP 評分
experiments/  批次執行與分析
scripts/      ping_models、case_study、sop_stats、recompute_costs
tasks/        題目（_dev 為開發用、_srdd 為挑題工具，不列入正式實驗）
runs/         執行結果（不進版控）
results/      評估與分析輸出
```

## 7. 測試

```bash
pytest tests_internal -q     # A 的模組（不呼叫任何 API）
pytest tests_b -q            # B 的模組
```

## 8. 注意事項

- 生成的程式只能用 Python 標準函式庫；沙盒在臨時資料夾執行，並移除名稱含 `API_KEY`／`TOKEN`／`SECRET`／`PASSWORD` 的環境變數。
- 相同的請求會命中 `.cache/` 的磁碟快取，不會再扣額度；要強制重新呼叫，刪掉 `.cache/` 即可。
- 免費方案的速率限制（每分鐘請求數、每分鐘 token 數、每日 token 數）由 `common/llm.py` 自動節流與重試；每日額度用盡時丟出 `QuotaExhausted`。
- SRDD 題目來源授權為 CC BY-NC 4.0（非商業研究用途）。
