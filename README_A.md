# README_A — 生成系統（給 Claude Code 執行）

> 你是負責「成員 A」部分的 Claude Code。請依本文件從上到下實作。
> 本專案由兩人平行開發，**另一位成員 B 同時在同一個 repo 開發題目、基準組與評估**。
> 你只能修改「你的檔案範圍」內的檔案；共用格式（第 2 節）不得自行更改。

---

## 0. 專案背景（一段話）

研究題目：**AI 自動生成 SOP 的多 LLM 代理軟體開發框架**。
輸入一段自然語言軟體需求 → SOP 生成代理依專案特性自動產生 SOP（角色、順序、輸入輸出、驗收標準）→ 多個不同家族的模型交叉審核 SOP → 執行器依 SOP 動態分派角色逐步產出文件與程式 → 測試失敗時回饋修正（有最大迭代次數）。
題目取自 ChatDev 的 SRDD 資料集（B 負責挑題與寫驗收測試）。
實驗比較三組：g1 無 SOP（B 負責）、g2 人工固定 SOP（你負責執行流程，SOP 檔由 B 提供）、g3 AI 產生 SOP（你負責）。

**你的終點**：`run_task(task_dir, group, out_dir, model, seed)` 能對 g2、g3 產出完全符合第 2 節格式的 `runs/` 資料夾。

---

## 1. 你的檔案範圍

| 可以建立／修改 | 不可修改（屬於 B） |
| --- | --- |
| `common/`（你是擁有者）、`agents/`、`executor/`、`tasks/_dev/`、`tests_internal/`、`scripts/` | `tasks/`（`_dev` 以外）、`baseline/`、`eval/`、`experiments/`、`results/`、`fixtures/`、`tests_b/` |

- `runs/`、`.cache/`、`.env` 加入 `.gitignore`。
- 每完成一個步驟就 commit，訊息以 `[A]` 開頭。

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

### 步驟 A1：環境與 `common/`
1. 建 `requirements.txt`：`openai google-genai pydantic>=2 python-dotenv pytest pytest-timeout tenacity`（`openai` 套件只用來呼叫 Groq、OpenRouter、Ollama 的 OpenAI 相容端點，不使用 OpenAI 付費 API）
2. `.env.example`（模型 ID 以主控台實際顯示為準；RPM 預設值偏保守，依實際額度調整）：
   ```
   GOOGLE_API_KEY=
   GROQ_API_KEY=
   OPENROUTER_API_KEY=
   MAIN_MODEL=groq/qwen/qwen3.8-27b
   FALLBACK_MAIN_MODEL=
   REVIEWER_MODELS=gemini-3.5-flash-lite,openrouter/nvidia/nemotron-3-ultra-550b-a55b:free
   JUDGE_MODELS=groq/openai/gpt-oss-120b,ollama/phi4-mini-8k,openrouter/meta/muse-ember-1.1:free
   RPM_GEMINI=8
   RPM_GROQ=20
   RPM_OPENROUTER=15
   ```
3. `common/config.py`：照 2.4，用 python-dotenv 讀環境變數。
4. `common/llm.py`：
   - 依模型名稱前綴分派供應商（照 2.7 的表：`gemini-` → google-genai；`groq/`、`openrouter/`、`ollama/` → `openai.OpenAI(base_url=..., api_key=...)`，送出前去掉前綴）。
   - 節流：每個供應商一個簡單的 token bucket，依 `RPM_LIMITS` 控制每分鐘請求數（多執行緒、多行程共用時用檔案鎖 `.cache/ratelimit/{provider}.lock`）。
   - 重試：tenacity 指數退避，最多 5 次；單次 timeout 雲端 120 秒、`ollama/` 300 秒（CPU 較慢）；429 等待時間至少 20 秒，若回應帶 `Retry-After` 就照它等。
   - 判斷每日額度用盡（錯誤訊息含 `per day`、`RPD`、`daily`、`quota` 等字樣且重試仍失敗）→ 拋出 `QuotaExhausted(provider, model)`；不要無限重試。
   - 價格表 `PRICES = {model: (input_per_1M, output_per_1M)}` 填各模型的**付費方案**官方價格，用來算「等價成本」；`ollama/` 一律 0；未知模型記 0 並 `warnings.warn`。
   - 磁碟快取：key = sha256(model, messages, temperature, seed, json_mode)，存 `.cache/{key}.json`；命中時**不呼叫 API、不扣額度**，仍寫一行 log（`cost_usd` 記原值、`latency_s` 記 0）。
   - Gemini 的 `json_mode` 用 `response_mime_type="application/json"`；OpenAI 相容端點用 `response_format={"type":"json_object"}`，若該模型不支援就改成在 prompt 要求只輸出 JSON 並自行擷取第一個 `{...}`。
   - Qwen3 主模型：關閉思考模式（見 2.7），回傳前用正規表示式刪掉 `<think>...</think>`。
   - `log_path` 非 None 時 append 一行 JSON（2.3 格式）。
5. `common/sop_schema.py`：`validate_sop` 至少檢查：
   - pydantic 結構正確；step id 不重複；
   - 每個 input 若不是 `"requirement"`，必須是「更前面某步驟」的 output；
   - `next` 若有，指向的 id 存在；
   - 至少一個步驟的 output 含 `.py`（非 test_）；
   - 至少一個步驟的 output 含 `test_*.py`（否則修正迴圈沒有測試可跑）。
6. `common/parse.py`：實作 `parse_files`；若完全找不到 `### FILE:`，退回把第一個 code block 當 `main.py`。
7. `tests_internal/test_common.py`：parse_files 3 個案例、validate_sop 正確與錯誤各 2 個案例。

**驗收**：`pytest tests_internal -q` 全過；寫 `scripts/ping_models.py`，對 `MAIN_MODEL`、2 個 `REVIEWER_MODELS`、3 個 `JUDGE_MODELS` 各呼叫一次 `say hi`，六個都有回應、回應中沒有 `<think>`，且 log 檔每個模型各有一行。

### 步驟 A2：開發用題目
在 `tasks/_dev/` 建 2 題（照 2.2 格式，可附簡單 acceptance 供自測）：
- `dev_calc`：命令列四則運算計算機，介面 `def evaluate(expr: str) -> float`。
- `dev_todo`：待辦清單 CLI，資料存 `todo.json`，介面 `add_task(title) -> int`、`delete_task(id) -> bool`、`complete_task(id) -> bool`、`list_tasks() -> list[dict]`。

### 步驟 A3：SOP 生成代理 `agents/sop_generator.py`
- `generate_sop(requirement: str, model, seed, log_path) -> dict`
- System prompt 要點：
  1. 先分析專案特性（規模、是否需要 UI、是否需資料儲存、是否需要資料庫、主要風險）。
  2. 依特性決定需要的角色與順序，**不需要的階段要省略、需要的特殊角色要新增**。
  3. 每步填 `role / instruction / input / output / acceptance / next`。
  4. 必須有「工程師類」步驟產出程式、「測試類」步驟產出 `test_*.py`，測試步驟的 `next` 填 `"on_test_fail: <工程師步驟 id>"`。
  5. 必須遵守需求中的「介面規格」。
  6. 只輸出 JSON（`json_mode=True`）。
- 附 few-shot 範例（待辦清單網頁：需求分析 → UI 設計師 → 工程師 → 測試員）。
- 驗證失敗：把 `validate_sop` 錯誤訊息附回對話重產，最多 3 次；仍失敗則丟出 `SOPGenerationError`。

### 步驟 A4：通用角色代理 `agents/role_agent.py`
- `run_role(step: Step, inputs: dict[str, str], requirement: str, model, seed, log_path, feedback: str | None = None) -> dict[str, str]`
- System：「你是{role}。任務：{instruction}。驗收標準：{acceptance}。只用 Python 標準函式庫。必須遵守需求的介面規格。」
- User：需求全文 + 每個 input 檔案全文（標上檔名）+（若有）feedback（測試錯誤與目前程式碼）。
- 要求依 2.5 格式輸出**每一個** output 檔；用 `parse_files` 解析；缺檔就追問一次。

### 步驟 A5：沙盒 `executor/sandbox.py`
- `smoke_run(code_dir) -> (ok: bool, stderr: str)`：`python -c "import main"`，10 秒 timeout，抓 SyntaxError / ImportError / 例外。
- `run_pytest(code_dir, tests_dir) -> dict`：把 tests 複製到 code_dir 的臨時副本，執行 `python -m pytest -q --timeout=30 --junitxml=report.xml`，整體 timeout 120 秒；回傳 `{passed, total, output}`（output 截最後 4000 字元）。

### 步驟 A6：SOP 執行器與修正迴圈 `executor/sop_runner.py`
- `execute_sop(sop, requirement, workdir, model, seed, log_path) -> dict`
- 依 step 順序：收集 inputs（`requirement` 或 workdir 中的檔案）→ `run_role` → 依副檔名寫入 `docs/`、`tests/`、`code/`。
- 遇到測試步驟後：`smoke_run` + `run_pytest(code/, tests/)`；若失敗且 `next` 為 `on_test_fail: N`（沒寫就用最後一個產出 .py 的步驟），把錯誤訊息與目前程式交給步驟 N 的角色修正，再重跑測試；最多 `MAX_ITER` 次。
- 回傳 `{iterations, self_tests_passed, self_tests_total}`。

### 步驟 A7：多模型審核 `agents/sop_reviewer.py`
- `review_sop(requirement, sop, reviewer_models, seed, log_path) -> list[dict]`：每個審核模型 temperature=0、json_mode，回傳 `{"approve": bool, "issues": [str]}`。
- `refine_sop(...)`：任一不通過 → 把所有 issues 交給 SOP 生成代理修正（修正後也要過 `validate_sop`），最多 `REVIEW_ROUNDS` 輪。

### 步驟 A8：`executor/run.py` 的 `run_task`
- 建 `out_dir`（= `runs/{task_id}/{group}/{seed}/`）；讀 `requirement.md`；**不可讀 `acceptance/`、`_reference/`**。
- `g3_ai`：generate → 存 `sop_draft.json` → review/refine → 存 `reviews.json`、`sop.json`、`sop.md` → execute。
- `g2_human`：讀 `baseline/human_sop.json`（若不存在，用 `executor/fallback_human_sop.json`，內容為 PM 寫 prd.md → 架構師寫 design.md → 專案經理寫 tasks.md → 工程師寫程式 → 測試員寫測試、失敗回工程師）→ 存 `sop.json`、`sop.md` → execute。
- `g1_nosop`：丟出 `NotImplementedError("g1 由 B 的 baseline/no_sop.py 負責")`。
- 全程 try/except：任何例外都寫 `meta.json`（`status="failed"`、`error=repr(e)`）；整題超過 45 分鐘（免費方案較慢）→ `status="timeout"`。
- **例外：`QuotaExhausted` 不寫 meta.json**（刪掉該 run 的半成品資料夾後重新拋出），讓批次腳本知道要停、隔天續跑時會重做這一題。
- 從 `log.jsonl` 加總 tokens、cost；記錄總時間。
- 提供 CLI：`python -m executor.run --task tasks/_dev/dev_todo --group g3_ai --seed 0`。

**驗收**：`_dev` 兩題 × g2、g3 × seed 0 全部產出符合 2.3 的資料夾；故意讓迴圈觸發至少一次（可暫時把工程師 prompt 改差確認），`iterations` 有被記錄。

### 步驟 A9（整合當天）
- 把 `run_task` 推上 main，告知 B。
- 與 B 用 2 題正式題目 × 3 組 × seed 0 試跑；修格式問題。
- 正式實驗規模（方案 C，因主模型每日 token 上限而縮小）：8 題 × 3 組 × seed 0，`MAX_ITER=2`、`REVIEW_ROUNDS=1`。
- 全部實驗期間處理 `status=failed` 中屬於程式 bug 的部分（修完只重跑那些組合）。

### 步驟 A10（第 3 天）
- `scripts/case_study.py`：對指定題目輸出 g2 與 g3 的 SOP 對照 Markdown（角色、步驟數、被省略／新增的步驟、最終測試結果）。
- `scripts/sop_stats.py`：統計所有 g3 SOP 的角色出現次數、步驟數分布，輸出 Markdown 表（展示「不同題目產生不同流程」）。
- README.md（正式版）：安裝、設定 `.env`、跑單題、跑全部（指向 B 的 `experiments/run_all.py`）。

---

## 4. 完成定義
- [x] `pytest tests_internal -q` 全過
- [x] `python -m executor.run --task tasks/_dev/dev_todo --group g3_ai --seed 0` 產出完整資料夾
- [x] g2 同上
- [x] 任何錯誤都不會讓 `run_task` 拋出到外層（都寫成 meta）
- [x] 系統從未讀取 `acceptance/` 或 `_reference/`
- [x] 整個流程只呼叫 2.7 列出的免費端點；`.env` 沒有任何付費金鑰（A 本人於 2026-12-13 確認）

---

## 5. 來自 B 的通知（由 B 維護，A 只需閱讀；第 2 節共用約定不變）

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
