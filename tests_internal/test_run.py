import builtins
import io
import json
import os
import shutil
from pathlib import Path

import pytest

from agents import sop_generator, sop_reviewer
from common.llm import QuotaExhausted
from executor import run as run_mod
from executor import sop_runner

ROOT = Path(__file__).resolve().parent.parent
DEV_TODO = ROOT / "tasks" / "_dev" / "dev_todo"
RUN_FILES_G2 = {"sop.json", "sop.md", "docs", "code", "tests", "log.jsonl", "meta.json"}
META_KEYS = {"task_id", "group", "seed", "model", "status", "iterations", "self_tests_passed",
             "self_tests_total", "total_tokens", "total_cost", "total_time", "error"}

CODE = "def f():\n    return 1\n"
TEST = "from main import f\ndef test_f():\n    assert f() == 1\n"


def fake_run_role(step, inputs, requirement, model, seed, log_path, feedback=None):
    if log_path:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": "t", "step": f"step{step.id}", "role": step.role, "model": model,
                                 "tokens_in": 10, "tokens_out": 5, "cost_usd": 0.001, "latency_s": 0.1}) + "\n")
    out = {}
    for o in step.output:
        out[o] = TEST if o.startswith("test_") else (CODE if o.endswith(".py") else f"# {o}\n")
    return out


# ---------------------------------------------------------------- A7 審核

def test_review_parse_and_abstain(monkeypatch):
    replies = iter(['{"approve": false, "issues": ["缺少資料儲存設計"]}', "not json", "still not json"])
    monkeypatch.setattr(sop_reviewer, "call", lambda *a, **k: next(replies))
    sop = {"project": "p", "steps": []}
    res = sop_reviewer.review_sop("需求", sop, ["gemini-x", "openrouter/y:free"], 0, None)
    assert res[0] == {"reviewer_model": "gemini-x", "approve": False, "issues": ["缺少資料儲存設計"]}
    assert res[1]["approve"] is True and res[1]["issues"] == [sop_reviewer.ABSTAIN_NOTE]


def test_review_uses_temperature_0_json_mode_and_hides_analysis(monkeypatch):
    seen = []
    monkeypatch.setattr(sop_reviewer, "call",
                        lambda m, msgs, **k: seen.append((msgs, k)) or '{"approve": true, "issues": []}')
    sop = {"project": "p", "steps": [], "analysis": {"decisions": "秘密的分析"}}
    sop_reviewer.review_sop("需求", sop, ["gemini-x"], 3, None)
    msgs, kw = seen[0]
    assert kw["temperature"] == 0 and kw["json_mode"] and kw["seed"] == 3
    assert "秘密的分析" not in msgs[-1]["content"]


def test_refine_until_approved(monkeypatch):
    monkeypatch.setattr(sop_reviewer, "REVIEW_ROUNDS", 2)
    reviews = iter([
        [{"reviewer_model": "a", "approve": False, "issues": ["加入資料儲存設計師"]},
         {"reviewer_model": "b", "approve": True, "issues": []}],
        [{"reviewer_model": "a", "approve": True, "issues": []},
         {"reviewer_model": "b", "approve": True, "issues": []}],
    ])
    monkeypatch.setattr(sop_reviewer, "review_sop", lambda *a, **k: next(reviews))
    refined = {"project": "p2", "steps": sop_generator.FEW_SHOT_SOP["steps"]}
    captured = {}

    def fake_loop(messages, model, seed, log_path, step):
        captured["messages"], captured["step"] = messages, step
        return refined, {"decisions": "新"}

    monkeypatch.setattr(sop_generator, "run_generation_loop", fake_loop)
    sop, analysis, all_reviews = sop_reviewer.refine_sop("需求", {"project": "p", "steps": []}, {}, ["a", "b"],
                                                         "groq/m", 0, None)
    assert sop == refined and analysis == {"decisions": "新"}
    assert [r["round"] for r in all_reviews] == [1, 1, 2, 2]
    assert set(all_reviews[0]) == {"round", "reviewer_model", "approve", "issues"}
    assert "加入資料儲存設計師" in captured["messages"][-1]["content"] and captured["step"] == "sop_refine_r1"


def test_refine_stops_after_review_rounds(monkeypatch):
    monkeypatch.setattr(sop_reviewer, "REVIEW_ROUNDS", 2)
    monkeypatch.setattr(sop_reviewer, "review_sop",
                        lambda *a, **k: [{"reviewer_model": "a", "approve": False, "issues": ["x"]}])
    calls = []
    monkeypatch.setattr(sop_generator, "run_generation_loop",
                        lambda *a, **k: calls.append(1) or ({"project": "p", "steps": []}, {}))
    _, _, all_reviews = sop_reviewer.refine_sop("需求", {"project": "p", "steps": []}, {}, ["a"], "m", 0, None)
    assert len(calls) == 2 and len(all_reviews) == 2      # REVIEW_ROUNDS = 2


# ---------------------------------------------------------------- A8 run_task

@pytest.fixture
def task_copy(tmp_path):
    dst = tmp_path / "tasks" / "dev_todo"
    shutil.copytree(DEV_TODO, dst)
    return dst


@pytest.fixture
def spy_open(monkeypatch):
    """記錄所有被開啟的檔案路徑。"""
    opened = []
    real_open, real_io_open = builtins.open, io.open

    def spy(file, *a, **k):
        if isinstance(file, (str, bytes, os.PathLike)):
            opened.append(os.path.abspath(os.fsdecode(file)))
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", spy)
    monkeypatch.setattr(io, "open", spy)
    return opened


def test_run_task_g2_writes_complete_run_and_never_reads_acceptance(task_copy, tmp_path, monkeypatch, spy_open):
    monkeypatch.setattr(sop_runner.role_agent, "run_role", fake_run_role)
    out = tmp_path / "runs" / "dev_todo" / "g2_human" / "0"
    meta = run_mod.run_task(str(task_copy), "g2_human", str(out), "groq/m", 0)
    assert meta["status"] == "ok", meta["error"]
    assert set(meta) == META_KEYS
    assert (meta["self_tests_passed"], meta["self_tests_total"]) == (1, 1)
    assert meta["total_tokens"] == 5 * 15 and meta["total_cost"] == pytest.approx(0.005)
    assert {p.name for p in out.iterdir()} == RUN_FILES_G2
    assert json.loads((out / "meta.json").read_text(encoding="utf-8")) == meta
    roles = [s["role"] for s in json.loads((out / "sop.json").read_text(encoding="utf-8"))["steps"]]
    assert roles == ["產品經理", "架構師", "專案經理", "工程師", "測試員"]
    task_files = [p for p in spy_open if p.startswith(str(task_copy))]
    assert task_files, "應至少讀過 requirement.md"
    assert not [p for p in task_files if "acceptance" in p or "_reference" in p]


def test_run_task_g3_files(task_copy, tmp_path, monkeypatch, spy_open):
    monkeypatch.setattr(sop_runner.role_agent, "run_role", fake_run_role)
    monkeypatch.setattr(run_mod.config, "REVIEWER_MODELS", ["a", "b"])
    sop = {k: sop_generator.FEW_SHOT_SOP[k] for k in ("project", "steps")}
    monkeypatch.setattr(sop_generator, "generate_sop_with_analysis", lambda *a: (sop, {"scale": "小"}))
    monkeypatch.setattr(sop_reviewer, "refine_sop",
                        lambda *a: (sop, {"scale": "小"}, [{"round": 1, "reviewer_model": "a", "approve": True,
                                                            "issues": []}]))
    out = tmp_path / "runs" / "dev_todo" / "g3_ai" / "0"
    meta = run_mod.run_task(str(task_copy), "g3_ai", str(out), "groq/m", 0)
    assert meta["status"] == "ok", meta["error"]
    assert {p.name for p in out.iterdir()} == RUN_FILES_G2 | {"sop_draft.json", "reviews.json", "sop_analysis.json"}
    assert set(json.loads((out / "sop.json").read_text(encoding="utf-8"))) == {"project", "steps"}
    assert not [p for p in spy_open if "acceptance" in p or "_reference" in p]


def test_run_task_any_exception_becomes_meta(task_copy, tmp_path, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("模型掛了")
    monkeypatch.setattr(sop_runner.role_agent, "run_role", boom)
    out = tmp_path / "run"
    meta = run_mod.run_task(str(task_copy), "g2_human", str(out), "groq/m", 0)
    assert meta["status"] == "failed" and "模型掛了" in meta["error"]
    assert json.loads((out / "meta.json").read_text(encoding="utf-8"))["status"] == "failed"
    # 題目資料夾不存在也一樣寫成 meta
    meta = run_mod.run_task(str(tmp_path / "no_such_task"), "g2_human", str(tmp_path / "run2"), "groq/m", 0)
    assert meta["status"] == "failed" and (tmp_path / "run2" / "meta.json").exists()


def test_run_task_timeout(task_copy, tmp_path, monkeypatch):
    monkeypatch.setattr(sop_runner.role_agent, "run_role", fake_run_role)
    monkeypatch.setattr(run_mod, "RUN_TIMEOUT_S", -1)
    meta = run_mod.run_task(str(task_copy), "g2_human", str(tmp_path / "run"), "groq/m", 0)
    assert meta["status"] == "timeout"


def test_run_task_quota_exhausted_removes_partial_and_reraises(task_copy, tmp_path, monkeypatch):
    calls = []

    def quota_on_third(step, *a, **k):
        calls.append(step.id)
        if len(calls) == 3:
            raise QuotaExhausted("groq", "groq/m", "per day")
        return fake_run_role(step, *a, **k)

    monkeypatch.setattr(sop_runner.role_agent, "run_role", quota_on_third)
    out = tmp_path / "runs" / "dev_todo" / "g2_human" / "0"
    with pytest.raises(QuotaExhausted):
        run_mod.run_task(str(task_copy), "g2_human", str(out), "groq/m", 0)
    assert not out.exists()                       # 半成品資料夾已刪除，也沒有 meta.json
    assert task_copy.exists() and (task_copy / "requirement.md").exists()


def test_run_task_g1_not_implemented(tmp_path):
    with pytest.raises(NotImplementedError):
        run_mod.run_task("x", "g1_nosop", str(tmp_path), "m", 0)


def test_official_task_requires_b_human_sop(tmp_path, monkeypatch):
    monkeypatch.setattr(run_mod, "HUMAN_SOP", tmp_path / "missing_human_sop.json")
    task = tmp_path / "tasks" / "srdd_x"
    task.mkdir(parents=True)
    (task / "requirement.md").write_text("# X\n\n需求", encoding="utf-8")
    (task / "meta.json").write_text('{"task_id": "srdd_x", "source": "SRDD"}', encoding="utf-8")
    meta = run_mod.run_task(str(task), "g2_human", str(tmp_path / "run"), "groq/m", 0)
    assert meta["status"] == "failed" and "human_sop" in meta["error"]
    assert not (tmp_path / "run" / "sop.json").exists()
    assert run_mod._is_dev_task(run_mod.config.ROOT / "tasks" / "_dev" / "dev_todo")
    assert not run_mod._is_dev_task(task)
    # 開發題目仍可用備用版
    assert run_mod.load_human_sop("P", allow_fallback=True)["project"] == "P"
