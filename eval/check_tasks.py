"""B2 驗收：每題把 acceptance/ 測試複製到 _reference/ 的臨時副本執行 pytest，確認參考解答全部通過。

用法：python -m eval.check_tasks [task_id ...]
略過 `_` 開頭的資料夾（例如 _dev、_srdd）。全部通過時結束代碼 0。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
REQUIRED = ("requirement.md", "meta.json", "acceptance", "_reference")


def task_dirs(names=None):
    for d in sorted(TASKS_DIR.iterdir()):
        if d.is_dir() and not d.name.startswith("_") and (not names or d.name in names):
            yield d


def check(task: Path) -> tuple[bool, str]:
    missing = [n for n in REQUIRED if not (task / n).exists()]
    if missing:
        return False, f"缺少 {', '.join(missing)}"
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copytree(task / "_reference", work, dirs_exist_ok=True)
        for f in (task / "acceptance").iterdir():
            if f.is_file():
                shutil.copy2(f, work / f.name)
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "."],
                           cwd=work, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL, timeout=300)
    last = (r.stdout.strip().splitlines() or [""])[-1]
    return r.returncode == 0, last if r.returncode == 0 else r.stdout[-3000:]


def main(argv):
    ok_all = True
    for task in task_dirs(set(argv)):
        ok, info = check(task)
        ok_all &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] {task.name}: {info}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
