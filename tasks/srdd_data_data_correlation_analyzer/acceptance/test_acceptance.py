import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from main import correlation_matrix, interpret, load_csv, pearson, strongest_pairs

MAIN_PY = str(Path(main.__file__).resolve())
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}

CSV_TEXT = """height,weight,name,age,score
150,50,amy,30,90
160,58,bob,25,80
170,66,cat,40,75
180,74,dan,35,60
190,82,eve,20,50
"""


@pytest.fixture
def csv_path(tmp_path):
    p = tmp_path / "data.csv"
    p.write_text(CSV_TEXT, encoding="utf-8")
    return str(p)


def test_load_csv_keeps_numeric_columns(csv_path):
    data = load_csv(csv_path)
    assert list(data) == ["height", "weight", "age", "score"]
    assert data["height"] == [150, 160, 170, 180, 190]
    assert all(isinstance(v, float) for v in data["age"])


def test_load_csv_errors(tmp_path):
    p = tmp_path / "text.csv"
    p.write_text("a,b\nx,y\nz,w\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(p))
    q = tmp_path / "header_only.csv"
    q.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_csv(str(q))


@pytest.mark.parametrize("x,y,expected", [
    ([1, 2, 3, 4], [2, 4, 6, 8], 1.0),
    ([1, 2, 3, 4], [8, 6, 4, 2], -1.0),
    ([1, 2, 3, 4, 5], [2, 1, 4, 3, 5], 0.8),
    ([1, 2, 3], [1, 3, 2], 0.5),
])
def test_pearson_values(x, y, expected):
    assert pearson(x, y) == pytest.approx(expected)


def test_pearson_errors():
    with pytest.raises(ValueError):
        pearson([1, 2, 3], [1, 2])
    with pytest.raises(ValueError):
        pearson([1], [2])
    with pytest.raises(ValueError):
        pearson([5, 5, 5], [1, 2, 3])


def test_correlation_matrix(csv_path):
    data = load_csv(csv_path)
    m = correlation_matrix(data)
    assert set(m) == {"height", "weight", "age", "score"}
    for a in m:
        assert m[a][a] == pytest.approx(1.0)
        for b in m:
            assert m[a][b] == pytest.approx(m[b][a])
    assert m["height"]["weight"] == pytest.approx(1.0)
    assert m["height"]["score"] == pytest.approx(pearson(data["height"], data["score"]))
    sub = correlation_matrix(data, ["age", "score"])
    assert set(sub) == {"age", "score"}
    with pytest.raises(KeyError):
        correlation_matrix(data, ["height", "salary"])


def test_strongest_pairs():
    data = {"a": [1, 2, 3, 4, 5], "b": [2, 4, 6, 8, 10], "c": [5, 3, 4, 1, 2], "d": [1, 1, 1, 1, 1]}
    pairs = strongest_pairs(data, n=2)
    assert len(pairs) == 2
    assert tuple(pairs[0][:2]) == ("a", "b") and pairs[0][2] == pytest.approx(1.0)
    assert abs(pairs[0][2]) >= abs(pairs[1][2])
    assert all("d" not in p[:2] for p in strongest_pairs(data, n=10))
    assert len(strongest_pairs(data, n=10)) == 3


@pytest.mark.parametrize("r,expected", [
    (0.95, "strong positive"), (-0.7, "strong negative"), (0.5, "moderate positive"),
    (-0.3, "moderate negative"), (0.1, "weak positive"), (-0.29, "weak negative"), (0, "none"),
])
def test_interpret(r, expected):
    assert interpret(r) == expected


def test_cli(csv_path, tmp_path):
    ok = subprocess.run([sys.executable, MAIN_PY, csv_path], capture_output=True, text=True,
                        stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    assert ok.returncode == 0
    assert "height" in ok.stdout and "score" in ok.stdout and "name" not in ok.stdout
    bad = subprocess.run([sys.executable, MAIN_PY, str(tmp_path / "missing.csv")], capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    assert bad.returncode != 0 and bad.stderr.strip()
