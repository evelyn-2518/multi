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
MAX_ATTEMPTS = 5
MIN_429_WAIT_S = 20
MAX_BACKOFF_S = 120

OPENAI_COMPAT = {
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "ollama": ("http://localhost:11434/v1", None),
}

# 「若改用付費方案的等價成本」用的價格表：(input 每 1M tokens 美元, output 每 1M tokens 美元)。
# 實際花費一律為 0；這裡填各家官方「付費方案」價格，開工時請依官方價格頁核對並補上 .env 實際使用的模型。
# openrouter/<id>:free 會改查同名的非 free 版本；ollama/ 一律 0；查不到的模型記 0 並警告。
PRICES: Dict[str, Tuple[float, float]] = {
    # Google AI Studio 付費方案（≤200k context）
    "gemini-3-pro-preview": (2.00, 12.00),
    "gemini-3-flash-preview": (0.50, 3.00),
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-2.0-flash": (0.10, 0.40),
    "gemini-2.0-flash-lite": (0.075, 0.30),
    # Groq 付費方案（Developer tier）
    "groq/llama-3.3-70b-versatile": (0.59, 0.79),
    "groq/llama-3.1-8b-instant": (0.05, 0.08),
    "groq/meta-llama/llama-4-scout-17b-16e-instruct": (0.11, 0.34),
    "groq/meta-llama/llama-4-maverick-17b-128e-instruct": (0.20, 0.60),
    "groq/qwen/qwen3-32b": (0.29, 0.59),
    "groq/moonshotai/kimi-k2-instruct": (1.00, 3.00),
    "groq/openai/gpt-oss-120b": (0.15, 0.75),
    "groq/openai/gpt-oss-20b": (0.10, 0.50),
}

_DAILY_RE = re.compile(r"per[\s_-]?day|\brpd\b|\btpd\b|daily", re.IGNORECASE)
_QUOTA_RE = re.compile(r"quota|resource[_\s]?exhausted", re.IGNORECASE)


class QuotaExhausted(Exception):
    """供應商的每日免費額度已用盡；批次腳本收到後應停止派工、隔天續跑。"""

    def __init__(self, provider: str, model: str, message: str = ""):
        self.provider = provider
        self.model = model
        super().__init__(f"{provider} 每日額度用盡（model={model}）{': ' + message if message else ''}")


class _CallError(Exception):
    """供應商呼叫錯誤的統一包裝，供重試判斷用。"""

    def __init__(self, message: str, status: Optional[int] = None,
                 retry_after: Optional[float] = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retry_after = retry_after
        self.retryable = retryable

    @property
    def is_rate_limit(self) -> bool:
        return self.status == 429 or "RESOURCE_EXHAUSTED" in str(self)

    @property
    def looks_daily(self) -> bool:
        return self.is_rate_limit and bool(_DAILY_RE.search(str(self)))

    @property
    def looks_quota(self) -> bool:
        return self.is_rate_limit and bool(_DAILY_RE.search(str(self)) or _QUOTA_RE.search(str(self)))


# ---------------------------------------------------------------- 供應商分派

def provider_of(model: str) -> str:
    if not model:
        raise ValueError("模型名稱為空：請在 .env 設定 MAIN_MODEL / REVIEWER_MODELS / JUDGE_MODELS")
    if model.startswith("gemini-"):
        return "gemini"
    for p in ("groq", "openrouter", "ollama"):
        if model.startswith(p + "/"):
            return p
    raise ValueError(f"不支援的模型前綴：{model!r}（只允許 gemini- / groq/ / openrouter/ / ollama/）")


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
    return text, tin, tout


def _call_openai_compat(provider: str, model_id: str, messages: List[dict], temperature: float,
                        seed: Optional[int], json_mode: bool) -> Tuple[str, int, int]:
    import openai

    if provider not in _clients:
        base_url, key_env = OPENAI_COMPAT[provider]
        key = os.getenv(key_env) if key_env else "ollama"
        if not key:
            raise _CallError(f"未設定 {key_env}")
        timeout = OLLAMA_TIMEOUT_S if provider == "ollama" else TIMEOUT_S
        _clients[provider] = openai.OpenAI(base_url=base_url, api_key=key,
                                           timeout=timeout, max_retries=0)
    client = _clients[provider]
    unsupported = _unsupported.setdefault(f"{provider}/{model_id}", set())
    qwen = _is_qwen(model_id)

    def _do():
        msgs = [dict(m) for m in messages]
        kwargs = dict(model=model_id, temperature=temperature)
        if seed is not None:
            kwargs["seed"] = seed
        if json_mode and "format" not in unsupported:
            kwargs["response_format"] = {"type": "json_object"}
        elif json_mode:
            # 模型不支援 response_format：改在 prompt 要求只輸出 JSON，再自行擷取
            msgs.append({"role": "user", "content": _JSON_ONLY_HINT})
        if qwen:
            # Qwen3 關閉思考模式：Groq 用 reasoning_effort=none；其他端點（或 Groq 不接受時）用 /no_think
            if provider == "groq" and "reasoning" not in unsupported:
                kwargs["extra_body"] = {"reasoning_effort": "none"}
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
        raise _CallError(f"{code}: {e.message}", status=code, retry_after=ra,
                         retryable=code in (408, 409, 429) or code >= 500) from e
    except (openai.APITimeoutError, openai.APIConnectionError) as e:
        raise _CallError(f"{type(e).__name__}: {e}", retryable=True) from e

    text = (resp.choices[0].message.content or "") if resp.choices else ""
    if json_mode and "format" in unsupported:
        text = extract_json(strip_think(text))
    usage = resp.usage
    tin = (usage.prompt_tokens or 0) if usage else 0
    tout = (usage.completion_tokens or 0) if usage else 0
    return text, tin, tout


# ---------------------------------------------------------------- 重試

def _wait(rs: RetryCallState) -> float:
    exc = rs.outcome.exception() if rs.outcome else None
    backoff = min(MAX_BACKOFF_S, 2 ** rs.attempt_number)
    if isinstance(exc, _CallError) and exc.is_rate_limit:
        return max(MIN_429_WAIT_S, exc.retry_after or 0, backoff)
    return backoff


def _stop(rs: RetryCallState) -> bool:
    if stop_after_attempt(MAX_ATTEMPTS)(rs):
        return True
    exc = rs.outcome.exception() if rs.outcome else None
    # 明確是「每日」額度：重試一次仍失敗就停，不浪費時間
    return isinstance(exc, _CallError) and exc.looks_daily and rs.attempt_number >= 2


def _invoke(provider: str, model: str, messages: List[dict], temperature: float,
            seed: Optional[int], json_mode: bool) -> Tuple[str, int, int]:
    model_id = _strip_prefix(model, provider)

    def once():
        _throttle(provider)
        if provider == "gemini":
            return _call_gemini(model_id, messages, temperature, seed, json_mode)
        return _call_openai_compat(provider, model_id, messages, temperature, seed, json_mode)

    retrying = Retrying(
        stop=_stop,
        wait=_wait,
        retry=retry_if_exception(lambda e: isinstance(e, _CallError) and e.retryable),
        reraise=True,
    )
    try:
        return retrying(once)
    except _CallError as e:
        if e.looks_quota:
            raise QuotaExhausted(provider, model, str(e)[:500]) from e
        raise RuntimeError(f"LLM 呼叫失敗（{model}）：{e}") from e


# ---------------------------------------------------------------- 快取與 log

def _cache_key(model: str, messages: List[dict], temperature: float,
               seed: Optional[int], json_mode: bool) -> str:
    payload = json.dumps([model, messages, temperature, seed, json_mode],
                         ensure_ascii=False, sort_keys=True)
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

    if cached is not None:
        text = cached["text"]
        tin, tout = cached.get("tokens_in", 0), cached.get("tokens_out", 0)
        cost, latency = cached.get("cost_usd", 0.0), 0.0
    else:
        t0 = time.time()
        text, tin, tout = _invoke(provider, model, messages, temperature, seed, json_mode)
        text = strip_think(text)
        latency = round(time.time() - t0, 3)
        cost = _cost(model, tin, tout)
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
