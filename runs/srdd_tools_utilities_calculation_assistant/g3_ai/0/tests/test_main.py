import pytest
import subprocess
import sys

from main import calculate

# Unit tests for calculate function

def test_calculate_operations():
    assert calculate("add", 1, 2) == 3.0
    assert calculate("sub", 5, 3) == 2.0
    assert calculate("mul", 2, 3) == 6.0
    assert calculate("div", 6, 2) == 3.0
    assert calculate("pow", 2, 10) == 1024.0
    assert calculate("sqrt", 9) == 3.0
    assert calculate("percent", 15, 200) == 30.0

def test_calculate_unknown_op():
    with pytest.raises(ValueError):
        calculate("mod", 10, 3)

def test_calculate_missing_b():
    with pytest.raises(ValueError):
        calculate("add", 1)
    with pytest.raises(ValueError):
        calculate("percent", 15)

def test_calculate_sqrt_negative():
    with pytest.raises(ValueError):
        calculate("sqrt", -4)

def test_calculate_div_zero():
    with pytest.raises(ZeroDivisionError):
        calculate("div", 1, 0)

# CLI tests using subprocess

def run_cli(args):
    return subprocess.run([sys.executable, "main.py"] + args, capture_output=True, text=True)

def test_cli_success():
    result = run_cli(["pow", "2", "10"])
    assert result.returncode == 0
    assert result.stdout.strip() == "1024.0"
    assert result.stderr == ""

def test_cli_failure_unknown_op():
    result = run_cli(["mod", "10", "3"])
    assert result.returncode != 0
    assert result.stderr != ""
    assert result.stdout == ""
