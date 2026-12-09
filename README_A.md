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
MAIN_MODEL: str            # 三組共用的主模型，環境變數 MAIN_MODEL（例：gemini-flash 系列中免費每日額度最高者）
REVIEWER_MODELS: list[str] # 審核用，2 個，與主模型不同家族；環境變數 REVIEWER_MODELS（逗號分隔）
JUDGE_MODELS: list[str]    # 評分用，3 個，不含主模型家族；環境變數 JUDGE_MODELS
FALLBACK_MAIN_MODEL: str | None  # 主模型每日額度用完時才用；環境變數，可空
MAX_ITER = 3
REVIEW_ROUNDS = 2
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

| 前綴 | 供應商 | 端點 | 金鑰環境變數 | 用途 |
| --- | --- | --- | --- | --- |
| `gemini-` | Google AI Studio 免費方案 | google-genai SDK | `GOOGLE_API_KEY` | 主模型 |
| `groq/` | Groq 免費方案 | OpenAI 相容 `https://api.groq.com/openai/v1` | `GROQ_API_KEY` | 審核、評分 |
| `openrouter/`（模型 ID 以 `:free` 結尾） | OpenRouter 免費模型 | OpenAI 相容 `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | 備用（每日額度很少） |
| `ollama/` | 本機 Ollama | OpenAI 相容 `http://localhost:11434/v1` | 無 | 評分備用、RQ3 |

- 模型 ID 會變動：開工時到各家主控台的模型清單與 Limits 頁確認實際可用的免費模型與額度，填進 `.env`，**不要寫死在程式裡**。
- 家族分配建議：主模型 = Google（Gemini）；審核 2 個 = Groq 上的 Meta Llama + Groq 上另一個非 Google、非 Meta 家族的開源模型；評分 3 個 = 上述兩個 + Ollama 本機的另一家族模型（例如 Mistral 或 Phi）。評分模型不可與主模型同家族（所以不用 Gemma）。
- 免費方案會被限速：每次 API 呼叫前依 `RPM_LIMITS` 節流；遇到 429 先指數退避重試。若錯誤訊息顯示是**每日額度用盡**，`call()` 拋出 `common.llm.QuotaExhausted`，批次腳本收到後停止派新工作、等隔天續跑（主模型可改用 `FALLBACK_MAIN_MODEL`，但同一題三組必須用同一個主模型，換模型時整題重跑並記錄）。
- 快取非常重要：所有重跑都先查 `.cache/`，避免浪費免費額度。
- 成本指標：實際花費一律為 0。`log.jsonl` 的 `cost_usd` 記錄「若改用付費方案的等價成本」（依 `common/llm.py` 的 `PRICES` 表，填各家官方付費價格），報告中說明這是估算值。
- Gemini 免費方案的資料可能被 Google 用於改進產品；不要在 prompt 放任何個人或機密資料。

---

## 3. 實作步驟

### 步驟 A1：環境與 `common/`
1. 建 `requirements.txt`：`openai google-genai pydantic>=2 python-dotenv pytest pytest-timeout tenacity`（`openai` 套件只用來呼叫 Groq、OpenRouter、Ollama 的 OpenAI 相容端點，不使用 OpenAI 付費 API）
2. `.env.example`：`GOOGLE_API_KEY= GROQ_API_KEY= OPENROUTER_API_KEY= MAIN_MODEL= FALLBACK_MAIN_MODEL= REVIEWER_MODELS= JUDGE_MODELS= RPM_GEMINI=10 RPM_GROQ=25 RPM_OPENROUTER=15`（RPM 預設值偏保守，依主控台實際額度調整）
3. `common/config.py`：照 2.4，用 python-dotenv 讀環境變數。
4. `common/llm.py`：
   - 依模型名稱前綴分派供應商（照 2.7 的表：`gemini-` → google-genai；`groq/`、`openrouter/`、`ollama/` → `openai.OpenAI(base_url=..., api_key=...)`，送出前去掉前綴）。
   - 節流：每個供應商一個簡單的 token bucket，依 `RPM_LIMITS` 控制每分鐘請求數（多執行緒、多行程共用時用檔案鎖 `.cache/ratelimit/{provider}.lock`）。
   - 重試：tenacity 指數退避，最多 5 次；單次 timeout 120 秒；429 等待時間至少 20 秒，若回應帶 `Retry-After` 就照它等。
   - 判斷每日額度用盡（錯誤訊息含 `per day`、`RPD`、`daily`、`quota` 等字樣且重試仍失敗）→ 拋出 `QuotaExhausted(provider, model)`；不要無限重試。
   - 價格表 `PRICES = {model: (input_per_1M, output_per_1M)}` 填各模型的**付費方案**官方價格，用來算「等價成本」；`ollama/` 一律 0；未知模型記 0 並 `warnings.warn`。
   - 磁碟快取：key = sha256(model, messages, temperature, seed, json_mode)，存 `.cache/{key}.json`；命中時**不呼叫 API、不扣額度**，仍寫一行 log（`cost_usd` 記原值、`latency_s` 記 0）。
   - Gemini 的 `json_mode` 用 `response_mime_type="application/json"`；OpenAI 相容端點用 `response_format={"type":"json_object"}`，若該模型不支援就改成在 prompt 要求只輸出 JSON 並自行擷取第一個 `{...}`。
   - `log_path` 非 None 時 append 一行 JSON（2.3 格式）。
5. `common/sop_schema.py`：`validate_sop` 至少檢查：
   - pydantic 結構正確；step id 不重複；
   - 每個 input 若不是 `"requirement"`，必須是「更前面某步驟」的 output；
   - `next` 若有，指向的 id 存在；
   - 至少一個步驟的 output 含 `.py`（非 test_）。
6. `common/parse.py`：實作 `parse_files`；若完全找不到 `### FILE:`，退回把第一個 code block 當 `main.py`。
7. `tests_internal/test_common.py`：parse_files 3 個案例、validate_sop 正確與錯誤各 2 個案例。

**驗收**：`pytest tests_internal -q` 全過；執行 `python -c "from common.llm import call; from common.config import *; print(call(MAIN_MODEL,[{'role':'user','content':'say hi'}], log_path='/tmp/l.jsonl'))"` 有回應且 `/tmp/l.jsonl` 有一行。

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
- 全部實驗期間處理 `status=failed` 中屬於程式 bug 的部分（修完只重跑那些組合）。

### 步驟 A10（第 3 天）
- `scripts/case_study.py`：對指定題目輸出 g2 與 g3 的 SOP 對照 Markdown（角色、步驟數、被省略／新增的步驟、最終測試結果）。
- `scripts/sop_stats.py`：統計所有 g3 SOP 的角色出現次數、步驟數分布，輸出 Markdown 表（展示「不同題目產生不同流程」）。
- README.md（正式版）：安裝、設定 `.env`、跑單題、跑全部（指向 B 的 `experiments/run_all.py`）。

---

## 4. 完成定義
- [ ] `pytest tests_internal -q` 全過
- [ ] `python -m executor.run --task tasks/_dev/dev_todo --group g3_ai --seed 0` 產出完整資料夾
- [ ] g2 同上
- [ ] 任何錯誤都不會讓 `run_task` 拋出到外層（都寫成 meta）
- [ ] 系統從未讀取 `acceptance/` 或 `_reference/`
- [ ] 整個流程只呼叫 2.7 列出的免費端點；`.env` 沒有任何付費金鑰
