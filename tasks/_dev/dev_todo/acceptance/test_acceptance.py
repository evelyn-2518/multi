import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from main import add_task, complete_task, delete_task, list_tasks

MAIN_PY = str(Path(main.__file__).resolve())
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # 讓子行程輸出 UTF-8（Windows 預設為 cp950）


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_empty_list_when_no_file():
    assert list_tasks() == []


def test_add_returns_incrementing_ids_and_lists():
    assert add_task("買牛奶") == 1
    assert add_task("  寫報告  ") == 2
    assert list_tasks() == [
        {"id": 1, "title": "買牛奶", "done": False},
        {"id": 2, "title": "寫報告", "done": False},
    ]


def test_add_empty_title_raises():
    with pytest.raises(ValueError):
        add_task("   ")


def test_complete_and_delete():
    a, b = add_task("a"), add_task("b")
    assert complete_task(a) is True
    assert delete_task(b) is True
    assert list_tasks() == [{"id": a, "title": "a", "done": True}]
    assert complete_task(99) is False
    assert delete_task(b) is False


def test_ids_not_reused_after_delete():
    add_task("a")
    b = add_task("b")
    delete_task(b)
    assert add_task("c") == b + 1


def test_persisted_to_todo_json(in_tmp_dir):
    add_task("持久化")
    assert (in_tmp_dir / "todo.json").exists()
    json.loads((in_tmp_dir / "todo.json").read_text(encoding="utf-8"))
    out = subprocess.run([sys.executable, MAIN_PY, "list"], cwd=in_tmp_dir, capture_output=True,
                         text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    assert out.returncode == 0
    assert "1. [ ] 持久化" in out.stdout


def test_cli_add_done_delete(in_tmp_dir):
    def run(*args):
        return subprocess.run([sys.executable, MAIN_PY, *args], cwd=in_tmp_dir, capture_output=True,
                              text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    r = run("add", "task one")
    assert r.returncode == 0 and r.stdout.strip() == "1"
    assert run("done", "1").returncode == 0
    assert "1. [x] task one" in run("list").stdout
    assert run("delete", "5").returncode != 0
    assert run("delete", "1").returncode == 0
    assert run("list").stdout.strip() == ""
