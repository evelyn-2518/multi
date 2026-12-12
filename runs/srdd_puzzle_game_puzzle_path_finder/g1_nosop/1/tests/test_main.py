import pytest
import main
import os
import json

def test_puzzle_init_valid():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    assert p.run()["success"] == True

def test_puzzle_init_invalid_chars():
    with pytest.raises(ValueError):
        main.Puzzle(["SXG"])

def test_puzzle_init_no_s():
    with pytest.raises(ValueError):
        main.Puzzle([".G"])

def test_place_and_run():
    grid = ["S",
            ".",
            "G"]
    p = main.Puzzle(grid)
    p.place(0, 0, 'v')
    result = p.run()
    assert result["success"] == True
    assert result["steps"] == 2

def test_rotate():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    p.place(0, 0, '^')
    assert p.rotate(0, 0) == '>'
    assert p.arrows() == {(0, 0): '>'}

def test_remove():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    p.place(0, 0, '^')
    assert p.remove(0, 0) == True
    assert p.remove(0, 0) == False

def test_min_arrows_simple():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    assert p.min_arrows() == 0

def test_min_arrows_need_arrow():
    grid = ["S",
            ".",
            "G"]
    p = main.Puzzle(grid)
    assert p.min_arrows() == 1

def test_record_completion():
    path = "test_progress.json"
    if os.path.exists(path):
        os.remove(path)
    main.record_completion(0, 5, 10.0, path)
    progress = main.load_progress(path)
    assert progress[0] == {"arrows": 5, "seconds": 10.0}
    main.record_completion(0, 3, 10.0, path)
    progress = main.load_progress(path)
    assert progress[0] == {"arrows": 3, "seconds": 10.0}
    os.remove(path)

def test_load_progress_not_exist():
    assert main.load_progress("nonexistent.json") == {}
