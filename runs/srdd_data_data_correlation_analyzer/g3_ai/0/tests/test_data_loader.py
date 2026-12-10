import pytest
import os
import tempfile
from data_loader import load_csv, correlation_matrix, strongest_pairs

@pytest.fixture
def sample_csv():
    content = "a,b,c\n1,2,3\n4,5,6\n7,8,9\n"
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write(content)
        path = f.name
    yield path
    os.unlink(path)

def test_load_csv_basic(sample_csv):
    data = load_csv(sample_csv)
    assert list(data.keys()) == ['a', 'b', 'c']
    assert data['a'] == [1.0, 4.0, 7.0]

def test_load_csv_no_data():
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write("a,b\n")
        path = f.name
    try:
        with pytest.raises(ValueError):
            load_csv(path)
    finally:
        os.unlink(path)

def test_correlation_matrix_symmetry():
    data = {'a': [1, 2, 3], 'b': [3, 2, 1]}
    m = correlation_matrix(data)
    assert m['a']['b'] == m['b']['a']
    assert m['a']['a'] == 1.0

def test_correlation_matrix_key_error():
    data = {'a': [1, 2, 3]}
    with pytest.raises(KeyError):
        correlation_matrix(data, ['a', 'z'])

def test_strongest_pairs_order():
    data = {
        'a': [1, 2, 3, 4],
        'b': [4, 3, 2, 1],
        'c': [1, 1, 1, 1]
    }
    pairs = strongest_pairs(data, n=2)
    assert pairs[0][:2] == ('a', 'b')
    assert abs(pairs[0][2]) == 1.0
    # 'c' has zero variance, should not appear
    assert not any('c' in pair[:2] for pair in pairs)
