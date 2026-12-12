import copy

from common.parse import parse_files
from common.sop_schema import SOP, sop_to_markdown, validate_sop

FENCE = "```"

# ---------------------------------------------------------------- parse_files


def test_parse_multiple_files():
    text = (
        "說明文字\n"
        "### FILE: main.py\n"
        f"{FENCE}python\nimport utils\nprint(utils.add(1, 2))\n{FENCE}\n"
        "### FILE: utils.py\n"
        f"{FENCE}python\ndef add(a, b):\n    return a + b\n{FENCE}\n"
    )
    files = parse_files(text)
    assert set(files) == {"main.py", "utils.py"}
    assert files["main.py"] == "import utils\nprint(utils.add(1, 2))\n"
    assert files["utils.py"] == "def add(a, b):\n    return a + b\n"


def test_parse_markdown_with_nested_fence_and_quoted_name():
    text = (
        "### FILE: `design.md`\n"
        f"{FENCE}markdown\n# 設計\n\n範例：\n{FENCE}python\nx = 1\n{FENCE}\n結尾\n{FENCE}\n"
        "### FILE: ./tests/test_main.py\n"
        f"{FENCE}python\ndef test_ok():\n    assert True\n{FENCE}\n"
    )
    files = parse_files(text)
    assert set(files) == {"design.md", "tests/test_main.py"}
    assert files["design.md"] == f"# 設計\n\n範例：\n{FENCE}python\nx = 1\n{FENCE}\n結尾\n"
    assert "def test_ok" in files["tests/test_main.py"]


def test_parse_fallback_first_code_block_as_main():
    text = f"這是程式：\n{FENCE}python\nprint('hi')\n{FENCE}\n另一段：\n{FENCE}\nignored\n{FENCE}\n"
    assert parse_files(text) == {"main.py": "print('hi')\n"}


# ---------------------------------------------------------------- validate_sop

GOOD_SOP = {
    "project": "todo",
    "steps": [
        {"id": 1, "role": "需求分析師", "instruction": "寫 PRD", "input": ["requirement"],
         "output": ["prd.md"], "acceptance": "涵蓋所有功能"},
        {"id": 2, "role": "工程師", "instruction": "實作", "input": ["requirement", "prd.md"],
         "output": ["main.py", "storage.py"], "acceptance": "符合介面規格"},
        {"id": 3, "role": "測試員", "instruction": "寫測試", "input": ["main.py", "prd.md"],
         "output": ["test_main.py"], "acceptance": "測試通過", "next": "on_test_fail: 2"},
    ],
}


def test_validate_good_sop():
    assert validate_sop(GOOD_SOP) == []
    md = sop_to_markdown(SOP.model_validate(GOOD_SOP))
    assert "工程師" in md and "on_test_fail: 2" in md


def test_validate_good_minimal_sop():
    sop = {"project": "calc", "steps": [
        {"id": 10, "role": "工程師", "instruction": "實作並寫測試", "input": ["requirement"],
         "output": ["main.py", "test_main.py"], "acceptance": "可執行"},
    ]}
    assert validate_sop(sop) == []


def test_validate_bad_duplicate_id_and_unknown_input_and_next():
    sop = copy.deepcopy(GOOD_SOP)
    sop["steps"][1]["id"] = 1                      # id 重複
    sop["steps"][1]["input"].append("design.md")   # 沒有前面步驟產出
    sop["steps"][2]["next"] = "on_test_fail: 9"    # 指向不存在的 id
    errors = validate_sop(sop)
    assert any("重複" in e for e in errors)
    assert any("design.md" in e for e in errors)
    assert any("9" in e and "next" in e for e in errors)


def test_validate_bad_structure_and_no_code_output():
    assert validate_sop({"project": "x", "steps": [{"id": "a", "role": "PM"}]})  # 結構錯誤
    sop = {"project": "x", "steps": [
        {"id": 1, "role": "PM", "instruction": "寫文件", "input": ["requirement"],
         "output": ["prd.md"], "acceptance": "ok"},
        {"id": 2, "role": "測試員", "instruction": "寫測試", "input": ["prd.md"],
         "output": ["test_x.py"], "acceptance": "ok"},
    ]}
    errors = validate_sop(sop)
    assert any("程式檔" in e for e in errors)
    no_test = copy.deepcopy(GOOD_SOP)
    no_test["steps"] = no_test["steps"][:2]
    assert any("test_" in e for e in validate_sop(no_test))


# ---------------------------------------------------------------- family_of

def test_family_of_by_model_name_not_provider():
    from common.config import family_of
    cases = {
        "gemini-2.5-flash": "Google",
        "openrouter/google/gemma-3-27b-it:free": "Google",
        "groq/qwen/qwen3-32b": "Qwen",
        "groq/openai/gpt-oss-120b": "OpenAI",
        "openrouter/nvidia/llama-3.1-nemotron-70b-instruct:free": "NVIDIA",
        "openrouter/baidu/ernie-4.5-21b-a3b:free": "Baidu",
        "ollama/phi3": "Microsoft",
        "ollama/mistral": "Mistral",
        "groq/llama-3.3-70b-versatile": "Meta",
        "openrouter/meta/muse-ember-1.1:free": "Meta",
        "ollama/dolphin-foo": None,   # 不可因 ollama/ 判成 Meta，也不可因 dolphin 判成 Microsoft
        "": None,
    }
    for model, expected in cases.items():
        assert family_of(model) == expected, model


def test_strip_think():
    from common.llm import strip_think
    assert strip_think("<think>\n推理\n</think>\n\n{\"a\": 1}") == '{"a": 1}'
    assert strip_think("推理…</think>答案") == "答案"
    assert strip_think("<think>被截斷的推理") == ""
    assert strip_think("沒有思考段落") == "沒有思考段落"


def test_invoke_continues_truncated_output(monkeypatch):
    from common import llm
    pieces = [("### FILE: main.py\n```python\ndef f():\n", 10, 5, True),
              ("```python\n    return 1\n```\n", 20, 4, False)]
    seen = []

    def fake(provider, model_id, msgs, temperature, seed, jm):
        seen.append((msgs, jm))
        return pieces[len(seen) - 1]

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    monkeypatch.setattr(llm, "_throttle", lambda p: None)
    text, tin, tout = llm._invoke("groq", "groq/m", [{"role": "user", "content": "q"}], 0.7, 0, False)
    assert text == "### FILE: main.py\n```python\ndef f():\n    return 1\n```\n"   # 重開的 fence 被去掉
    assert (tin, tout) == (30, 9)
    assert seen[1][0][-2]["role"] == "assistant" and "截斷" in seen[1][0][-1]["content"]


def test_request_too_large_retried_once(monkeypatch):
    import pytest
    from common import llm
    calls = []

    def fake(*a):
        calls.append(1)
        raise llm._CallError("413: Request too large ... OTPM", retry_after=60, retryable=True, too_large=True)

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    monkeypatch.setattr(llm, "_throttle", lambda p: None)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)   # tenacity 的等待
    import tenacity
    monkeypatch.setattr(tenacity.nap, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        llm._invoke("groq", "groq/m", [{"role": "user", "content": "q"}], 0.7, 0, False)
    assert len(calls) == 2   # 等一分鐘重試一次，仍失敗就放棄


def test_join_continuation_cases():
    from common.llm import _join_continuation as j
    fence = "```"
    head = f"### FILE: main.py\n{fence}python\nfor t in ts:\n    s = 'x' if t else \""
    # 1. 重開標頭與 fence，並重寫被截斷的半行（實際遇到的情況）
    piece = f"### FILE: main.py\n{fence}python\n    s = 'x' if t else \" \"\n    print(s)\n{fence}\n"
    assert j(head, piece) == f"### FILE: main.py\n{fence}python\nfor t in ts:\n    s = 'x' if t else \" \"\n    print(s)\n{fence}\n"
    # 2. 從行中間直接接著寫
    assert j(head, ' "\n    print(s)\n') == head + ' "\n    print(s)\n'
    # 3. 重寫了前面完整的兩行
    a = "line1\nline2\nline3\n"
    assert j(a, "line2\nline3\nline4\n") == "line1\nline2\nline3\nline4\n"


def _keys_env(monkeypatch, tmp_path, keys):
    import os
    from common import llm
    for name in list(os.environ):
        if name.startswith("GROQ_API_KEY"):
            monkeypatch.delenv(name)
    for name, v in keys.items():
        monkeypatch.setenv(name, v)
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(llm, "_throttle", lambda p: None)
    import tenacity
    monkeypatch.setattr(tenacity.nap, "sleep", lambda s: None)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    return llm


def test_api_keys_order_and_dedupe(monkeypatch, tmp_path):
    llm = _keys_env(monkeypatch, tmp_path, {"GROQ_API_KEY": "a", "GROQ_API_KEY2": "b",
                                           "GROQ_API_KEY_3": "c", "GROQ_API_KEY4": "a"})
    assert llm._api_keys("groq") == ["a", "b", "c"]
    assert llm._api_keys("ollama") == ["ollama"]


def test_backup_key_used_after_daily_quota(monkeypatch, tmp_path):
    import pytest
    llm = _keys_env(monkeypatch, tmp_path, {"GROQ_API_KEY": "a", "GROQ_API_KEY2": "b"})
    used = []

    def fake(provider, model_id, msgs, temperature, seed, jm, key_index=0):
        used.append(key_index)
        if key_index == 0:
            raise llm._CallError("429: Rate limit reached on tokens per day (TPD)", status=429, retryable=True)
        return ("ok", 1, 1, False)

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    msgs = [{"role": "user", "content": "q"}]
    with pytest.warns(UserWarning, match="改用第 2 把"):
        assert llm._invoke("groq", "groq/m", msgs, 0.7, 0, False)[0] == "ok"
    assert used == [0, 0, 1]                    # 第 1 把重試一次確認是每日額度，再換第 2 把
    used.clear()
    assert llm._invoke("groq", "groq/m", msgs, 0.7, 0, False)[0] == "ok"
    assert used == [1]                          # 已記錄第 1 把用盡，冷卻期間直接用第 2 把
    assert llm._key_exhausted("groq", "groq/m", 0) and not llm._key_exhausted("groq", "groq/other", 0)
    # 額度以「模型」計：別的模型仍先試第 1 把


def test_all_keys_exhausted_raises_quota(monkeypatch, tmp_path):
    import pytest
    llm = _keys_env(monkeypatch, tmp_path, {"GROQ_API_KEY": "a", "GROQ_API_KEY2": "b"})

    def fake(provider, model_id, msgs, temperature, seed, jm, key_index=0):
        raise llm._CallError("429: tokens per day (TPD) limit", status=429, retryable=True)

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    with pytest.warns(UserWarning):
        with pytest.raises(llm.QuotaExhausted):
            llm._invoke("groq", "groq/m", [{"role": "user", "content": "q"}], 0.7, 0, False)
    assert llm._key_exhausted("groq", "groq/m", 0) and llm._key_exhausted("groq", "groq/m", 1)
    assert not llm._key_exhausted("groq", "groq/other", 0)


def test_single_key_quota_unchanged(monkeypatch, tmp_path):
    import pytest
    llm = _keys_env(monkeypatch, tmp_path, {"GROQ_API_KEY": "a"})

    def fake(*a, **k):
        raise llm._CallError("429: tokens per day (TPD) limit", status=429, retryable=True)

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    with pytest.raises(llm.QuotaExhausted):
        llm._invoke("groq", "groq/m", [{"role": "user", "content": "q"}], 0.7, 0, False)
    assert not any(tmp_path.rglob("*.exhausted"))   # 只有一把時不留紀錄，行為與以前相同


def test_join_continuation_full_restart_replaces_file():
    from common.llm import _join_continuation as j
    fence = "```"
    sofar = f"### FILE: test_main.py\n{fence}python\nimport sys\nimport json\n\ndef test_a():\n    assert 1\n\ndef test_b("
    piece = f"### FILE: test_main.py\n{fence}python\nimport sys\nimport json\n# 重寫\ndef test_a():\n    assert 1\n{fence}\n"
    out = j(sofar, piece)
    assert out == f"### FILE: test_main.py\n{fence}python\nimport sys\nimport json\n# 重寫\ndef test_a():\n    assert 1\n{fence}\n"
    assert out.count("import sys") == 1


def test_rate_limit_waits_are_capped(monkeypatch, tmp_path):
    import pytest
    llm = _keys_env(monkeypatch, tmp_path, {"GROQ_API_KEY": "a", "GROQ_API_KEY2": "b"})
    waits = []
    import tenacity
    monkeypatch.setattr(tenacity.nap, "sleep", lambda s: waits.append(s))
    used = []

    def fake(provider, model_id, msgs, temperature, seed, jm, key_index=0):
        used.append(key_index)
        if key_index == 0:   # 沒寫 per day，但要等 2 小時：視為額度用盡，不等、直接換第 2 把
            raise llm._CallError("429: Rate limit reached", status=429, retry_after=7200, retryable=True)
        return ("ok", 1, 1, False)

    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    with pytest.warns(UserWarning, match="改用第 2 把"):
        assert llm._invoke("groq", "groq/m", [{"role": "user", "content": "q"}], 0.7, 0, False)[0] == "ok"
    assert used == [0, 1] and waits == []


def test_wait_values():
    from types import SimpleNamespace
    from common import llm

    def rs(exc, n=1):
        return SimpleNamespace(attempt_number=n, outcome=SimpleNamespace(exception=lambda: exc))
    E = llm._CallError
    assert llm._wait(rs(E("429 tokens per day (TPD)", status=429, retry_after=5000))) == llm.MIN_429_WAIT_S
    assert llm._wait(rs(E("429", status=429, retry_after=250))) == 250
    assert llm._wait(rs(E("429", status=429, retry_after=3))) == llm.MIN_429_WAIT_S
    assert llm._wait(rs(E("503", retry_after=9999))) == llm.MAX_WAIT_S


def test_join_continuation_rewrite_with_changed_imports():
    from common.llm import _join_continuation as j
    fence = "```"
    sofar = (f"### FILE: test_main.py\n{fence}python\nimport sys\nimport json\nimport main\n\n"
             "def test_a():\n    assert main.f() == 1\n\ndef test_b():\n    assert")
    # 實際遇到：重新輸出標頭後從頭重寫，但 import 略有不同（json → os）
    piece = (f"### FILE: test_main.py\n{fence}python\nimport sys\nimport os\nimport main\n\n"
             f"def test_a():\n    assert main.f() == 1\n{fence}\n")
    out = j(sofar, piece)
    assert out.count("import sys") == 1 and "import os" in out and "import json" not in out
    assert out.count("def test_a") == 1
    # 沒有重寫：續寫接在函式中間，不可誤判
    assert j(sofar, " main.g() == 2\n" + fence + "\n").endswith("assert main.g() == 2\n" + fence + "\n")
    # 續寫剛好以不同的 import 開頭也不算重寫
    assert "import json" in j(sofar + "\n", "import os\n" + fence + "\n")


def test_join_continuation_truncated_shorter_rewrite_is_dropped():
    from common.llm import _join_continuation as j
    fence = "```"
    sofar = (f"### FILE: main.py\n{fence}python\nimport sys\n\ndef evaluate(expr):\n    tokens = []\n"
             "    i = 0\n    while i < len(expr):\n        if expr[i].isspace():\n            i += 1\n"
             "            continue\n        if expr[i].isdigit():\n            tokens.append(expr[i])\n        i +=")
    # 實際遇到：續寫又從頭重寫，重寫本身也被截斷且比較短 → 保留原本較長的內容
    piece = f"### FILE: main.py\n{fence}python\nimport sys\n\ndef evaluate(expr: str) -> float:\n    if not expr"
    assert j(sofar, piece, True) == sofar
    # 重寫完整（沒被截斷）時仍以重寫取代
    done = f"### FILE: main.py\n{fence}python\nimport sys\n\ndef evaluate(expr):\n    return 0.0\n{fence}\n"
    assert j(sofar, done, False).count("import sys") == 1 and "return 0.0" in j(sofar, done, False)


def test_continue_hint_quotes_last_line():
    from common.llm import _continue_hint, _CONTINUE_HINT
    h = _continue_hint("a\n    x = foo(\n\n")
    assert h.startswith(_CONTINUE_HINT) and "    x = foo(" in h
    assert _continue_hint("") == _CONTINUE_HINT


def test_join_continuation_short_partial_line_rewritten_on_new_line():
    from common.llm import _join_continuation as j
    fence = "```"
    sofar = f"### FILE: main.py\n{fence}python\ndef f(args):\n    try:\n        task"
    piece = f"\n        task_id = int(args[1])\n    except ValueError:\n        pass\n{fence}\n"
    out = j(sofar, piece)
    assert "        task\n" not in out and out.count("task_id = int(args[1])") == 1
    assert out.startswith(f"### FILE: main.py\n{fence}python\ndef f(args):\n    try:\n        task_id")
    # 續寫直接接在同一行（沒有換行）時照舊直接接上
    assert j("x = foo(", "1, 2)\n").endswith("x = foo(1, 2)\n")


def test_quota_exhausted_is_picklable():
    import pickle
    from common.llm import QuotaExhausted
    e = pickle.loads(pickle.dumps(QuotaExhausted("groq", "m", "x")))
    assert isinstance(e, QuotaExhausted) and (e.provider, e.model, e.message) == ("groq", "m", "x")
    assert "groq" in str(e)


def test_continuation_prefix_keeps_tail_within_budget(monkeypatch):
    from common import llm
    monkeypatch.setitem(llm.CONTINUE_INPUT_BUDGET, "groq", 3000)
    messages = [{"role": "user", "content": "寫程式"}]
    text = "\n".join(f"line_{i} = {i} * 2  # some code here" for i in range(2000))
    hint = llm._continue_hint(text)
    prefix = llm._continuation_prefix("groq", messages, text, hint)
    assert prefix.startswith(llm._OMITTED_NOTE)
    assert prefix.endswith(text.split("\n")[-1])          # 保留最後一行
    assert llm._est_tokens(prefix) <= 3000
    short = "x = 1\n"
    assert llm._continuation_prefix("groq", messages, short, hint) == short
    assert llm._continuation_prefix("gemini", messages, text, hint) == text   # 沒有預算限制的供應商送全部


def test_continuation_requests_stay_small(monkeypatch):
    from common import llm
    monkeypatch.setitem(llm.CONTINUE_INPUT_BUDGET, "groq", 2000)
    monkeypatch.setattr(llm, "_throttle", lambda provider: None)
    sizes, n = [], {"i": 0}

    def fake(provider, model_id, msgs, temperature, seed, jm, key_index=0):
        sizes.append(sum(llm._est_tokens(m["content"]) for m in msgs))
        n["i"] += 1
        piece = "".join(f"v{n['i']}_{k} = {k}\n" for k in range(300))
        return piece, 10, 10, n["i"] < 6
    monkeypatch.setattr(llm, "_call_openai_compat", fake)
    text, _, _ = llm._invoke_with_key("groq", "groq/m", [{"role": "user", "content": "go"}], 0, 0, False, 0)
    assert n["i"] == 6 and "v1_0 = 0" in text and "v6_299 = 299" in text    # 拼接仍用完整內容
    assert max(sizes) <= 2000 + 200


def test_cloudflare_provider(monkeypatch):
    from common import llm
    from common.config import family_of
    m = "cloudflare/@cf/qwen/qwen3.8-27b"
    assert llm.provider_of(m) == "cloudflare"
    assert llm._strip_prefix(m, "cloudflare") == "@cf/qwen/qwen3.8-27b"
    assert family_of(m) == "Qwen"
    assert llm.price_of(m) == llm.price_of("groq/qwen/qwen3.8-27b")
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID2", "acc2")
    assert llm._cloudflare_base_url("k-test", 1).endswith("/accounts/acc2/ai/v1")
    quota = llm._CallError("429: you have used up your daily free allocation of 10,000 neurons", status=429)
    assert quota.looks_quota


def test_per_minute_limit_is_not_quota():
    from common import llm
    otpm = llm._CallError("429: Rate limit reached ... on output tokens per minute (OTPM): Limit 1000, Used 900",
                          status=429, retry_after=400)
    assert otpm.per_minute and not otpm.looks_quota and not otpm.long_wait
    daily = llm._CallError("429: Rate limit reached ... on tokens per day (TPD): Limit 200000", status=429, retry_after=4000)
    assert not daily.per_minute and daily.looks_quota


def test_cache_key_depends_on_max_output(monkeypatch):
    from common import llm
    msgs = [{"role": "user", "content": "x"}]
    k1 = llm._cache_key("groq/qwen/qwen3.8-27b", msgs, 0.7, 0, False)
    monkeypatch.setenv("MAX_OUTPUT_TOKENS_GROQ", "900")
    assert llm._cache_key("groq/qwen/qwen3.8-27b", msgs, 0.7, 0, False) != k1
    g = llm._cache_key("gemini-3.5-flash-lite", msgs, 0.7, 0, False)
    import hashlib, json
    assert g == hashlib.sha256(json.dumps(["gemini-3.5-flash-lite", msgs, 0.7, 0, False], ensure_ascii=False,
                                          sort_keys=True).encode("utf-8")).hexdigest()   # 其他供應商快取不變


def test_looks_looping_detects_repeated_tail():
    from common import llm
    raw = open(__file__, encoding="utf-8").read()[:3000]
    assert not llm._looks_looping(raw)
    block = "".join(f"    # 交換 ({i},1) 'B' 和 ({i},2) 'E' → 無消除，我將改用 4x4 盤面。\n" for i in range(12))
    assert llm._looks_looping("import pytest\n" + block * 6)


def test_cloudflare_bare_429_is_quota(monkeypatch):
    import httpx
    import openai
    from common import llm

    def resp(code, text):
        return httpx.Response(code, request=httpx.Request("POST", "https://x"), text=text)

    class FakeClient:
        def __init__(self, err):
            self.chat = type("C", (), {"completions": type("D", (), {"create": staticmethod(self._raise)})()})()
            self.err = err

        def _raise(self, **kw):
            raise self.err

    cases = [("Error code: 429", True),
             ("Capacity temporarily exceeded, please try again (3040)", False),
             ("Rate limit: requests per minute exceeded", False)]
    for text, quota in cases:
        err = openai.RateLimitError(text, response=resp(429, text), body=None)
        monkeypatch.setitem(llm._clients, "cloudflare#0", FakeClient(err))
        try:
            llm._call_openai_compat("cloudflare", "@cf/qwen/qwen3.8-27b", [{"role": "user", "content": "x"}], 0, 0, False)
        except llm._CallError as e:
            assert e.looks_quota is quota, text


def test_empty_response_is_not_cached(tmp_path, monkeypatch):
    """空回應不寫入快取；舊的空快取也不使用，重試才會真的重新呼叫。"""
    import json
    from common import llm
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path)
    replies = ["", "  \n", "ok"]
    calls = []

    def fake(*a, **k):
        calls.append(1)
        return replies[len(calls) - 1], 1, 1

    monkeypatch.setattr(llm, "_invoke", fake)
    msgs = [{"role": "user", "content": "q"}]
    model = "gemini-3.5-flash-lite"
    assert llm.call(model, msgs).strip() == ""
    assert not list(tmp_path.glob("*.json"))
    (tmp_path / f"{llm._cache_key(model, msgs, 0.7, None, False)}.json").write_text(
        json.dumps({"text": ""}), "utf-8")
    assert llm.call(model, msgs).strip() == ""      # 舊的空快取被忽略
    assert llm.call(model, msgs) == "ok"
    assert llm.call(model, msgs) == "ok" and len(calls) == 3   # 正常回應照樣快取
