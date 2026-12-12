import pytest
import subprocess
import sys
import os

from main import calculate

# Unit Tests for calculate()

def test_calculate_operations():
    assert calculate("add", 1, 2) == 3.0
    assert calculate("sub", 5, 3) == 2.0
    assert calculate("mul", 4, 5) == 20.0
    assert calculate("div", 10, 2) == 5.0
    assert calculate("pow", 2, 10) == 1024.0
    assert calculate("sqrt", 16) == 4.0
    assert calculate("percent", 15, 200) == 30.0

def test_calculate_invalid_op():
    with pytest.raises(ValueError):
        calculate("invalid_op", 1, 2)

def test_calculate_missing_b():
    with pytest.raises(ValueError):
        calculate("add", 1)
    with pytest.raises(ValueError):
        calculate("div", 1)

def test_calculate_sqrt_negative():
    with pytest.raises(ValueError):
        calculate("sqrt", -4)

def test_calculate_div_zero():
    with pytest.raises(ZeroDivisionError):
        calculate("div", 1, 0)

# Integration Tests for CLI

def run_cli(args):
    script = os.path.join(os.path.dirname(__file__), "main.py")
    return subprocess.run([sys.executable, script] + args, capture_output=True, text=True)

def test_cli_success():
    result = run_cli(["pow", "2", "10"])
    assert result.returncode == 0
    assert result.stdout.strip() == "1024.0"
    assert result.stderr == ""

def test_cli_invalid_op():
    result = run_cli(["foo", "1", "2"])
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Unsupported operation" in result.stderr

def test_cli_missing_b():
    result = run_cli(["add", "1"])
    assert result.returncode != 0
    assert result.stdout == ""
    assert "requires two operands" in result.stderr

def test_cli_div_zero():
    result = run_cli(["div", "1", "0"])
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Division by zero" in result.stderr

def test_cli_invalid_number():
    result = run_cli(["add", "abc", "2"])
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Invalid number format" in result.stderr

def test_cli_insufficient_args():
    result = run_cli(["add"])
    assert result.returncode != 0
    assert result.stdout == ""
    assert "Usage" in result.stderr
