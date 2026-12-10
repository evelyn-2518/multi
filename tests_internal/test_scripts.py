"""A10：case_study.py、sop_stats.py、角色歸類。"""
import csv
import importlib.util
import json
from pathlib import Path

from common.roles import role_category

ROOT = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


case_study = _load("case_study")
sop_stats = _load("sop_stats")


def _step(i, role, inp, out, nxt=None):
    return {"id": i, "role": role, "instruction": "x", "input": inp, "output": out, "acceptance": "ok", "next": nxt}


G2 = {"project": "p", "steps": [
    _step(1, "產品經理", ["requirement"], ["prd.md"]),
    _step(2, "架構師", ["prd.md"], ["design.md"]),
    _step(3, "專案經理", ["design.md"], ["tasks.md"]),
    _step(4, "工程師", ["tasks.md"], ["main.py"]),
    _step(5, "測試員", ["main.py"], ["test_main.py"], "on_test_fail: 4")]}
G3 = {"project": "p", "steps": [
    _step(1, "需求分析師", ["requirement"], ["req.md"]),
    _step(2, "資料儲存設計師", ["req.md"], ["storage.md"]),
    _step(3, "工程師", ["storage.md"], ["main.py"]),
    _step(4, "測試員", ["main.py"], ["test_main.py"], "on_test_fail: 3")]}


def _run(root, task, group, seed, sop=None, meta=None, **extra):
    d = root / task / group / str(seed)
    d.mkdir(parents=True)
    if sop is not None:
        (d / "sop.json").write_text(json.dumps(sop, ensure_ascii=False), encoding="utf-8")
    (d / "meta.json").write_text(json.dumps(meta or {"status": "ok", "iterations": 1,
                                                     "self_tests_passed": 3, "self_tests_total": 4}),
                                 encoding="utf-8")
    for name, data in extra.items():
        (d / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return d


def test_role_category():
    assert role_category("產品經理") == "需求分析"
    assert role_category("專案經理") == "規劃"
    assert role_category("Project Manager") == "規劃"
    assert role_category("UI 設計師") == "UI 設計" and role_category("UI設計師") == "UI 設計"
    assert role_category("Build Engineer") == "實作"          # 不可因 "ui" 子字串誤判
    assert role_category("資料儲存設計師") == "資料設計"
    assert role_category("架構師") == "架構設計"
    assert role_category("測試工程師") == "測試"
    assert role_category("工程師") == "實作"
    assert role_category("吉祥物") == "其他"


def test_compare_steps():
    d = case_study.compare_steps(G2, G3)
    assert d["omitted"] == ["架構設計", "規劃"]
    assert d["added"] == ["資料設計"]
    assert d["common"] == ["需求分析", "實作", "測試"]


def test_case_study_markdown(tmp_path):
    runs, tasks = tmp_path / "runs", tmp_path / "tasks"
    (tasks / "t1").mkdir(parents=True)
    (tasks / "t1" / "requirement.md").write_text("# 記帳本\n\n需求", encoding="utf-8")
    (tasks / "t1" / "meta.json").write_text('{"type": "tool"}', encoding="utf-8")
    _run(runs, "t1", "g2_human", 0, G2)
    _run(runs, "t1", "g3_ai", 0, G3, sop_draft=G3, sop_analysis={"scale": "小", "risks": ["a", "b"]},
         reviews=[{"round": 1, "reviewer_model": "m", "approve": False, "issues": ["缺 | 測試"]}])
    res = tmp_path / "results.csv"
    with res.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["task_id", "group", "seed", "passed", "total", "pass_rate", "executability"])
        w.writeheader()
        w.writerow({"task_id": "t1", "group": "g3_ai", "seed": 0, "passed": 5, "total": 6,
                    "pass_rate": 0.833, "executability": 3})
    md = case_study.build_case_study("t1", 0, runs, res, tasks)
    assert md.startswith("# 個案對照：記帳本")
    assert "| 步驟數 | 5 | 4 |" in md
    assert "| 驗收測試通過 | — | 5/6 |" in md and "| executability（1–4） | — | 3 |" in md
    assert "省略的步驟**（g2 有、g3 沒有）：架構設計、規劃" in md
    assert "新增的步驟**（g3 有、g2 沒有）：資料設計" in md
    assert "審核後未修改" in md and "**risks**：a；b" in md
    assert "缺 \\| 測試" in md                     # 表格內的 | 要跳脫


def test_case_study_missing_group_and_cli(tmp_path):
    runs, tasks = tmp_path / "runs", tmp_path / "tasks"
    _run(runs, "t1", "g3_ai", 0, G3)
    md = case_study.build_case_study("t1", 0, runs, tmp_path / "none.csv", tasks)
    assert "找不到 g2 人工 SOP" in md and "無法比較" in md and "尚未產生" in md
    out = tmp_path / "case.md"
    assert case_study.main(["--task", "t1", "--runs", str(runs), "--tasks-dir", str(tasks),
                            "--results", str(tmp_path / "none.csv"), "--out", str(out)]) == 0
    assert out.read_text(encoding="utf-8") == md


def test_sop_stats(tmp_path):
    runs, tasks = tmp_path / "runs", tmp_path / "tasks"
    for t, typ in (("a", "game"), ("b", "tool")):
        (tasks / t).mkdir(parents=True)
        (tasks / t / "meta.json").write_text(json.dumps({"type": typ}), encoding="utf-8")
    (tasks / "_dev" / "d").mkdir(parents=True)
    _run(runs, "a", "g3_ai", 0, G3, sop_draft=G2)
    _run(runs, "b", "g3_ai", 0, G2)
    _run(runs, "b", "g2_human", 0, G2)            # 非 g3，不計
    _run(runs, "d", "g3_ai", 0, G3)               # dev 題目，預設不計
    _run(runs, "_preview", "g3_ai", 0, G3)        # 預覽，一律不計
    items = sop_stats.collect(runs, tasks)
    assert [(i["task_id"], i["n_steps"], i["type"], i["draft_n_steps"]) for i in items] == \
        [("a", 4, "game", 5), ("b", 5, "tool", None)]
    assert len(sop_stats.collect(runs, tasks, include_dev=True)) == 3
    md = sop_stats.build_stats(items, G2)
    assert "SOP 數：2（2 題）" in md and "**2** 種 / 2 份" in md
    assert "| 4 | 1 | 50% |" in md and "| 5 | 1 | 50% |" in md
    assert "| 測試員 | 測試 | 2 | 100% | 2 |" in md
    assert "g2 人工 SOP 固定 5 步" in md
    assert "找不到任何" in sop_stats.build_stats([])


def test_recompute_costs(tmp_path):
    rc = _load("recompute_costs")
    from common.llm import PRICES
    d = tmp_path / "runs" / "t" / "g2_human" / "0"
    d.mkdir(parents=True)
    rows = [{"model": "groq/qwen/qwen3.8-27b", "tokens_in": 1_000_000, "tokens_out": 0, "cost_usd": 0.0},
            {"model": "ollama/phi4-mini-8k", "tokens_in": 500, "tokens_out": 500, "cost_usd": 0.0},
            {"model": "openrouter/nvidia/nemotron-3-ultra-550b-a55b:free", "tokens_in": 0,
             "tokens_out": 1_000_000, "cost_usd": 0.0}]
    (d / "log.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (d / "meta.json").write_text(json.dumps({"total_cost": 0.0}), encoding="utf-8")
    expect = PRICES["groq/qwen/qwen3.8-27b"][0] + PRICES["openrouter/nvidia/nemotron-3-ultra-550b-a55b"][1]
    assert rc.recompute_run(d, dry_run=True) == (0.0, round(expect, 6))
    assert json.loads((d / "meta.json").read_text(encoding="utf-8"))["total_cost"] == 0.0   # dry-run 不改
    rc.recompute_run(d)
    assert json.loads((d / "meta.json").read_text(encoding="utf-8"))["total_cost"] == round(expect, 6)


def test_prices_cover_configured_models():
    """.env 實際使用的模型都要有價格（ollama 本機為 0）。"""
    import warnings
    from common import config
    from common.llm import price_of
    models = [config.MAIN_MODEL, *config.REVIEWER_MODELS, *config.JUDGE_MODELS]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for m in filter(None, models):
            pin, pout = price_of(m)
            assert m.startswith("ollama/") or (pin > 0 and pout > 0), m
