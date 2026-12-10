import pytest
from stats import pearson, interpret

def test_pearson_perfect_positive():
    assert pearson([1, 2, 3], [2, 4, 6]) == 1.0

def test_pearson_perfect_negative():
    assert pearson([1, 2, 3], [6, 4, 2]) == -1.0

def test_pearson_length_mismatch():
    with pytest.raises(ValueError):
        pearson([1, 2], [1])

def test_pearson_too_few_points():
    with pytest.raises(ValueError):
        pearson([1], [1])

def test_pearson_zero_variance():
    with pytest.raises(ValueError):
        pearson([1, 1, 1], [1, 2, 3])

def test_interpret_none():
    assert interpret(0) == "none"

def test_interpret_strong_positive():
    assert interpret(0.8) == "strong positive"

def test_interpret_moderate_negative():
    assert interpret(-0.5) == "moderate negative"

def test_interpret_weak_positive():
    assert interpret(0.1) == "weak positive"
