import pytest
import json
import os
import sys
import subprocess
from main import Puzzle, LEVELS, record_completion, load_progress

def test_puzzle_init_validation():
    with pytest.raises(ValueError):
        Puzzle([])
    with pytest.raises(ValueError):
        Puzzle(["S.G", "S.G"])
    with pytest.raises(ValueError):
        Puzzle(["SXG"])
    with pytest.raises(ValueError):
        Puzzle(["S.G", "SG."])
    with pytest.raises(ValueError):
        Puzzle(["S.."])

def test_place_and_remove():
    p = Puzzle(["S.G"])
    p.place(0, 1, 'v')
    assert p.arrows() == {(0, 1): 'v'}
    assert p.remove(0, 1) is True
    assert p.arrows() == {}
    assert p.remove(0, 1) is False
    
    with pytest.raises(ValueError):
        p.place(0, 2, '>') # Cannot place on G
    with pytest.raises(ValueError):
        p.place(0, 0, 'x') # Invalid direction
    with pytest.raises(ValueError):
        p.place(1, 0, '>') # Out of bounds

def test_rotate():
    p = Puzzle(["S.G"])
    p.place(0, 1, '^')
    assert p.rotate(0, 1) == '>'
    assert p.rotate(0, 1) == 'v'
    assert p.rotate(0, 1) == '<'
    assert p.rotate(0, 1) == '^'
    with pytest.raises(KeyError):
        p.rotate(0, 0)

def test_run_success_and_fail():
    # Level 0: S.G -> S(0,0) moves right to (0,1) then (0,2) G
    p = Puzzle(["S.G"])
    res = p.run()
    assert res["success"] is True
    assert res["path"] == [(0, 0), (0, 1), (0, 2)]
    assert res["steps"] == 2

    # Fail: Wall
    p2 = Puzzle(["S#G"])
    res2 = p2.run()
    assert res2["success"] is False
    assert res2["path"] == [(0, 0)]
    assert res2["steps"] == 0

    # Loop Test:
    # Grid:
    # S .
    # . .
    # G .
    # Place 'v' at (0,1) -> (1,1)
    # Place '<' at (1,1) -> (1,0)
    # Place 'v' at (1,0) -> (2,0) is G? No, G is at (2,0).
    # Let's make a loop that doesn't hit G.
    # Grid:
    # S . .
    # . . .
    # G . .
    # Arrows:
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0) G. This succeeds.
    
    # To loop:
    # S .
    # . .
    # . G
    # Arrows:
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0)
    # (2,0) '>' -> (2,1) G. Succeeds.
    
    # Let's try:
    # S .
    # . .
    # . G
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0)
    # (2,0) '>' -> (2,1) G.
    
    # How to loop?
    # S .
    # . .
    # . .
    # G .
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0)
    # (2,0) '>' -> (2,1)
    # (2,1) 'v' -> (3,1)
    # (3,1) '<' -> (3,0) G.
    
    # Let's construct a 2x2 loop.
    # S .
    # . G
    # (0,1) 'v' -> (1,1) G. Succeeds.
    
    # 3x3
    # S . .
    # . . .
    # G . .
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0) G.
    
    # It seems hard to make a loop without hitting G if G is in the way.
    # Put G out of the loop path.
    # S . .
    # . . .
    # . . G
    # (0,1) 'v' -> (1,1)
    # (1,1) '<' -> (1,0)
    # (1,0) 'v' -> (2,0)
    # (2,0) '>' -> (2,1)
    # (2,1) '^' -> (1,1)
    # (1,1) was '<'. So (1,1) -> (1,0).
    # (1,0) was 'v'. So (1,0) -> (2,0).
    # (2,0) was '>'. So (2,0) -> (2,1).
    # (2,1) was '^'. So (2,1) -> (1,1).
    # Loop: (1,1) -> (1,0) -> (2,0) -> (2,1) -> (1,1).
    # Start (0,0) '>'. (0,1) 'v'.
    # Path: (0,0) -> (0,1) -> (1,1) -> (1,0) -> (2,0) -> (2,1) -> (1,1) (Loop detected)
    
    p3 = Puzzle([
        "S..",
        "...",
        "..G"
    ])
    p3.place(0, 1, 'v')
    p3.place(1, 1, '<')
    p3.place(1, 0, 'v')
    p3.place(2, 0, '>')
    p3.place(2, 1, '^')
    
    res3 = p3.run()
    assert res3["success"] is False
    # The path should end before the loop closes completely or at the point of detection.
    # Spec: "path ... last one is the cell where failure occurred"
    # Failure: "If passing through the same cell with the same direction a second time (trapped in a loop) is also considered a failure."
    # The loop is (1,1)->(1,0)->(2,0)->(2,1)->(1,1).
    # The state (1,1, '<') is reached first. Then (1,0, 'v'), (2,0, '>'), (2,1, '^').
    # Then moving to (1,1) with direction '<' (from arrow at 2,1? No, 2,1 is '^', so dir becomes '^'. Move to 1,1. Dir at 1,1 is '<').
    # So we arrive at (1,1) with dir '<'.
    # We visited (1,1) with dir '<' at the beginning of the loop.
    # So the failure happens when we try to process (1,1) again.
    # The path should include the cells visited.
    # (0,0), (0,1), (1,1), (1,0), (2,0), (2,1).
    # The next move is to (1,1).
    # Does the path include the final (1,1)?
    # "path lists the cells the character passes through... last one is the cell where failure occurred"
    # Usually, if it fails *because* it's about to enter a loop, the last cell in path is the one it's currently at or the one it just entered?
    # Let's look at the implementation of run() in main.py.
    # It appends (nr, nc) to path, then checks if state is in visited.
    # If state is in visited, it breaks.
    # So the path *includes* the cell that completes the loop.
    # So path should be [(0,0), (0,1), (1,1), (1,0), (2,0), (2,1), (1,1)]
    # Let's verify steps.
    # (0,0)->(0,1): 1
    # (0,1)->(1,1): 2
    # (1,1)->(1,0): 3
    # (1,0)->(2,0): 4
    # (2,0)->(2,1): 5
    # (2,1)->(1,1): 6
    # So steps = 6.
    assert res3["path"] == [(0, 0), (0, 1), (1, 1), (1, 0), (2, 0), (2, 1), (1, 1)]
    assert res3["steps"] == 6

def test_min_arrows():
    p = Puzzle(["S.G"])
    assert p.min_arrows() == 0
    
    p2 = Puzzle([
        "S..",
        "##.",
        "G.."
    ])
    # S(0,0) -> (0,1) -> (0,2) -> (1,2) -> (2,2) -> (2,1) -> (2,0) G
    # Need arrow at (0,2) to go down? No, (0,2) is '.'.
    # If I place 'v' at (0,2), it goes (1,2) -> (2,2) -> OOB.
    # I need to go left at (2,2). Place '<' at (2,2).
    # So arrows: (0,2) 'v', (2,2) '<'. Total 2.
    # Is there a way with 1?
    # If I place 'v' at (0,1)? (0,0)->(0,1) 'v' -> (1,1) #. Fail.
    # So min is 2.
    assert p2.min_arrows() == 2

def test_progress(tmp_path):
    path = str(tmp_path / "test.json")
    assert load_progress(path) == {}
    
    record_completion(0, 5, 10.0, path)
    data = load_progress(path)
    assert data == {0: {"arrows": 5, "seconds": 10.0}}
    
    # Worse result (more arrows)
    record_completion(0, 6, 5.0, path)
    data = load_progress(path)
    assert data[0]["arrows"] == 5
    assert data[0]["seconds"] == 10.0

    # Better result (fewer arrows)
    record_completion(0, 4, 20.0, path)
    data = load_progress(path)
    assert data[0]["arrows"] == 4
    assert data[0]["seconds"] == 20.0
    
    # Same arrows, less time
    record_completion(0, 4, 10.0, path)
    data = load_progress(path)
    assert data[0]["seconds"] == 10.0
    
    # Same arrows, more time
    record_completion(0, 4, 15.0, path)
    data = load_progress(path)
    assert data[0]["seconds"] == 10.0
    
    with pytest.raises(ValueError):
        record_completion(99, 1, 1.0, path)
    with pytest.raises(ValueError):
        record_completion(0, -1, 1.0, path)
    with pytest.raises(ValueError):
        record_completion(0, 1, -1.0, path)

def test_cli(tmp_path):
    # Test CLI by running subprocess
    # Ensure we are in the correct directory or provide the path
    # Since main.py is in the current directory, this should work.
    
    # Level 0 min arrows is 0
    result = subprocess.run([sys.executable, "main.py", "0"], capture_output=True, text=True)
    assert "min arrows = 0" in result.stdout
    
    # Invalid level
    result2 = subprocess.run([sys.executable, "main.py", "99"], capture_output=True, text=True)
    assert "Invalid level index" in result2.stdout

def test_levels_exist():
    assert len(LEVELS) >= 3
    for level in LEVELS:
        p = Puzzle(level)
        assert p.min_arrows() != -1
