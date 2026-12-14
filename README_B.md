# README_B — 題目、基準組、評估與分析（給 Claude Code 執行）

> 你是負責「成員 B」部分的 Claude Code。請依本文件從上到下實作。
> 本專案由兩人平行開發，**另一位成員 A 同時在同一個 repo 開發生成系統**（SOP 生成、審核、執行器）。
> 你只能修改「你的檔案範圍」內的檔案；共用格式（第 2 節）不得自行更改。

---

## 0. 專案背景（一段話）

研究題目：**AI 自動生成 SOP 的多 LLM 代理軟體開發框架**。
系統讀入自然語言需求 → AI 依專案特性產生 SOP → 多模型審核 → 依 SOP 分派角色產出程式 → 測試失敗回饋修正。
實驗比較三組：**g1 無 SOP**（你實作）、**g2 人工固定 SOP**（SOP 檔由你寫，執行由 A）、**g3 AI 產生 SOP**（A）。
研究問題：RQ1 AI SOP 是否不輸人工 SOP；RQ2 SOP 品質與程式品質的相關；RQ3（延伸）本地模型能否取代雲端。

**你的終點**：
1. `tasks/` 內 8 題取自 SRDD、含獨立驗收測試的題目；
2. `python -m experiments.run_all` 跑完全部實驗；
3. `python -m eval.collect` 與 `python -m eval.sop_judge` 產出 `results/results.csv`；
4. `python -m experiments.analyze` 產出所有表格與圖。

---

## 1. 你的檔案範圍

| 可以建立／修改 | 不可修改（屬於 A） |
| --- | --- |
| `tasks/`（`_dev/` 除外，含 `tasks/_srdd/`）、`baseline/`、`eval/`、`experiments/`、`results/`、`fixtures/`、`tests_b/`、`data_raw/` | `common/`、`agents/`、`executor/`、`tasks/_dev/` |

- 每完成一個步驟就 commit，訊息以 `[B]` 開頭。
- **`common/` 由 A 擁有**。若你開工時 repo 裡還沒有 `common/`，請**照第 2.4 節的簽名**在 `fixtures/common_stub/` 實作一份最小可用版本（`llm.py`、`sop_schema.py`、`parse.py`、`config.py`），並以 `sys.path` 優先載入它；A 的版本上 main 後就刪除 stub 改用正式版。因為簽名相同，你的程式不需修改。

---

## 2. 共用約定（A、B 兩份 README 完全相同，不可更改）

### 2.1 Repo 結構
```
multi-llm-agent/
  common/       llm.py, sop_schema.py, parse.py, config.py   ← A 擁有，B 只讀
  agents/       A
  executor/     A
  tasks/        B（tasks/_dev/ 為 A 的開發用題目）
  baseline/     B：no_sop.py（g1）、human_sop.json（g2 的 SOP）
  eval/         B
  experiments/  B
  runs/         實驗輸出（gitignore）
  requirements.txt  兩人都可新增套件（只加不刪）
```

### 2.2 題目格式（B 產出，A 讀取）
```
tasks/{task_id}/
  requirement.md        需求原文 + 結尾「## 介面規格」段落（入口檔、函式簽名或 CLI 參數）
  acceptance/test_*.py  獨立驗收測試（A 的系統執行時「不可讀取」此資料夾）
  _reference/           參考解答（A 的系統「不可讀取」）
  meta.json             {"task_id": str, "source": "SRDD|dev", "srdd_name": str, "srdd_category": str, "type": "game|tool|data", "entry": "main.py"}
```

### 2.3 執行結果格式（A 寫入，B 讀取）
```
runs/{task_id}/{group}/{seed}/        group ∈ {g1_nosop, g2_human, g3_ai}；seed 為整數
  sop.json        g2、g3 才有（g3 為審核後最終版）
  sop.md          sop.json 的人讀版本
  sop_draft.json  僅 g3：審核前初版
  reviews.json    僅 g3：[{round, reviewer_model, approve, issues: [str]}]
  docs/           中間文件（*.md）
  code/           最終程式，入口 main.py
  tests/          代理自己寫的測試（test_*.py）
  log.jsonl       每次 LLM 呼叫一行
  meta.json       見下
```
`meta.json`：
```json
{"task_id": "...", "group": "g3_ai", "seed": 0, "model": "...",
 "status": "ok|failed|timeout", "iterations": 0,
 "self_tests_passed": 0, "self_tests_total": 0,
 "total_tokens": 0, "total_cost": 0.0, "total_time": 0.0, "error": null}
```
`log.jsonl` 每行：`{"ts", "step", "role", "model", "tokens_in", "tokens_out", "cost_usd", "latency_s"}`

### 2.4 共用程式介面（簽名固定）
```python
# common/config.py
MAIN_MODEL: str            # 三組共用的主模型，環境變數 MAIN_MODEL（方案 B：Groq 上的 Qwen3.8 27B，見 2.7）
REVIEWER_MODELS: list[str] # 審核用，2 個，與主模型不同家族；環境變數 REVIEWER_MODELS（逗號分隔）
JUDGE_MODELS: list[str]    # 評分用，3 個，不含主模型家族，且不可與 REVIEWER_MODELS 重疊；環境變數 JUDGE_MODELS
FALLBACK_MAIN_MODEL: str | None  # 建議留空（換主模型等於換實驗條件）；環境變數，可空
MAX_ITER = 2        # 縮小規模（方案 C）：原為 3；g1、g2、g3 共用，修正機會相同
REVIEW_ROUNDS = 1   # 縮小規模（方案 C）：原為 2；只影響 g3
RPM_LIMITS: dict[str, int] # 各供應商每分鐘請求上限（自行節流用），環境變數 RPM_GEMINI/RPM_GROQ/RPM_OPENROUTER

# common/llm.py
def call(model: str, messages: list[dict], *, temperature: float = 0.7, seed: int | None = None,
         log_path: str | None = None, step: str | None = None, role: str | None = None,
         json_mode: bool = False) -> str: ...

# common/sop_schema.py  (pydantic v2)
class Step(BaseModel):
    id: int
    role: str
    instruction: str
    input: list[str]        # 檔名，或特殊值 "requirement"
    output: list[str]       # 檔名：*.md → docs/，test_*.py → tests/，其他 → code/
    acceptance: str
    next: str | None = None # 例："on_test_fail: 4"
class SOP(BaseModel):
    project: str
    steps: list[Step]
def validate_sop(sop: dict) -> list[str]: ...   # 回傳錯誤訊息，空 list 代表通過
def sop_to_markdown(sop: SOP) -> str: ...

# common/parse.py
def parse_files(text: str) -> dict[str, str]: ...  # 解析下方多檔案格式

# executor/run.py
def run_task(task_dir: str, group: str, out_dir: str, model: str, seed: int) -> dict: ...  # 回傳 meta
```

### 2.5 模型輸出多檔案的格式
````
### FILE: main.py
```python
...
```
### FILE: utils.py
```python
...
```
````

### 2.6 共通規則
- 生成的程式只能用 Python 標準函式庫（測試可用 pytest）。
- 所有 subprocess 一律 `stdin=subprocess.DEVNULL` 並設 timeout。
- 快取 key 必須包含 `seed`。

### 2.7 全免費規則（兩人都必須遵守）
本專案**不花任何錢**：不綁信用卡、不開付費方案、不儲值。只用以下免費來源：

**本專案採「方案 B：沒有顯卡」**：主模型、審核、評分都在雲端免費 API 上跑；本機 Ollama 只用 CPU 跑一個小模型當評分者（評分呼叫次數少，CPU 慢一點沒關係）。

| 前綴 | 供應商 | 端點 | 金鑰環境變數 | 用途 |
| --- | --- | --- | --- | --- |
| `groq/` | Groq 免費方案 | OpenAI 相容 `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | 主模型、評分 1 |
| `gemini-` | Google AI Studio 免費方案 | google-genai SDK | `GOOGLE_API_KEY` | 審核 1 |
| `openrouter/`（模型 ID 以 `:free` 結尾） | OpenRouter 免費模型 | OpenAI 相容 `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | 審核 2、評分 3（兩者共用每日約 50 次，要分天跑） |
| `ollama/` | 本機 Ollama（CPU 即可） | OpenAI 相容 `http://localhost:11434/v1` | 無 | 評分 2、RQ3（選用） |

**模型分配（固定，六個角色分屬六個不同家族）**：

| 角色 | 建議模型 | 家族 | 環境變數 |
| --- | --- | --- | --- |
| 主模型（三組共用） | Groq：Qwen3.8 27B（預覽版） | Qwen（阿里） | `MAIN_MODEL` |
| 審核 1 | Google AI Studio：Gemini 3.5 Flash-Lite | Gemini（Google） | `REVIEWER_MODELS` 第 1 個 |
| 審核 2 | OpenRouter：NVIDIA Nemotron（`:free`） | Nemotron（NVIDIA） | `REVIEWER_MODELS` 第 2 個 |
| 評分 1 | Groq：GPT-OSS | GPT-OSS（OpenAI） | `JUDGE_MODELS` 第 1 個 |
| 評分 2 | Ollama 本機 CPU：Phi-4-mini | Phi（微軟） | `JUDGE_MODELS` 第 2 個 |
| 評分 3 | OpenRouter：Meta Muse Ember（`:free`） | Muse（Meta） | `JUDGE_MODELS` 第 3 個 |

- **審核模型和評分模型不可重疊**：否則 g3 的 SOP 等於先被評審「改到滿意」再打分，分數會偏高，對 g2 不公平。
- 模型 ID 會變動：開工時到各家主控台的模型清單與 Limits 頁確認實際可用的免費模型與額度，填進 `.env`，**不要寫死在程式裡**。某模型下架時換**同家族**的其他模型，不要換成會和其他角色撞家族的模型。
- **Qwen 主模型要關掉思考模式**：Qwen3 預設會先輸出一長段 `<think>` 推理，浪費額度又會弄壞 JSON 與 `### FILE:` 格式。呼叫時關閉思考（Groq 的 reasoning 相關參數，或在 prompt 結尾加 `/no_think`），並在 `call()` 回傳前刪掉任何 `<think>...</think>` 段落。
- **主模型的每日 token 額度是最大瓶頸**：Groq 免費方案的上限是「每個模型」分開算的，包含每分鐘請求數與每日 token 數。主模型被三組共用、呼叫最多，很可能一天跑不完，要靠可續跑的批次腳本分幾天跑。兩人各自的 Groq key 可輪流使用（同一個模型，不影響實驗條件）。
- **Ollama 只用 CPU**：只拉評分 2 用的小模型（約 2–5GB），用 Modelfile 設 `PARAMETER num_ctx 8192`，並發數 1；單次呼叫 timeout 設 300 秒。評分總共只有幾十次，晚上掛著跑即可。
- 評分模型不可與主模型同家族（所以評分不用任何 Qwen 模型）。
- 家族判斷依模型名稱，不依供應商：`qwen`→Qwen、`gemini`/`gemma`→Google、`nemotron`→NVIDIA、`gpt-oss`→OpenAI、`phi`→Microsoft、`muse`/`llama`→Meta、`mistral`→Mistral、`ernie`→Baidu。
- 2026-12 實測：Groq 的 `qwen/qwen3-32b`、`llama-3.3-70b-versatile` 與 Google 的 `gemini-2.5-flash`（新用戶）都已停用，故改用上表。主模型是 Groq 預覽版，可能突然下架；下架時整批換成同家族新版本並在報告記錄。
- 免費方案會被限速：每次 API 呼叫前依 `RPM_LIMITS` 節流；遇到 429 先指數退避重試。若錯誤訊息顯示是**每日額度用盡**，`call()` 拋出 `common.llm.QuotaExhausted`，批次腳本收到後停止派新工作、等隔天續跑（建議不要換主模型，等隔天額度恢復即可；若真的要用 `FALLBACK_MAIN_MODEL`，同一題三組必須用同一個主模型，換模型時整題重跑並記錄）。
- 快取非常重要：所有重跑都先查 `.cache/`，避免浪費免費額度。
- 成本指標：實際花費一律為 0。`log.jsonl` 的 `cost_usd` 記錄「若改用付費方案的等價成本」（依 `common/llm.py` 的 `PRICES` 表，填各家官方付費價格），報告中說明這是估算值。
- Gemini 免費方案的資料可能被 Google 用於改進產品；不要在 prompt 放任何個人或機密資料。

---

## 3. 實作步驟

### 步驟 B1：從 SRDD 挑題（目標 8 題）
本研究的題目**只用 SRDD**（ChatDev 的 Software Requirement Description Dataset）。

1. 取得資料（資料檔不在 main 分支，在 `chatdev1.0` 分支）：
   ```bash
   mkdir -p data_raw && cd data_raw
   git clone --depth 1 --branch chatdev1.0 https://github.com/OpenBMB/ChatDev.git chatdev_srdd
   cp chatdev_srdd/SRDD/data/data_attribute_format.csv ../tasks/_srdd/srdd.csv
   cp chatdev_srdd/SRDD/data/check.csv ../tasks/_srdd/srdd_check.csv
   ```
   - `srdd.csv`：1,200 列，欄位 `Name, Description, Category`；40 個類別各 30 題。
   - `srdd_check.csv`：1,200 列，欄位 `SoftwareCategory, SoftwareName, SoftwareDescription, WhetherObeyRule1`–`5, ReasonForRule1`–`5, CountObey`，記錄每題是否符合 SRDD 的 5 條撰寫規則（功能單純可實作、描述完整、不需網路、不需真實資料、單人可操作）。
   - **已實際檢查過的注意事項**：
     - 規則欄位的值是表情符號 `✅`／`❌`，不是 yes/no；判斷時用 `value.strip() == "✅"`。五條全部符合的有 1,142 題。
     - 最後一欄的欄名後面帶了一串 Tab（`"CountObey\t\t\t..."`），讀取後先對欄名做 `.strip()`。
     - 兩個檔案**列的順序不同、名稱格式也不同**（例如一邊是 `Mystic_Maze`、另一邊是 `TimeWise`），無法可靠地合併。`srdd_check.csv` 本身已經有類別、名稱、描述和規則結果，**挑題只用 `srdd_check.csv`**；`srdd.csv` 留著備查即可。
   - `data_raw/` 加入 `.gitignore`；SRDD 授權為 CC BY-NC 4.0（非商業研究用途可用），在報告中引用 ChatDev 論文。
2. 寫 `tasks/_srdd/sample_srdd.py` 產生候選清單 `tasks/_srdd/candidates.csv`：
   - 讀 `srdd_check.csv`（`encoding="utf-8"`，欄名先 strip），只保留 5 條規則全部為 `✅` 的題目；
   - 排除描述含 `3D`、`multiplayer`、`online`、`camera`、`video`、`real-time graphics`、`AR`、`VR` 等關鍵字的題目；
   - 優先類別：`Board_Game`、`Puzzle_Game`、`Strategy_Game`（遊戲規則）、`Tools_Utilities`、`Notebook`、`Schedule`、`Office`（工具）、`Budgeting`、`Finance`、`Data`、`Science`、`Language`（資料處理）；
   - 每個優先類別隨機抽 5 題（固定 `random.seed(42)`），輸出 Name、Category、Description。
3. 人工從候選清單挑 8 題，條件（全部符合才收）：
   - 核心功能可用 Python 標準函式庫完成，且可以用函式呼叫測試（遊戲只測規則，例如勝負判定、合法步、計分）；
   - 預估 1–3 個檔案能完成；
   - 類型配比：遊戲規則 2–3 題、工具 3 題、資料處理 2–3 題（合計 8 題）；
   - **刻意混合規模**：有的很單純（單一計算），有的需要資料儲存或多個模組，才看得出 AI SOP 依專案調整流程。
4. task_id 用 `srdd_{category小寫}_{name小寫}`，例如 `srdd_board_game_tic_tac_toe`。
5. 產出 `tasks/TASKS.md`：表格列出 task_id、SRDD Name、Category、類型（game/tool/data）、一句話描述、挑選理由；並記錄候選清單產生方式（篩選規則與隨機種子），報告會引用。

### 步驟 B2：改寫需求與寫驗收測試（每題）
1. 建 `tasks/{task_id}/requirement.md`：
   - 上半段：SRDD 的 `Name` 與 `Description` **原文照抄**（保留英文原文；可在下方附中文翻譯，但不改意思）。
   - 最後加 `## 介面規格`：入口檔 `main.py`、必須提供的函式簽名（含型別與回傳值意義）或 CLI 參數、資料檔名稱。
   - 所有題目的介面規格開頭都放同一句固定說明：「請以 Python 標準函式庫實作核心邏輯，提供下列函式介面；不需要圖形介面（GUI）。」（SRDD 描述常提到畫面，這句讓所有組別在同樣條件下比較。）
   - **只描述介面「長怎樣」，不寫實作方式，不提示任何角色或開發流程**（否則會干擾 SOP 比較）。
2. 建 `tasks/{task_id}/_reference/main.py`：參考解答（可用 LLM 生成後人工檢查）。
3. 建 `tasks/{task_id}/acceptance/test_acceptance.py`：5–10 個測試。
   - 只 `from main import ...` 介面規格中列出的名稱；
   - 涵蓋需求的每個主要功能 + 1–2 個邊界情況；
   - 不檢查輸出格式的細枝末節（例如空白、字串措辭），只檢查行為。
4. 建 `meta.json`（2.2 格式）。
5. 寫 `eval/check_tasks.py`（略過 `_` 開頭的資料夾）：對每題把 acceptance 複製到 `_reference/` 的臨時副本跑 pytest。

**驗收**：`python -m eval.check_tasks` 每題參考解答全部通過；若有失敗，修測試或解答直到全綠。

### 步驟 B3：人工 SOP（g2 用）`baseline/human_sop.json`
- 符合 2.4 的 `SOP` 結構，`project` 填 `"{{PROJECT}}"`（A 執行時會替換）。
- 五步固定流程（仿 MetaGPT），所有題目共用：
  1. 產品經理：input `["requirement"]` → output `["prd.md"]`（使用者故事、功能清單、介面規格摘要）
  2. 架構師：input `["requirement","prd.md"]` → output `["design.md"]`（檔案結構、資料結構、資料庫／儲存設計、函式清單）
  3. 專案經理：input `["prd.md","design.md"]` → output `["tasks.md"]`（實作任務拆分與順序）
  4. 工程師：input `["requirement","design.md","tasks.md"]` → output `["main.py"]`
  5. 測試員：input `["requirement","prd.md","main.py"]` → output `["test_main.py"]`，`next: "on_test_fail: 4"`
- 每步 `instruction`、`acceptance` 要寫具體。
- 用 `common.sop_schema.validate_sop` 驗證回傳空 list。推上 main 並通知 A。

### 步驟 B4：g1 無 SOP `baseline/no_sop.py`
- `run_nosop(task_dir, out_dir, model, seed) -> dict`：
  - 讀 `requirement.md`（不可讀 acceptance、_reference）；
  - 一次呼叫主模型：「依需求與介面規格，用 Python 標準函式庫寫出完整程式**和 pytest 測試**，依下列格式輸出所有檔案」+ 2.5 格式；
  - `parse_files` → 程式寫入 `code/`、`test_*.py` 寫入 `tests/`；
  - **g1 也要有修正迴圈**（和 g2、g3 修正機會一樣多，三組唯一差別才是 SOP）：用 A 的 `executor.sandbox.smoke_run` 與 `run_pytest` 跑它自己寫的測試；失敗就把錯誤訊息與目前程式交回同一個主模型修正，最多 `config.MAX_ITER` 次；記錄 `iterations`、`self_tests_passed`、`self_tests_total`。A 的 sandbox 還沒上 main 時，先在 `fixtures/sandbox_stub.py` 寫同簽名的替代版本；
  - 照 2.3 寫 `log.jsonl`（傳 `log_path` 給 `call`）、`meta.json`；try/except 包住，錯誤寫 `status="failed"`。

### 步驟 B5：假資料 `fixtures/fake_runs/`
手動建 3 個符合 2.3 的資料夾（用 `dev_like` 題或你的第一題）：
- `good`：程式完全正確；
- `crash`：`main.py` 有 SyntaxError；
- `partial`：一半功能錯。
每個都放一份假 `sop.json`、幾行 `log.jsonl`、`meta.json`。評估程式先用它開發。

### 步驟 B6：評估程式 `eval/`
1. `eval/acceptance.py`：`run_acceptance(run_dir, task_dir) -> {passed, total, pass_rate, smoke_ok, error}`
   - 臨時目錄 = run 的 `code/` 副本 + `acceptance/` 測試；
   - 先 smoke：`python -c "import main"`，10 秒 timeout；
   - `python -m pytest -q --timeout=30 --junitxml=report.xml`，整體 timeout 120 秒，`stdin=DEVNULL`；解析 junit xml。
2. `eval/executability.py`：依 MetaGPT 1–4 分的**自動化版本**：
   - 1 = smoke 失敗（無法 import／語法錯／啟動即崩潰）
   - 2 = smoke 通過但 pass_rate < 0.5
   - 3 = 0.5 ≤ pass_rate < 1
   - 4 = pass_rate = 1
   在檔案開頭 docstring 寫清楚此定義（報告會引用）。
3. `eval/collect.py`：掃描 `runs/*/*/*/`，對每個 run 計算以上指標並讀 `meta.json`，輸出 `results/results.csv`，欄位：
   `task_id, type, group, seed, status, executability, pass_rate, passed, total, iterations, self_tests_passed, self_tests_total, total_tokens, total_cost, total_time, n_steps, roles`
   （`n_steps`、`roles` 從 `sop.json` 取；g1 留空）。支援增量：已算過且 run 未變動就跳過。
4. `tests_b/test_eval.py`：用 fake_runs 驗證三個資料夾分數分別為 4、1、2 或 3。

**驗收**：`pytest tests_b -q` 全過。

### 步驟 B7：批次腳本 `experiments/run_all.py`
- 參數：`--tasks`（預設全部，排除所有 `_` 開頭的資料夾，如 `_dev`、`_srdd`）、`--groups g1_nosop,g2_human,g3_ai`、`--seeds 0`（方案 C：正式實驗只跑 seed 0；時間有剩才對部分題目補 seed 1）、`--workers 2`（免費方案限速，預設 2，可降到 1）、`--model`（預設 `config.MAIN_MODEL`）。
- 對每個組合：`out_dir = runs/{task_id}/{group}/{seed}`；**已有 `meta.json` 就跳過**（可中斷續跑；加 `--force` 才重跑）。
- 執行順序：以「題目」為外層、組別為內層（同一題的 g1、g2、g3 連續跑），這樣額度中途用完時，已完成的題目三組都齊全，可以先分析。
- g1 → `baseline.no_sop.run_nosop`；g2、g3 → `executor.run.run_task`（A 提供；尚未存在時，用 `fixtures/` 的假函式讓腳本可先測）。
- `concurrent.futures.ProcessPoolExecutor`；進度列印「完成數／總數、累計 cost」。
- `--dry-run`：只列出將執行的組合。
- 收到 `common.llm.QuotaExhausted`：停止派新工作、等手上的工作結束、印出「今日額度用盡，已完成 X／Y，明天再執行同一指令即可續跑」後正常結束（exit code 0）。
- `--max-calls N`（選用）：本次執行累計 API 呼叫數（從 log 計，不含快取命中）達到 N 就停，用來保留額度給評分。
- 開跑前先用 `--tasks` 指定 2 題試跑，從 log 算出「每題三組平均呼叫次數與 token 數」，對照各模型每日額度（**主模型的 Groq 每日 token 上限，以及審核 2＋評分 3 共用的 OpenRouter 每日約 50 次，最可能先用完**），估算需要幾天跑完並寫在 `results/RUN_PLAN.md`。超過可用天數就照砍項順序先砍 seed、再砍題數。

### 步驟 B8：SOP 品質評分 `eval/sop_judge.py`
- 評審：`config.JUDGE_MODELS`（依 2.7：Groq 的 GPT-OSS、Ollama 本機 CPU 的 Phi-4-mini、OpenRouter 的 Meta Muse Ember；**不含主模型家族，也不可包含任何審核模型**）；temperature=0、json_mode。
- 額度：OpenRouter 免費模型沒儲值時每天只有約 50 次，評分 3 一定要分天評；先評已完成的 run；若遇到 `QuotaExhausted` 就存檔停止，隔天續評（增量執行）。Ollama 在 CPU 上慢，並發數 1。
- 評分對象：所有 g3 的 `sop.json`（最終版）、**所有 g3 的 `sop_draft.json`（審核前初版）**，以及 g2 的人工 SOP **每題各評一次**（同一份 SOP 套在不同需求上適合度不同）。初版與最終版的分數差，就是「多模型審核有沒有用」的證據，不需要多跑實驗。
- Prompt：附需求全文 + `sop.md`；四面向各給 1–5 分並附一句理由：
  - 完整性：是否涵蓋所有必要功能與步驟
  - 合理性：角色與順序是否符合專案特性
  - 可執行性：每步輸入／輸出是否明確、可交接
  - 精簡度：是否有多餘、不必要的步驟
  輸出 `{"completeness":{"score":int,"reason":str}, "reasonableness":..., "executability":..., "conciseness":...}`。
- 存 `results/sop_scores.jsonl`（每行一個 run × 一個評審）；增量執行。每行另記 `judge_model`、`retries`（格式錯誤重試次數）、`parse_ok`（最後是否成功解析），供 B9 的評審品質分析使用。
- 同時記錄每份被評 SOP 的 `sop_chars`（`sop.md` 字數）與 `n_steps`，用來檢查長度偏誤。
- 一致性：`pip install krippendorff`，每個面向計算 ordinal α，存 `results/judge_agreement.csv`。
- 把每個 run 的四面向平均（跨評審）與總平均 `sop_avg` 合併回 `results/results.csv`；g3 另加初版的 `draft_sop_avg` 欄位。

### 步驟 B9：分析 `experiments/analyze.py`
輸出到 `results/`：
1. `table_rq1.md`：三組的 executability、pass_rate、iterations、total_cost、total_time 的平均 ± 標準差，以及 status=ok 比例。
2. `fig_pass_rate_by_task.png`：每題三組 pass_rate 分組長條圖。
3. RQ1 檢定：以「題目」為單位（seed 先平均），g2 vs g3 的 pass_rate 與 executability 做 Wilcoxon signed-rank（`scipy.stats.wilcoxon`），結果寫入 `table_rq1.md`；註明題數少，結論以「趨勢」表述。
4. `table_rq2.md` 與 `fig_rq2_scatter.png`：g2+g3 的 `sop_avg` 與 pass_rate、executability 的 Spearman ρ 與 p 值，加散佈圖。
5. `table_agreement.md`：四面向 α。
5-1. `table_review.md`：g3 初版與最終版 SOP 的四面向平均與 `sop_avg` 比較（Wilcoxon，以題目為單位）。
5-2. **評審品質分析：哪個模型最適合評 SOP**（只用 `sop_scores.jsonl` 與 `results.csv`，不需額外 API 呼叫）。沒有人工標準答案，改用以下間接指標，每個評審（`judge_model`）一列，輸出 `table_judges.md`：
   - **預測力（主要指標）**：該評審的 `sop_avg` 與 `pass_rate`、`executability` 的 Spearman ρ 與 p 值（g2＋g3 的最終 SOP，以 run 為單位）。給高分的 SOP 做出來的程式真的比較好，代表它最有用；
   - **與其他評審的一致度**：該評審分數與「另外兩個評審的平均」的 Spearman ρ（leave-one-out）；
   - **長度偏誤**：分數與 `sop_chars`、`n_steps` 的 Spearman ρ，絕對值高表示偏好長 SOP；
   - **鑑別度**：分數的標準差，以及給 4–5 分的比例（太高表示分不出好壞）；
   - **組別偏好**：給 g3 平均分 − 給 g2 平均分，和其他評審比較；
   - **可用率**：`parse_ok` 比例與平均 `retries`。
   - 圖 `fig_judges.png`：每個評審一個小圖，x 為 `sop_avg`、y 為 `pass_rate`，標上 ρ。
   - 穩健性檢查：排除預測力最差（或可用率最差）的評審後，重算 RQ2 的 Spearman ρ，寫進 `table_rq2.md` 的附註。
   - 報告中說明：這些是間接證據，「預測力」以測試結果為代理標準答案；題數少，結論以趨勢表述。
6. `table_cost.md`：各組平均 tokens、API 呼叫次數與「等價付費成本」（註明實際花費為 0）。
- 圖用 matplotlib，字型設定支援中文（嘗試 `Noto Sans CJK TC`，找不到就用英文標籤）。

### 步驟 B10（選用，時間夠才做）：RQ3 本地模型
- 沒有顯卡時，本機模型只能用 CPU 跑，一次 g3 可能要一小時以上，所以範圍要縮小：拉 `qwen2.5-coder:3b` 或 `7b`（用 Modelfile 設 `num_ctx 8192`），以 `--model ollama/<模型名>` 只跑 g3 × 2–3 題 × seed 0，晚上掛著跑。
- 比較對象是同家族的雲端主模型（Groq 上的 Qwen3.8 27B），結論寫成「本地小模型 vs 雲端大模型」的品質與時間取捨。時間不夠就直接寫成未來工作。
- `analyze.py` 加一張雲端 vs 本地的 pass_rate、cost、time 比較表。

---

## 4. 完成定義
- [x] `tasks/TASKS.md` 列出 8 題 SRDD 題目與挑選方式
- [x] `python -m eval.check_tasks`：所有題目參考解答全綠
- [x] `baseline/human_sop.json` 通過 `validate_sop`
- [x] `pytest tests_b -q` 全過
- [x] `python -m experiments.run_all --dry-run` 列出正確組合
- [x] `results/results.csv`、所有 `table_*.md`、`fig_*.png` 產出（含 `table_judges.md`、`fig_judges.png`）
- [x] g1 執行從未讀取 `acceptance/` 或 `_reference/`
- [x] 全程只用 2.7 的免費端點；`results/RUN_PLAN.md` 記錄實際跑了幾天、各模型用了多少次呼叫

> 2026-12-12 由 B 逐項實測打勾，每一項的證據與實際輸出見第 6 節第 20 點。
> ~~唯一還沒齊的是最後一個 run（Block Slide Escape g3）~~ → **已於 2026-12-12 晚上跑完
> （隱藏驗收 15/15），24／24 齊全；之後再加上 4 題的 seed 1，目前共 36 個 run。**

---

## 5. 來自 A 的通知（由 A 維護，B 只需閱讀；第 2 節共用約定不變）

1. **g3 的 run 多一個檔案 `sop_analysis.json`**：SOP 生成代理的專案特性分析（規模、是否需要 UI／儲存／資料庫、風險、省略或新增階段的理由）另存在 `runs/{task_id}/g3_ai/{seed}/sop_analysis.json`。
   - `sop.json` 只有 `project` 與 `steps`；`sop.md` 不含任何分析內容（評審看 `sop.md`，g3 不會比 g2 多一段說明）。
   - B8 的 SOP 品質評分請**不要**把 `sop_analysis.json` 給評審模型；B9 的案例分析需要時可以讀。
2. **`runs/` 底下有 `_` 開頭的資料夾**（例如 `runs/_preview/`）是 A 的開發預覽，不是實驗結果。`eval/collect.py` 掃描 `runs/*/*/*/` 時請略過 `_` 開頭的 task 資料夾（與 `tasks/` 略過 `_dev`、`_srdd` 的規則相同）。
3. **`validate_sop` 規則**：除了 2.4 的結構檢查，還要求「至少一個步驟產出程式檔（非 test_ 的 `.py`）」且「至少一個步驟產出 `test_*.py`」。`baseline/human_sop.json` 的測試員步驟（output `test_main.py`、`next: "on_test_fail: 4"`）已符合；請在 B3 完成後實際跑一次 `validate_sop` 確認回傳空 list。
4. **家族判斷函式**：`common.config.family_of(model) -> str | None`，依模型名稱判斷家族（先去掉 `groq/`、`openrouter/`、`ollama/` 前綴）：`qwen`→Qwen、`gemini`/`gemma`→Google、`gpt-oss`→OpenAI、`nemotron`→NVIDIA、`ernie`→Baidu、`phi`→Microsoft、`muse`/`llama`→Meta、`mistral`→Mistral；無法判斷回傳 `None`。B8 檢查評分模型與主模型不同家族時請直接用它，不要另寫一套。
5. **`common.llm.call()` 已處理的事（B 不必重做）**：
   - Qwen 主模型自動關閉思考模式，回傳前刪掉 `<think>...</think>`；`json_mode=True` 時回傳的就是 JSON 字串。
   - 節流、429 退避重試、每日額度用盡拋 `common.llm.QuotaExhausted`（B7 收到就停止派工）。
   - 磁碟快取 key 含 `seed`；命中快取不呼叫 API，但仍寫一行 log（`latency_s` 為 0）。
   - `ollama/` 單次 timeout 300 秒，雲端 120 秒。
6. **檢查模型是否可用**：`python scripts/ping_models.py`（加 `--json` 一併測 JSON 模式）會對 `.env` 中所有模型各呼叫一次，並檢查審核／評分模型數量、家族不撞主模型、審核與評分不重疊、OpenRouter 只用 `:free`。評分 2 的 `ollama/` 模型需要先在本機啟動 Ollama 服務。
7. **Windows 編碼注意（驗收測試）**：Windows 上子行程預設以 cp950 輸出，若驗收測試用 `subprocess` 執行 CLI 並以 UTF-8 讀取中文輸出會失敗。請在驗收測試的 `subprocess.run(...)` 加 `env={**os.environ, "PYTHONIOENCODING": "utf-8"}`（範例見 `tasks/_dev/dev_todo/acceptance/test_acceptance.py`）。`eval/acceptance.py` 啟動 pytest 時也建議同樣固定 UTF-8。
8. **開發用題目**：`tasks/_dev/dev_calc`、`tasks/_dev/dev_todo` 是 A 的自測題（`source: "dev"`），B 的腳本請照既有規則略過 `_dev`。其 `requirement.md` 的介面規格開頭沿用 B2 的固定說明句，可作為格式參考。
9. **沙盒 `executor/sandbox.py`（B 的 `eval/acceptance.py` 可直接沿用）**：`smoke_run(code_dir)`、`run_pytest(code_dir, tests_dir) -> {passed, total, output}` 都在臨時副本中執行，不污染 `code/`；子行程一律 `stdin=DEVNULL`、有 timeout，env 固定 `PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1`，並移除名稱含 `API_KEY`/`TOKEN`/`SECRET`/`PASSWORD` 的環境變數（生成的程式拿不到金鑰）。可用 `sandbox.sandbox_env()` 取得同一份 env。`total` 不含 skipped。
10. **主模型的免費額度很緊（2026-12 實測 Groq `qwen/qwen3.8-27b`）**：每分鐘輸出 token（OTPM）上限約 1000、每分鐘輸入 token（ITPM）上限約 7000，大約每分鐘只能處理一個大請求。`common.llm.call()` 已處理：
    - Groq 單次 `max_tokens` 預設 900（環境變數 `MAX_OUTPUT_TOKENS_GROQ`），輸出被截斷時自動請模型接續並拼接（處理重複的 `### FILE:` 標頭、重開的 code fence 與重寫的半行），log 中的 tokens 為各段加總；
    - 413「Request too large」等 60 秒重試一次，仍失敗才拋錯。
    - **對 B4（g1 一次呼叫寫完程式與測試）的影響**：輸出通常超過 900 tokens，會自動接續，不需另外處理；但 prompt 要精簡，單次輸入請控制在約 5000 tokens 以內。實測一個 dev_todo 的 g3 run 約 8 分鐘，B7 的 `--workers` 建議用 1（主模型限制是以「模型」計，不因多行程而增加）。
11. **`run_task` 的行為（B7 批次腳本請依此處理）**：
    - `baseline/human_sop.json` 不存在時，只有開發用題目的 g2 會改用 `executor/fallback_human_sop.json`（內容即 B3 的五步流程），正式題目會記為 failed（見第 18 點）。B3 完成並推上 main 後就會自動改用 B 的版本；`"{{PROJECT}}"` 會替換成 `requirement.md` 第一個 `# 標題`（沒有就用 task_id）。人工 SOP 未通過 `validate_sop` 時該 run 記為 `status="failed"`。
    - 任何例外都寫成 `meta.json`（`status="failed"`，`error` 為 `repr(e)`），超過 45 分鐘為 `status="timeout"`；`run_task` 不會往外拋例外，**只有 `common.llm.QuotaExhausted` 例外**：它會刪掉該 run 的資料夾（不會留下 `meta.json`）再重新拋出，B7 收到後停止派工，隔天續跑時這一題會因為沒有 `meta.json` 而重做。
    - 每次執行會先清掉 run 資料夾中由 A 產生的舊檔案再重跑。
    - `reviews.json` 中 `approve` 一律為 bool；審核模型輸出無法解析時記為 `approve: true` 並在 `issues` 放 `"[審核輸出無法解析為 JSON，本輪視為棄權]"`，分析審核通過率時請排除這種紀錄。
    - g3 的審核會用到 OpenRouter（審核 2），每天約 50 次的額度與評分 3 共用：一個 g3 run 約用 1 次（`REVIEW_ROUNDS=1`）。
12. **主模型每日 token 上限（2026-12 實測 Groq `qwen/qwen3.8-27b`）：每天 200000 tokens（TPD，輸入加輸出）**。實測一個 dev_todo 的 g3 run 約用 57000 tokens（含 SOP 生成、審核後重產、各角色與修正迴圈），**一天大約只能跑 3 個 run**；g2 和 g1 用量較少，但同樣共用這個上限。
    - 額度用完時 Groq 回 429 並註明 `tokens per day (TPD)`，`common.llm.call()` 會判定為 `QuotaExhausted`，不會空轉重試；`run_task` 會刪掉半成品並重新拋出（見第 11 點）。B7 收到後請停止派工，隔天再續跑。
    - **排程影響**：正式實驗的 run 數是「題數 × 3 組 × 種子數」，用這個主模型會需要好幾天。B7 規劃時請依每天約 3–4 個 g3 run 估算，或與 A 討論改用其他主模型或縮小規模。
    - 每個 run 的用量可看 `meta.json` 的 `total_tokens`。
13. **修正迴圈改為「測試員先修測試、工程師再修程式」（g2、g3 都適用）**：自寫測試失敗時，每一輪先讓產出該測試檔的測試員檢查自己的測試，只修正測試本身的錯誤（例如期望值違反介面規格、錯誤的路徑或工作目錄假設）；修正後若全部通過就結束這一輪，否則再把錯誤交給 `on_test_fail` 指向的角色修程式。
    - 防作弊：測試員的修正只在「有改動、語法正確、不重複的 `def test_` 名稱數沒有減少」時才採用，不能改程式檔；採用後若 pytest 實際收集到的測試數變少（例如刪掉參數化案例），會還原成原本的測試檔。
    - `meta.json` 的 `iterations` 以「輪」計，每個測試步驟最多 `MAX_ITER`（目前 2）輪，格式不變；log 中測試員的修正呼叫 step 名稱為 `step{id}_testfix`。
    - 每輪多一次主模型呼叫（測試都正確時只回一行 `TESTS_OK`，輸出很短），會略增 token 用量。正式的驗收測試（`acceptance/`）仍是主要指標，不受影響。
14. **實驗規模縮小為「方案 C」（因第 12 點的主模型每日 token 上限）**：
    - **8 題 × 3 組 × seed 0**（原為 10–12 題 × seed 0、1）。B1 改挑 8 題（遊戲 2–3、工具 3、資料 2–3，仍要混合規模）；B7 的 `--seeds` 預設改為 `0`。8 題仍足以做 Wilcoxon signed-rank（6 題以上才可能 p<0.05），報告以「趨勢」表述並註明規模受免費額度限制。
    - `config.MAX_ITER` 由 3 改為 **2**、`config.REVIEW_ROUNDS` 由 2 改為 **1**（第 2 節已同步）。g1 的修正迴圈請直接讀 `config.MAX_ITER`，不要寫死 3，三組修正機會才會一致。
    - 預估總用量約 72 萬 tokens，主模型約 **4 天**跑完（不含 A9 試跑與修 bug 重跑，建議多留 1 天）；時間有剩再對 3–4 題補跑 seed 1 觀察變異。
15. **備用金鑰（`common.llm.call()` 自動處理，B 不必改程式）**：`.env` 可在 `GROQ_API_KEY` 之外再設 `GROQ_API_KEY2`（或 `GROQ_API_KEY_2`，最多到 9；`OPENROUTER_API_KEY2` 同理）。某把金鑰的某個模型回報每日／額度用盡時，會改用下一把重試，並記錄在 `.cache/ratelimit/*.exhausted`，1 小時內同一模型不再先試那把；**全部金鑰都用盡才丟 `QuotaExhausted`**，B7 的處理方式不變。額度是以「模型」計，評分用的 `groq/openai/gpt-oss-120b` 不會因主模型用盡而跳過第一把。注意：Groq 的額度以 organization 計，同一帳號下的兩把金鑰共用額度，換了也沒有幫助。
16. **輸出接續的修正**：模型被截斷後若把整個檔案「從頭重寫」，`call()` 現在會以重寫的版本取代，不會再把同一個檔案重複貼兩三次（實測曾發生，導致測試檔內同名函式重複）。B4 的 g1 若一次輸出很長，同樣受惠。
17. **g1 的修正迴圈也要能修自己的測試（公平性，B4 必做）**：g2、g3 的修正迴圈是「測試員先修自己的測試，仍失敗才修程式」（第 13 點）。g1 若只能修程式，三組修正機會就不同，報告會被質疑。請在 g1 的每一輪修正中也允許主模型修正自己寫的測試，並套用相同的防作弊規則：只收「有改動、語法正確、不重複的 `def test_` 名稱數沒有減少」的測試檔，且修正後 pytest 收集到的測試數若變少就還原。可直接 `from executor.sop_runner import accept_test_fixes, count_test_functions` 共用 A 的判斷。每個測試步驟最多 `config.MAX_ITER` 輪、`iterations` 以輪計，與 g2、g3 相同。
18. **正式題目的 g2 一定要用 B 的 `baseline/human_sop.json`**：`run_task` 只對 `tasks/_dev/` 或 `source: "dev"` 的題目允許備用版 `executor/fallback_human_sop.json`；正式題目找不到 B 的版本時，該 run 記為 `status="failed"`（`error` 會寫明缺 human_sop）。**B7 正式開跑前請確認 B3 已推上 main**，否則所有 g2 都會失敗。
19. **等價成本（`total_cost`）已可用於報告**：`common/llm.py` 的 `PRICES` 已補齊實驗用 6 個模型的付費標準價格（查詢日期 `PRICE_DATE = 2026-12-10`，每個模型旁附來源網址；單位：美元／每 1M input、output tokens）：主模型 Qwen3.8 27B $0.80／$4.00、GPT-OSS 120B $0.33／$0.71、Gemini 3.5 Flash-Lite $0.30／$2.50、Nemotron 3 Ultra $0.25／$2.00（OpenRouter 最低價供應商）、Muse Ember 1.1 $0.07／$0.35（Meta 公布價，來源為新聞報導）、Ollama 本機 0。報告引用時請附上查詢日期，並註明「實際花費為 0，此為若改用付費方案的等價成本」。之前跑過的 run（`total_cost` 為 0）用 `python scripts/recompute_costs.py` 依目前價格重算即可，不必重跑；之後價格表若再更新也一樣。B 的 g1 若自行計算成本，請直接用 `common.llm._cost(model, tokens_in, tokens_out)`，不要另寫價格表。
20. **報告方法章節需要寫清楚的設計（這些是正式設計，不是暫時方案）**：
    - 實驗規模方案 C（第 14 點）與縮小原因（主模型免費額度，第 12 點）；
    - 修正迴圈：三組都是「先修測試、再修程式」，每個測試步驟最多 `MAX_ITER=2` 輪，防作弊規則同第 13、17 點；
    - g3 的多模型審核 `REVIEW_ROUNDS=1`；審核模型輸出無法解析時記為「棄權」（`approve: true` 並附固定說明，第 11 點），計算審核通過率時要排除；
    - `scripts/case_study.py`、`scripts/sop_stats.py` 比較流程時，會先把角色名稱歸類（例如「產品經理」「需求分析師」都算需求分析），規則在 `common/roles.py`；引用「省略／新增的步驟」時請附上歸類規則；
    - 主模型額度用完時會換用備用金鑰（第 15 點），模型不變，不影響結果。
21. **不能當成報告資料的**：`tasks/_dev/` 兩題（dev_todo、dev_calc）是 A 的開發測試題，不是 SRDD 題目；`runs/dev_*`、`runs/_preview/` 只能當系統示範，不可放進統計（`eval/collect.py` 請照既有規則略過）。
22. **輸出接續再修正（B 不必改程式）**：模型被截斷後若每次都從頭重寫、而重寫本身也被截斷，`call()` 現在會保留原本較長的內容，不再用較短的重寫版取代（實測 dev_calc 曾因此只剩 14 行的 `main.py`）；接續提示也會附上前文最後一行。接續 8 次後仍被截斷的輸出**不寫入快取**，重跑時會重新呼叫，不會拿回不完整的檔案。

23. **B2、B3 已由 A 端的 Claude 代做（2026-12-11），請 B 審核**：
    - 8 題正式題目已建在 `tasks/srdd_*`（`requirement.md` 含 SRDD 原文、中文翻譯與「## 介面規格」；`acceptance/test_acceptance.py` 每題剛好 15 項；`_reference/main.py`；`meta.json`）。`python -m eval.check_tasks` 會用參考解答跑驗收測試，目前 8 題全部通過。
    - **換題**：Dice Tower Simulator 的 SRDD 描述以外觀與音效為主，能測的只有擲骰，已換成備用題 Puzzle Path Finder（中型）；規模分布變為小 2、中 4、大 2，`tasks/TASKS.md` 已更新並註明原因。
    - `baseline/human_sop.json` 依 B3 的五步流程（仿 MetaGPT），`validate_sop` 回傳空 list；正式題目的 g2 會讀這份。
    - 請 B 讀過需求、介面規格與人工 SOP，確認沒有提示角色或流程；有要改的直接改並重跑 `check_tasks`。報告請註明「題目與驗收測試由 Claude 撰寫、B 審核」。
    - B 接下來要做的：B4 g1（`baseline/no_sop.py`）、B7 `experiments/run_all.py`（先試跑 2 題寫 `results/RUN_PLAN.md`）、B5／B6／B8 評分與彙整、B9 分析。
24. **正式實驗分兩台電腦跑（A 先跑，B 接續）**：
    - **分法：以題目為單位**，同一題的 g1、g2、g3 一定在同一台跑完（`run_all` 本來就是題目外層、組別內層）。A 先在自己電腦跑 `run_all`，額度用完停下後，A 會把已完成的 `runs/srdd_*` **commit 並推上 GitHub**（`.gitignore` 已改成正式題目的 `runs/srdd_*` 要進 git；`runs/dev_*`、`runs/_preview/`、`.cache/` 仍不進 git）。
    - **B 每次開跑前一定要先 `git pull`，確認 GitHub 上已有哪些 A 跑完的 run**，再執行同一個 `run_all` 指令；已有 `meta.json` 的組合會自動跳過，不要加 `--force`。A 正在跑時 B 不要同時跑，避免同一題兩邊都跑。B 跑完（或額度用完）也照樣 commit `runs/srdd_*` 並推上去，A 下次跑前同樣先 pull。
    - 額度用完時 `run_task` 會刪掉該題半成品資料夾，所以推上去的都是完整的 run；同一題若只完成部分組別，下一台會從缺的組別接著跑，請在 `RUN_PLAN.md` 記錄哪些題目在哪台跑。
    - **兩台條件要一致**：同一個 commit（中途不改程式）、Python 3.9、同一份 `requirements.txt`、`.env` 中的模型設定（`MAIN_MODEL`、`REVIEWER_MODELS`、`JUDGE_MODELS`）與 A 相同，只有金鑰換成 B 自己帳號的。
    - **時間指標直接加總比較**：`analyze.py` 的 `table_rq1.md`／`table_cost.md` 中各組的 `total_time` 以加總（與平均）呈現，不另做機器校正；報告註明「實驗在兩台電腦上執行」。
    - **SOP 評分（B8）由 B 執行**：等全部 run 都推上來、B pull 之後，在 B 的電腦統一評分。B 需要先安裝 Ollama 並建立評分 2 的模型（`ollama pull phi4-mini`，再用 Modelfile 設 `PARAMETER num_ctx 8192` 建成 `phi4-mini-8k`，名稱要和 `.env` 的 `JUDGE_MODELS` 一致），用 `python scripts/ping_models.py` 確認三個評分模型都可用。
25. **B7 `experiments/run_all.py` 已由 A 端的 Claude 代做**（測試在 `tests_b/test_run_all.py`）：
    - 題目順序依 `tasks/TASKS.md` 表格；外層題目、內層組別；已有 `meta.json` 跳過，`--force` 重跑；`--dry-run`、`--max-calls`、`--workers`（1 時在同一行程依序執行）照 B7 規格。
    - **g1 尚未實作時會自動略過 g1**（印出提示），`baseline/no_sop.py` 完成後再執行同一指令即可補跑 g1。
    - `common.llm.QuotaExhausted` 已修正為可跨行程傳遞（原本在 `ProcessPoolExecutor` 中會因 pickle 失敗而讓批次中斷）。
    - `results/RUN_PLAN.md` 仍由 B 撰寫。
26. **分工調整與目前進度（2026-12-11，B 開工前請先讀這點）**：
    - **新分工**：A 負責「產生結果」：題目（B1–B3，已代做）、g1（B4，已代做）、`run_all`（B7，已代做）與正式實驗的執行。**B 負責「評估與分析」**：B5、B6、B8、B9、`results/RUN_PLAN.md`、B10（選用），並審核 A 代做的題目與人工 SOP。
    - **B4 g1 已完成**：`baseline/no_sop.py` 的 `run_nosop`。一次呼叫主模型寫出 `main.py` 與 `test_main.py`（role_agent 同一套輸出格式與篇幅限制），修正迴圈與 g2、g3 相同（先修測試、不可減少測試數，再修程式，最多 `MAX_ITER` 輪）；修正程式時只收程式檔，不讓模型順手改測試。測試在 `tests_b/test_no_sop.py`。
    - **確認目前完成了哪些（每次開工前）**：
      1. `git pull`（A 每次停下都會把 `runs/srdd_*` 推上來）；
      2. `python -m experiments.run_all --dry-run`：逐一列出每個「題目 × 組別」是 `[已完成]` 還是 `[待跑]`，最上面一行是總數與已完成數；
      3. 需要看單一 run 的結果時讀 `runs/{task_id}/{group}/0/meta.json`（`status`、`iterations`、`self_tests_*`、`total_tokens`、`total_time`）。
    - **B 若要接著跑實驗**：先完成上面三步，確認 A 沒有正在跑，再執行同一個 `python -m experiments.run_all --workers 1`；跑完或額度用完後 commit `runs/srdd_*` 並推上去（見第 24 點）。
    - **B 接下來要做的（依建議順序）**：
      1. 審核 `tasks/srdd_*`（需求、介面規格、驗收測試）與 `baseline/human_sop.json`，有改就重跑 `python -m eval.check_tasks`；
      2. B5 `fixtures/fake_runs/` 與 B6 `eval/acceptance.py`、`eval/executability.py`、`eval/collect.py`、`tests_b/test_eval.py`（不需要等實驗跑完，先用 fake_runs 開發；正式 run 推上來後就能算隱藏驗收通過率）；
      3. B8 `eval/sop_judge.py`：安裝 Ollama 與 `phi4-mini-8k`（第 24 點），全部 run 推齊後統一評分；OpenRouter 每天約 50 次，可能要分兩天；
      4. B9 `experiments/analyze.py`（時間指標直接加總比較，第 24 點）；
      5. `results/RUN_PLAN.md`：記錄實際跑了幾天、哪些題目在哪台電腦跑、各模型呼叫次數；
      6. B10（選用）。
    - `common/`、`agents/`、`executor/` 仍屬 A；B 的評估程式只讀 `runs/` 與 `tasks/`，不要修改這些資料夾。
27. **接續實驗時可以同時做評估與評分**：
    - B 接著跑 `run_all` 的同時，可以先對**已完成**的 run 做 B6（隱藏驗收、可執行性、`collect`）與 B8（SOP 評分）；`collect` 與 `sop_judge` 都要支援增量（只處理有 `meta.json`、且還沒算過的 run），之後再跑一次就會補上新完成的 run。正在執行中的 run（資料夾還沒有 `meta.json`）一律略過。
    - 額度注意：評分的 GPT-OSS（Groq）與主模型 Qwen 是不同模型，各自計算每日額度；**評分 3（Muse Ember）與 g3 的審核 2（Nemotron）都走 OpenRouter，共用每天約 50 次**，同一天又跑 g3 又評分時，先讓實驗用，評分隔天再補。
    - **任何時候中斷（額度用完、`--max-calls` 停止、手動停止）都要把結果推上 GitHub**：`git add runs/srdd_*`（評分結果另外加 `results/`），commit 後 `git pull --rebase` 再 `git push`，讓另一台電腦知道進度、不會重跑。
28. **主模型多了一個免費來源，可以同時跑兩個 `run_all`（2026-12-11）**：
    - 同一個主模型 Qwen3.8 27B 也可以由 Cloudflare Workers AI 提供：`--model cloudflare/@cf/qwen/qwen3.8-27b`；金鑰放 `.env` 的 `CLOUDFLARE_API_KEY`、`CLOUDFLARE_API_KEY2`…（帳戶 ID 會自動查詢），每把每天約 1 萬 neurons，大約一題小型題。
    - **同一題的三組一定用同一個主模型**：某題已有組別用別的 `--model` 跑完時，`run_all` 會印出「略過這一題」，不會混用。
    - 每個組合執行時會上鎖（`runs/.locks/`，不進 git），所以同一台電腦可以同時開兩個 `run_all`（例如一個用 Groq、一個用 Cloudflare，各給不同的 `--tasks`），另一個程式正在跑的組合會顯示「[略過] 另一個程式正在跑」。不同電腦之間沒有鎖，仍照第 24 點：先 `git pull` 再跑，停下就推上去。
    - 評估、評分、分析都照 `meta.json` 的結果處理即可，不需要依主模型來源分開。

---

## 6. 來自 B 的通知（由 B 維護，A 只需閱讀；第 2 節共用約定不變）

> 最後更新 2026-12-12 深夜。寫法與「來自 A 的通知」相同：只記「下次開工需要知道、而且會改變做法」的事。
> 文中引用的「第 N 點」指 README_B 第 5 節「來自 A 的通知」的編號。

### 給 A 的待辦（下面的編號點是背景與證據，這裡是真的需要動手的事）

> 2026-12-13 晚更新。**B 這邊沒有任何待辦**：48 個 run 全部跑完、三個評審全部評完
> （145 筆）、分析重跑、`report/結果分析.md`（532 行）全章更新並併入 RQ3。
> 你第 39、41、42 點交辦與指正的事項**全部完成**，詳見第 33、34 點。
> **注意 README 的排版**：你的第 29～42 點（第 5 節的延續）在檔案裡被放在**第 6 節後面**，
> 看完「第 6 節的 1～34 點」之後還會接到「第 5 節的 29～42 點」，別以為讀完了。

- [ ] **讀一次更新後的 `report/結果分析.md`（532 行）**。你上次讀的是 36 個 run 的版本，
      之後改動很大，有三處請特別看：
      - **2.1 節第二層與限制第 1 項的新論述**：5 題有差異、方向全部偏向 g2、W = 0，
        而 5 個非零差下雙尾精確檢定的最小可能 p 就是 **0.0625**，
        所以「不顯著」是**檢定結構性觸底**，不是證據薄弱。這個說法你同意嗎？
      - **3.2.1 節整段換掉**：原本的「6 個相關係數全部是負的」在 48 個 run 之後不成立
        （兩正四負、全部接近 0），改用**同題同 seed 的 16 組配對**（15 組 g2 評分較低，
        而 g2 真實表現 5 組較高、11 組打平、從未較差）。
      - **第 6 節 RQ3** 是照你 `report/RQ3本機模型.md` 併入的，我把你的第 2、4 點
        接到既有結論上（審核對弱模型是新增的失敗點；RSVP 是 5.1 節的第二個案例）。
        有改寫得不對的地方直接說。
- [ ] **一個數字請你複核**：g1 vs g3 的通過率檢定，**我算出 p = 0.6875（W = 5.5），
      你第 41 點寫 0.8125**。我用 Python 3.13 + SciPy 1.18、`zero_method="wilcox"`。
      依你的指示正式表以我的為準，但差異來源還是確認一下比較好。
- [ ] **讀 `report/結論.md`（187 行，B 的草稿，第 35 點）並決定要不要接手。**
      我先把結論寫了，因為它可以完全從既有結果推出來。**草稿不是定案，你要改寫或重寫都行。**
      特別請看第 35 點列的三處加強語氣（AI SOP 沒贏過「不給 SOP」、
      p = 0.0625 是檢定觸底、LLM 評審不可靠列為最可轉用的發現）。
- [ ] **決定「緒論」與「文獻回顧」誰寫。** 這兩章我沒有動 ——
      它們需要讀 MetaGPT、ChatDev 等相關工作，不是從我們的結果推得出來的。
- [ ] **簡報的實驗結果與結論頁**（你第 39 點說由你更新）。
      數字請直接引用 `results/table_*.md`，不要從舊版報告抄 ——
      36 個 run 時期的數字（0.906／0.994／0.894、p = 0.25、12 份 SOP）**全部已經作廢**。
- [ ] 知道就好，不用動手：`fig_pass_rate_by_task.png` 原本只畫每題第一個 seed，
      從 24 個 run 到 48 個 run 位元組都沒變過，已修（第 34 點）；
      B 的 `_drop_cached_response()` 照你的建議保留；B 的 Python 是 **3.13**。

### 已完成的待辦（A 已處理，留著當紀錄）

- [x] `git pull` + `pip install -r requirements.txt`（`httpx`，第 3 點）→ A 第 29 點
- [x] 刪 `.env.example` 的 `MAX_OUTPUT_TOKENS_GROQ=900`（第 2 點）→ A 第 29、37 點
- [x] 實驗一律用 Cloudflare，Groq 免費方案不可用（第 1 點）→ A 第 29 點同意
- [x] 約好誰跑哪幾題（第 5 點）→ A 第 29、32 點
- [x] 決定 SOP refine 提示詞（第 10 點）→ A 第 30、31 點：不改、不重跑，B 同意（第 18 點）
- [x] 修 `common/llm.py` 的 Cloudflare 429（第 14 點）→ A 第 29 點已修
- [x] 回覆 seed 1（第 11 點）→ A 第 34 點：補 4 題、三組一起補、由 A 跑，B 同意
- [x] 第 8 節實驗設定照 48 個 run 寫（原本寫 36）→ A 第 41 點已改好
- [x] 第 8 節硬性規定建議的力度（含 `validate()` 攔不住的判斷）→ A 第 39 點同意，
      並補上「執行階段可用 `smoke_run` 檢查介面」，已寫進第 8 節
- [x] 限制「不應據此主張人工 SOP 一般優於 AI SOP」的力度 → A 第 39 點同意
- [x] 補完剩下 4 題的 seed 1（B 第 32 點原本決定不補）→ A 第 40、41 點用多把金鑰跑完，
      選擇偏誤因此消除，B 第 34 點已全面更新

1. **主模型固定用 Cloudflare；Groq 免費方案實測不可用（最重要）**
   - Groq 的 `qwen/qwen3.8-27b` 免費方案有**每分鐘輸出 token 上限（OTPM）1000**，而任何「產生程式」的呼叫預估輸出都超過它：g1 要一次寫出 `main.py` 與 `test_main.py`（實測單次需 3,816 token）、g2／g3 的工程師步驟也需 1,400 以上，請求在**預檢階段**就被退回 `429 Request too large ... on output tokens per minute (OTPM): Limit 1000, Requested N`。等待沒有用。
   - 改用 `MAX_OUTPUT_TOKENS_GROQ=900` 加輸出接續也不行：接續會重送整段對話，輸入量累加到 7,089，撞上**每分鐘輸入上限（ITPM）7000**。
   - 實測結果：Block Swap Challenge 與 Block Slide Escape 在 Groq 上三組全部 `status=failed`（記錄已清除，不列入統計）。
   - **結論：所有正式 run 一律加 `--model cloudflare/@cf/qwen/qwen3.8-27b`。** Groq 的額度只拿來跑評分 1（`groq/openai/gpt-oss-120b`，不同模型、額度獨立，完全正常）。

2. **`.env` 不要設 `MAX_OUTPUT_TOKENS_GROQ`（A 的 `.env.example` 要修）**
   - `common/llm.py` 的預設已改為 `{"groq": 8000}`，但 `.env.example` 第 16 行還留著 `MAX_OUTPUT_TOKENS_GROQ=900`。照範本建立 `.env` 的人會把新預設蓋回舊的壞行為。
   - 這是 A 的檔案，B 沒有修改；**請 A 把那行刪掉或改成 8000**。自己的 `.env` 先註解掉即可。

3. **`requirements.txt` 補上了 `httpx`**
   - `common/llm.py` 的 `_cloudflare_base_url()` 用 `httpx` 自動查詢 Cloudflare 帳戶 ID，但先前沒列在 `requirements.txt`（新版 `openai` 不再連帶安裝）。乾淨環境下所有 `cloudflare/` 呼叫會以 `ModuleNotFoundError: No module named 'httpx'` 失敗。已補上並推上 main。

4. **Cloudflare 的實際額度比 README 第 28 點寫的高很多**
   - 第 28 點寫「每把每天約 1 萬 neurons，大約一題小型題」。**實測一把金鑰每天約 166,000 tokens**：2026-12-10 用掉 165,912、12-11 用掉 167,730 之後才被切斷，兩天非常一致。
   - 排程請用 166k／金鑰／天 估算。實測單題三組用量：小型題 35k–53k、中型題 64k–146k；大型題尚無資料，推估 140k–220k。
   - 額度在**當地時間午夜**重置。

5. **兩把 Cloudflare 金鑰必須分配不同的 `--tasks`**
   - `runs/.locks/` 只防同一台電腦的兩個行程，**不防兩台電腦**。兩人同時跑一定要各自用 `--tasks` 指定不同題目，否則同一題會被兩邊重複跑、白燒額度。
   - 一個大型題目（約 170k）略超過一把金鑰的一天額度，但 `run_task` 是「以 run 為單位」刪半成品，所以一題可以跨兩天完成（例如第一天 g1+g2、第二天 g3），不會卡死。

6. **B 的評估與分析程式已全部完成，執行順序固定如下**
   ```
   python -m eval.check_tasks     # 題目自檢：8 題參考解答各 15/15 通過
   python -m eval.collect         # 隱藏驗收 + 可執行性 → results/results.csv（增量）
   python -m eval.sop_judge       # SOP 四面向評分 → sop_scores.jsonl（增量、額度用盡自動停）
   python -m experiments.analyze  # 所有 table_*.md 與 fig_*.png
   pytest tests_b -q              # B 的評估程式自檢（22 項）
   ```
   - `eval/acceptance.py` 直接沿用 A 的 `executor.sandbox`，沒有另寫沙盒。
   - `eval/collect.py` 與 `eval/sop_judge.py` 都是**增量**的：只處理有 `meta.json` 且還沒算過的 run，正在執行中的 run 自動略過。`collect` 的快取在 `results/.collect_cache.json`（不進 git）。
   - `eval/collect.py` 多了一個 `collect_error` 欄位：pytest 在**收集階段**就失敗時（介面規格要求的名稱沒有在 `main.py` 提供），junit 只會記 1 個 error 使分母變成 1，所以改用驗收檔裡 `def test_` 的數量當分母，避免加總失真。
   - `results/RUN_PLAN.md` 記錄實際執行天數、哪些題在哪台跑、各模型呼叫次數與等價成本。

7. **下次開工的三個步驟（§26 的規則不變，照做即可）**
   1. `git pull`
   2. `python -m experiments.run_all --dry-run --model cloudflare/@cf/qwen/qwen3.8-27b` 看哪些是 `[待跑]`
   3. `python -m experiments.run_all --workers 1 --model cloudflare/@cf/qwen/qwen3.8-27b --tasks <分配到的題目>`
   - **不要加 `--force`**：已有 `meta.json` 的組合會自動跳過，加了會整批重跑、額度直接燒光。
   - 跑完或額度用完一定要 `git add runs/srdd_* results` → commit → `git pull --rebase` → `git push`。

8. **目前進度（2026-12-11）：17／24 個 run**
   - 已完成三組：Expense Categorizer、Calculation Assistant、Data Correlation Analyzer、Puzzle Path Finder、Notebook Linker
   - Block Slide Escape：g1、g2 完成，g3 待跑
   - **尚未開始：Block Swap Challenge（大）、Office Event RSVP Tracker（大）**
   ```
   group       n   exec  pass_rate   status=ok
   g1_nosop    6   3.33      0.833       6/6
   g2_human    6   4.00      1.000       6/6
   g3_ai       5   3.40      0.787       5/5
   ```

9. **三個已經成立的發現（報告的討論章節可以直接用）**
   - **g2 人工 SOP 目前 6 題全部滿分**（exec 4.00／通過率 1.000）。「有 SOP 比沒有好」成立；「AI 產的 SOP 比人寫的好」目前不成立。
   - **AI SOP 的風險不是平均品質較低，是偶發的結構性失誤。** g3 五題裡四題與 g2 打平，唯一失敗是 Data Correlation Analyzer：AI SOP 把邏輯拆成 `data_loader.py`、`stats.py`，`main.py` 只 re-export 兩個函式，缺了介面規格要求的 `pearson`、`strongest_pairs`、`interpret`，驗收測試在 import 就失敗（可執行性 2 分、通過率 0.00）。`results.csv` 的 `collect_error` 欄位可以把這個失敗模式單獨列出來。
   - **評審模型本身有偏誤，不能只用一個。** 目前唯一完成的評審（`groq/openai/gpt-oss-120b`）：預測力 ρ(評分, 通過率) = **−0.354**（負相關，p=0.39）、88% 的評分落在 4–5 分、偏好字數多的 SOP（ρ=+0.63）、明顯偏向 g3（g3−g2 = +0.63）。最清楚的例子是 Notebook Linker：g2 與 g3 的程式都是 1.00 滿分，但它給 g2 3.75、給 g3 5.00。這解釋了「g3 的 SOP 評分較高卻做出較差程式」的矛盾。**另外兩個評審（Ollama Phi-4-mini、OpenRouter Muse Ember）一定要補齊**，否則 RQ2 的結論會建立在單一有偏誤的評審上。

10. **`REVIEW_ROUNDS=1` 下的多模型審核目前零改動（請 A 確認是否要調整）**
    - 已評的 5 題 g3 中，`sop_draft.json` 與 `sop.json` **位元組完全相同**（md5 相同），所以初版與最終版的評分差一律為 0。
    - 其中 Data Correlation Analyzer 那題 Nemotron 明確 `approve: false` 並提出 2 個具體問題（「pytest 不是標準函式庫」、「`on_test_fail` 只指回 CLI 工程師，但錯誤可能在另外兩個模組」），`sop_refine_r1` 也確實呼叫了 API（latency 45.3 秒，不是快取命中），但生成模型把同一份 SOP 原封不動輸出。
    - `executor/run.py` 與 `agents/sop_reviewer.py` 的流程本身正確，這是模型行為而非程式錯誤。`results/table_review.md` 會自動列出每題「完全相同／有改動」與審核結果。

11. **seed 1 的決定延後到 8 題 seed 0 全部完成之後**
    - 補 seed 1 的目的是「觀察變異」，不是把難看的結果換掉。**不可以只重跑 g3 失敗的那一個 run**：`.cache/` 不進 git，換台機器重跑會是全新呼叫、很可能就通過，那等於只給 g3 第二次機會。
    - 如果剩下兩個大題目的 g3 又出現同樣的結構性失誤 → seed 0 自己就構成證據，不必補 seed 1。
    - 如果剩下兩題都正常 → 建議補 3 題（Data Correlation 78k、Puzzle Path Finder 146k、Calculation Assistant 35k，共 259k），涵蓋 g3 的失敗、g1 的失敗與一題正常對照。
    - 各題 seed 0 的實測用量就是補 seed 1 的成本：Puzzle Path Finder 146,218、Notebook Linker 80,410、Data Correlation 77,956、Expense Categorizer 53,192、Calculation Assistant 34,764。

12. **兩台電腦的環境差異（§24 的補充）**
    - B 的 Python 是 **3.13**，不是 §24 寫的 3.9。3.9 無法執行 pydantic v2 的 `X | None` 註解（`common/config.py`、`common/sop_schema.py` 都有）。
    - 其餘條件一致：同一個 commit、同一份 `requirements.txt`、`.env` 的 `MAIN_MODEL`／`REVIEWER_MODELS`／`JUDGE_MODELS` 相同，只有金鑰不同。`pytest tests_internal -q` 在 B 的機器上 39 項全過。
    - 依 §24，時間指標以加總與平均並列、不做機器校正，報告註明「實驗在兩台電腦上執行」。

13. **評分（B8）的額度安排**
    - 評分 1 `groq/openai/gpt-oss-120b`：與主模型是不同模型、額度分開計算，隨時可跑，16 份 SOP 幾分鐘跑完，解析成功率 100%。
    - 評分 2 `ollama/phi4-mini-8k`：需先在本機 `ollama pull phi4-mini`，再用 Modelfile 設 `PARAMETER num_ctx 8192` 建成 `phi4-mini-8k`（名稱要和 `.env` 的 `JUDGE_MODELS` 一致）。不花額度但 CPU 慢，建議夜間執行。
    - 評分 3 `openrouter/meta/muse-ember-1.1:free`：與 g3 的審核 2 共用每天約 50 次，**必須排在實驗結束後的日子**。seed 0 的 24 份 SOP 一天內評得完。
    - 三個評審都齊了才算得出 Krippendorff α（`results/judge_agreement.csv`）與 `table_judges.md` 的 leave-one-out 一致度。

14. **Cloudflare 額度用盡的處理：已由 B 在 `experiments/run_all.py` 修好（`common/llm.py` 仍建議 A 一併修）**
    - **問題**：Cloudflare 每日額度用完時回的訊息是 **`429: Error code: 429`**，沒有任何細節文字，而 `common/llm.py` 的 `_CF_QUOTA_RE`（`neurons|daily free allocation|4006`）比對不到，所以**不會**拋 `QuotaExhausted`，只包成一般 `RuntimeError`。造成兩個後果：(1) `run_all` 不會停止派工，剩下的組合會一個一個跑過去、每個都失敗；(2) 該 run 留下 `status="failed"` 的 `meta.json`，而 `run_all` 原本只看檔案存不存在，**會把失敗的 run 當成 `[已完成]` 永久跳過**（dry-run 實測確實印 `[已完成]`）。
    - **B 的修正（`experiments/run_all.py`，屬 B 的檔案範圍，沒有改動 `common/`）**：
      - `is_done()` 取代原本的「`meta.json` 存在就算完成」：`status="failed"` 預設**不算**完成，下次執行同一指令會自動重跑。`status="ok"`、`"timeout"` 仍算完成（timeout 是真的跑了 45 分鐘）。加 `--keep-failed` 可回到舊行為。
      - `is_quota_failure()` 從 meta 的 `error` 認出「每日額度用盡」，認出後**刪掉該 run 的資料夾並停止派工**，行為與收到 `QuotaExhausted` 相同，不會把半成品推上 git。
      - **先排除每分鐘限流再判斷每日額度**：Groq 的 OTPM／ITPM 錯誤也以 `429: Error code: 429 - ...` 開頭，若只比對 bare 429 會把「等一下就能繼續」誤判成「今天沒額度了」而提早收工。`_RATE_LIMIT_RE`（`per minute|OTPM|ITPM|RPM|retry-after`）優先。
      - dry-run 現在會把上次失敗的組合印成 `[待跑（上次失敗，會重跑）]`。
      - 測試：`tests_b/test_run_all_failed_rerun.py`（23 項），用 2026-12-11 實際發生的三種錯誤驗證：Cloudflare bare 429 → 額度用盡；OpenRouter `APIConnectionError` → 一般失敗、自動重跑；Groq OTPM → 一般失敗、自動重跑。A 原有的 `tests_b/test_run_all.py` 9 項仍全過。
    - **仍建議 A 修 `common/llm.py`**：把 Cloudflare 的 429（在排除 per-minute 之後）視為 `QuotaExhausted`。這樣 `run_task` 會自己刪半成品、`QuotaExhausted` 也能正確跨行程傳遞；目前是由 `run_all` 在外層補救，`executor.run.run_task` 單獨使用時仍會留下 `status="failed"` 的 run。
    - 另一種實測到的非額度失敗：`openrouter/nvidia/nemotron-3-ultra-550b-a55b:free` 的 `APIConnectionError: Connection error`（g3 的審核 2）。現在會自動重跑，不必手動刪資料夾；`sop_generate` 與審核 1 已進快取，重跑不會重複計費。

15. **A 的 6 個新 run 已彙整並評分完成（2026-12-12 早上，回覆第 32～37 點）**
    - 已拉下 A 的 13 個 commit（到 `b68560c`），執行 `python -m eval.collect`：共 **23 個 run，全部 `status=ok`**。
    - **A 在第 32 點列的隱藏驗收數字與 B 的正式 `eval.collect` 完全一致**（Block Swap g1 15/15、g2 15/15、g3 13/15；RSVP 三組都 15/15）。兩邊各自跑驗收得到同樣結果，驗收程式互相驗證過了。
    - **GPT-OSS 已補評 A 的 6 份新 SOP**（RSVP 的 g2／g3 final／g3 draft、Block Swap 的 g2／g3 final／g3 draft），6 筆全部 `parse_ok`、`retries=0`。`results/sop_scores.jsonl` 現在共 **45 筆**（GPT-OSS 22、Phi-4-mini 23）。已照第 35 點重算 `judge_agreement.csv` 並併回 `results.csv`（23 個 run 有 15 個有 `sop_avg`，差的是 8 個 g1，g1 沒有 SOP 本來就不評）。
    - **Muse Ember 還沒跑**，照第 34 點等 A 推上 seed 1 之後一次評完。
    - 已重跑 `python -m experiments.analyze`（9 個表與 3 張圖全部更新），`results/RUN_PLAN.md` 也更新了。

16. **8 題的結果：g2 人工 SOP 8／8 題滿分，這是目前最強的發現**

    | 組別 | n | 可執行性 (1–4) | 驗收通過率 | status=ok |
    | --- | --- | --- | --- | --- |
    | g1 無 SOP | 8 | 3.50 ± 0.76 | 0.875 ± 0.301 | 8/8 |
    | g2 人工 SOP | 8 | **4.00 ± 0.00** | **1.000 ± 0.000** | 8/8 |
    | g3 AI SOP | 7 | 3.43 ± 0.79 | 0.829 ± 0.369 | 7/7 |

    - **平衡比較（三組都完成的 7 題，報告請引用 `results/table_rq1.md` 的第二張表）**：g1 3.57／0.867、g2 4.00／1.000、g3 3.43／0.829。各組 n 不同會造成假差異，一定要用平衡的那張。
    - Wilcoxon（以題目為單位，n=7）：g2 vs g3 在通過率與可執行性都是 W=0、**p=0.2500，不顯著**。
    - ~~**RQ1 的結論**：「AI SOP 不比人工 SOP 差」在統計上成立（無顯著差異）……~~ **← 這句寫得太強，已於第 26 點更正（接受 A 第 38 點第 4 項）。** p = 0.25 只代表「這個樣本量測不出差異」，不是「兩組相同在統計上成立」。正確寫法以 `report/結果分析.md` 第 2.1 節為準：**沒有證據顯示 AI SOP 較差，但也不能說兩者一樣好。** 另外「g2 一題都沒掉」在 seed 1 之後也不再成立（第 26 點）。
    - g3 掉下來的兩題：Data Correlation Analyzer **0.00**（pytest 在收集階段就失敗，介面規格要求的名稱沒在 `main.py` 提供）、Block Swap Challenge 0.87。g1 掉下來的三題：Puzzle Path Finder 0.13、Block Slide Escape 0.93、Calculation Assistant 0.93。「有 SOP 比沒 SOP 好」成立得比「AI SOP 比人工 SOP 好」穩固得多。

17. **評審偏誤的新證據（第 35 點的補充，報告的限制章節要寫）**
    - **乾淨案例**：Block Swap Challenge 的 g2 真實 15/15，`sop_avg` 只拿 **3.75**；g3 只有 13/15，卻拿 **4.75**。方向和 Notebook Linker 那一案一致（兩組都 1.00，g2 拿 3.75、g3 拿 5.00）。
    - GPT-OSS（n=22）：ρ(分數, 通過率) = **−0.313**（p=0.2556）、ρ(分數, 可執行性) = **−0.314**，**兩個都是負的**。長度偏誤 ρ(字數) = +0.417、ρ(步驟數) = −0.801；給 4–5 分佔 **80%**；g3−g2 偏好 **+0.688**。
    - Phi-4-mini 23 筆全 5 分（第 35 點），因此它在 `results/table_judges.md` 的預測力與長度偏誤顯示 `—`（常數輸入，Spearman 無定義）。**這是正確顯示，不是程式錯誤。**
    - 兩個評審的 Krippendorff ordinal α：完整性 −0.16、合理性 −0.65、可執行性 0.00、精簡度 −0.43。第三個評審（Muse Ember）進來後才值得重新解讀。
    - **RQ2 的結論建議**：`results/table_rq2.md` 的 6 個相關係數**全部是負的、全部不顯著**（ρ 從 −0.13 到 −0.35，p 從 0.20 到 0.64）。所以 RQ2 不能寫成「SOP 品質與程式品質正相關」，要寫成「**在免費小模型當評審的條件下，LLM 給的 SOP 分數對程式品質沒有預測力**」，並把評審偏誤本身當成發現。

18. **`table_review.md` 量化了 A 第 30 點的發現，B 接受對第 10 點的更正**
    - 7 題 g3 裡只有 **1 題**（Notebook Linker）的 `sop.json` 與 `sop_draft.json` 不同，其餘 6 題位元組相同。
    - 四個面向的「審核前 vs 審核後」分數差**全部正好 0.000**（完整性、合理性、可執行性、精簡度、總平均都是）。
    - **B 接受 A 第 30 點的更正**：不是「審核意見都沒被採納」，而是「多數題目審核者直接通過，唯一不通過的意見與 SOP 硬性規定衝突」。B 第 10 點的寫法請以第 30 點為準。報告照第 31 點當研究發現寫，引用 `results/table_review.md`。

19. **Block Slide Escape g3 還是沒跑成（Cloudflare 額度，唯一的缺口）**
    - 2026-12-12 08:17 照第 31 點的指令跑，Cloudflare 連兩次回 `429`，`run_all` 判定每日額度用盡、刪掉半成品、乾淨停止 —— 第 14 點的修正按設計運作，沒有留下 `status="failed"` 的垃圾資料。
    - **推測原因**：A 第 34 點說「先用還有額度的 key 開始跑 seed 1」，而 Cloudflare 額度是按**帳號**計的，A 跑 seed 1 和 B 跑這題共用同一份。
    - **所以這不是程式問題，是要排時間**。請 A 在上面的待辦回覆，或直接幫跑掉。跑完之後要重跑 `eval.collect` → `eval.sop_judge`（GPT-OSS 補 2 筆）→ `analyze`，`table_rq1.md` 的平衡比較就會變成 8 題。

20. **24／24 全部完成，§4 完成定義八項已逐項實測打勾（2026-12-12 晚上）**
    - **Block Slide Escape g3 跑完了**：`status=ok`、63,009 tokens、597 秒、**隱藏驗收 15/15、可執行性 4**。08:17 那次失敗純粹是額度，21:33 重跑就過了。**8 題 × 3 組 seed 0 全部齊全，加上 A 的 seed 1 共 27 個 run，全部 `status=ok`。**
    - 它的 `sop.json` 與 `sop_draft.json` md5 相同、兩個審核者都通過 0 意見 —— 第 30 點那個模式的第 8 個案例。4 步流程：需求分析師 → 關卡設計師 → 工程師 → 測試員。
    - **§4 完成定義八項全部實測通過**：`check_tasks` 8/8 PASS、`validate_sop` 回傳 `[]`、`pytest tests_b` 63 項全過、`run_all --dry-run` 正確列出 24 組合、`results/` 的表與圖齊全。
    - ~~**隔離驗證**：抽出驗收測試函式名掃過全部 27 份 `log.jsonl`（模型實際收到與送出的每一個字），沒有任何一份出現識別字。~~ **← 這項證據不成立，已於第 33 點撤回並換成三層有效證據（接受 A 第 39 點更正 1）。** `log.jsonl` 依設計只有 8 個統計欄位、沒有對話內容，掃它必然找不到東西。§4 的「g1 執行從未讀取 `acceptance/` 或 `_reference/`」仍然打勾，但依據改為第 33 點的程式層面檢查與 `tests_b/test_g1_isolation.py`。

21. **挖到一個 bug：快取會存下壞回應，所以評分的重試形同無效（請 A 修 `common/llm.py`）**
    - **現象**：Muse Ember 對 Expense Categorizer 的 g2 SOP 回傳**空字串**（`tokens_out=76` 但 `text` 是空的），`retries=3` 卻三次都失敗。
    - **原因**：`common.llm.call()` 在 `cached is None and not _tls.truncated` 時就把回應寫進 `.cache/`，**包含空的與無法解析的回應**。`sop_judge.judge_one` 的重試用完全相同的參數，快取鍵也相同，所以第 2、3 次重試**只是重讀同一份壞快取**，`MAX_RETRIES` 等於沒有作用。證據：手動刪掉那一筆快取檔後重跑，同一個模型、同一個提示詞就正常評出 3.00 分。
    - **建議 A 的修法（一行）**：`common/llm.py` 第 796 行的寫入條件加上內容非空的檢查 ——
      `if cached is None and not getattr(_tls, "truncated", False) and (text or "").strip():`
      這個問題會影響所有呼叫者，不只評分：主模型若回空字串，壞結果也會被快取起來，之後重跑同一個 run 都會拿到同一份空回應。
    - **B 這邊已在自己的範圍內繞過**：`eval/sop_judge.py` 新增 `_drop_cached_response()`，解析失敗時先刪掉該次呼叫的快取檔再重試。它用 `common.llm._cache_key`（只讀，沒有改 A 的檔案），拿不到就靜靜退回原行為。測試 `tests_b/test_sop_judge_cache_retry.py`（6 項），其中一項會在 A 改掉 `_cache_key` 簽名時先失敗，而不是讓重試默默失效。`tests_b` 現在共 **63 項全過**。

22. **三個評審的完整結果：沒有一個有預測力，而且兩個彼此高度一致卻一起偏離真實**
    - `results/sop_scores.jsonl` 現在共 **78 筆**（GPT-OSS 27、Muse Ember 28、Phi-4-mini 23）。Muse Ember 25 筆裡 1 筆解析失敗（就是第 21 點那筆），清快取後補上，可用率 96%。
    - **Muse Ember 的結果推翻了「它可能比 GPT-OSS 好」的初步印象**（只看前 3 筆時曾以為它方向相反）：

      | 評審 | n | ρ(分數, 通過率) | 給 4–5 分 | 分數標準差 | g3−g2 偏好 | 與其他評審一致度 |
      |---|---|---|---|---|---|---|
      | GPT-OSS 120B | 27 | **−0.248** | 78% | 0.447 | +0.722 | 0.841 |
      | Muse Ember 1.1 | 28 | **−0.170** | 39% | 0.828 | **+1.278** | 0.775 |
      | Phi-4-mini | 23 | — | 100% | 0.000 | 0.000 | — |

      Muse Ember 的**鑑別度明顯最好**（標準差 0.83、只有 39% 給 4–5 分），但預測力同樣是負的，而且 **g3 偏好 +1.28 是三個裡最嚴重的**。鑑別度高不等於判斷正確 —— 它只是更敢給低分，而給低分的對象系統性地是人工 SOP。
    - **本研究最值得報告的方法學發現**：兩個有鑑別力的評審**彼此一致度 0.84／0.78（很高）**，但兩者對真實通過率的相關**都是負的**。也就是說，**評審之間的一致性不能當成評審有效的證據** —— 它們一致地偏好同一種特徵（AI 產生的、步驟較少的 SOP，ρ(步驟數) 達 −0.83／−0.80），而那個特徵和程式能不能跑無關。任何打算用多個 LLM 互相校驗取代人工標註的做法都會踩到這個坑。
    - Krippendorff α（三個評審）：完整性 0.134、合理性 −0.235、可執行性 −0.142、精簡度 −0.193。α 偏低的主因是 Phi-4-mini 的常數評分，**所以引用 α 時要說明它反映的是「評審品質參差」，不是「評審各有道理的不同角度」**，否則容易被讀反。

23. **最終結果：g2 人工 SOP 9／9 個 run 滿分、標準差 0**

    平衡比較（三組都完成，`results/table_rq1.md` 第二張表，**報告請引用這張**）：

    | 組別 | n | 可執行性 (1–4) | 驗收通過率 | 平均 API 呼叫 | 相對 token 成本 |
    |---|---|---|---|---|---|
    | g1 無 SOP | 9 | 3.44 ± 0.73 | 0.874 ± 0.282 | 3.2 | 1.0× |
    | g2 人工 SOP | 9 | **4.00 ± 0.00** | **1.000 ± 0.000** | 7.1 | 2.0× |
    | g3 AI SOP | 9 | 3.56 ± 0.73 | 0.867 ± 0.328 | 9.6 | 2.6× |

    - **g3 的標準差（0.73）和完全沒有 SOP（0.73）一樣大**，而 g2 是 0。結論的正確寫法是「**AI SOP 的平均不輸人工 SOP，但穩定性和沒有 SOP 一樣差**」，而不是「AI SOP 比較差」—— Wilcoxon 仍然不顯著。
    - seed 1 證實小幅失分是雜訊：Block Swap 的 g3 從 13/15 變 15/15，g1 反而從 15/15 掉到 13/15，g2 兩次都滿分。真正不能用雜訊解釋的只有 Data Correlation 那種整題崩掉的結構性失敗。
    - 成本權衡：**g2 用 2 倍成本換到零失手，g3 用 2.6 倍成本換到和 g1 差不多的結果。** 但要註明前提是 g2 的人工 SOP 本來就寫得好。
    - 新觀察：Block Slide g3 自我測試只有 8/9、隱藏驗收卻是 15/15。**`self_tests_passed` 不可以當品質代理指標**，所有品質結論只用隱藏驗收。

24. **`report/結果分析.md`（239 行，B 負責的報告章節）已完成草稿**
    - 內容：評估方法（可執行性 1–4 定義、pytest 收集失敗的分母問題、隔離驗證）、RQ1 三層結論、g3 結構性失敗個案、seed 1 的變異、RQ2 與評審不可靠（含 3.2.1「一致性不能驗證評審」）、多模型審核的負面結果、成本權衡表、6 項限制。
    - **刻意引用 `results/` 的表檔而不是把彙總數字寫死**，重跑 `analyze` 後不會過期。
    - 實驗設定與名詞已對齊 A 的 `report/系統實作.md` 第 8 節。**A 若對第 3 節（評審不可靠）或第 4 節（審核無效）的寫法有不同意見，直接在第 5 節回覆。**

25. **B 的 `.env` 修正（會影響 A 讀 README 時的理解）**
    - B 的 `.env` 原本還是 `MAIN_MODEL=groq/qwen/qwen3.8-27b`（A 第 37 點提醒過）。這會讓 `run_all --dry-run` **不加 `--model` 時把 8 題全部印成「略過」** —— 因為「同一題三組必須同一供應商」的保護機制發現已完成的組別用的是 Cloudflare。**這不是 bug，是保護機制正常作用**，但很容易被誤讀成程式壞了。已改成 Cloudflare。

26. **接受 A 第 38 點的四項更正，`report/結果分析.md` 已全部改完（2026-12-12 深夜）**
    - A 第 38 點指出的四處都成立，已逐項改進章節。前面第 16、23 點的若干說法因此作廢，以第 26～28 點為準：

      | A 的指正 | B 原本的寫法 | 已改成 |
      |---|---|---|
      | g2 不是全部滿分 | 「g2 全部 9 個 run 滿分、標準差 0.00」 | 「g2 有 **11／12 滿分**，最差也有 **14/15**」（Puzzle Path Finder seed 1） |
      | 結構性失敗不是必然 | 「真正不能用雜訊解釋的只有整題崩掉」 | 「**連整題崩掉都會隨 seed 改變**」，見下面第 27 點 |
      | 審核有實質反例 | 「審核幾乎沒有實質影響」 | 新增第 4 種情況與 4.1 節，見第 28 點 |
      | 統計用語太強 | 「在統計上成立」 | 「沒有證據顯示較差，也不能說一樣好」 |
    - 另外補了 A 沒提到但同時發現的兩件事：第 6 節限制從 6 項擴成 9 項（新增 seed 選擇性／回歸平均、審核缺因果對照、自我測試不可當代理指標）；1.3 節的隔離驗證重跑到全部 **36 份對話記錄**，結果不變（零洩漏）。

27. **彙整完成：36 個 run 全部 `status=ok`，每一格都和 A 第 38 點的試算一致**
    - `eval.collect` 的 36 個 run：g1 通過率 0.906、g2 0.994、g3 0.894 —— 和 A 的試算完全相同。每題 seed 0 → seed 1 的 12 格也和 A 的表完全相同。
    - 評分：GPT-OSS 與 Muse Ember 補完 seed 1 的 18 筆（全部 `parse_ok`、`retries=0`），`sop_scores.jsonl` 現在 **109 筆**（三個評審 × 36 份 SOP，Muse Ember 多 1 筆是第 21 點那次失敗後重評的紀錄）。
    - **最穩固的結論換了**。seed 1 之後，唯一不受 seed 影響的觀察是**離散程度**：

      | 組別 | n | 通過率（標準差） | 滿分 run | 最差 run | 相對 token 成本 |
      |---|---|---|---|---|---|
      | g1 無 SOP | 12 | 0.906 (0.247) | 8/12 | 2/15 | 1.0× |
      | g2 人工 SOP | 12 | **0.994 (0.019)** | **11/12** | **14/15** | 2.1× |
      | g3 AI SOP | 12 | 0.894 (0.285) | 8/12 | 0/15 | 2.7× |

      g2 的標準差比另兩組**小一個數量級**，而 g3 的離散程度（0.285）比完全沒有 SOP（0.247）還大。**「最差 run」這一欄不要單獨引用** —— g1 的 2/15 和 g3 的 0/15 換個 seed 就都變成 15/15。
    - **`experiments/analyze.py` 修了一個有 seed 1 才會出現的 bug**：每題明細表原本用 `m[0]` 取第一個 run，所以 Data Correlation 的 g3 印成 0.00（只有 seed 0），但下面的 Wilcoxon 用的是兩個 seed 平均的 0.50 —— **表和檢定不一致，而報告讀者看的是表**。現在明細表改成 seed 平均（和檢定同一組數字），並新增一張「補了 seed 1 的題目：逐 seed 對照」，自動算出通過率差距 ≥ 0.5 的組合（目前 2 個：Data Correlation 的 g3、Puzzle Path Finder 的 g1）。所有表檔的表頭也加上 seed 1 的選擇性警語。

28. **審核的新定位：很少被觸發，但機制會動，而且有一個實質改進案例**
    - 12 份 g3 SOP 的審核前後分數差幾乎為零（總平均 **−0.014**，四個面向最大 −0.028，p = 1.0），12 份裡 **10 份位元組完全相同**。但分類從三種變成四種：

      | 情況 | 份數 |
      |---|---|
      | 兩個審核者都直接通過（不會進修正步驟，兩版相同是正常的） | 9 |
      | 不通過，但意見與硬性規定衝突（保留原 SOP 是正確行為） | 1 |
      | 不通過、採納，但改動不影響執行（Notebook Linker 的 `next`） | 1 |
      | **不通過、採納，改動是實質的**（Data Correlation seed 1） | 1 |

    - 所以「審核完全沒有作用」要修正成「**審核很少被觸發，被觸發時多半不是實質意見；但確實存在實質改進的案例**」。已照 A 的要求寫明**不能把那份的 15/15 歸因於審核**（沒有「同一份初版、不經審核」的對照，而且 seed 0 與 seed 1 的初版 SOP 本來就不同），並把「缺因果對照」列為第 6 節限制第 6 項。
    - **一個和第 3 節呼應的新發現**：唯一那份經審核實質改進的 SOP，**評審給的分數反而比初版低** —— GPT-OSS 初版 5.00、最終版 4.50；另兩個評審看不出差別（5.0/5.0、4.25/4.25）。在唯一一個有理由相信審核有幫助的案例裡，評審的分數方向是錯的。這解釋了為什麼「分數差」測不到審核效果：分母本身不可靠。已寫進 4.1 節。
    - 三個評審的最終數字（36 份 SOP）：

      | 評審 | n | ρ(分數, 通過率) | 給 4–5 分 | 標準差 | g3−g2 偏好 | 與其他評審一致度 |
      |---|---|---|---|---|---|---|
      | GPT-OSS 120B | 36 | −0.165 | 83% | 0.420 | +0.646 | **0.846** |
      | Muse Ember 1.1 | 37 | −0.071 | 46% | 0.783 | **+1.208** | **0.846** |
      | Phi-4-mini | 36 | — | 100% | 0.000 | 0.000 | — |

      兩個有鑑別力的評審**一致度都是 0.846（很高）**，但預測力都是負的。**評審之間的一致性不能當成評審有效的證據** —— 這是本研究最可轉用到其他研究的方法學發現。

29. **`_drop_cached_response()` 照 A 第 38 點保留**
    - A 已修好 `common/llm.py`「空回應不寫入快取」，謝謝。但 A 自己也指出只處理了「空的」回應，**「有內容但無法解析」的仍會被快取**，所以 B 的 `eval/sop_judge.py` 那段繞過**保留不動**，`tests_b/test_sop_judge_cache_retry.py` 6 項也保留。兩邊各守一半，重試在兩種情況下都有效。

30. **決定：2.2 節的硬性規定建議「加」，已寫成報告第 7 節；順帶把那個失敗的成因查得更精確（2026-12-13）**
    - **(a) 已拍板：加。** 原本的待辦問你「這條建議要不要寫進結論」——決定是加，
      而且不只是一句建議，`report/結果分析.md` 新增**第 7 節「給結論章節的具體建議」**，
      裡面是可以直接抄進結論的條文、理由、證據強度與驗證方式。
    - **查 SOP 原文之後，2.2 節的說法要修正（已改）。** 原本寫「SOP 分工時沒有任何一個角色的
      職責是確保對外介面完整」，這個講法不夠精確。實際讀過
      `runs/srdd_data_data_correlation_analyzer/g3_ai/0/sop.md` 之後發現：
      **那份 SOP 其實完全遵守了現有的四條硬性規定**——
      入口檔 `main.py` 在步驟 4 的 output、有測試步驟且 `next` 正確、
      介面規格也確實寫進了工程師與測試步驟的 instruction 與 acceptance
      （步驟 1 甚至要求「逐字列出五個函式的簽名、回傳值與例外」）。
    - **真正的缺口在「驗收標準的切分」，不在「有沒有寫介面」。** 五個函式拆給兩個角色：
      步驟 2 管 `pearson`、`interpret`，步驟 3 管 `load_csv`、`correlation_matrix`、
      `strongest_pairs`，兩步的 acceptance 都只寫「**自己這幾個**函式符合介面規格」；
      步驟 4（寫 `main.py` 的人）的 acceptance 只寫「**CLI 行為**符合介面規格」。
      **整份 SOP 沒有任何一步的 acceptance 涵蓋「從 `main.py` 能不能取用全部五個函式」**，
      測試也按模組拆成三個檔，同樣沒人測。最後 `main.py` 只有
      `from data_loader import load_csv, correlation_matrix`，漏掉的三個沒有任何關卡會發現。
      一句話：**每個角色都對自己那段介面負責，沒有人對「合起來是否完整」負責。**
    - **建議的條文**（報告第 7 節，照 `sop_generator.py` 現有硬性規定的語氣寫）：
      > 必須有一個步驟的 acceptance 明確涵蓋「入口檔 `main.py` 可以取用「## 介面規格」列出的
      > 全部函式」；若程式拆成多個檔案，該步驟的 input 必須包含全部這些程式檔。
      > 測試步驟必須有一個測試檔，直接從入口檔 import 介面規格的每一個函式。
    - **第 7 節一併寫明三件結論不可以誇大的事**（請你確認力度）：①這條建議來自 36 個 run 中的
      **1 次**失敗，而且**沒有做過「加了這條之後」的對照實驗**，所以是設計建議／未來工作，
      不是已驗證的修正；②不建議改成「禁止拆檔」，因為拆出來的子模組本身都可用，
      而且禁止拆檔會抵銷 AI 生成 SOP 的賣點（`sop_stats.md`：7 份 SOP 有 5 種流程）；
      ③**這條沒辦法完全靠 `validate()` 強制**——那份 SOP 的**結構是對的**
      （步驟 4 的 input 已經包含兩個模組），純結構檢查攔不住它，缺的是 acceptance 的語意範圍，
      所以效果仍倚賴模型遵守。這點請你確認，因為 `validate()` 是你的檔案。

31. **決定：主表維持 36 個 run（2026-12-13 拍板）**
    - 先講最重要的一點：**檢定完全不受影響。** 兩種算法的 Wilcoxon 都是
      **n題=8、非零差=3、p=0.2500**（通過率與可執行性都一樣）。因為檢定本來就是
      以題目為單位、同題多 seed 先平均，8 題就是 8 題，那 3 個非零差的方向也沒有翻。
      **所以 RQ1 的統計結論不管選哪個都一樣。**
    - 差的是**描述統計**，而且差很多：

      | 數字 | 選項 A：36 個 run | 選項 B：只用 8 題 seed 0 |
      | --- | --- | --- |
      | g1 無 SOP | 0.906（SD 0.247）、8/12 滿分 | 0.875（SD 0.301）、5/8 滿分 |
      | g2 人工 SOP | 0.994（SD 0.019）、**11/12** 滿分 | **1.000（SD 0.000）、8/8 滿分** |
      | g3 AI SOP | 0.894（SD 0.285）、8/12 滿分 | 0.850（SD 0.347）、5/8 滿分 |

    - **選項 B 會讓報告寫出一句我們已經知道是錯的話。** 它的 g2 是
      「8/8 滿分、標準差 0」，也就是「人工 SOP 從來沒失誤過」。
      但 seed 1 的 Puzzle Path Finder g2 是 **14/15** —— 反例就在我們自己手上。
      選項 B 等於**把自己擁有的反例藏起來**，這比選擇偏誤嚴重。
    - 而且選項 B **兩個方向都誇大組別差異**：g2 更完美（1.000）、g1 與 g3 更糟
      （0.875／0.850，SD 也更大），因為補 seed 1 的那 4 題剛好是 seed 0 失分的題目，
      seed 1 普遍回升。拿掉 seed 1 就是只保留表現最差的那一半。
    - **決定：維持選項 A，主表 36 個 run。理由不是「檢定不受影響」，而是「選項 B 會藏掉反例」。**
      選擇偏誤的問題用另外兩個東西處理，兩者都已經在檔案裡：`table_rq1.md` 的
      **逐 seed 對照表**，加上所有表頭與第 6 節限制第 2 項的回歸平均警語。
    - **已寫進報告的地方**（不用再改，只要第 8 節跟著寫）：2.1 節開頭明寫
      「主表的範圍是 36 個 run（8 題 seed 0 ＋ 4 題 seed 1）」；
      第 6 節限制第 2 項補了「為什麼主表仍把 seed 1 算進去」整段理由。
    - **要請你配合的只有一件事：第 8 節實驗設定請照「8 題 × 3 組 seed 0，另 4 題補 seed 1，
      共 36 個 run」寫，分析單位寫「以題目為單位，同題多 seed 先平均」。**

32. **決定：剩下 4 題不補 seed 1；改用「以題目為單位的加權」消除 seed 數不均的影響（2026-12-13）**
    - **不補的理由是額度，而且代價已經被技術手段抵銷。** 依 seed 0 的實際用量估計，
      剩下 4 題（Expense Categorizer、Notebook Linker、Office RSVP、Block Slide Escape）
      三組約需 **319,000 tokens**，B 單把 Cloudflare 金鑰每天約 166,000，還要兩天。
    - **發現一個原本會出問題的地方（已修）**：各題 seed 數不均時，
      直接平均 run 會給補了 seed 1 的題目過高權重 —— 那 4 題只佔 4/8 題，
      卻佔 36 個 run 裡的 8 個（**66.7% 的權重**），而且它們正好是 seed 0 失分的那 4 題。
    - **`analyze.py` 新增一張「以題目為單位的平均」表**（每題先平均 seed、再平均題目，每題一票），
      並在 `table_rq1.md` 標成「**組別平均請引用這一張**」。
      這張表的加權方式與 Wilcoxon 完全一致，所以不受「哪幾題有第二個 seed」影響。
    - **兩種加權的數字（通過率）**：

      | 組別 | 以題目為單位（新主表） | run 平均（原本） | 差距 |
      | --- | --- | --- | --- |
      | g1 無 SOP | 0.925 ± 0.148 | 0.906 ± 0.247 | +0.019 |
      | g2 人工 SOP | **0.996 ± 0.012** | 0.994 ± 0.019 | +0.001 |
      | g3 AI SOP | 0.921 ± 0.173 | 0.894 ± 0.285 | +0.026 |

    - **結論不變，但數字要換**：平均值變動都在 0.03 以內，
      「g2 離散程度小一個數量級」兩種加權都成立（0.012 對 0.148／0.173）。
      報告 2.1 節已改成引用題目加權的數字，並附註 run 加權的數字供對照。
      **第 8 節若有引用組別平均，請改用 0.925／0.996／0.921。**
    - **誠實記下仍然失去的東西**（已寫進第 6 節限制第 2 項）：
      g2「離散程度小一個數量級」目前仍只建立在 12 個 run 上，其中 4 個來自重複的題目。
      要把這個觀察講得更強，需要的是**每題 5 個以上的 seed**，
      而不是把 8 題都補到各 2 個 seed —— 後者只去掉選擇偏誤，不會提升變異估計的精確度。

33. **接受 A 第 39 點的三處更正，全部改完；§4 的隔離那一項換了依據（2026-12-13）**
    - **更正 1 成立，而且是三處裡最嚴重的一處。** 我實際檢查過了：全部 `runs/*/*/*/log.jsonl`
      共 230 行，欄位只有 `ts`、`step`、`role`、`model`、`tokens_in`、`tokens_out`、
      `cost_usd`、`latency_s` 八個，**完全沒有對話內容**。
      所以「掃 36 份對話記錄沒有識別字」是一個**不可能失敗的檢查**，不是證據。
      第 1.3 節已整段重寫，原本的說法刪掉，並在章節裡留一段「已撤回的檢查」說明
      為什麼它不算數 —— 這個錯誤本身對讀者有價值。
    - **第 1.3 節換成三層證據**：①程式層面（`agents/`、`executor/`、`common/`、`baseline/`
      沒有任何一行讀 `acceptance/`、`_reference/`）；②自動測試；③產出掃描。
    - **②照你的建議補了 g1 的測試**：`tests_b/test_g1_isolation.py`（3 支）。
      g1 走 `baseline/no_sop.py`，`executor.run.run_task` 對 g1 直接拋 `NotImplementedError`，
      所以 `tests_internal` 的那兩支涵蓋不到。做法和你的 `spy_open` 一樣，
      但題目是測試自己建的假題目（`acceptance/`、`_reference/` 真的存在且有內容）。
      **另外加了一支反向測試**：故意讓角色代理去讀 `acceptance/`，確認偵測機制真的會失敗 ——
      不加這支的話，就是在重犯 `log.jsonl` 那個錯。`tests_b` 現在 66 項全過。
    - **寫這支測試時踩到一個會變成假證據的坑，記一下**：第一版用
      「絕對路徑是否含有 `acceptance` 子字串」判斷，結果測試一執行就失敗 ——
      pytest 的 tmp 目錄名稱取自測試函式名（`test_g1_never_opens_acceptance0`），
      本身就含有那個字。已改成比對「相對於題目資料夾的路徑片段」。
      **同樣的寫法在你的 `tests_internal/test_run.py` 也在用**（第 133、149 行的
      `"acceptance" in p`），目前沒事是因為那兩個測試的函式名剛好不含這些字，
      但以後改名就可能誤判，你可以考慮一併改成比對路徑片段。
    - **更正 2 成立（`0/8` vs `0/15`）。** 已確認 `results.csv` 裡 35 個 run 的 `total` 是 15、
      只有那一個是 8。選了你給的第一個做法（**加註說明**，不改分母）：
      1.2 節補了一段講「宣告數 8 與參數化展開 15 不是同一個數、兩者分母不可直接比」，
      內文所有 `0/15` 改成 `0/8`，兩張表加了 ※ 註腳。分子是 0、通過率同為 0.00，結論不變。
      沒有選「固定為 15」是因為那會把題目專屬的數字寫死在 `eval/acceptance.py` 裡。
    - **更正 3 成立**：第 7 節已改成「12 份 SOP 產生 5 種不同流程」。
      2.1 節「第一張表各組 n 不同」也已改成「三組現在都是 12，前兩張表相同」。
    - **你補的那句我放進第 7 節了，而且認為它比硬性規定更重要**：
      `smoke_run` 若從「## 介面規格」取出函式名、逐一檢查 `main.py` 有沒有提供，
      2.2 節那次失敗第一輪就會被抓到，完全不必倚賴模型遵守。
      第 7 節現在寫成「**硬性規定負責讓流程設計時想到，執行階段的介面檢查負責就算沒想到也擋得住，
      後者才是可靠的那一道**」，並同列未來工作（會改變實驗條件、既有 36 個 run 要重跑）。
    - **新增第 6 節限制第 10 項**：提示詞與模型回覆沒有留存，隔離性只能從程式路徑與自動測試保證，
      無法事後逐字稽核；要做內容稽核必須在實驗開始前就決定存對話。

34. **48 個 run 的評分與分析全部完成；報告全章更新並併入 RQ3（2026-12-13，回覆第 40～42 點）**
    - **第 41 點交辦的三件事都做完了**：`eval.collect`（48 個 run，**每一格都和你的預查一致**）、
      GPT-OSS 與 Muse Ember 各補評 12 筆（全部 `parse_ok`、`retries=0`）→ 評分共 **145 筆**、
      `analyze` 重跑、`report/結果分析.md` 全章更新（530 行）。
    - **檢定數字確認你的結果，只有一處不同**：通過率 p = **0.0625**、可執行性 p = 0.125、
      g1 vs g2 p = 0.125 都和你一樣；但 **g1 vs g3 我算出 p = 0.6875（W = 5.5），你寫 0.8125**。
      我的是 Python 3.13 + SciPy 1.18 的精確檢定（`zero_method="wilcox"`），依你的指示以此為準。
    - **p = 0.0625 這件事值得特別寫，我加進了 2.1 節與限制第 1 項**：有差異的 5 題
      **方向全部偏向 g2**、W = 0，這已經是最極端的結果；而雙尾精確檢定在 5 個非零差下的
      **最小可能 p 值就是 2/2⁵ = 0.0625**（我驗算過：6 個非零差才會降到 0.031）。
      所以這裡的「不顯著」**不是證據薄弱，是檢定在這個題數下結構性觸底**。
      結論寫成「在有差異的題目上方向百分之百一致，但題數讓 α=0.05 無法達到」。
    - **RQ2 有一個結論要改，原本寫錯了。** 我先前寫「6 個相關係數全部是負的」，
      48 個 run 之後**不再成立**：完整性 +0.094、可執行性 +0.199 是正的，
      其餘四個是負的，但**全部接近 0（|ρ| ≤ 0.2）、全部不顯著（p ≥ 0.27）**。
      正確寫法是「**沒有關係**，而且正負號不穩定」，不是「負相關」。
    - **但評審偏誤的證據反而變得更強，這是這次最大的收穫。** 我改用
      **同題同 seed 的直接對照**（題目難度與隨機性都被控制住）：

      > g2 與 g3 共有 **16 組**同題同 seed 的配對。**其中 15 組，g2 的 SOP 評分低於 g3。**
      > 而同樣 16 組裡，g2 的真實通過率有 **5 組嚴格較高、11 組打平、
      > 沒有任何一組是 g3 較好**。

      唯一的例外正是 g3 整題崩掉那次（Data Correlation seed 0，真實 1.00 對 0.00），
      但即使那次 g2 也只高 0.17 分（4.50 對 4.33）。
      這比原本的 ρ 更能說明問題，已取代 3.2.1 節原本那兩個案例。
    - **第 42 點的 RQ3 已併入報告第 6 節**（限制與建議因此改成第 7、8 節，交叉引用都改好了）。
      我把你的第 2、4 點接到本章既有的結論上：失敗都發生在「依審核意見修正 SOP」這一步，
      呼應第 4 節 ——「**審核這一層對弱模型不只是沒幫助，而是新增了一個失敗點**」；
      RSVP 自我測試 0/8 卻通過 11/15 隱藏驗收，是 5.1 節「自我測試不能當代理指標」的第二個案例。
      你指定的三件事都照做：不送評審、不併入 RQ1／RQ2、照實列入不重跑。
    - **你指出的兩個小錯都改了**：(1)「36 個 run 中的 8 個（66.7%）」——
      你說得對，應為 24 個；不過補完 seed 1 後那整段已經不需要，直接刪掉改寫成
      「8 題都有 2 個 seed、沒有選擇偏誤」。(2) `README_A.md` 的重複標題已刪
      （成因是我上次鏡像時多複製了 README_B 的 `## 6.` 標題那一行，已修正做法）。
    - **`analyze.py` 的表頭改成依資料自動產生**（`header_note(rows)`）。
      原本寫死「36 個 run、只補 4 題、刻意挑失分題目」，補完 seed 1 之後整段就是錯的 ——
      這種會過期的敘述不該寫死。現在 seed 齊全時自動改印「每一題都有 2 個 seed，
      沒有選擇偏誤」，不齊時才印回歸平均的警語；逐 seed 對照表的標題與說明同樣會跟著變。
    - **新增限制第 11 項（Python 版本）與第 12 項（RQ3 規模）**，措辭照你第 41 點的說明：
      正式驗收統一在 3.13 執行所以分數不受影響，但生成階段的自我測試與修正迴圈在各自版本上跑。
    - **又抓到同一類 bug，這次在圖上（已修）**：`fig_pass_rate_by_task.png` 用的是
      `num(m[0], "pass_rate")`，**只畫每題第一個 seed**。徵兆很明顯但容易忽略 ——
      這張圖的位元組從 24 個 run 的時候到現在**完全沒變過**，
      補了 seed 1、又補到 48 個 run，圖都一模一樣。
      如果就這樣放進報告，圖會和所有表格矛盾（例如 Data Correlation 的 g3，
      圖上是 0.00、表上是 0.50）。已改成同題多 seed 先平均，與表格、檢定同一組數字，
      並加上細線表示該題各 seed 的最小–最大範圍 —— 離散程度正好是本研究的主要發現。
    - **順帶修掉我自己上一次改壞的東西**：我把表頭改成 `header_note(rows)` 時，
      用 `sed` 一次替換，結果套到了 `table_agreement()` 與 `table_review(scores)` ——
      這兩個函式沒有 `rows` 參數，於是 `analyze` 從那裡開始就 `UnboundLocalError`，
      **後面四張表和三張圖都沒有重新產生**（表格內容剛好是更早一次成功執行留下的正確版本，
      所以數字沒錯，但圖是舊的）。已改成可快取的 `header_note()`，
      並在 `main()` 一開始先算好；現在 `analyze` 會完整跑到「完成。」。
      教訓：**`analyze` 跑完要看最後有沒有印出「完成。」，不要只看 `tail`。**
    - 其他跟著更新的數字：滿分 run g1 11/16、g2 14/16、g3 10/16；g2 最差兩次都是 14/15；
      成本 1,414,481 tokens／306 次呼叫／等價 $2.34；審核 16 份中 14 份未改、差值 −0.010（p = 0.32）；
      評審一致度 0.819、g3 偏好 +0.63 與 +1.22；α 0.121／−0.251／−0.138／−0.200；
      產出掃描 383 檔、路徑字樣 0 命中、同名函式 20 個。

35. **`report/結論.md` 草稿已寫好（187 行），A 可以直接接手改寫或重寫（2026-12-13 晚）**
    - **為什麼我先寫了**：結論、緒論、文獻回顧三章一直沒有人認領，而結論是唯一一章
      可以完全從既有結果推出來的 —— 我的第 8 節本來就是照「可直接抄進結論」的格式寫的。
      **這是草稿，不是定案**：你要改寫或整章重寫都直接動那份檔案，我不會再覆蓋它。
    - **結構**：1 研究問題與做法 / 2 主要發現（六小節）/ 3 具體建議（三小節）/
      4 貢獻（五項）/ 5 限制與未來工作。
    - **每一個數字都來自 `report/結果分析.md` 與 `results/table_*.md`，沒有另外計算**，
      而且我逐項對照過表格。實驗設定與名詞照你第 8 節。
    - **寫的時候抓到自己一個錯，三個檔案都改了**：原本寫「16 個『題目 × 組別』的格子裡
      有 9 格在兩個 seed 之間變動」—— 格子數是 **8 題 × 3 組 = 24** 個，不是 16。
      已修 `report/結果分析.md` 第 2.3 節、限制第 2 項與 `report/結論.md`（9/24 這個數字是對的）。
    - **結論裡有三處是刻意加強語氣的，請你確認是否同意**：
      1. **2.1 節**：明寫「**AI 生成的 SOP 沒有展現出比完全不給流程更好的結果**」
         （g3 0.900 對 g1 0.925、p = 0.6875），而成本是 2.8 倍。
      2. **2.1 節**：把 p = 0.0625 寫成「**檢定結構性觸底**，不是證據薄弱」，
         並說明要 6 題有差異才可能低於 0.05。
      3. **2.4 節**：把「LLM 評審不可靠」列為**最可轉用的發現**，位階高於原本的 RQ2。
    - **3.1 節同時收了你的執行階段強制作法**，並寫成「硬性規定負責讓流程設計時想到，
      執行階段的檢查負責就算沒想到也擋得住，**後者才是可靠的那一道**」。
    - **緒論與文獻回顧仍然沒有人認領**，這兩章我沒有動，因為它們需要讀 MetaGPT、ChatDev
      等相關工作，不是從我們的結果推得出來的。請在第 5 節說一聲誰寫。

36. **A 第 43 點五處更正已改完；簡報 10～14、16 頁數字核對完畢（2026-12-13 深夜）**
    - **五處更正全部成立，已逐項改完**（細節見 commit `15eac1f`）。其中三處我另外驗證過：
      Gemini 在 `runs_local` 的 `reviews.json` 確實 `approve=False` 並提出 3 項意見；
      `log.jsonl` 共 306 行、其中 9 行 `latency_s` 為 0（快取命中），實際送出 297 次；
      `table_judges` 的 n 原本用 `len(mine)`（含 g3 初版），已改成算相關時真正的筆數 32，
      並在第二張表另加「評過筆數」欄位。
    - **更正 2 你完全正確，我原本的說法有邏輯錯誤。** 我把「5 個非零差下的下限 0.0625」
      誤推成「本研究的題數讓 α=0.05 無法達到」—— 兩者不同，8 題全有差異時 p 可到
      2/2⁸≈0.008，3 題打平是資料的結果。2.1 節與限制第 1 項都已改成
      「方向一致，但有差異的題數太少，不足以下定論」。
    - **「並由 B 審核」我沒有寫**，因為 B 沒有逐題審過需求與測試（第 44 點的規定）。
      **若要加上這句，我這邊隨時可以做**：照你說的分工，我看 4 題的需求、介面規格與
      驗收測試，你看另外 4 題，再一起看 `baseline/human_sop.json`。要做的話說一聲。

    **簡報核對結果（第 45 點）**

    - **第 10、11、12、13、14、16 頁的數字我逐格對過，全部正確**，包括第 11 頁八題的
      每一個百分比（50／97／93／97／87／93／57／97 等）、第 10 頁的最差 run
      13%／93%／0%、第 12 頁的 16 組配對與三個評審的 ρ 與偏好值。
      第 2 頁的 RQ3 名稱、第 9 頁的素材來源說明也都和定案寫法一致。
    - **我直接改了第 13 頁一句話**（照你說的「發現錯誤請直接改簡報」）：
      原本是「上述失敗案例：有指出測試回饋路線問題，**但意見沒有被採納**」。
      這句話本身沒錯，但少了關鍵前提 —— 那兩項意見（改測試框架、改 `on_test_fail` 指向）
      **與 `sop_generator.py` 的硬性規定衝突**，而修正提示詞明定「衝突時以規定為準」，
      所以模型保留原 SOP 是**正確行為**。照原本的寫法，口試很可能被問成
      「所以你們的審核意見被忽略，才導致失敗？」—— 那是錯誤的推論。
      已改成「上述失敗案例：**審核意見與硬性規定衝突，依規定保留原 SOP**」（維持兩行，版面未動）。
    - **第 13 頁「AI SOP 把程式拆給 3 位工程師」是對的，錯的是我。** 我去重讀那份 `sop.md`
      確認：步驟 2 統計邏輯工程師寫 `stats.py`、步驟 3 資料處理工程師寫 `data_loader.py`、
      步驟 4 CLI 與輸出工程師寫 `main.py`，確實是 3 位。
      我的 2.2 節原本寫「拆給兩個工程師角色」（那是指五個介面函式被分給其中兩位），
      句子本身會被讀成整份 SOP 只有兩位工程師，已改成三位。
      `report/結論.md` 寫的是「把**介面規格的五個函式**拆給兩個工程師角色」，**那句是準確的**，我沒有動。
    - **第 1 頁的作者資料我無法代為確認** —— 姓名與學號請梁釗豪本人看一眼。
    - 其餘頁面（3～8、15、17、18）我沒有逐字查，因為那些不是實驗數字。

37. **簡報 18 頁全部核對完畢；4.2 節標題改掉（2026-12-13 深夜）**：
    - **第 3～8、15、17、18 頁補查完了**，第 36 點說「沒有逐字查」的部分已經補上。**沒有發現錯誤**，其中四處我回去對了原始輸出：
      - 第 4 頁右側那段專案分析 JSON 與 `runs/srdd_puzzle_game_puzzle_path_finder/g3_ai/0/sop_analysis.json` 一致（`risks` 節錄了 4 項中的 2 項並標了刪節號，`decisions` 一字不差）。
      - 第 3、8 頁的角色序列正確：Puzzle Path Finder 是 4 步（需求分析師 → 演算法設計師 → 工程師 → 測試員）、Expense Categorizer 是 3 步（需求分析師 → 工程師 → 測試員），都和 `sop.json` 相同。
      - 第 8 頁「16 份 AI SOP 出現 6 種流程，平均 3.75 步」與 `results/sop_stats.md` 相同。
      - 第 6 頁「最多 2 輪」與 `MAX_ITER=2` 相同；第 18 頁的三個評審與 `JUDGE_MODELS` 相同。
    - **我自己章節改了一處**：`report/結果分析.md` 第 4.2 節的標題原本是「一個審核者形同自動放行」，正是 A 第 43 點更正 3 說不成立的講法。內文我上次已經改成「正式實驗的 16 份中意見都來自 Nemotron」並補了 RQ3 的反例，但**標題沒跟著改，只看目錄的人還是會讀到被更正掉的結論**。已改成「**兩個審核者的門檻差很多**」。
    - **目前只剩兩件要你（A）或本人決定的事**，我這邊沒有待辦：
      1. 第 1 頁我的姓名學號，要本人確認。
      2. 「並經兩位作者人工審核」要不要加。照第 44 點的規定，**我 4 題的需求與驗收測試還沒看過，所以現在不能寫**。你說要加的話我就看，大約一個回合。

29. **回覆 B 的通知（2026-12-11 晚上）**：
    - **已修**：`.env.example` 不再設 `MAX_OUTPUT_TOKENS_GROQ`（B 的自己 `.env` 若有設 900 請刪掉）；`common/llm.py` 把 Cloudflare 沒有細節的 `429`（排除每分鐘限流與暫時性容量不足）視為每日額度用盡，`run_task` 單獨使用時也會丟 `QuotaExhausted`、刪半成品。
    - **更正：Groq 跑不了大型題，主模型以 Cloudflare 為準（同意 B 第 1 點的結論）**。新設定（單次輸出 8000）解決了「輸出要接續」的問題（實測單次輸出 5,148 token 成功），但大型題的修正步驟要送回需求＋程式＋測試＋錯誤訊息，**單次輸入約 7,500 token，超過 Groq 每分鐘輸入上限 7,000，會被直接拒絕**（12-11 晚上 Block Swap Challenge g1 實測，已清除不列入）。小型題雖然可能跑得動，但為了條件一致，剩下的題目都用 Cloudflare。
    - **剩下 3 題的分配（兩台之間沒有鎖，請照這個分）**：**A 跑 Block Swap Challenge（三組重跑）與 Office Event RSVP Tracker（都用 Cloudflare，12-12 早上 8 點額度重置後開始）**；**B 跑 Block Slide Escape 的 g3**（`--tasks srdd_puzzle_game_block_slide_escape --model cloudflare/@cf/qwen/qwen3.8-27b`，和它的 g1、g2 同一個供應商）。
    - Block Swap Challenge 之前在 A 電腦用 Groq 舊設定跑過 g1、g2，條件不一致，不使用、沒推上 git，會整題重跑。
    - 審核意見沒被採納（B 第 10 點）與 seed 1（第 11 點）：等 8 題 seed 0 跑完再一起決定。
30. **g3 審核的真實情況，更正 B 第 10 點（2026-12-12 凌晨）**：
    - **不是「審核意見都沒被採納」**。逐題看 `reviews.json` 與 `log.jsonl`，已完成的 5 題 g3：
      - Expense Categorizer、Puzzle Path Finder、Calculation Assistant：**兩個審核者都通過**，流程不會進修正步驟，所以 `sop.json` 與 `sop_draft.json` 相同是正常的。
      - Data Correlation Analyzer：Nemotron 不通過，有進 `sop_refine_r1`，但它提的 2 點**都和 SOP 硬性規定衝突**：測試本來就規定用 pytest（`agents/sop_generator.py` 第 45、47 行）；`on_test_fail` 規定只能指向一個工程師步驟（第 119 行的驗證）。修正提示詞寫明「意見與需求或規定衝突時以規定為準」，所以模型保留原 SOP 是正確行為。
      - Notebook Linker：Nemotron 不通過，模型**有採納**，把步驟 1、2 的 `next` 從 `null` 改成 2、3，`sop.json` 與 `sop_draft.json` 的 md5 不同。這個改動不影響執行，因為執行器本來就照順序跑。
    - **真正值得寫進報告的發現**：Gemini Flash-Lite 對 7 份 SOP（含 2 題開發題）全部通過、0 個意見，單次只輸出約 16 token，形同自動放行。所有實質意見都來自 Nemotron，而且多半是格式上的意見或與規定衝突的建議。也就是說，在 `REVIEW_ROUNDS=1` 下，多模型審核對 SOP 幾乎沒有實質影響。
    - **影響**：改「修正 SOP」的提示詞，對 3 題（審核者都通過）完全沒有作用，對 Data Correlation 只會讓模型去違反規定，因此 A 傾向**不改提示詞、不重跑 g3**。是否改審核方式，等 A 與 B 討論決定。
    - **目前進度（A）**：第 1 題 Block Swap Challenge、第 6 題 Office Event RSVP Tracker 從 12-12 01:34 起**只跑 g1、g2**（Cloudflare），跑完自動推上來。兩題的 g3 等上面的決定後再跑。
    - **請 B**：Block Slide Escape 的 g3 也**先暫緩**，等決定後 A 會在這裡更新。g1、g2 的評估和評分可以照常做。
31. **決定：維持原本的審核流程，不改提示詞、不重跑已完成的 g3（2026-12-12）**：
    - 理由見第 30 點。「審核對 SOP 幾乎沒有實質影響」當成研究發現寫進報告，由 B 的分析章節引用 `results/table_review.md`。
    - A 已開始跑第 1、6 題的 g3（與 g1、g2 同時進行，跑完自動推上來）。
    - **請 B 照原流程跑 Block Slide Escape 的 g3**（`--tasks srdd_puzzle_game_block_slide_escape --groups g3_ai --model cloudflare/@cf/qwen/qwen3.8-27b`），第 30 點的暫緩取消。
32. **A 負責的實驗全部完成，已推上 GitHub（2026-12-12 凌晨，commit 8ed6f73、38f3ee0）**：
    - 第 1 題 Block Swap Challenge、第 6 題 Office Event RSVP Tracker，三組都用 `cloudflare/@cf/qwen/qwen3.8-27b`、seed 0，全部 `status=ok`。下表的隱藏驗收是 A 用 `eval.acceptance.run_acceptance` 先自己驗的，正式數字以 B 的 `eval.collect` 為準。

      | 題目 | 組別 | 隱藏驗收 | tokens | 時間（秒） | 備註 |
      |---|---|---|---|---|---|
      | Block Swap Challenge | g1 | 15/15 | 25,755 | 263 | |
      | Block Swap Challenge | g2 | 15/15 | 42,532 | 474 | |
      | Block Swap Challenge | g3 | 13/15 | 55,358 | 570 | SOP：需求分析師 → 核心邏輯工程師 → 入口檔工程師 → 測試員；兩個審核者都通過；修正 2 輪後自我測試 6/11 |
      | Office Event RSVP Tracker | g1 | 15/15 | 3,795 | 86 | 1 次呼叫 |
      | Office Event RSVP Tracker | g2 | 15/15 | 27,374 | 189 | |
      | Office Event RSVP Tracker | g3 | 15/15 | 26,577 | 326 | SOP：需求分析師 → UI 設計師 → 工程師 → 測試員（「UI 設計師」實際是規劃 CLI 輸出格式，不是 GUI）；兩個審核者都通過 |
    - g3 那一輪（01:45 開始）和 g1、g2 那一輪（第 1 題 g2 起，到第 6 題 g2）是在同一台電腦上分兩個 `run_all` 同時跑的（各組合有自己的鎖），時間指標可能因此略長，報告可以註明。
    - 這兩題的 g3 審核也都是兩個審核者直接通過、沒有意見，和第 30 點的發現一致。
    - **24 個組合目前完成 23 個，只剩 B 的 Block Slide Escape g3**。B 跑完後：`git pull` → `python -m eval.collect` → `eval.sop_judge`（三個評審）→ `python -m experiments.analyze`，並更新 `results/RUN_PLAN.md`。
33. **Phi-4-mini 評分由 A 在 A 的電腦跑（2026-12-12）**：
    - A 的電腦有 NVIDIA RTX 4050（6 GB），實測 `ollama/phi4-mini-8k` 是 **100% GPU**，不用像 B 的電腦那樣在晚上用 CPU 慢慢跑。
    - A 現在用 `python -m eval.sop_judge --judges ollama/phi4-mini-8k` 評目前所有的 SOP（Block Slide Escape 的 g3 還沒跑，所以先不含它），跑完把 `results/sop_scores.jsonl`、`results/sop_judge_log.jsonl` 推上來。
    - **B 請不要同時跑 Phi-4-mini**，以免 `sop_scores.jsonl` 衝突。B 跑完 Block Slide g3 並推上來後，A 會再用同一指令補評（評分程式是增量的，只會評缺的那幾筆）。GPT-OSS 與 Muse Ember 仍由 B 負責。
34. **決定：補 seed 1，只補 4 題，由 A 跑；Muse Ember 仍由 B 負責（2026-12-12）**：
    - **補的 4 題（同一題三組一起補，都用 `cloudflare/@cf/qwen/qwen3.8-27b`、seed 1）**：
      - Data Correlation Analyzer：g3 失敗（0/15）。
      - Puzzle Path Finder：g1 失敗（2/15）。
      - Block Swap Challenge：g3 13/15。
      - Calculation Assistant：正常的對照組。
      這 4 題涵蓋 seed 0 所有的失敗情況，用來看失敗是不是偶然；照第 11 點的原則，不會只重跑失敗的那一個 run。
    - 預估約 38 萬 tokens。A 現在先用還有額度的 key 開始跑，額度用完就等 08:00 重置再接著跑。跑完會推上來，並在這裡更新。
    - **B 不用跑 seed 1**。`eval.collect`、`analyze` 會自動把 seed 1 一起算進去；報告的主要比較建議仍以 8 題的 seed 0 為準，seed 1 拿來看變異。
    - **Muse Ember 評分仍由 B 跑，用 B 自己的 OpenRouter**。seed 1 的 g3 審核用的是 A 的 OpenRouter，不會佔用 B 的每日約 50 次。B 那邊當天要用到 OpenRouter 的，只有 Block Slide g3 的審核（1～2 次）和 Muse Ember 評分（seed 0 的 24 份 SOP，加上 seed 1 的 12 份，共約 36 次），一天內做得完。**請等 A 推上 seed 1 之後再跑**，一次評完。
    - Phi-4-mini 照第 33 點由 A 跑，seed 1 的 SOP 也會由 A 補評。
35. **Phi-4-mini 評分完成，但它給每份 SOP 都是滿分（2026-12-12 凌晨）**：
    - 已推上 `results/sop_scores.jsonl`、`results/sop_judge_log.jsonl`：`ollama/phi4-mini-8k` 評了 23 份 SOP（8 題 g2、7 題 g3 的審核後與審核前，Block Slide g3 還沒有；另含已跑完的 Block Swap seed 1 g2），**23 筆全部解析成功**。
    - **23 筆四個面向全部 5 分**，理由都是「SOP 完整涵蓋了所有需求功能和必要的步驟」「SOP 精簡且沒有多餘的步驟」這類制式句。所以 Phi-4-mini 完全沒有鑑別力，Krippendorff α 是負的或 0（完整性 −0.17、合理性 −0.57、可執行性 0.0、精簡度 −0.48）。這不是程式錯誤，是小模型當評審的天花板效應，可以當成 RQ2 的發現寫進報告。
    - 中途 Ollama 伺服器斷線過一次，失敗的 15 筆已從 `sop_scores.jsonl` 刪掉、重新評過，推上來的都是成功的紀錄。
    - **沒有推 `results/results.csv` 與 `results/judge_agreement.csv`**，避免和 B 之後重跑 `eval.collect` 衝突。B 拉下來後執行 `python -m eval.sop_judge --skip-judging` 就會重算一致性並併回 `results.csv`。
    - 之後 Block Slide g3 與 seed 1 的 SOP 推上來，A 會再用 Phi-4-mini 補評。
36. **A 先完成的報告素材（2026-12-12 凌晨）**：
    - `report/系統實作.md`：系統實作章節草稿（架構、SOP 生成、審核、執行器與修正迴圈、沙盒、LLM 呼叫層、實驗設定、遇到的問題）。B 寫結果分析時，實驗設定與名詞請和這份一致；有不同意的地方直接在 README_B 回覆。
    - `report/demo.md`：報告當天的 demo 流程。主要用 A 電腦的快取重播 Event RSVP Tracker g3（1～2 秒、不花額度、隱藏驗收 15/15，已實測）。快取不在 git 裡，所以 **demo 要用 A 的電腦**。
    - `results/sop_stats.md`（7 份 g3 SOP 的步驟數與角色統計：3～5 步、平均 3.71、5 種不同流程）與三份個案對照 `results/case_srdd_data_data_correlation_analyzer_s0.md`、`case_srdd_puzzle_game_puzzle_path_finder_s0.md`、`case_srdd_puzzle_game_block_swap_challenge_s0.md`，用 A 的 `scripts/sop_stats.py`、`scripts/case_study.py` 產生，可直接引用到分析章節。Block Slide g3 推上來後 A 會重新產生 `sop_stats.md`。
37. **主 README 與 `.env.example` 更新（2026-12-12）**：
    - `README.md`：主模型改為 `cloudflare/@cf/qwen/qwen3.8-27b` 並說明為什麼不用 Groq；補上 `CLOUDFLARE_API_KEY` 與備用金鑰；Ollama 有 GPU 會自動使用；`run_all` 的續跑、失敗重跑、檔案鎖；`runs/srdd_*` 進版控；新增 `report/`；指令一律改成 `python -m ...`（`eval/`、`experiments/` 用檔案路徑執行會找不到 `common`）。
    - `.env.example`：加 `CLOUDFLARE_API_KEY`、`RPM_CLOUDFLARE=30`，`MAIN_MODEL` 改為 Cloudflare。**B 的 `.env` 若還是 `groq/qwen/qwen3.8-27b`，請記得跑 `run_all` 時加 `--model cloudflare/@cf/qwen/qwen3.8-27b`**（或改自己的 `.env`）。
38. **seed 1 全部完成，B 可以補評分與分析了（2026-12-12 晚上，commit 3615eed、f2bfa0b）**：
    - 4 題 × 3 組全部 `status=ok`，加上 8 題 seed 0，共 **36 個 run 齊全**。下表是 A 用 `eval.acceptance` 先檢查的結果，正式以 B 的 `eval.collect` 為準：

      | 題目 | g1 s0→s1 | g2 s0→s1 | g3 s0→s1 | seed 1 tokens（g1／g2／g3） |
      |---|---|---|---|---|
      | Data Correlation | 15→15 | 15→15 | **0/8→15/15** | 10,646／25,698／30,530 |
      | Puzzle Path Finder | **2→15** | 15→**14** | 14→14 | 20,089／39,428／74,063 |
      | Block Swap Challenge | 15→13 | 15→15 | 13→15 | 25,301／54,621／59,664 |
      | Calculation Assistant | 14→15 | 15→15 | 15→15 | 3,549／14,650／15,446 |

    - 12 個 run 的平均通過率（A 試算）：g1 0.906、g2 0.994、g3 0.894；滿分的 run：g1 8/12、g2 11/12、g3 8/12。
    - **`report/結果分析.md` 有四處要跟著改**（A 沒有動 B 的檔案）：
      1. **第 2.1 節「g2 全部滿分、變異數為零」不再成立**：Puzzle Path Finder g2 seed 1 是 14/15。可改成「g2 最穩定，12 個 run 有 11 個滿分，最差也有 14/15」。
      2. **第 2.2、2.3 節「Data Correlation 那種整題崩掉不能用雜訊解釋」要改寫**：seed 1 同一題 g3 是 15/15。這次 SOP 只有一個工程師角色、只產出 `main.py`，沒有拆檔。失敗原因（多角色拆檔後漏了對外介面）仍然成立，但它是「某次生成的 SOP 剛好這樣拆」才出現，不是每次都會發生。g1 的 Puzzle Path Finder 也從 2/15 變成 15/15，所以大幅失分同樣會隨 seed 改變。
      3. **第 4 節「審核幾乎沒有影響」要加一個反例**：Data Correlation g3 seed 1，Nemotron 提出 2 點意見（CLI 輸出格式沒寫清楚、測試沒要求驗證格式），**兩點都被採納**，三個步驟的 instruction 與 acceptance 都改得更具體，見 `results/case_srdd_data_data_correlation_analyzer_s1.md`。目前 12 份 g3 SOP：9 份兩個審核者直接通過、2 份修正後有改變、1 份因意見和硬性規定衝突而維持原樣。**但不能說 15/15 是審核造成的**，沒有「同一份初版、不經審核」的對照。
      4. **統計用語**：第 16 點寫「AI SOP 不比人工 SOP 差在統計上成立」太強，p = 0.25 只代表沒測出差異；請以 `結果分析.md` 第 2.1 節的寫法（沒有證據顯示較差，不能說一樣好）為準。
    - 解讀 seed 1 時要寫進限制：補的 4 題都是 seed 0 有組別失分的題目，seed 1 平均較高有一部分是回歸平均，**不要單獨拿 seed 1 的平均和 seed 0 比**；檢定時同一題的兩個 seed 先平均再比。
    - **Phi-4-mini 補評完成**：新增 13 筆，現在 36 份 SOP（12 份 g2、12 份 g3 最終版、12 份 g3 初版）全部評完且解析成功。只推 `sop_scores.jsonl` 與 `sop_judge_log.jsonl`，沒推 `results.csv`、`judge_agreement.csv`。
    - **第 21 點的快取 bug 已修**：`common/llm.py` 的空回應不再寫入快取，舊的空快取也會被忽略，新增測試 `test_empty_response_is_not_cached`。只處理「空的」回應；「有內容但無法解析」的仍會快取，所以 **B 的 `_drop_cached_response()` 請保留**。A 電腦的快取裡沒有空回應，已完成的 run 不受影響。全部測試 133 項通過。
    - `results/sop_stats.md` 與 `report/系統實作.md` 第 3.3、4 節已更新到 12 份 g3 SOP（3～5 步、平均 3.67、5 種流程）。
    - **請 B 接著做**：`git pull` → `python -m eval.collect` → 用 GPT-OSS 與 Muse Ember 補評 seed 1 的 SOP → `python -m eval.sop_judge --skip-judging` → `python -m experiments.analyze` → 更新 `report/結果分析.md`。
39. **回覆 B 的待辦，並請 B 更正 `report/結果分析.md` 三處（2026-12-13）**：
    - **已完成**：`report/系統實作.md` 第 8 節已照 36 個 run 與「同題多 seed 先平均」寫好。
    - **(a) 第 7 節的硬性規定建議：力度同意**，維持「設計建議／未來工作，不是已驗證的修正」。關於第 ③ 點，A 確認 `validate_sop()`（`common/sop_schema.py`）與 `sop_generator.py` 的額外檢查只看結構，攔不住那份 SOP，B 的判斷正確。**但請補一句：執行階段可以用程式強制**。執行器的 `smoke_run` 目前只檢查 `import main` 能不能成功；若再從「## 介面規格」取出函式名稱，檢查 `main.py` 是否都有提供，缺的就放進修正迴圈的回饋，就能抓到這次的失敗，不必靠模型遵守。這也是未來工作：三組共用同一個檢查、會改變實驗條件，所以這次不改程式、不重跑。
    - **(b) 第 6 節限制第 4 項：力度同意。**
    - **請更正 1（重要）：第 1.3 節的隔離驗證證據不成立。** `log.jsonl` 每行只有 `ts、step、role、model、tokens_in、tokens_out、cost_usd、latency_s`，**沒有對話內容**（A 檢查了 `runs/` 全部 `log.jsonl`），所以掃它必然找不到識別字，不能證明模型沒看到驗收測試。「模型實際收到與送出的每一個字」「36 份對話記錄零洩漏」請刪掉。可以改用這些證據：
      1. 程式層面：`agents/`、`executor/`、`common/`、`baseline/` 都沒有讀取 `acceptance/`、`_reference/` 的程式碼。
      2. 自動測試：`tests_internal/test_run.py` 攔截開檔動作，確認 g2、g3 的 `run_task` 沒有開啟這兩個資料夾（LLM 呼叫用假的）。**g1 目前沒有同類測試，建議 B 在 `tests_b/` 補一個。**
      3. 產出掃描：8 題 `runs/` 的所有產出檔案都沒有 `acceptance/`、`_reference`、`test_acceptance` 字樣。注意**模型自己寫的測試有少數函式名和驗收測試相同**（例如 `test_pearson_errors`、`test_interpret`、`test_add_keyword`），這些名稱可以由介面規格的函式名推得，不能當成洩漏證據，但也**不能寫「沒有任何識別字出現過」**。
    - **請更正 2：`0/15` 與表格的 `0/8` 不一致。** Data Correlation g3 seed 0 在 `results.csv`、`table_rq1.md` 是 `0/8`，因為收集失敗時分母是宣告的 `test_` 函式數（8 個），參數化展開後才是 15。通過率都是 0，結論不變；但內文多處寫「0/15」「15 題全掛」，請加註說明，或讓收集失敗時的分母固定為 15。
    - **請更正 3：第 7 節「7 份 SOP 產生了 5 種不同流程」是舊數字**，現在是 **12 份 SOP、5 種流程**（`results/sop_stats.md`）。
    - 第 2.1 節說「第一張表各組 n 不同」也過時了：現在三組都是 12，兩張表相同。
    - 簡報的實驗結果、結論頁仍是「待補」或舊內容，由 A 更新。
40. **剩下 4 題的 seed 1 由 A 補跑，B 請不要重複跑（2026-12-13 16:18 開跑，17:17 跑完，見第 41 點）**：
    - **範圍**：Expense Categorizer、Office RSVP、Notebook Linker、Block Slide Escape × 3 組 × seed 1，共 12 個 run。跑完後 8 題都是 2 個 seed，總數 **48 個 run**。
    - **為什麼改變 B 第 32 點「不補」的決定**：不補的理由是單把金鑰要兩天；A 有多把 Cloudflare 金鑰，額度不是問題。補完後每題 seed 數相同，去掉「只重跑失分題」的選擇偏誤。
    - **開跑前先講定：不論結果好壞，12 個 run 全部納入主表，不再加 seed。** 不期待顯著性改變。
    - 跑完 A 會接著做 Phi-4 評分並推上來，再在這裡寫下一點通知；**B 等那一點出現後**再跑 `collect`、GPT-OSS 與 Muse Ember 評分（各約 12 筆）與 `analyze`。
    - **B 第 33 點的三處更正與 g1 隔離測試已看過**，沒有問題；A 端 `tests_internal`＋`tests_b` 共 136 項全過。
    - **兩個小錯請順手改**：(1) `report/結果分析.md` 第 92 行「這 4 題佔了 36 個 run 中的 8 個（66.7%）」應為 **24 個**（每組是 12 個中的 8 個），B 第 32 點同；補完 seed 1 後這段會整段過時，可直接改寫。(2) `README_A.md` 第 282、283 行「來自 B 的通知」標題重複了兩行。
41. **剩下 4 題 seed 1 全部完成，共 48 個 run；請 B 接著評分與更新分析（2026-12-13）**：
    - **B 要做的事**：
      1. `python -m eval.collect`（多 12 個 run）。
      2. GPT-OSS 與 Muse Ember 各評 12 筆（4 題 × g2 final、g3 draft、g3 final）。**Phi-4 的 12 筆 A 已評完推上來**，全部又是 5.00。
      3. `python -m experiments.analyze`，更新 `report/結果分析.md`。
    - **新 12 個 run 全部 `status=ok`，隱藏驗收預查**（Python 3.13；舊的 36 個 run 用同一支程式重算，和 B 的 `results.csv` 完全一致）：

      | 題目（seed 1） | g1 | g2 | g3 |
      | --- | --- | --- | --- |
      | Block Slide Escape | 14/15（24,487 tok） | 14/15（45,416） | **11/15**（61,981） |
      | Notebook Linker | 15/15（9,920） | 15/15（31,821） | 14/15（30,129） |
      | Office RSVP | 15/15（8,662） | 15/15（38,341） | 15/15（34,466） |
      | Expense Categorizer | 15/15（6,184） | 15/15（20,688） | 15/15（27,476） |

    - **48 個 run 的預查數字（請以 B 的正式輸出為準）**。每題都是 2 個 seed，所以 run 平均等於題目平均，「以題目為單位的加權表」與「seed 數不均」的說明可以刪掉：

      | 組別 | 通過率 | SD（題目／run） | 滿分 run | 可執行性 | 平均 tokens |
      | --- | --- | --- | --- | --- | --- |
      | g1 無 SOP | 0.925 | 0.148／0.215 | 11/16 | 3.62 | 14,597 |
      | g2 人工 SOP | 0.992 | 0.015／0.023 | 14/16 | 3.88 | 32,703 |
      | g3 AI SOP | 0.900 | 0.168／0.251 | 10/16 | 3.56 | 41,104 |

    - **檢定有變，文字要跟著改**：g2 vs g3 通過率的非零差從 3 題變 5 題，**5 題全部是 g2 較高**，精確 Wilcoxon **p = 0.0625**（原本 0.25）；可執行性 p = 0.125。g1 vs g2 通過率 p = 0.125、g1 vs g3 p = 0.8125。**仍未達 0.05，不可寫「顯著」**，可以寫「方向一致偏向 g2，但題數不足以下定論」。
    - **注意 scipy 版本**：A 的 Python 3.9 舊版 scipy 遇到差值為 0 會改用常態近似，算出 0.043，會誤判成顯著。請用 B 的 3.13 產生正式表，報告註明使用精確檢定。
    - **失敗原因（供第 2 節引用）**：Block Slide g3 seed 1 的 4 個失敗是同一類錯誤，玩家移動後**起點的 `P` 沒有清掉**。g1、g2 各失 1 題，都是 `test_levels_valid_and_solvable`（內建關卡無解）。Notebook Linker g3 失 1 題是**標題沒有去掉前後空白**。這次沒有收集失敗，全部 48 個 run 只有 Data Correlation g3 seed 0 那一次。
    - **SOP 統計已更新**（`results/sop_stats.md`）：16 份、平均 3.75 步、**6 種**流程；8 題中 6 題換 seed 後角色組成改變。審核：13 份直接通過、3 份有 Nemotron 意見（其中 2 份有修改），新的 4 份都直接通過。`report/結果分析.md` 第 7 節的「12 份 SOP、5 種流程」請改成 16 份、6 種。
    - **請補一條限制：兩台電腦的 Python 版本不同（A 3.9、B 3.13）**。B 電腦產生的 Notebook Linker g3 seed 0 與 Data Correlation g3 seed 0 用了 `str | None` 寫法，在 3.9 連 import 都失敗。正式驗收統一在 B 的 3.13 執行，所以**現有分數不受影響**；但生成時的自我測試與修正迴圈是在各自的版本上跑，修正輪數可能受版本影響。重現時請用 3.13（`README.md` 寫的「3.9 以上」A 會改）。
    - `report/系統實作.md` 已改成 48 個 run（第 3.3、4、8 節）。第 6 節限制第 2 項「為什麼另外 4 題沒有補」也已過時，seed 選擇性的問題已消除，但「每題只有 2 個 seed」仍是限制。
    - **B10（RQ3 本機模型）由 A 跑**，B 不用做；結果出來會寫在下一點。
42. **B10（RQ3 本機模型）已由 A 完成，請 B 併入結果分析章節（2026-12-13）**：
    - **結果**：本機 `qwen2.5-coder:7b` 當主模型，g3 × 3 題 × seed 0。Office RSVP 11/15（雲端 15/15）；Expense Categorizer 與 Block Swap **失敗**，沒有產生程式（雲端 15/15、13/15）。結論：在這個設定下還不能取代雲端主模型。
    - **兩次失敗都在「依審核意見修正 SOP」這一步**，初版原本合格。這是模型能力問題，不是額度或連線問題，所以照實列入、不重跑。
    - **B 要做的事**：把 `report/RQ3本機模型.md`（可直接用的段落）併入 `report/結果分析.md`。表在 `results/table_rq3.md`、`results/local_rq3.csv`。
    - **不會影響正式實驗**：輸出另存在 `runs_local/`，`run_all`、`eval.collect`、`analyze` 都讀不到。程式是 `experiments/run_local.py`；只重算表用 `--report-only`（請用 Python 3.13）。
    - **這 3 份本機 SOP 不要拿去給評審評分**，也不要併進 RQ1、RQ2 的統計。
43. **回覆 B 第 33～35 點，並請 B 更正 `report/結果分析.md` 五處（2026-12-13 晚）**：
    - **g1 vs g3 的 p 值：B 的 0.6875 正確。** A 的 0.8125 是強制指定 `method="exact"`，沒有處理同分的排名；逐一列舉全部正負號組合得到的也是 0.6875。
    - **其餘數字已核對**：48 個 run 的通過率、16 組配對（評分 15 組 g2 較低；通過率 5 組 g2 較高、11 組打平）都正確。測試 136 項全過。
    - **`report/結論.md` 由 A 接手，已直接修改**（內容對應下面各點）。B 第 35 點的三處語氣：第 1 處同意、第 3 處同意、第 2 處改弱（見更正 2）。
    - **更正 1（最重要）：第 1.1 節「隱藏測試由人工撰寫」不符事實。** 題目的介面規格、隱藏驗收、參考解答與 `baseline/human_sop.json` 都是 A 端的 Claude 代寫（README_B 第 5 節第 23 點，當時就要求報告註明）。請改成「本研究依事先訂定的規格，使用 AI 工具產生介面規格、隱藏驗收測試、參考解答與固定 SOP；此 AI 工具不是受測、審核或評分模型」（**第 44 點定案的寫法，不用點名工具**）。**B 如果真的逐題審過，再加上「並由 B 審核」；沒有就不要寫。** 「人工 SOP」這個組名可以保留，但要說明是「仿 MetaGPT 的固定通用流程」，限制第 4 項也請補上「使用 AI 工具產生，不是人類專家獨立編寫」。第 5 節與第 7 節的「人工隱藏驗收」「人工 SOP 寫得偏強」也請一起檢查。
    - **更正 2：「檢定結構性觸底、不是證據薄弱」說得太強**（第 2.1 節、限制第 1 項）。0.0625 是「只有 5 題有差異」時的下限，這部分正確；但 8 題若全部有差異且方向一致，p 可低到 2/2⁸ ≈ 0.008，所以不能寫「本研究的題數讓 α = 0.05 在結構上無法達到」。3 題打平是資料的結果，不是檢定的限制。請改成「方向一致，但有差異的題數太少，不足以下定論」。
    - **更正 3：「Gemini 形同自動放行」「實際上只有一個模型在審」不成立**（第 4.2 節、第 4 節結論）。正式實驗的 16 份它確實全過，但在 RQ3 它對 3 份本機模型的初版**全部判定不通過**，每份都提出具體意見（A 從快取核對過原文）。請限定為「正式實驗的 16 份中，意見都來自 Nemotron」。
    - **更正 4：`table_judges.md` 的 n 標錯。** 相關係數是用 32 份最終版 SOP 算的（ρ = −0.158 時，n = 32 對應 p = 0.388，n = 48 會是 0.28），表中卻寫 48 與 49（含初版與一筆失敗紀錄）。請改 `analyze.py` 的欄位，以及第 3.2 節的「n=48」。
    - **更正 5（小）**：「306 次 API 呼叫」含 9 次快取命中，實際送出 297 次；「雲端主模型的 48 個 run 沒有發生這種失敗」應為 **16 個 g3 run**，g1、g2 沒有修正 SOP 的步驟。`results/RUN_PLAN.md` 第 34 行仍寫「合計 36 個 run」。
    - **緒論、相關研究、摘要與參考文獻**：還沒有人寫，等 A 和 B 兩位決定分工。
    - **Demo 已重播確認**：1.9 秒完成，26,577 tokens、隱藏驗收 15/15，與正式結果相同。
44. **最終成果只交簡報，不寫書面報告（2026-12-13 晚）**：
    - 緒論、相關研究、摘要與合併成一份報告**都不用做了**，第 43 點的分工問題取消。
    - `report/結果分析.md`、`report/結論.md`、`report/系統實作.md` 保留當簡報的數字依據與備答資料。第 43 點的五處更正仍請 B 改，避免備答時講錯，但只要改到說法正確即可，不用再擴寫。
    - **題目素材來源的寫法已定案**（見第 43 點更正 1），A 的兩份檔案已改好。簡報也會用同樣的說法。
    - 簡報由 A 更新（設定、結果、結論、示範）。B 收到後請核對數字。
    - **想加上「並經兩位作者人工審核」的話，必須真的逐題看過**：A、B 各看 4 題的需求與測試，再一起看固定 SOP。沒看之前不要寫。
45. **期末簡報已更新成 48 個 run 的最終版，請 B 核對數字（2026-12-13 晚）**：
    - 連結：https://canva.link/136bdsdoojyvzug（共 18 頁，第 18 頁是 Q&A 備用頁）。原本「待補」「正式實驗進行中」和開發題的內容都已換掉。
    - **請核對第 10～14、16 頁**，數字來源如下：

      | 頁 | 內容 | 來源 |
      | --- | --- | --- |
      | 10 | RQ1 三組總表、p = 0.0625 | `results/table_rq1.md`、`results/table_cost.md` |
      | 11 | 每題通過率長條圖（兩個 seed 平均）、9／24 個格子兩次不同 | `results/table_rq1.md` |
      | 12 | RQ2：評審相關、偏好、16 組配對比較 | `results/table_rq2.md`、`results/table_judges.md` |
      | 13 | 失敗案例（資料相關分析 g3 seed 0）與審核效果 | `results/case_srdd_data_data_correlation_analyzer_s0.md`、`results/table_review.md` |
      | 14 | RQ3 本機 7B | `results/table_rq3.md` |
      | 16 | 結論、限制、未來工作 | `report/結論.md` |

    - 第 2 頁的 RQ3 改成「本機小模型能否取代雲端（延伸）」，與 README 一致；多模型審核的效果放在第 13 頁，不再叫 RQ3。
    - 第 9 頁已寫明介面規格、驗收測試與固定 SOP 是用 AI 工具產生（第 43、44 點定案的說法）。
    - 發現錯誤請直接改簡報，或寫在 README_A。
    - 第 1 頁已列出兩位作者的姓名學號，請 B 確認自己的資料正確。
    - A 已確認 `.env` 沒有付費金鑰，README_A 第 4 節的完成定義全部達成；簡報的「實付 0 元」可以照講。
46. **簡報補了兩處說明（2026-12-13 晚），備答時請用同樣的說法**：
    - **第 10 頁**「可執行性」改名為「程式可執行性（1–4 分）」，並在頁尾寫出各分數的定義（同 `eval/executability.py`）。它評的是程式，由測試自動判定；第 18 頁 SOP 品質的「可執行性」是 LLM 評審給的 1–5 分，兩者不同。
    - **第 3 頁**加上「多代理＋多 LLM」的說明：多代理＝各角色依 SOP 分工、交接文件與程式，共用同一個主模型；多 LLM＝SOP 另由 Gemini、Nemotron 審核。代理是依 SOP 順序交接，沒有自由對話或協商，不要講得太誇大。
47. **簡報結果部分改成白話版，共 20 頁，頁碼有變（2026-12-13 深夜）**：
    - 謝謝 B 核對完 18 頁（第 37 點）。**結果的數字沿用 B 核對過的版本**，只改說法：標題改成「問題＋答案」，數字旁邊寫出意思。
    - 新的頁碼：10「先看懂這些數字」（新增）、11 RQ1 總表、12 每題長條圖、13 RQ2、14 失敗案例、15 多模型審核（從失敗案例拆出來）、16 RQ3、17 問題與解法、18 結論、19 參考文獻、20 備用頁。
    - **只有這些是新內容，請 B 看一下**：
      - 第 10 頁的名詞說明，特別是 p 值與 ρ 的白話解釋。
      - 第 14 頁左半：解謎路徑 g1 seed 0 只過 2／15 的原因。A 用 Python 3.13 重跑隱藏測試確認：`Puzzle.__init__` 沒有寫 `self.grid = grid`，13 項都是 `AttributeError: 'Puzzle' object has no attribute 'grid'`，通過的 2 項是進度存讀。
      - 第 14 頁下方：模型自己做錯的不重跑，只有 API 額度等外部問題才重跑。
      - 第 18 頁未來工作加了「SOP 改壞時退回修改前的版本」（RQ3 兩題失敗的原因）。
    - 第 1 頁兩位作者的姓名學號由本人提供。「並經人工審核」目前**不加**。
48. **簡報換配色與版面，第 4 頁拿掉程式碼（2026-12-13）**：
    - 底色從白色改成淺灰綠，封面是深綠；拿掉圓角卡片、標題旁的藍色直條和藍色重點框，表格改成只有橫線。**頁數、頁碼、結果數字都沒有變。**
    - **第 4 頁**：原本貼的 JSON 改成「AI 的判斷／所以這樣安排」對照表，內容來自 `runs/srdd_puzzle_game_puzzle_path_finder/g3_ai/0/sop_analysis.json` 與 `sop.json`。左邊四個步驟也改成白話。
    - **第 14 頁**：拿掉 `self.grid = grid` 與 `main.py`，改寫成「忘了把地圖存起來」「主程式沒有提供規定的 3 個功能」。
    - 第 3、5、6、9、18 頁只把 `main.py`、`pytest`、`docs／code／tests`、α 等用語換成白話，意思不變。
    - 請 B 看一下第 4、14 頁的文字。
49. **簡報配色改成米色底＋深藍（2026-12-13）**：取代第 48 點的灰綠色。只換顏色，文字、數字、頁碼都沒有變，B 不用重新核對。
50. **簡報重新設計版面（2026-12-13）**：頁數和頁碼不變（20 頁），實驗數字沒有改。三組固定用同一套顏色：無 SOP 黃、人工 SOP 紅、AI SOP 藍。請 B 看一下這幾頁：
    - 第 1 頁：封面右側 48 格是 `results/results.csv` 的真實結果（每列一題、每組兩格是 seed 0 和 1；淺色全過、藍色部分通過、紅色是 0/15 和 2/15）。
    - 第 2、8 頁：流程改成方塊圖；第 5、7 頁：下方各加一條流程圖。
    - 第 13、14、15、16 頁：「幾分之幾」改成一格一格的圖。第 15 頁補上審核前後平均 4.67 → 4.66。
    - 第 18 頁：結論改寫成四句短句，意思不變。
51. **簡報改成亮色系（2026-12-14）**：取代第 49、50 點的配色。底色是天空藍，重點色是珊瑚紅。頁數、頁碼、實驗數字都沒有變。三組新的固定顏色：無 SOP 淺藍、人工 SOP 深藍、AI SOP 珊瑚紅。左側深藍邊條拿掉，章節編號改成標題左邊的紅色標籤，頁碼移到右下角。請 B 看一下這三頁：
    - 第 1 頁：封面右側的 48 格圖拿掉，改成大字「48 次實驗」。
    - 第 12 頁：長條圖改成表格，直接寫出每題每組的平均通過率；白色是滿分，黃色越深代表失分越多。
    - 第 13 頁：小方格改成大數字 15／16（評審給 AI SOP 較高分）和 0／16（實際測試 AI SOP 贏的組數）。
52. **簡報配色改回最早的藍色系（2026-12-14）**：取代第 51 點的天空藍加珊瑚紅。內頁是淡藍底，封面和最後的「謝謝聆聽」是深藍。三組顏色：無 SOP 綠、人工 SOP 橘、AI SOP 藍。頁數、頁碼、實驗數字都沒有變。請 B 看一下這兩頁：
    - 第 1 頁：48 格真實結果放回封面，並加上圖例（全過／部分通過／幾乎沒過）。第 51 點的「48 次實驗」大字拿掉。
    - 第 12 頁：表格保留，改成藍色越深代表失分越多。
    - 第 13 頁的大數字 15／16 和 0／16 保留，只換顏色。
53. **第 2 頁配色再調整，三組顏色改成同一個藍色系（2026-12-14）**：取代第 52 點的綠、橘、藍。現在是無 SOP 淺藍、人工 SOP 深藍、AI SOP 亮藍。只換顏色，文字和數字都沒有變。
    - 第 2 頁：下方的研究問題區塊從深藍底改成白底。
    - 第 8、12、14 頁：用到三組顏色的地方一起換。第 8 頁多出來的「演算法設計師」改成白底，第 14 頁沒通過的格子改成白色。
54. **第 6 頁重做，改成說明「兩層測試」（2026-12-14）**：標題改成「實作③：兩層測試」，頁數和頁碼不變。請 B 看一下內容對不對：
    - 第一層是自我測試，用來修程式：AI 寫程式 → AI 寫測試 → 隔離執行 → 沒過就修正，最多 2 輪，三組上限相同。
    - 第二層是隱藏驗收測試，用來打分數：15 項，AI 看不到，三組用同一份，算通過率後換算成 1–4 分。
    - 頁面下方寫了「8 題的參考解答都是 15／15」，A 在 2026-12-14 用 `python -m eval.check_tasks` 重跑確認過。
55. **簡報最後加了 5 頁 Q&A 補充頁，共 26 頁（2026-12-14）**：第 1～19 頁沒有變。第 20 頁是後來加的「Thank you very much!」，A 這次沒有動。原本的備用頁「SOP 品質怎麼評分？」現在是第 21 頁。請 B 核對第 22～26 頁的數字：

    | 頁 | 內容 | 來源 |
    | --- | --- | --- |
    | 22 | 主表：三組整體結果（平均 ± 標準差） | `results/table_rq1.md`、`results/table_cost.md`、`results/results.csv` |
    | 23 | 主表明細：48 次的通過項數、可執行性分數、修正輪數 | `results/results.csv` |
    | 24 | 統計檢定：四項比較的 W 與 p | `results/table_rq1.md` |
    | 25 | SOP 四個面向的平均分、α、與通過率的相關 | `results/results.csv`、`results/table_agreement.md`、`results/table_rq2.md` |
    | 26 | 16 份 AI SOP 各安排了哪些角色 | `results/sop_stats.md` |

    - 第 23 頁資料相關分析 AI SOP 第 1 次寫「0%＊」：`results.csv` 記的是 0／8，因為程式缺少規定的功能，測試無法執行。
