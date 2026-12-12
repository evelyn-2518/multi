import pytest
from main import calculate

def test_add():
    assert calculate("add", 2, 3) == 5.0

def test_sub():
    assert calculate("sub", 5, 3) == 2.0

def test_mul():
    assert calculate("mul", 4, 5) == 20.0

def test_div():
    assert calculate("div", 10, 2) == 5.0

def test_div_zero():
    with pytest.raises(ZeroDivisionError):
        calculate("div", 10, 0)

def test_pow():
    assert calculate("pow", 2, 10) == 1024.0

def test_sqrt():
    assert calculate("sqrt", 16) == 4.0

def test_sqrt_negative():
    with pytest.raises(ValueError):
        calculate("sqrt", -1)

def test_percent():
    assert calculate("percent", 15, 200) == 30.0

def test_unknown_op():
    with pytest.raises(ValueError):
        calculate("mod", 10, 3)

def test_missing_b():
    with pytest.raises(ValueError):
        calculate("add", 10)
