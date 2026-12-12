import pytest
import subprocess
import sys
import os
import csv
from main import load_csv, pearson, correlation_matrix, strongest_pairs, interpret

def test_load_csv_valid(tmp_path):
    f = tmp_path / "valid.csv"
    f.write_text("a,b,c\n1,2,3\n4,5,6\n", encoding="utf-8")
    data = load_csv(str(f))
    assert data == {"a": [1.0, 4.0], "b": [2.0, 5.0], "c": [3.0, 6.0]}
    assert list(data.keys()) == ["a", "b", "c"]

def test_load_csv_errors(tmp_path):
    # No data rows
    f1 = tmp_path / "empty.csv"
    f1.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(f1))
        
    # No numeric columns
    f2 = tmp_path / "non_numeric.csv"
    f2.write_text("a,b\nx,y\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(f2))

def test_pearson_valid():
    x = [1.0, 2.0, 3.0, 4.0]
    y = [2.0, 4.0, 6.0, 8.0]
    assert pearson(x, y) == pytest.approx(1.0)
    
    y_neg = [-2.0, -4.0, -6.0, -8.0]
    assert pearson(x, y_neg) == pytest.approx(-1.0)

def test_pearson_errors():
    with pytest.raises(ValueError):
        pearson([1.0, 2.0], [1.0])
    with pytest.raises(ValueError):
        pearson([1.0], [1.0])
    with pytest.raises(ValueError):
        pearson([1.0, 1.0, 1.0], [1.0, 2.0, 3.0])

def test_correlation_matrix():
    data = {"a": [1.0, 2.0, 3.0], "b": [2.0, 4.0, 6.0], "c": [3.0, 1.0, 2.0]}
    m = correlation_matrix(data)
    assert m["a"]["a"] == 1.0
    assert m["a"]["b"] == pytest.approx(1.0)
    assert m["b"]["a"] == pytest.approx(1.0)
    assert m["a"]["c"] == pytest.approx(-0.5)
    
    # KeyError
    with pytest.raises(KeyError):
        correlation_matrix(data, columns=["a", "nonexistent"])

def test_strongest_pairs():
    data = {
        "a": [1.0, 2.0, 3.0],
        "b": [2.0, 4.0, 6.0], # r=1
        "c": [3.0, 1.0, 2.0], # r(a,c)=-0.5, r(b,c)=-0.5
        "d": [5.0, 5.0, 5.0]  # var=0
    }
    pairs = strongest_pairs(data, n=2)
    assert pairs[0] == ("a", "b", pytest.approx(1.0))
    # Next strongest are a-c and b-c with |r|=0.5. Order between them might vary but they should be next.
    assert pairs[1][2] == pytest.approx(-0.5)
    assert pairs[1][0] in ["a", "b"]
    assert pairs[1][1] in ["c"]
    # Check that 'd' is not in any pair
    for p in pairs:
        assert "d" not in p[:2]

def test_interpret():
    assert interpret(0.0) == "none"
    assert interpret(0.8) == "strong positive"
    assert interpret(-0.8) == "strong negative"
    assert interpret(0.5) == "moderate positive"
    assert interpret(-0.5) == "moderate negative"
    assert interpret(0.1) == "weak positive"
    assert interpret(-0.1) == "weak negative"

def test_cli_success(tmp_path):
    f = tmp_path / "cli_test.csv"
    f.write_text("a,b\n1,2\n2,4\n", encoding="utf-8")
    result = subprocess.run([sys.executable, "main.py", str(f)], capture_output=True, text=True)
    assert result.returncode == 0
    assert "a" in result.stdout
    assert "b" in result.stdout
    assert "1.00" in result.stdout # Diagonal

def test_cli_error_file_not_found(tmp_path):
    result = subprocess.run([sys.executable, "main.py", str(tmp_path / "nonexistent.csv")], capture_output=True, text=True)
    assert result.returncode != 0
    assert "not found" in result.stderr.lower() or "error" in result.stderr.lower()

def test_cli_error_no_numeric(tmp_path):
    f = tmp_path / "non_numeric.csv"
    f.write_text("a,b\nx,y\n1,2\n", encoding="utf-8")
    result = subprocess.run([sys.executable, "main.py", str(f)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "error" in result.stderr.lower()
