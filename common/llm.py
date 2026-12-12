"""統一的 LLM 呼叫入口（只使用 README 2.7 列出的免費端點）。

- 依模型前綴分派供應商：gemini- / groq/ / openrouter/ / ollama/
- 每個供應商依 RPM_LIMITS 節流（跨執行緒、跨行程共用檔案鎖）
- tenacity 指數退避重試；每日額度用盡時拋出 QuotaExhausted
- 磁碟快取（key 含 seed）；命中時不呼叫 API，仍寫一行 log
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
import warnings
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from tenacity import RetryCallState, Retrying, retry_if_exception, stop_after_attempt

from common.config import CACHE_DIR, RPM_LIMITS

TIMEOUT_S = 120          # 雲端單次 timeout
OLLAMA_TIMEOUT_S = 300   # 本機 CPU 較慢
MAX_CONTINUATIONS = 8    # 輸出被截斷時最多接續幾次

# 單次輸出 token 上限（環境變數 MAX_OUTPUT_TOKENS_GROQ 等）。
# Groq 免費方案有「每分鐘輸出 token」(OTPM 1000) 限制，原本單次設 900、超過的部分靠接續補完；但 Groq 不支援
# 「接著 assistant 訊息寫下去」，接續時模型常從頭重寫，實測大檔案接續 8 次仍寫不完、輸入量累加到單步 4 萬 token 以上。
# 2026-12-11 實測：每分鐘的額度還有空時，Groq 接受單次輸出 3000 token 以上（之後的請求依 retry-after 等待），
# 所以改成單次 8000，一般輸出一次寫完；Cloudflare 不設上限（使用端點預設，實測單次可輸出 3000 token 以上）。
_DEFAULT_MAX_OUTPUT = {"groq": 8000}


def _max_output_tokens(provider: str) -> Optional[int]:
    raw = os.getenv(f"MAX_OUTPUT_TOKENS_{provider.upper()}", "").strip()
    if raw:
        try:
            return int(raw) if int(raw) > 0 else None
        except ValueError:
            pass
    return _DEFAULT_MAX_OUTPUT.get(provider)


_CONTINUE_HINT = ("你的輸出因長度限制被截斷了。請從中斷處直接接著輸出剩下的內容：不要重複已輸出的部分，"
                  "不要重新開始，不要加任何說明。")


def _continue_hint(text: str) -> str:
    """接續提示，附上前文最後一行，讓模型從那裡接著寫而不是從頭重寫。"""
    last = next((ln for ln in reversed(text.split("\n")) if ln.strip()), "")
    if not last:
        return _CONTINUE_HINT
    return _CONTINUE_HINT + f"\n已輸出內容的最後一行是：\n{last[-200:]}\n請緊接在這一行之後繼續（若這行只寫了一半，從斷掉的地方補完）。"


# 接續時送回的「已輸出內容」上限：Groq 免費方案每分鐘輸入上限（ITPM）約 7000 tokens，
# 每次接續都把已輸出的全部內容送回會越來越大（實測一次寫程式＋測試時第 5 次接續就超過），
# 因此估算輸入量，超過預算時只送回已輸出內容的最後一段（拼接時仍用完整內容）。
CONTINUE_INPUT_BUDGET = {"groq": int(os.environ.get("MAX_INPUT_TOKENS_GROQ", "5000"))}
CONTINUE_MIN_TAIL_TOKENS = 1200
_OMITTED_NOTE = "（前面已輸出的內容因長度限制省略；以下是最後一段）\n"


def _est_tokens(text: str) -> int:
    """粗估 token 數（偏保守）：ASCII 約 3.5 字元一個 token，中文等非 ASCII 字元一字一個。"""
    ascii_n = sum(1 for ch in text if ord(ch) < 128)
    return int(ascii_n / 3.5 + (len(text) - ascii_n)) + 1


def _looks_looping(text: str, window: int = 600) -> bool:
    """輸出陷入重複迴圈：最後 window 個字元（去掉空白差異）在前文中已完整出現過。
    模型寫困難的測試時偶爾會在註解裡反覆重寫同一段推理直到輸出上限，這時再接續只會繼續重複、白白消耗額度。"""
    norm = re.sub(r"\s+", " ", text)
    if len(norm) < window * 3:
        return False
    tail = norm[-window:]
    return norm.find(tail) < len(norm) - window


def _continuation_prefix(provider: str, messages: List[dict], text: str, hint: str) -> str:
    """接續請求中 assistant 訊息的內容：預算內送全部，超過就只送最後一段。"""
    budget = CONTINUE_INPUT_BUDGET.get(provider)
    if not budget:
        return text
    base = sum(_est_tokens(str(m.get("content") or "")) + 8 for m in messages) + _est_tokens(hint) + 16
    room = max(CONTINUE_MIN_TAIL_TOKENS, budget - base)
    if _est_tokens(text) <= room:
        return text
    lines, kept, used = text.split("\n"), [], _est_tokens(_OMITTED_NOTE)
    for line in reversed(lines):
        cost = _est_tokens(line) + 1
        if kept and used + cost > room:
            break
        kept.append(line)
        used += cost
    return _OMITTED_NOTE + "\n".join(reversed(kept))


MAX_ATTEMPTS = 5
MIN_429_WAIT_S = 20
MAX_BACKOFF_S = 120
MAX_WAIT_S = 300   # 429 建議等待超過這個秒數（例如每日額度）就不等了，視為額度用盡

OPENAI_COMPAT = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "ollama": ("http://localhost:11434/v1", None),
    # Cloudflare Workers AI：網址含帳戶 ID，依金鑰自動查詢（見 _cloudflare_base_url）
    "cloudflare": (None, "CLOUDFLARE_API_KEY"),
}
CLOUDFLARE_API = "https://api.cloudflare.com/client/v4"
_cf_accounts: Dict[str, str] = {}


def _cloudflare_base_url(key: str, key_index: int) -> str:
    """Cloudflare 的 OpenAI 相容網址需要帳戶 ID：先看 CLOUDFLARE_ACCOUNT_ID（第 2 把起 CLOUDFLARE_ACCOUNT_ID2…），
    沒設就用金鑰查詢它能用的第一個帳戶。"""
    env = "CLOUDFLARE_ACCOUNT_ID" + (str(key_index + 1) if key_index else "")
    acc = (os.getenv(env) or "").strip() or _cf_accounts.get(key)
    if not acc:
        import httpx
        try:
            r = httpx.get(f"{CLOUDFLARE_API}/accounts", headers={"Authorization": f"Bearer {key}"}, timeout=30)
            res = r.json().get("result") or []
        except Exception as e:  # noqa: BLE001
            raise _CallError(f"Cloudflare 查詢帳戶失敗：{type(e).__name__}", retryable=True) from e
        if not res:
            raise _CallError(f"Cloudflare 第 {key_index + 1} 把金鑰查不到帳戶（HTTP {r.status_code}）；可在 .env 設定 {env}")
        acc = res[0]["id"]
    _cf_accounts[key] = acc
    return f"{CLOUDFLARE_API}/accounts/{acc}/ai/v1"

# 備用金鑰：GROQ_API_KEY 之外，可再設 GROQ_API_KEY2（或 GROQ_API_KEY_2）…；
# 某把金鑰的某個模型回報每日／額度用盡時，改用下一把，並記錄 KEY_COOLDOWN_S 秒內不再先試它。
MAX_EXTRA_KEYS = 8
KEY_COOLDOWN_S = 3600

# 「若改用付費方案的等價成本」用的價格表：(input 每 1M tokens 美元, output 每 1M tokens 美元)。
# 實際花費一律為 0（全部用免費方案）；這裡是各模型「付費方案」的標準價格（非批次、非快取），只用來算等價成本。
# openrouter/<id>:free 會改查同名的非 free 版本；ollama/ 一律 0；查不到的模型記 0 並警告。
# 價格查詢日期：2026-12-10。更新價格後可用 scripts/recompute_costs.py 重算既有 run 的成本，不必重跑。
PRICE_DATE = "2026-12-10"
PRICES: Dict[str, Tuple[float, float]] = {
    # 主模型。Groq 官方模型表（Preview Models）：https://console.groq.com/docs/models
    "groq/qwen/qwen3.8-27b": (0.80, 4.00),
    # 同一個主模型改由 Cloudflare 提供時，等價成本沿用同一個價格，各題成本才能直接比較
    "cloudflare/@cf/qwen/qwen3.8-27b": (0.80, 4.00),
    # 評分 1。Groq 官方模型表（Production Models）：https://console.groq.com/docs/models
    "groq/openai/gpt-oss-120b": (0.33, 0.71),
    # 審核 1。Google 官方價格頁（Paid tier, Standard）：https://ai.google.dev/gemini-api/docs/pricing
    "gemini-3.5-flash-lite": (0.30, 2.50),
    # 審核 2。OpenRouter 模型頁列出多家供應商，取最低價供應商（OpenRouter 預設依價格路由）：
    # https://openrouter.ai/nvidia/nemotron-3-ultra-550b-a55b （範圍 $0.25–0.75 / $2.00–3.30）
    "openrouter/nvidia/nemotron-3-ultra-550b-a55b": (0.25, 2.00),
    # 評分 3。OpenRouter 尚無付費路由；採 Meta 公布的 Muse Ember 1.1 定價（2026-12-16 起生效，
    # 來源為報導 Meta 定價文件的新聞，非 Meta 官方頁面）
    "openrouter/meta/muse-ember-1.1": (0.07, 0.35),
    # 評分 2：ollama/phi4-mini-8k 為本機模型，一律 0（見 price_of）
}

_DAILY_RE = re.compile(r"per[\s_-]?day|\brpd\b|\btpd\b|daily", re.IGNORECASE)
_QUOTA_RE = re.compile(r"quota|resource[_\s]?exhausted", re.IGNORECASE)
_MINUTE_RE = re.compile(r"per[\s_-]?minute|\b[IO]?TPM\b|\bRPM\b", re.IGNORECASE)
MAX_MINUTE_WAIT_S = 900   # 每分鐘上限（例如一次輸出很長之後的 OTPM）要等的時間可能超過 MAX_WAIT_S，但不是每日額度
_CF_TRANSIENT_RE = re.compile(r"capacity|temporar|try again|\b3040\b", re.IGNORECASE)
_CF_QUOTA_RE = re.compile(r"neurons|daily free allocation|\b4006\b", re.IGNORECASE)


class QuotaExhausted(Exception):
    """供應商的每日免費額度已用盡；批次腳本收到後應停止派工、隔天續跑。"""

    def __init__(self, provider: str, model: str, message: str = ""):
        self.provider = provider
        self.model = model
        self.message = message
        super().__init__(f"{provider} 每日額度用盡（model={model}）{': ' + message if message else ''}")

    def __reduce__(self):
        # 讓例外能在 ProcessPoolExecutor 的子行程與主行程之間傳遞（預設的 pickle 會用錯參數重建）
        return (type(self), (self.provider, self.model, self.message))


class _CallError(Exception):
    """供應商呼叫錯誤的統一包裝，供重試判斷用。"""

    def __init__(self, message: str, status: Optional[int] = None,
                 retry_after: Optional[float] = None, retryable: bool = False, too_large: bool = False):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.retryable = retryable
        self.too_large = too_large

    @property
    def is_rate_limit(self) -> bool:
        return self.status == 429 or "RESOURCE_EXHAUSTED" in str(self)

    @property
    def looks_daily(self) -> bool:
        return self.is_rate_limit and bool(_DAILY_RE.search(str(self)))

    @property
    def per_minute(self) -> bool:
        return self.is_rate_limit and bool(_MINUTE_RE.search(str(self))) and not _DAILY_RE.search(str(self))

    @property
    def long_wait(self) -> bool:
        limit = MAX_MINUTE_WAIT_S if self.per_minute else MAX_WAIT_S
        return self.is_rate_limit and (self.retry_after or 0) > limit

    @property
    def looks_quota(self) -> bool:
        return self.is_rate_limit and (bool(_DAILY_RE.search(str(self)) or _QUOTA_RE.search(str(self)))
                                       or self.long_wait)


# ---------------------------------------------------------------- 供應商分派

def provider_of(model: str) -> str:
    if not model:
        raise ValueError("模型名稱為空：請在 .env 設定 MAIN_MODEL / REVIEWER_MODELS / JUDGE_MODELS")
    if model.startswith("gemini-"):
        return "gemini"
    for p in ("groq", "openrouter", "ollama", "cloudflare"):
        if model.startswith(p + "/"):
            return p
    raise ValueError(f"不支援的模型前綴：{model!r}（只允許 gemini- / groq/ / openrouter/ / ollama/ / cloudflare/）")


def _strip_prefix(model: str, provider: str) -> str:
    return model if provider == "gemini" else model[len(provider) + 1:]


# ---------------------------------------------------------------- 節流

@contextmanager
def _file_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+b") as f:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            while True:
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


_thread_locks: Dict[str, threading.Lock] = {}
_thread_locks_guard = threading.Lock()


def _throttle(provider: str) -> None:
    """Token bucket：容量 1、補充速率 rpm/60 個/秒，等同相鄰請求至少間隔 60/rpm 秒。

    狀態（下一個可用時間點）存在 .cache/ratelimit/{provider}.json，以檔案鎖跨行程共用。
    """
    rpm = RPM_LIMITS.get(provider)
    if not rpm or rpm <= 0:
        return  # 例如 ollama：本機不節流
    interval = 60.0 / rpm
    rl_dir = CACHE_DIR / "ratelimit"
    state_path = rl_dir / f"{provider}.json"
    with _thread_locks_guard:
        tlock = _thread_locks.setdefault(provider, threading.Lock())
    with tlock, _file_lock(rl_dir / f"{provider}.lock"):
        try:
            next_ok = float(json.loads(state_path.read_text("utf-8"))["next_ok"])
        except Exception:
            next_ok = 0.0
        now = time.time()
        if next_ok > now + interval * 2:  # 時鐘異常時避免卡死
            next_ok = now
        wait = next_ok - now
        if wait > 0:
            time.sleep(wait)
        state_path.write_text(json.dumps({"next_ok": max(now, next_ok) + interval}), "utf-8")


# ---------------------------------------------------------------- 價格

_warned_models: set = set()


def price_of(model: str) -> Tuple[float, float]:
    if model.startswith("ollama/"):
        return (0.0, 0.0)
    if model in PRICES:
        return PRICES[model]
    if model.startswith("openrouter/"):
        base = model[len("openrouter/"):]
        if base.endswith(":free"):
            base = base[: -len(":free")]
        for key in (model, "openrouter/" + base, base):
            if key in PRICES:
                return PRICES[key]
    if model not in _warned_models:
        _warned_models.add(model)
        warnings.warn(f"PRICES 中沒有 {model!r} 的付費價格，等價成本記為 0", stacklevel=3)
    return (0.0, 0.0)


def _cost(model: str, tokens_in: int, tokens_out: int) -> float:
    pin, pout = price_of(model)
    return round((tokens_in * pin + tokens_out * pout) / 1_000_000, 8)


# ---------------------------------------------------------------- JSON 擷取

def extract_json(text: str) -> str:
    """擷取文字中第一個平衡的 {...}；找不到就原樣回傳。"""
    start = text.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            elif ch == '"':
                in_str = True
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start: i + 1]
                    try:
                        json.loads(candidate)
                        return candidate
                    except ValueError:
                        break
        start = text.find("{", start + 1)
    return text


_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)


def strip_think(text: str) -> str:
    """刪掉 Qwen 等模型的 <think>...</think> 推理段落（含只剩結尾標籤、或未收尾的情況）。"""
    text = _THINK_BLOCK_RE.sub("", text)
    low = text.lower()
    if "</think>" in low:                      # 只有結尾標籤：刪掉它之前的全部
        text = text[low.rindex("</think>") + len("</think>"):]
    elif low.lstrip().startswith("<think>"):   # 未收尾（被截斷）：整段都是推理
        text = ""
    return text.strip()


def _is_qwen(model_id: str) -> bool:
    return "qwen" in model_id.lower()


_unsupported: Dict[str, set] = {}   # model -> 該端點不接受的參數（"reasoning" / "format"）

_JSON_ONLY_HINT = "只輸出一個 JSON 物件，不要任何其他文字或 Markdown。Respond with a single JSON object only."


# ---------------------------------------------------------------- 供應商實作

_clients: Dict[str, object] = {}


def _call_gemini(model_id: str, messages: List[dict], temperature: float,
                 seed: Optional[int], json_mode: bool) -> Tuple[str, int, int]:
    from google import genai
    from google.genai import errors, types

    if "gemini" not in _clients:
        key = os.getenv("GOOGLE_API_KEY")
        if not key:
            raise _CallError("未設定 GOOGLE_API_KEY")
        _clients["gemini"] = genai.Client(
            api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_S * 1000))
    client = _clients["gemini"]

    system_parts = [m["content"] for m in messages if m["role"] == "system"]
    contents = [
        types.Content(role="model" if m["role"] == "assistant" else "user",
                      parts=[types.Part(text=m["content"])])
        for m in messages if m["role"] != "system"
    ]
    cfg = types.GenerateContentConfig(
        temperature=temperature,
        seed=seed,
        system_instruction="\n\n".join(system_parts) or None,
        response_mime_type="application/json" if json_mode else None,
    )
    try:
        resp = client.models.generate_content(model=model_id, contents=contents, config=cfg)
    except errors.APIError as e:
        msg = f"{e.code} {e.status}: {e.message} {e.details or ''}"
        ra = None
        m = re.search(r"retryDelay['\"]?\s*[:=]\s*['\"]?(\d+(?:\.\d+)?)s", msg)
        if m:
            ra = float(m.group(1))
        raise _CallError(msg, status=e.code, retry_after=ra,
                         retryable=e.code in (408, 429) or (e.code or 0) >= 500) from e
    except Exception as e:  # 逾時、連線錯誤
        raise _CallError(f"{type(e).__name__}: {e}", retryable=True) from e

    # 自己取文字段落（略過 thought / thought_signature），避免 resp.text 的警告
    parts = []
    if resp.candidates and resp.candidates[0].content and resp.candidates[0].content.parts:
        parts = [pt.text for pt in resp.candidates[0].content.parts if pt.text and not pt.thought]
    text = "".join(parts)
    usage = resp.usage_metadata
    tin = (usage.prompt_token_count or 0) if usage else 0
    tout = ((usage.candidates_token_count or 0) + (getattr(usage, "thoughts_token_count", 0) or 0)) if usage else 0
    truncated = bool(resp.candidates) and str(resp.candidates[0].finish_reason or "").endswith("MAX_TOKENS")
    return text, tin, tout, truncated


def _api_keys(provider: str) -> List[str]:
    """這個供應商可用的金鑰（依序：主金鑰、備用金鑰 2、3…；重複的值只算一次）。不含 gemini。"""
    key_env = OPENAI_COMPAT[provider][1]
    if not key_env:
        return ["ollama"]
    names = [key_env]
    for i in range(2, 2 + MAX_EXTRA_KEYS):
        names += [f"{key_env}{i}", f"{key_env}_{i}"]
    keys: List[str] = []
    for n in names:
        v = (os.getenv(n) or "").strip()
        if v and v not in keys:
            keys.append(v)
    return keys


def _key_mark_path(provider: str, model: str, idx: int) -> Path:
    tag = hashlib.sha256(model.encode("utf-8")).hexdigest()[:10]
    return CACHE_DIR / "ratelimit" / f"{provider}_{tag}_key{idx}.exhausted"


def _key_exhausted(provider: str, model: str, idx: int) -> bool:
    p = _key_mark_path(provider, model, idx)
    try:
        return time.time() - p.stat().st_mtime < KEY_COOLDOWN_S
    except OSError:
        return False


def _mark_key_exhausted(provider: str, model: str, idx: int) -> None:
    p = _key_mark_path(provider, model, idx)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(datetime.now(timezone.utc).isoformat(), encoding="utf-8")
    except OSError:
        pass


def _call_openai_compat(provider: str, model_id: str, messages: List[dict], temperature: float,
                        seed: Optional[int], json_mode: bool, key_index: int = 0) -> Tuple[str, int, int, bool]:
    import openai

    ckey = f"{provider}#{key_index}"
    if ckey not in _clients:
        base_url, key_env = OPENAI_COMPAT[provider]
        keys = _api_keys(provider)
        if not keys:
            raise _CallError(f"未設定 {key_env}")
        timeout = OLLAMA_TIMEOUT_S if provider == "ollama" else TIMEOUT_S
        key = keys[min(key_index, len(keys) - 1)]
        if provider == "cloudflare":
            base_url = _cloudflare_base_url(key, min(key_index, len(keys) - 1))
        _clients[ckey] = openai.OpenAI(base_url=base_url, api_key=key, timeout=timeout, max_retries=0)
    client = _clients[ckey]
    unsupported = _unsupported.setdefault(f"{provider}/{model_id}", set())
    qwen = _is_qwen(model_id)

    def _do():
        msgs = [dict(m) for m in messages]
        kwargs = dict(model=model_id, temperature=temperature)
        if seed is not None:
            kwargs["seed"] = seed
        max_out = _max_output_tokens(provider)
        if max_out:
            kwargs["max_tokens"] = max_out
        if json_mode and "format" not in unsupported:
            kwargs["response_format"] = {"type": "json_object"}
        elif json_mode:
            # 模型不支援 response_format：改在 prompt 要求只輸出 JSON，再自行擷取
            msgs.append({"role": "user", "content": _JSON_ONLY_HINT})
        if qwen:
            # Qwen3 關閉思考模式：Groq 用 reasoning_effort=none；其他端點（或 Groq 不接受時）用 /no_think
            if provider == "groq" and "reasoning" not in unsupported:
                kwargs["extra_body"] = {"reasoning_effort": "none"}
            elif provider == "cloudflare":
                kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
            else:
                for m in reversed(msgs):
                    if m["role"] == "user":
                        m["content"] = m["content"].rstrip() + " /no_think"
                        break
        kwargs["messages"] = msgs
        return client.chat.completions.create(**kwargs)

    try:
        while True:
            try:
                resp = _do()
                break
            except openai.BadRequestError as e:
                # 依錯誤訊息逐一拿掉端點不接受的參數再試（不算重試次數）
                msg = str(e).lower()
                if qwen and provider == "groq" and "reasoning" not in unsupported and "reasoning" in msg:
                    unsupported.add("reasoning")
                elif json_mode and "format" not in unsupported:
                    unsupported.add("format")
                else:
                    raise
    except openai.APIStatusError as e:
        ra = None
        try:
            ra = float(e.response.headers.get("retry-after"))
        except (TypeError, ValueError, AttributeError):
            pass
        code = e.status_code
        too_large = "request too large" in str(e.message).lower()
        if too_large:
            # Groq 的 413 "Request too large"：可能是這一分鐘已用量加上本次超過上限（等一分鐘就會過），
            # 也可能是單次請求本身就超過上限。等 60 秒重試一次，仍失敗就放棄（見 _stop）。
            raise _CallError(f"{code}: {e.message}（請求超過供應商每分鐘 token 上限；若持續發生請調低 "
                             f"MAX_OUTPUT_TOKENS_{provider.upper()} 或縮短輸入）",
                             status=None, retry_after=60, retryable=True, too_large=True) from e
        msg = str(e.message)
        if provider == "cloudflare" and (_CF_QUOTA_RE.search(msg) or (
                code == 429 and not _MINUTE_RE.search(msg) and not _CF_TRANSIENT_RE.search(msg))):
            # Cloudflare 每日免費 neurons 用完：錯誤碼不一定是 429，訊息有時只有「429: Error code: 429」沒有細節（B 實測）。
            # 排除每分鐘限流與暫時性容量不足之後，一律當成每日額度用盡，換下一把金鑰或丟 QuotaExhausted
            code = 429
            msg += "（Cloudflare daily quota）"
        raise _CallError(f"{code}: {msg}", status=code, retry_after=ra,
                         retryable=code in (408, 409, 429) or code >= 500) from e
    except (openai.APITimeoutError, openai.APIConnectionError) as e:
        raise _CallError(f"{type(e).__name__}: {e}", retryable=True) from e

    text = (resp.choices[0].message.content or "") if resp.choices else ""
    truncated = bool(resp.choices) and resp.choices[0].finish_reason == "length"
    usage = resp.usage
    tin = (usage.prompt_tokens or 0) if usage else 0
    tout = (usage.completion_tokens or 0) if usage else 0
    return text, tin, tout, truncated


# ---------------------------------------------------------------- 重試

def _wait(rs: RetryCallState) -> float:
    exc = rs.outcome.exception() if rs.outcome else None
    backoff = min(MAX_BACKOFF_S, 2 ** rs.attempt_number)
    if isinstance(exc, _CallError) and exc.looks_daily:
        return MIN_429_WAIT_S   # 每日額度：只短暫等一下再確認一次，不照 Retry-After 等好幾小時
    if isinstance(exc, _CallError) and exc.per_minute:
        return min(MAX_MINUTE_WAIT_S, max(5, (exc.retry_after or 0) + 1, min(backoff, 30)))
    if isinstance(exc, _CallError) and exc.is_rate_limit:
        return min(MAX_WAIT_S, max(MIN_429_WAIT_S, exc.retry_after or 0, backoff))
    if isinstance(exc, _CallError) and exc.retry_after:
        return min(MAX_WAIT_S, max(exc.retry_after, backoff))
    return backoff


MAX_MINUTE_ATTEMPTS = 10   # 每分鐘上限的 429 只要等就會過，可以多試幾次


def _stop(rs: RetryCallState) -> bool:
    exc = rs.outcome.exception() if rs.outcome else None
    if isinstance(exc, _CallError) and exc.per_minute and not exc.long_wait:
        return rs.attempt_number >= MAX_MINUTE_ATTEMPTS
    if stop_after_attempt(MAX_ATTEMPTS)(rs):
        return True
    # 明確是「每日」額度、或請求過大：重試一次仍失敗就停，不浪費時間
    if isinstance(exc, _CallError) and exc.long_wait:
        return True   # 要等超過 MAX_WAIT_S：不重試，直接換金鑰或丟 QuotaExhausted
    return isinstance(exc, _CallError) and (exc.looks_daily or exc.too_large) and rs.attempt_number >= 2


_HEADER_LINE_RE = re.compile(r"^\s*#{2,4}\s*FILE\s*:", re.IGNORECASE)


def _open_block_start(text: str) -> int:
    """最後一個尚未收尾的 code block 內容開始的位置（fence 行的下一行）。"""
    pos, start, inside = 0, len(text), False
    for ln in text.split("\n"):
        nxt = pos + len(ln) + 1
        if ln.strip().startswith("```"):
            inside = not inside
            if inside:
                start = min(nxt, len(text))
        pos = nxt
    return start


def _first_lines(text: str, n: int = 2) -> List[str]:
    out = [ln.strip() for ln in text.split("\n") if ln.strip()][:n]
    return out if len(out) == n else []


_FILE_START_RE = re.compile(r"^(import\s|from\s\S+\s+import\s|#!|\"\"\"|\'\'\'|# -\*-|#{1,3}\s)")


def _is_rewrite(body: str, piece: str, restarted: bool) -> bool:
    """續寫是否把目前這個檔案從頭重寫。"""
    b, p = _first_lines(body, 1), _first_lines(piece, 1)
    if not b or b != p or len(body.strip()) < 40:
        return False
    if restarted and _first_lines(body) == _first_lines(piece) != []:
        return True
    return bool(_FILE_START_RE.match(p[0]))


def _join_continuation(sofar: str, piece: str, piece_truncated: bool = False) -> str:
    """接上續寫內容。模型續寫時常會：重新輸出 `### FILE:` 標頭與 ```lang 開頭、或重寫前文最後幾行（含被截斷的半行）。

    1. 前文停在未收尾的 code block 時，去掉續寫開頭的檔案標頭與「非收尾」的 fence 行；
       若續寫是把這個檔案「從頭重寫」，就以續寫取代這個檔案目前的內容。判斷方式：開頭兩行非空白內容與檔案開頭相同，
       或第一行相同且是典型的檔案開頭（import／from／#!／docstring／Markdown 標題），模型重寫時後面幾行常會略有不同；
       但重寫本身也被截斷、且比目前內容短時，丟掉這段重寫、保留目前內容（否則每次接續都重寫又被截斷，
       檔案會越來越短，實際遇到過最後只剩 14 行）；
    2. 去掉續寫開頭與前文結尾重疊的行（最後一行可能只寫了一半，用前綴比對）。
    """
    open_fence = sum(1 for ln in sofar.split("\n") if ln.strip().startswith("```")) % 2 == 1
    lines = piece.split("\n")
    restarted = False   # 續寫是否重新開頭（去掉過標頭／fence），若是則內容從新的一行開始
    if open_fence:
        while lines and (not lines[0].strip() or _HEADER_LINE_RE.match(lines[0])
                         or (lines[0].strip().startswith("```") and lines[0].strip() != "```")):
            restarted = restarted or bool(lines[0].strip())
            lines.pop(0)
    if open_fence:
        body_start = _open_block_start(sofar)
        new_body = "\n".join(lines)
        if _is_rewrite(sofar[body_start:], new_body, restarted):
            if piece_truncated and len(new_body.strip()) < len(sofar[body_start:].strip()):
                return sofar
            return sofar[:body_start] + new_body
    ends_nl = sofar.endswith("\n")
    head = sofar.split("\n")
    if ends_nl:
        head = head[:-1]
    # 前文停在半行、續寫從新的一行重寫這一行（例如前文結尾 "    task"、續寫 "\n    task_id = int(x)"）：
    # 去掉那半行。半行可能很短，所以不受下面「重疊至少 8 個字元」的限制；但續寫必須明確另起一行。
    partial = head[-1].strip() if head and not ends_nl else ""
    if partial and piece.lstrip(" \t").startswith("\n"):
        first_line = next((ln for ln in lines if ln.strip()), "")
        if first_line.strip().startswith(partial) and first_line.strip() != partial:
            body = list(lines)
            while body and not body[0].strip():
                body.pop(0)
            return "\n".join(head[:-1] + body)
    for k in range(min(8, len(head), len(lines)), 0, -1):
        tail, cand = head[-k:], lines[:k]
        if not all(a.strip() == b.strip() for a, b in zip(tail[:-1], cand[:-1])):
            continue
        last, first = tail[-1].strip(), cand[-1].strip()
        # 前文以換行結尾：最後一行是完整的，要完全相同；否則最後一行可能只寫了一半，用前綴比對
        same = (last == first) if ends_nl else first.startswith(last)
        if same and len("".join(t.strip() for t in tail)) >= 8:   # 太短的重疊（如單一括號）不算
            return "\n".join(head[:-k] + lines)
    if restarted:
        return sofar + ("" if sofar.endswith("\n") else "\n") + "\n".join(lines)
    return sofar + piece   # 從中斷處（可能是行中間）直接接著寫


_tls = threading.local()


def _invoke(provider: str, model: str, messages: List[dict], temperature: float,
            seed: Optional[int], json_mode: bool) -> Tuple[str, int, int]:
    """依序嘗試這個供應商的金鑰；某把額度用盡就換下一把，全部用盡才丟 QuotaExhausted。"""
    n_keys = max(1, len(_api_keys(provider))) if provider in OPENAI_COMPAT else 1
    order = [i for i in range(n_keys) if not _key_exhausted(provider, model, i)] or list(range(n_keys))
    for pos, idx in enumerate(order):
        try:
            return _invoke_with_key(provider, model, messages, temperature, seed, json_mode, idx)
        except _CallError as e:
            if not e.looks_quota:
                raise RuntimeError(f"LLM 呼叫失敗（{model}）：{e}") from e
            if n_keys > 1:
                _mark_key_exhausted(provider, model, idx)
            if pos + 1 < len(order):
                warnings.warn(f"{provider} 第 {idx + 1} 把金鑰的 {model} 額度用盡，改用第 {order[pos + 1] + 1} 把",
                              stacklevel=3)
                continue
            raise QuotaExhausted(provider, model, str(e)[:500]) from e
    raise AssertionError("unreachable")


def _invoke_with_key(provider: str, model: str, messages: List[dict], temperature: float,
                     seed: Optional[int], json_mode: bool, key_index: int) -> Tuple[str, int, int]:
    model_id = _strip_prefix(model, provider)

    def once(msgs: List[dict], jm: bool):
        _throttle(provider)
        if provider == "gemini":
            return _call_gemini(model_id, msgs, temperature, seed, jm)
        if key_index:
            return _call_openai_compat(provider, model_id, msgs, temperature, seed, jm, key_index=key_index)
        return _call_openai_compat(provider, model_id, msgs, temperature, seed, jm)

    retrying = Retrying(
        stop=_stop,
        wait=_wait,
        retry=retry_if_exception(lambda e: isinstance(e, _CallError) and e.retryable),
        reraise=True,
    )
    text, tin, tout, truncated = retrying(once, messages, json_mode)
    continued = 0
    while truncated and continued < MAX_CONTINUATIONS:
        if _looks_looping(text):
            warnings.warn(f"{model} 輸出陷入重複，不再接續（已接續 {continued} 次）", stacklevel=3)
            break
        # 輸出被截斷：把已輸出的內容當成 assistant 訊息，請模型接著寫（續寫不用 JSON 模式，最後再擷取）
        continued += 1
        hint = _continue_hint(text)
        msgs = list(messages) + [{"role": "assistant", "content": _continuation_prefix(provider, messages, text, hint)},
                                 {"role": "user", "content": hint}]
        piece, t_in, t_out, truncated = retrying(once, msgs, False)
        text = _join_continuation(text, piece, truncated)
        tin, tout = tin + t_in, tout + t_out
    _tls.truncated = truncated   # 接續用完仍被截斷：call() 不寫入快取，下次重跑會重新呼叫
    if truncated:
        warnings.warn(f"{model} 輸出接續 {MAX_CONTINUATIONS} 次後仍被截斷", stacklevel=3)
    unsupported = _unsupported.get(f"{provider}/{model_id}", set())
    if json_mode and (continued or "format" in unsupported):
        text = extract_json(strip_think(text))
    return text, tin, tout


# ---------------------------------------------------------------- 快取與 log

def _cache_key(model: str, messages: List[dict], temperature: float,
               seed: Optional[int], json_mode: bool) -> str:
    parts = [model, messages, temperature, seed, json_mode]
    max_out = _max_output_tokens(provider_of(model)) if model else None
    if max_out:
        parts.append({"max_tokens": max_out})   # 單次輸出上限不同，輸出（接續方式）也不同，不共用快取
    payload = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _write_log(log_path: str, entry: dict) -> None:
    d = os.path.dirname(os.path.abspath(log_path))
    os.makedirs(d, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def call(model: str, messages: list[dict], *, temperature: float = 0.7, seed: int | None = None,
         log_path: str | None = None, step: str | None = None, role: str | None = None,
         json_mode: bool = False) -> str:
    provider = provider_of(model)
    key = _cache_key(model, messages, temperature, seed, json_mode)
    cache_path = CACHE_DIR / f"{key}.json"

    cached = None
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text("utf-8"))
        except ValueError:
            cached = None
    if cached is not None and not (cached.get("text") or "").strip():
        cached = None   # 舊版存下的空回應：當成沒有快取，重新呼叫

    if cached is not None:
        text = cached["text"]
        tin, tout = cached.get("tokens_in", 0), cached.get("tokens_out", 0)
        cost, latency = _cost(model, tin, tout), 0.0   # 依目前價格表重算（價格表更新後快取命中也正確）
    else:
        t0 = time.time()
        _tls.truncated = False
        text, tin, tout = _invoke(provider, model, messages, temperature, seed, json_mode)
        text = strip_think(text)
        latency = round(time.time() - t0, 3)
        cost = _cost(model, tin, tout)
    # 空回應不寫入快取，否則重試（參數相同、快取鍵相同）只會重讀同一份空回應
    if cached is None and not getattr(_tls, "truncated", False) and (text or "").strip():
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_text(json.dumps({"model": model, "text": text, "tokens_in": tin, "tokens_out": tout,
                                   "cost_usd": cost, "latency_s": latency}, ensure_ascii=False), "utf-8")
        os.replace(tmp, cache_path)

    if log_path is not None:
        _write_log(log_path, {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "step": step, "role": role, "model": model,
            "tokens_in": tin, "tokens_out": tout,
            "cost_usd": cost, "latency_s": latency,
        })
    return text
