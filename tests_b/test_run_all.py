import json
from pathlib import Path

import pytest

from common.llm import QuotaExhausted
from experiments import run_all


@pytest.fixture
def fake_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(run_all, "RUNS_DIR", tmp_path / "runs")
    calls = []

    def fake_run_one(task_dir, group, seed, out_dir, model):
        calls.append((Path(task_dir).name, group))
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "log.jsonl").write_text(json.dumps({"latency_s": 1.0}) + "\n" + json.dumps({"latency_s": 0.0}) + "\n",
                                       encoding="utf-8")
        meta = {"status": "ok", "total_cost": 0.01, "total_tokens": 10, "total_time": 1.0}
        (out / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        return meta

    monkeypatch.setattr(run_all, "run_one", fake_run_one)
    return calls


def test_tasks_follow_tasks_md_order_and_skip_underscore():
    tasks = run_all.list_tasks()
    ids = [run_all._task_id(t) for t in tasks]
    assert ids and all(not t.name.startswith("_") for t in tasks)
    order = run_all._tasks_md_order()
    assert ids == [i for i in order if i in ids]


def test_plan_is_task_outer_group_inner():
    tasks = run_all.list_tasks()[:2]
    plan = run_all.build_plan(tasks, ["g2_human", "g3_ai"], [0])
    assert [(p["task_id"], p["group"]) for p in plan] == [
        (run_all._task_id(tasks[0]), "g2_human"), (run_all._task_id(tasks[0]), "g3_ai"),
        (run_all._task_id(tasks[1]), "g2_human"), (run_all._task_id(tasks[1]), "g3_ai")]


def test_runs_pending_and_skips_done(fake_runs):
    tid = run_all._task_id(run_all.list_tasks()[0])
    assert run_all.main(["--tasks", tid, "--groups", "g2_human,g3_ai", "--workers", "1"]) == 0
    assert [g for _, g in fake_runs] == ["g2_human", "g3_ai"]
    fake_runs.clear()
    run_all.main(["--tasks", tid, "--groups", "g2_human,g3_ai", "--workers", "1"])
    assert fake_runs == []          # 已有 meta.json：跳過
    run_all.main(["--tasks", tid, "--groups", "g3_ai", "--workers", "1", "--force"])
    assert [g for _, g in fake_runs] == ["g3_ai"]


def test_dry_run_runs_nothing(fake_runs, capsys):
    assert run_all.main(["--dry-run", "--groups", "g2_human"]) == 0
    assert fake_runs == [] and "待跑" in capsys.readouterr().out


def test_quota_stops_dispatch(fake_runs, monkeypatch, capsys):
    original = run_all.run_one

    def quota_on_second(task_dir, group, seed, out_dir, model):
        if len(fake_runs) == 1:
            fake_runs.append(("quota", group))
            raise QuotaExhausted("groq", "m")
        return original(task_dir, group, seed, out_dir, model)

    monkeypatch.setattr(run_all, "run_one", quota_on_second)
    assert run_all.main(["--groups", "g2_human,g3_ai", "--workers", "1"]) == 0
    assert len(fake_runs) == 2      # 第二個組合額度用完後就不再派工
    assert "今日額度用盡" in capsys.readouterr().out


def test_max_calls_stops_dispatch(fake_runs):
    run_all.main(["--groups", "g2_human,g3_ai", "--workers", "1", "--max-calls", "2"])
    assert len(fake_runs) == 2      # 每個組合 1 次實際呼叫，達到 2 就停


def test_g1_skipped_when_not_implemented(fake_runs, monkeypatch, capsys):
    monkeypatch.setattr(run_all, "g1_available", lambda: False)
    tid = run_all._task_id(run_all.list_tasks()[0])
    run_all.main(["--tasks", tid, "--workers", "1"])
    assert [g for _, g in fake_runs] == ["g2_human", "g3_ai"]
    assert "略過 g1" in capsys.readouterr().out


def test_job_locked_by_another_process_is_skipped(fake_runs, capsys):
    job = run_all.build_plan(run_all.list_tasks()[:1], ["g2_human"], [0])[0]
    with run_all._job_lock(job["out_dir"]) as got:
        assert got
        assert run_all.run_job(job, "m") == {"status": run_all.LOCKED}   # 鎖被持有：不執行
    assert fake_runs == []
    assert run_all.run_job(job, "m")["status"] == "ok"                     # 鎖釋放後可以執行
    assert run_all.run_job(job, "m") == {"status": run_all.SKIPPED}        # 已有 meta.json：不重跑


def test_task_with_other_model_is_skipped(fake_runs, capsys):
    task = run_all.list_tasks()[0]
    out = run_all.out_dir_for(task, "g1_nosop", 0)
    out.mkdir(parents=True)
    (out / "meta.json").write_text(json.dumps({"status": "ok", "model": "groq/qwen/qwen3.8-27b"}), encoding="utf-8")
    run_all.main(["--tasks", task.name, "--workers", "1", "--model", "cloudflare/@cf/qwen/qwen3.8-27b"])
    assert fake_runs == []
    assert "略過這一題" in capsys.readouterr().out
    run_all.main(["--tasks", task.name, "--workers", "1", "--model", "groq/qwen/qwen3.8-27b"])
    assert [g for _, g in fake_runs] == ["g2_human", "g3_ai"]
