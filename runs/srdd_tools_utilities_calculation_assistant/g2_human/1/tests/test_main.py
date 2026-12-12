import pytest
import subprocess
import sys
from main import calculate

def test_calculate_basic_ops():
    assert calculate("add", 1, 2) == 3.0
    assert calculate("sub", 5, 3) == 2.0
    assert calculate("mul", 4, 2) == 8.0
    assert calculate("div", 10, 2) == 5.0

def test_calculate_advanced_ops():
    assert calculate("pow", 2, 3) == 8.0
    assert calculate("sqrt", 9) == 3.0
    assert calculate("percent", 15, 200) == 30.0

def test_calculate_errors():
    with pytest.raises(ValueError):
        calculate("invalid", 1, 2)
    with pytest.raises(ValueError):
        calculate("add", 1)
    with pytest.raises(ValueError):
        calculate("sqrt", -1)
    with pytest.raises(ZeroDivisionError):
        calculate("div", 1, 0)

def test_cli_success():
    result = subprocess.run([sys.executable, "main.py", "add", "1", "2"], 
                            capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.strip() == "3.0"

def test_cli_error_invalid_op():
    result = subprocess.run([sys.executable, "main.py", "invalid", "1", "2"], 
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "Invalid operation" in result.stderr

def test_cli_error_missing_operand():
    result = subprocess.run([sys.executable, "main.py", "add", "1"], 
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "requires two operands" in result.stderr

def test_cli_error_div_zero():
    result = subprocess.run([sys.executable, "main.py", "div", "1", "0"], 
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "Division by zero" in result.stderr

def test_cli_invalid_numeric():
    result = subprocess.run([sys.executable, "main.py", "add", "a", "b"], 
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "Invalid numeric argument" in result.stderr
