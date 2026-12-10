import pytest
import os
import main

def create_test_csv(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def test_load_csv_basic(tmp_path):
    p = tmp_path / "test.csv"
    create_test_csv(p, "a,b\n1,2\n3,4\n")
    data = main.load_csv(str(p))
    assert data == {'a': [1.0, 3.0], 'b': [2.0, 4.0]}

def test_load_csv_skip_non_numeric(tmp_path):
    p = tmp_path / "test.csv"
    create_test_csv(p, "a,b,c\n1,2,x\n3,4,y\n")
    data = main.load_csv(str(p))
    assert 'a' in data
    assert 'b' in data
    assert 'c' not in data

def test_load_csv_no_numeric(tmp_path):
    p = tmp_path / "test.csv"
    create_test_csv(p, "a,b\nx,y\nz,w\n")
    with pytest.raises(ValueError):
        main.load_csv(str(p))

def test_pearson_perfect_positive():
    x = [1.0, 2.0, 3.0]
    y = [2.0, 4.0, 6.0]
    assert main.pearson(x, y) == 1.0

def test_pearson_perfect_negative():
    x = [1.0, 2.0, 3.0]
    y = [6.0, 4.0, 2.0]
    assert main.pearson(x, y) == -1.0

def test_pearson_error_cases():
    with pytest.raises(ValueError):
        main.pearson([1.0], [2.0, 3.0])
    with pytest.raises(ValueError):
        main.pearson([1.0], [2.0])
    with pytest.raises(ValueError):
        main.pearson([1.0, 1.0], [2.0, 3.0])

def test_correlation_matrix():
    data = {'a': [1.0, 2.0, 3.0], 'b': [2.0, 4.0, 6.0]}
    m = main.correlation_matrix(data)
    assert m['a']['b'] == 1.0
    assert m['b']['a'] == 1.0
    assert m['a']['a'] == 1.0
    assert m['b']['b'] == 1.0

def test_correlation_matrix_key_error():
    data = {'a': [1.0, 2.0]}
    with pytest.raises(KeyError):
        main.correlation_matrix(data, ['z'])

def test_strongest_pairs():
    data = {
        'a': [1.0, 2.0, 3.0],
        'b': [2.0, 4.0, 6.0], # corr 1.0
        'c': [1.0, 1.0, 1.0], # var 0
        'd': [6.0, 4.0, 2.0]  # corr -1.0
    }
    pairs = main.strongest_pairs(data, 2)
    # 'a','b' is 1.0, 'a','d' is -1.0. Order depends on sort stability if abs equal.
    # Let's check values.
    assert len(pairs) == 2
    assert abs(pairs[0][2]) == 1.0
    assert abs(pairs[1][2]) == 1.0
    # Check that 'c' is not included
    for p in pairs:
        assert 'c' not in p

def test_interpret():
    assert main.interpret(0.8) == "strong positive"
    assert main.interpret(-0.8) == "strong negative"
    assert main.interpret(0.5) == "moderate positive"
    assert main.interpret(-0.5) == "moderate negative"
    assert main.interpret(0.1) == "weak positive"
    assert main.interpret(-0.1) == "weak negative"
    assert main.interpret(0.0) == "none"
