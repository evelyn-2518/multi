import pytest
import os
import tempfile
import main

def test_load_csv_valid():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write("a,b,c\n1,2,3\n4,5,6\n")
        path = f.name
    try:
        data = main.load_csv(path)
        assert data == {'a': [1.0, 4.0], 'b': [2.0, 5.0], 'c': [3.0, 6.0]}
    finally:
        os.remove(path)

def test_load_csv_skip_non_numeric():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write("a,b,c\n1,x,3\n4,5,6\n")
        path = f.name
    try:
        data = main.load_csv(path)
        assert 'a' in data
        assert 'b' not in data
        assert 'c' in data
    finally:
        os.remove(path)

def test_load_csv_no_numeric():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
        f.write("a,b\nx,y\nz,w\n")
        path = f.name
    try:
        with pytest.raises(ValueError):
            main.load_csv(path)
    finally:
        os.remove(path)

def test_pearson_perfect_positive():
    x = [1.0, 2.0, 3.0]
    y = [2.0, 4.0, 6.0]
    assert main.pearson(x, y) == pytest.approx(1.0)

def test_pearson_perfect_negative():
    x = [1.0, 2.0, 3.0]
    y = [6.0, 4.0, 2.0]
    assert main.pearson(x, y) == pytest.approx(-1.0)

def test_pearson_zero_variance():
    x = [1.0, 1.0, 1.0]
    y = [1.0, 2.0, 3.0]
    with pytest.raises(ValueError):
        main.pearson(x, y)

def test_correlation_matrix_basic():
    data = {'a': [1.0, 2.0, 3.0], 'b': [2.0, 4.0, 6.0]}
    matrix = main.correlation_matrix(data)
    assert matrix['a']['a'] == 1.0
    assert matrix['b']['b'] == 1.0
    assert matrix['a']['b'] == pytest.approx(1.0)
    assert matrix['b']['a'] == pytest.approx(1.0)

def test_strongest_pairs():
    data = {
        'a': [1.0, 2.0, 3.0, 4.0],
        'b': [2.0, 4.0, 6.0, 8.0],
        'c': [4.0, 3.0, 2.0, 1.0],
        'd': [1.0, 1.0, 1.0, 1.0] # Zero variance
    }
    pairs = main.strongest_pairs(data, n=2)
    # a-b is 1.0, a-c is -1.0, b-c is -1.0. d is excluded.
    # Sorted by abs value. All are 1.0.
    # Order depends on iteration.
    # a,b -> 1.0
    # a,c -> -1.0
    # b,c -> -1.0
    # The first two in the list should be the ones with abs 1.0.
    assert len(pairs) == 2
    assert all(abs(p[2]) == pytest.approx(1.0) for p in pairs)
    # Ensure d is not in any pair
    for p in pairs:
        assert p[0] != 'd' and p[1] != 'd'

def test_interpret():
    assert main.interpret(0.8) == "strong positive"
    assert main.interpret(-0.8) == "strong negative"
    assert main.interpret(0.5) == "moderate positive"
    assert main.interpret(-0.5) == "moderate negative"
    assert main.interpret(0.1) == "weak positive"
    assert main.interpret(-0.1) == "weak negative"
    assert main.interpret(0.0) == "none"
