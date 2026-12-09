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
