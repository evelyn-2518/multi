"""沙盒：在臨時副本中執行生成的程式與測試，不污染 code/ 與 tests/。

所有 subprocess：stdin=DEVNULL、有 timeout、env 固定 UTF-8，並移除 API 金鑰類環境變數
（生成的程式不需要、也不該拿到金鑰）。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Tuple

SMOKE_TIMEOUT_S = 10
PYTEST_TIMEOUT_S = 120      # 整體
PER_TEST_TIMEOUT_S = 30     # 單一測試（pytest-timeout）
OUTPUT_TAIL = 4000

_SECRET_MARKERS = ("API_KEY", "TOKEN", "SECRET", "PASSWORD")


def sandbox_env() -> Dict[str, str]:
    env = {k: v for k, v in os.environ.items() if not any(m in k.upper() for m in _SECRET_MARKERS)}
    env.update({
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    })
    env.pop("PYTHONPATH", None)
    return env


def _tail(text: str, n: int = OUTPUT_TAIL) -> str:
    return text if len(text) <= n else "...(前略)...\n" + text[-n:]


def _decode(b) -> str:
    if b is None:
        return ""
    return b.decode("utf-8", errors="replace") if isinstance(b, bytes) else b


def _copy_tree(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))


def smoke_run(code_dir) -> Tuple[bool, str]:
    """`python -c "import main"`：抓 SyntaxError / ImportError / import 時的例外。"""
    code_dir = Path(code_dir)
    if not (code_dir / "main.py").exists():
        return False, "找不到入口檔 main.py"
    with tempfile.TemporaryDirectory(prefix="smoke_") as tmp:
        _copy_tree(code_dir, Path(tmp))
        try:
            r = subprocess.run([sys.executable, "-c", "import main"], cwd=tmp, env=sandbox_env(),
                               stdin=subprocess.DEVNULL, capture_output=True, timeout=SMOKE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return False, f"import main 超過 {SMOKE_TIMEOUT_S} 秒（可能在 import 時就執行了 CLI 或無窮迴圈）"
        stderr = _decode(r.stderr)
        return r.returncode == 0, _tail(stderr)


def _parse_junit(path: Path) -> Tuple[int, int]:
    """回傳 (passed, total)；total 不含 skipped。"""
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    tests = failures = errors = skipped = 0
    for s in suites:
        tests += int(s.get("tests", 0))
        failures += int(s.get("failures", 0))
        errors += int(s.get("errors", 0))
        skipped += int(s.get("skipped", 0))
    total = tests - skipped
    return max(0, total - failures - errors), max(0, total)


def run_pytest(code_dir, tests_dir) -> dict:
    """把 tests 複製到 code_dir 的臨時副本執行 pytest；回傳 {passed, total, output}。"""
    code_dir, tests_dir = Path(code_dir), Path(tests_dir)
    with tempfile.TemporaryDirectory(prefix="pytest_") as tmp:
        work = Path(tmp)
        _copy_tree(code_dir, work)
        if tests_dir.is_dir():
            for f in tests_dir.iterdir():
                if f.is_file():
                    shutil.copy2(f, work / f.name)
        cmd = [sys.executable, "-m", "pytest", "-q", f"--timeout={PER_TEST_TIMEOUT_S}",
               "--junitxml=report.xml", "-p", "no:cacheprovider"]
        try:
            r = subprocess.run(cmd, cwd=work, env=sandbox_env(), stdin=subprocess.DEVNULL,
                               capture_output=True, timeout=PYTEST_TIMEOUT_S)
            output = _decode(r.stdout) + _decode(r.stderr)
        except subprocess.TimeoutExpired as e:
            output = _decode(e.stdout) + _decode(e.stderr) + f"\n[pytest 整體超過 {PYTEST_TIMEOUT_S} 秒，已中止]"
        report = work / "report.xml"
        passed = total = 0
        if report.exists():
            try:
                passed, total = _parse_junit(report)
            except ET.ParseError:
                output += "\n[report.xml 無法解析]"
        return {"passed": passed, "total": total, "output": _tail(output)}
