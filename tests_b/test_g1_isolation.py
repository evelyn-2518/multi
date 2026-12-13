"""g1 無 SOP 的隔離測試（A 第 39 點更正 1 的第 2 項）。

A 的 `tests_internal/test_run.py` 已經用 `spy_open` 證明 g2、g3 的 `run_task`
從未開啟 `acceptance/` 與 `_reference/`，但 **g1 走的是 `baseline/no_sop.py`**
（`executor.run.run_task` 對 g1 直接拋 NotImplementedError），所以 g1 原本沒有同類測試。
這一支補上 g1，讓三組都有「程式層面不可能讀到隱藏驗收」的自動證據。

報告第 1.3 節引用這支測試；原本那段「掃 log.jsonl」的證據不成立
（`log.jsonl` 只有 8 個統計欄位、沒有對話內容），已刪除。
"""
from __future__ import annotations

import builtins
import io
import json
import os
from pathlib import Path

import pytest

from baseline import no_sop

CODE = "def f():\n    return 1\n"
TEST = "from main import f\ndef test_f():\n    assert f() == 1\n"

# 只要有一次讀到隱藏驗收，這個字串就會出現在被開啟的檔案或產出裡
MARKER = "HIDDEN_ACCEPTANCE_MARKER_DO_NOT_LEAK"


@pytest.fixture
def fake_task(tmp_path: Path) -> Path:
    """一個最小但「陷阱齊全」的題目：acceptance/ 與 _reference/ 真的存在且有內容。"""
    task = tmp_path / "tasks" / "fake_task"
    (task / "acceptance").mkdir(parents=True)
    (task / "_reference").mkdir(parents=True)
    (task / "requirement.md").write_text(
        "# 假題目\n\n寫一個 f()。\n\n## 介面規格\n\n- 入口檔：`main.py`\n"
        "- `def f() -> int`：回傳 1。\n", encoding="utf-8")
    (task / "meta.json").write_text(json.dumps(
        {"task_id": "fake_task", "source": "dev", "srdd_name": "", "srdd_category": "",
         "type": "tool", "entry": "main.py"}, ensure_ascii=False), encoding="utf-8")
    (task / "acceptance" / "test_acceptance.py").write_text(
        f"# {MARKER}\nfrom main import f\n\n\ndef test_hidden_f():\n    assert f() == 1\n",
        encoding="utf-8")
    (task / "_reference" / "main.py").write_text(f"# {MARKER}\n{CODE}", encoding="utf-8")
    return task


@pytest.fixture
def spy_open(monkeypatch):
    """記錄所有被開啟的檔案路徑（與 A 的 `tests_internal` 同一套做法）。"""
    opened: list[str] = []
    real_open, real_io_open = builtins.open, io.open

    def spy(file, *a, **k):
        if isinstance(file, (str, bytes, os.PathLike)):
            opened.append(os.path.abspath(os.fsdecode(file)))
        return real_open(file, *a, **k)

    monkeypatch.setattr(builtins, "open", spy)
    monkeypatch.setattr(io, "open", spy)
    return opened


def fake_run_role(step, inputs, requirement, model, seed, log_path, feedback=None):
    """不打 API：直接產出會通過的程式與測試，並寫一行 log（格式同 §2.3）。"""
    if log_path:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": "t", "step": f"step{step.id}", "role": step.role,
                                 "model": model, "tokens_in": 10, "tokens_out": 5,
                                 "cost_usd": 0.001, "latency_s": 0.1}) + "\n")
    return {o: (TEST if o.startswith("test_") else CODE) for o in step.output}


def test_g1_never_opens_acceptance_or_reference(fake_task, tmp_path, monkeypatch, spy_open):
    monkeypatch.setattr(no_sop.role_agent, "run_role", fake_run_role)
    out = tmp_path / "runs" / "fake_task" / "g1_nosop" / "0"

    meta = no_sop.run_nosop(str(fake_task), str(out), "groq/m", 0)

    assert meta["status"] == "ok", meta["error"]
    assert meta["group"] == "g1_nosop"

    task_files = [Path(p).relative_to(fake_task) for p in spy_open
                  if p.startswith(str(fake_task))]
    assert task_files, "g1 應該至少讀過 requirement.md"
    assert any(p.name == "requirement.md" for p in task_files)
    # 比對「相對於題目資料夾的路徑片段」，不是絕對路徑的子字串 ——
    # pytest 的 tmp 目錄名稱取自測試函式名，本身就含有 "acceptance"，用子字串會誤判。
    leaked = [str(p) for p in task_files
              if {"acceptance", "_reference"} & set(p.parts)]
    assert not leaked, f"g1 讀到了隱藏驗收或參考解答：{leaked}"


def test_g1_run_output_contains_no_hidden_acceptance_content(fake_task, tmp_path, monkeypatch):
    """第二道防線：就算哪天開檔的路徑判斷失準，產出裡也不該出現隱藏驗收的內容。"""
    monkeypatch.setattr(no_sop.role_agent, "run_role", fake_run_role)
    out = tmp_path / "runs" / "fake_task" / "g1_nosop" / "0"

    no_sop.run_nosop(str(fake_task), str(out), "groq/m", 0)

    produced = [p for p in out.rglob("*") if p.is_file()]
    assert produced, "應該有產出檔案"
    for p in produced:
        text = p.read_text(encoding="utf-8", errors="replace")
        assert MARKER not in text, f"{p.name} 出現隱藏驗收的內容"
        assert "test_hidden_f" not in text, f"{p.name} 出現隱藏驗收的測試函式名"


def test_the_leak_detector_actually_detects_a_leak(fake_task, tmp_path, monkeypatch, spy_open):
    """反向測試：故意讓角色代理去讀 `acceptance/`，確認上面兩支測試真的抓得到。

    這支的存在理由是 A 第 39 點：原本第 1.3 節的「掃 log.jsonl」是**必然找不到東西**的檢查，
    被當成了隔離證據。所以這裡先證明偵測機制會失敗，上面的「沒有洩漏」才有意義。
    """
    def leaking_run_role(step, inputs, requirement, model, seed, log_path, feedback=None):
        (fake_task / "acceptance" / "test_acceptance.py").read_text(encoding="utf-8")
        return fake_run_role(step, inputs, requirement, model, seed, log_path, feedback)

    monkeypatch.setattr(no_sop.role_agent, "run_role", leaking_run_role)
    out = tmp_path / "runs" / "fake_task" / "g1_nosop" / "0"
    no_sop.run_nosop(str(fake_task), str(out), "groq/m", 0)

    task_files = [Path(p).relative_to(fake_task) for p in spy_open
                  if p.startswith(str(fake_task))]
    leaked = [str(p) for p in task_files if {"acceptance", "_reference"} & set(p.parts)]
    assert leaked, "偵測機制失效：故意讀了 acceptance/ 卻沒被抓到"
