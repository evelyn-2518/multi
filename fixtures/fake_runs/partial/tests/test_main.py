import pytest
from main import evaluate


def test_add():
    assert evaluate("1+2") == 3


def test_mul():
    assert evaluate("6*7") == 42


def test_div_zero():
    with pytest.raises(ZeroDivisionError):
        evaluate("1/0")
