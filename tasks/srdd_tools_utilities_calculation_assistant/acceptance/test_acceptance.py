import math
import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from main import calculate

MAIN_PY = str(Path(main.__file__).resolve())
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run_cli(*args):
    return subprocess.run([sys.executable, MAIN_PY, *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=10, env=ENV)


@pytest.mark.parametrize("op,a,b,expected", [
    ("add", 2, 3, 5), ("sub", 2, 3, -1), ("mul", -4, 2.5, -10), ("div", 7, 2, 3.5),
    ("add", 0.1, 0.2, 0.3),
])
def test_basic_arithmetic(op, a, b, expected):
    assert calculate(op, a, b) == pytest.approx(expected)


@pytest.mark.parametrize("a,b,expected", [(2, 10, 1024), (9, 0.5, 3), (2, -1, 0.5), (5, 0, 1)])
def test_power(a, b, expected):
    assert calculate("pow", a, b) == pytest.approx(expected)


def test_square_root():
    assert calculate("sqrt", 16) == pytest.approx(4)
    assert calculate("sqrt", 2) == pytest.approx(math.sqrt(2))
    assert calculate("sqrt", 0) == 0


@pytest.mark.parametrize("a,b,expected", [(15, 200, 30), (100, 7, 7), (50, -8, -4), (0, 99, 0)])
def test_percentage(a, b, expected):
    assert calculate("percent", a, b) == pytest.approx(expected)


def test_returns_float():
    assert isinstance(calculate("add", 1, 2), float)
    assert isinstance(calculate("sqrt", 9), float)


def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        calculate("div", 1, 0)


def test_invalid_input():
    with pytest.raises(ValueError):
        calculate("sqrt", -1)
    with pytest.raises(ValueError):
        calculate("mod", 5, 2)
    with pytest.raises(ValueError):
        calculate("add", 1)


def test_cli():
    ok = run_cli("pow", "2", "10")
    assert ok.returncode == 0 and float(ok.stdout.strip()) == 1024
    ok = run_cli("sqrt", "81")
    assert ok.returncode == 0 and float(ok.stdout.strip()) == 9
    bad = run_cli("div", "1", "0")
    assert bad.returncode != 0 and bad.stderr.strip()
    bad = run_cli("sqrt", "-4")
    assert bad.returncode != 0 and bad.stderr.strip()
