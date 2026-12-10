import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from main import drop, parse, roll

MAIN_PY = str(Path(main.__file__).resolve())
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run_cli(*args):
    return subprocess.run([sys.executable, MAIN_PY, *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=10, env=ENV)


@pytest.mark.parametrize("text,expected", [
    ("3d6", (3, 6, 0)), ("1d20+5", (1, 20, 5)), ("2D8-3", (2, 8, -3)), (" 4d10 ", (4, 10, 0)),
])
def test_parse_valid(text, expected):
    assert tuple(parse(text)) == expected


@pytest.mark.parametrize("bad", ["", "d6", "3d", "3x6", "0d6", "3d1", "101d6", "abc", "3d6+", "2d6*2"])
def test_parse_invalid(bad):
    with pytest.raises(ValueError):
        parse(bad)


def test_roll_structure_and_range():
    r = roll("5d8", seed=1)
    assert len(r["rolls"]) == 5
    assert all(isinstance(x, int) and 1 <= x <= 8 for x in r["rolls"])
    assert r["total"] == sum(r["rolls"])


def test_roll_modifier_applied():
    plus = roll("2d6+4", seed=3)
    assert plus["total"] == sum(plus["rolls"]) + 4
    minus = roll("3d4-2", seed=3)
    assert minus["total"] == sum(minus["rolls"]) - 2


def test_same_seed_same_result():
    assert roll("10d20", seed=42) == roll("10d20", seed=42)
    assert drop(["2d6", "1d20+1"], seed=7) == drop(["2d6", "1d20+1"], seed=7)


def test_rolls_are_random_and_cover_all_faces():
    r = roll("100d6", seed=123)
    assert set(r["rolls"]) == {1, 2, 3, 4, 5, 6}
    results = {tuple(roll("5d20", seed=s)["rolls"]) for s in range(10)}
    assert len(results) > 1


def test_roll_invalid_raises():
    with pytest.raises(ValueError):
        roll("2d")


def test_drop_multiple_groups():
    result = drop(["2d6", "1d20+3", "3d4-1"], seed=5)
    assert len(result["results"]) == 3
    assert [len(r["rolls"]) for r in result["results"]] == [2, 1, 3]
    assert result["results"][1]["total"] == result["results"][1]["rolls"][0] + 3
    assert result["grand_total"] == sum(r["total"] for r in result["results"])


def test_drop_invalid():
    with pytest.raises(ValueError):
        drop([])
    with pytest.raises(ValueError):
        drop(["2d6", "bad"])


def test_cli():
    ok = run_cli("2d6", "1d4+2", "--seed", "9")
    assert ok.returncode == 0
    total = int(ok.stdout.strip().splitlines()[-1])
    assert 5 <= total <= 18
    assert run_cli("2d6", "--seed", "9").stdout == run_cli("2d6", "--seed", "9").stdout
    bad = run_cli("2x6")
    assert bad.returncode != 0 and bad.stderr.strip()
