import subprocess
import sys
from pathlib import Path

import pytest

from main import evaluate

HERE = Path(__file__).resolve().parent


def test_basic_operations():
    assert evaluate("1+2") == 3
    assert evaluate("7-10") == -3
    assert evaluate("6*7") == 42
    assert evaluate("7/2") == 3.5


def test_precedence_and_parentheses():
    assert evaluate("2+3*4") == 14
    assert evaluate("(2+3)*4") == 20
    assert evaluate("10-4-3") == 3
    assert evaluate("8/4/2") == 1


def test_decimals_negatives_and_spaces():
    assert evaluate(" 2.5 * 4 ") == pytest.approx(10.0)
    assert evaluate("-3+5") == 2
    assert evaluate("-(1+2)*2") == -6
    assert evaluate("2*-3") == -6


def test_returns_float():
    assert isinstance(evaluate("1+1"), float)


def test_division_by_zero():
    with pytest.raises(ZeroDivisionError):
        evaluate("1/0")


@pytest.mark.parametrize("bad", ["", "   ", "1+", "(1+2", "1+2)", "2**3", "abc", "__import__('os')"])
def test_invalid_expressions(bad):
    with pytest.raises(ValueError):
        evaluate(bad)


def test_cli():
    ok = subprocess.run([sys.executable, "main.py", "2*(3+4)"], cwd=HERE, capture_output=True,
                        text=True, stdin=subprocess.DEVNULL, timeout=10)
    assert ok.returncode == 0 and float(ok.stdout.strip()) == 14
    bad = subprocess.run([sys.executable, "main.py", "1/0"], cwd=HERE, capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=10)
    assert bad.returncode != 0 and bad.stderr.strip()
