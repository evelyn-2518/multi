import json
from pathlib import Path

import pytest

from baseline import no_sop
from common.llm import QuotaExhausted

FENCE = "`" * 3
GOOD = "def f():\n    return 1\n"
BAD = "def f():\n    return 2\n"
TEST = "from main import f\n\ndef test_f():\n    assert f() == 1\n"


def reply(files):
    return "\n".join(f"### FILE: {n}\n{FENCE}python\n{c}{FENCE}\n" for n, c in files.items())


@pytest.fixture
def task(tmp_path):
    t = tmp_path / "tasks" / "demo"
    t.mkdir(parents=True)
    (t / "requirement.md").write_text("# Demo\n\n## 介面規格\n\n- `def f() -> int`：回傳 1\n", encoding="utf-8")
    (t / "meta.json").write_text(json.dumps({"task_id": "demo"}), encoding="utf-8")
    (t / "acceptance").mkdir()
    (t / "acceptance" / "test_acceptance.py").write_text("SECRET", encoding="utf-8")
    return t


def fake_call_factory(replies, seen):
    def fake_call(model, messages, **kw):
        seen.append((kw.get("step"), messages))
        return replies.pop(0)
    return fake_call


def test_g1_one_shot_success(task, tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(no_sop.role_agent, "call",
                        fake_call_factory([reply({"main.py": GOOD, "test_main.py": TEST})], seen))
    out = tmp_path / "runs" / "demo" / "g1_nosop" / "0"
    meta = no_sop.run_nosop(str(task), str(out), "m", 0)
    assert meta["status"] == "ok" and meta["group"] == "g1_nosop"
    assert (meta["iterations"], meta["self_tests_passed"], meta["self_tests_total"]) == (0, 1, 1)
    assert (out / "code" / "main.py").exists() and (out / "tests" / "test_main.py").exists()
    assert (out / "meta.json").exists()
    assert len(seen) == 1
    assert all("SECRET" not in m["content"] for _, msgs in seen for m in msgs)   # 不讀 acceptance


def test_g1_fix_loop_fixes_code_not_tests(task, tmp_path, monkeypatch):
    seen = []
    weakened = "def test_f():\n    assert True\n"
    replies = [reply({"main.py": BAD, "test_main.py": TEST}),
               "TESTS_OK",                                                  # 測試本身沒錯
               reply({"main.py": GOOD, "test_main.py": weakened})]          # 修程式時順手改測試：不採用
    monkeypatch.setattr(no_sop.role_agent, "call", fake_call_factory(replies, seen))
    out = tmp_path / "out"
    meta = no_sop.run_nosop(str(task), str(out), "m", 0)
    assert (meta["status"], meta["iterations"], meta["self_tests_passed"]) == ("ok", 1, 1)
    assert (out / "tests" / "test_main.py").read_text(encoding="utf-8") == TEST
    assert [s for s, _ in seen] == ["step1", "step1_testfix", "step1_fix"]


def test_g1_stops_after_max_iter(task, tmp_path, monkeypatch):
    monkeypatch.setattr(no_sop, "MAX_ITER", 2)
    replies = [reply({"main.py": BAD, "test_main.py": TEST})] + ["TESTS_OK", reply({"main.py": BAD})] * 2
    monkeypatch.setattr(no_sop.role_agent, "call", fake_call_factory(replies, []))
    meta = no_sop.run_nosop(str(task), str(tmp_path / "out"), "m", 0)
    assert (meta["status"], meta["iterations"], meta["self_tests_passed"]) == ("ok", 2, 0)


def test_g1_quota_removes_partial_run(task, tmp_path, monkeypatch):
    def quota(*a, **k):
        raise QuotaExhausted("groq", "m")
    monkeypatch.setattr(no_sop.role_agent, "call", quota)
    out = tmp_path / "runs" / "demo" / "g1_nosop" / "0"
    with pytest.raises(QuotaExhausted):
        no_sop.run_nosop(str(task), str(out), "m", 0)
    assert not out.exists()
