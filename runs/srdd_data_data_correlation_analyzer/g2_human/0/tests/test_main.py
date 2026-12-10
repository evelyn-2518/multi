import pytest
import sys
import os
from main import load_csv, pearson, correlation_matrix, strongest_pairs, interpret

def test_load_csv(tmp_path):
    p = tmp_path / "test.csv"
    p.write_text("a,b,c\n1,2,foo\n3,4,bar\n", encoding="utf-8")
    data = load_csv(str(p))
    assert list(data.keys()) == ["a", "b"]
    assert data["a"] == [1.0, 3.0]

    # Edge: no numeric columns
    p2 = tmp_path / "nonum.csv"
    p2.write_text("a,b\nfoo,bar\nbaz,qux\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(p2))

def test_pearson():
    x = [1, 2, 3, 4]
    y = [2, 4, 6, 8]
    assert pearson(x, y) == pytest.approx(1.0)
    y_neg = [-2, -4, -6, -8]
    assert pearson(x, y_neg) == pytest.approx(-1.0)
    
    # Errors
    with pytest.raises(ValueError):
        pearson([1, 2], [1, 2, 3])
    with pytest.raises(ValueError):
        pearson([1], [1])
    with pytest.raises(ValueError):
        pearson([1, 1, 1], [1, 2, 3])

def test_correlation_matrix():
    data = {
        "a": [1, 2, 3],
        "b": [2, 4, 6],
        "c": [1, 1, 1]
    }
    # Note: 'c' has zero variance, pearson will raise. 
    # Spec says correlation_matrix calls pearson. 
    # If pearson raises, matrix should raise? 
    # Let's use valid data for matrix test.
    data_valid = {
        "a": [1, 2, 3],
        "b": [2, 4, 6]
    }
    m = correlation_matrix(data_valid)
    assert m["a"]["a"] == 1.0
    assert m["a"]["b"] == pytest.approx(1.0)
    assert m["b"]["a"] == pytest.approx(1.0)
    
    # Test KeyError
    with pytest.raises(KeyError):
        correlation_matrix(data_valid, ["a", "z"])

def test_strongest_pairs():
    data = {
        "a": [1, 2, 3, 4],
        "b": [2, 4, 6, 8],
        "c": [4, 3, 2, 1],
        "d": [1, 1, 1, 1] # Zero variance
    }
    pairs = strongest_pairs(data, n=2)
    # a-b (1.0), a-c (-1.0), b-c (-1.0)
    # Top 2 by abs(r): a-b, a-c (or b-c, order depends on stability/sort)
    assert len(pairs) == 2
    assert pairs[0][2] == pytest.approx(1.0) or pairs[0][2] == pytest.approx(-1.0)
    assert pairs[1][2] == pytest.approx(1.0) or pairs[1][2] == pytest.approx(-1.0)
    
    # Check that 'd' is not in pairs
    for p in pairs:
        assert "d" not in p

def test_interpret():
    assert interpret(0) == "none"
    assert interpret(0.8) == "strong positive"
    assert interpret(-0.8) == "strong negative"
    assert interpret(0.5) == "moderate positive"
    assert interpret(-0.5) == "moderate negative"
    assert interpret(0.1) == "weak positive"
    assert interpret(-0.1) == "weak negative"

def test_cli_success(tmp_path, capsys):
    p = tmp_path / "cli.csv"
    p.write_text("a,b\n1,2\n3,4\n", encoding="utf-8")
    
    # Mock sys.argv
    sys.argv = ["main.py", str(p)]
    try:
        import main
        main.main()
    except SystemExit as e:
        assert e.code == 0
        
    out, _ = capsys.readouterr()
    assert "a" in out
    assert "b" in out

def test_cli_error_not_found(capsys):
    sys.argv = ["main.py", "nonexistent_file_xyz.csv"]
    try:
        import main
        main.main()
    except SystemExit as e:
        assert e.code != 0
        
    _, err = capsys.readouterr()
    assert "not found" in err.lower() or "error" in err.lower()

def test_cli_error_no_numeric(tmp_path, capsys):
    p = tmp_path / "nonum.csv"
    p.write_text("a,b\nfoo,bar\n", encoding="utf-8")
    sys.argv = ["main.py", str(p)]
    try:
        import main
        main.main()
    except SystemExit as e:
        assert e.code != 0
    _, err = capsys.readouterr()
    assert "error" in err.lower()
