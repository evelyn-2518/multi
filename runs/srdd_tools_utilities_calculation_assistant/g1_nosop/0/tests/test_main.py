import pytest
import main

def test_add():
    assert main.calculate("add", 2, 3) == 5.0

def test_sub():
    assert main.calculate("sub", 5, 3) == 2.0

def test_mul():
    assert main.calculate("mul", 4, 3) == 12.0

def test_div():
    assert main.calculate("div", 10, 2) == 5.0

def test_div_zero():
    with pytest.raises(ZeroDivisionError):
        main.calculate("div", 10, 0)

def test_pow():
    assert main.calculate("pow", 2, 10) == 1024.0

def test_sqrt():
    assert main.calculate("sqrt", 16) == 4.0

def test_sqrt_negative():
    with pytest.raises(ValueError):
        main.calculate("sqrt", -1)

def test_percent():
    assert main.calculate("percent", 15, 200) == 30.0

def test_invalid_op():
    with pytest.raises(ValueError):
        main.calculate("mod", 10, 3)

def test_missing_b():
    with pytest.raises(ValueError):
        main.calculate("add", 10)
