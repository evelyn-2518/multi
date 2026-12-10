import pytest
import subprocess
import sys
from main import calculate

def test_calculate_add():
    assert calculate("add", 1, 2) == 3.0

def test_calculate_sub():
    assert calculate("sub", 5, 3) == 2.0

def test_calculate_mul():
    assert calculate("mul", 4, 5) == 20.0

def test_calculate_div():
    assert calculate("div", 10, 2) == 5.0

def test_calculate_pow():
    assert calculate("pow", 2, 10) == 1024.0

def test_calculate_sqrt():
    assert calculate("sqrt", 16) == 4.0

def test_calculate_percent():
    assert calculate("percent", 15, 200) == 30.0

def test_calculate_errors():
    with pytest.raises(ValueError):
        calculate("invalid", 1, 1)
    with pytest.raises(ValueError):
        calculate("add", 1)
    with pytest.raises(ValueError):
        calculate("sqrt", -1)
    with pytest.raises(ZeroDivisionError):
        calculate("div", 1, 0)

def test_cli_success():
    result = subprocess.run([sys.executable, "main.py", "add", "1", "2"], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.strip() == "3.0"

def test_cli_error():
    result = subprocess.run([sys.executable, "main.py", "invalid", "1", "2"], capture_output=True, text=True)
    assert result.returncode != 0
    assert result.stderr != ""
