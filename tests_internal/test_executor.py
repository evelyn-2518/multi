
import pytest

from agents import role_agent
from common.sop_schema import Step
from executor import sandbox, sop_runner

FENCE = "```"


# ---------------------------------------------------------------- sandbox

def _write(d, name, text):
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(text, encoding="utf-8")


def test_smoke_run_ok_and_errors(tmp_path):
    _write(tmp_path / "ok", "main.py", "def f():\n    return 1\n")
    assert sandbox.smoke_run(tmp_path / "ok") == (True, "")
    _write(tmp_path / "syntax", "main.py", "def f(:\n")
    ok, err = sandbox.smoke_run(tmp_path / "syntax")
    assert not ok and "SyntaxError" in err
    _write(tmp_path / "imp", "main.py", "import no_such_module_xyz\n")
    ok, err = sandbox.smoke_run(tmp_path / "imp")
    assert not ok and "ModuleNotFoundError" in err
    ok, err = sandbox.smoke_run(tmp_path / "empty")
    assert not ok and "main.py" in err


def test_run_pytest_counts_and_does_not_touch_code_dir(tmp_path):
    code, tests = tmp_path / "code", tmp_path / "tests"
    _write(code, "main.py", "def add(a, b):\n    return a + b\n")
    _write(tests, "test_main.py",
           "from main import add\n"
           "def test_ok():\n    assert add(1, 2) == 3\n"
           "def test_bad():\n    assert add(1, 1) == 3\n"
           "def test_utf8():\n    print('中文輸出')\n")
    r = sandbox.run_pytest(code, tests)
    assert (r["passed"], r["total"]) == (2, 3)
    assert "test_bad" in r["output"]
    assert sorted(p.name for p in code.iterdir()) == ["main.py"]   # 只在臨時副本執行


def test_sandbox_env_utf8_and_no_secrets(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    env = sandbox.sandbox_env()
    assert env["PYTHONIOENCODING"] == "utf-8" and env["PYTHONUTF8"] == "1"
    assert "GROQ_API_KEY" not in env


# ---------------------------------------------------------------- role_agent

ENGINEER = Step(id=2, role="工程師", instruction="實作", input=["requirement", "prd.md"],
                output=["main.py"], acceptance="ok")


def test_run_role_parses_and_asks_once_for_missing(monkeypatch):
    replies = [
        f"### FILE: main.py\n{FENCE}python\nx = 1\n{FENCE}\n### FILE: utils.py\n{FENCE}python\ny = 2\n{FENCE}\n",
    ]
    calls = []
    monkeypatch.setattr(role_agent, "call", lambda m, msgs, **k: calls.append((msgs, k)) or replies[0])
    files = role_agent.run_role(ENGINEER, {"prd.md": "# PRD"}, "需求", "groq/x", 0, None)
    assert files == {"main.py": "x = 1\n", "utils.py": "y = 2\n"}   # 工程師可多給程式檔
    assert len(calls) == 1
    system, user = calls[0][0][0]["content"], calls[0][0][1]["content"]
    assert "你是工程師" in system and "只用 Python 標準函式庫" in system and "main.py" in system
    assert "需求" in user and "輸入檔案：prd.md" in user and "# PRD" in user

    tester = Step(id=3, role="測試員", instruction="寫測試", input=["main.py"], output=["test_main.py"],
                  acceptance="ok", next="on_test_fail: 2")
    replies2 = [f"### FILE: main.py\n{FENCE}python\nhacked\n{FENCE}\n",            # 漏檔且想覆寫 main.py
                f"{FENCE}python\ndef test_a():\n    assert True\n{FENCE}\n"]      # 追問後沒寫標頭
    calls.clear()
    monkeypatch.setattr(role_agent, "call", lambda m, msgs, **k: calls.append(k) or replies2[len(calls) - 1])
    files = role_agent.run_role(tester, {"main.py": "x"}, "需求", "groq/x", 0, None)
    assert files == {"test_main.py": "def test_a():\n    assert True\n"}
    assert [k["step"] for k in calls] == ["step3", "step3_missing"]


# ---------------------------------------------------------------- sop_runner

SOP = {"project": "p", "steps": [
    {"id": 1, "role": "工程師", "instruction": "實作", "input": ["requirement"], "output": ["main.py"],
     "acceptance": "ok"},
    {"id": 2, "role": "測試員", "instruction": "寫測試", "input": ["requirement", "main.py"],
     "output": ["test_main.py"], "acceptance": "ok", "next": "on_test_fail: 1"},
]}
TEST_FILE = "from main import f\ndef test_f():\n    assert f() == 1\n"


def _fake_role(good_after):
    """工程師前 good_after 次產出錯誤程式；測試員固定產出 TEST_FILE。"""
    state = {"engineer_calls": 0, "feedbacks": []}

    def run_role(step, inputs, requirement, model, seed, log_path, feedback=None):
        if step.role == "測試員":
            return {"test_main.py": TEST_FILE}
        state["engineer_calls"] += 1
        state["feedbacks"].append(feedback)
        good = state["engineer_calls"] > good_after
        return {"main.py": f"def f():\n    return {1 if good else 0}\n"}
    return run_role, state


@pytest.mark.parametrize("good_after,expected_iter,expected_pass", [(0, 0, 1), (2, 2, 1), (99, 3, 0)])
def test_execute_sop_fix_loop(tmp_path, monkeypatch, good_after, expected_iter, expected_pass):
    fake, state = _fake_role(good_after)
    monkeypatch.setattr(sop_runner.role_agent, "run_role", fake)
    res = sop_runner.execute_sop(SOP, "需求", tmp_path, "groq/x", 0, None)
    assert res == {"iterations": expected_iter, "self_tests_passed": expected_pass, "self_tests_total": 1}
    assert state["engineer_calls"] == 1 + expected_iter            # 最多修正 MAX_ITER=3 次就停
    assert (tmp_path / "code" / "main.py").exists() and (tmp_path / "tests" / "test_main.py").exists()
    if expected_iter:
        fb = state["feedbacks"][1]
        assert "第 1 次修正" in fb and "test_f" in fb and "目前程式碼：main.py" in fb
        assert "測試檔（僅供參考" not in fb   # 不附整份測試檔


def test_subdir_routing():
    assert sop_runner.subdir_for("prd.md") == "docs"
    assert sop_runner.subdir_for("test_main.py") == "tests"
    assert sop_runner.subdir_for("main.py") == "code"
    assert sop_runner.subdir_for("data.json") == "code"
    assert sop_runner._path_for(sop_runner.Path("w"), "../../evil.py") == sop_runner.Path("w/code/evil.py")
