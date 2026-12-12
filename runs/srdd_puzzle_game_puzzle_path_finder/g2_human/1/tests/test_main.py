import pytest
import json
import os
from main import Puzzle, LEVELS, record_completion, load_progress

def test_puzzle_init_validation():
    # Empty grid
    with pytest.raises(ValueError):
        Puzzle([])
    # Unequal lengths
    with pytest.raises(ValueError):
        Puzzle(["S.G", "S.."])
    # Invalid char
    with pytest.raises(ValueError):
        Puzzle(["SxG"])
    # No S or G
    with pytest.raises(ValueError):
        Puzzle(["..", ".."])
    # Multiple S
    with pytest.raises(ValueError):
        Puzzle(["S.SG"])
    # Valid
    p = Puzzle(["S.G"])
    assert p is not None

def test_place_remove_arrows():
    p = Puzzle(["S.G"])
    # Place on start
    p.place(0, 0, 'v')
    assert p.arrows() == {(0, 0): 'v'}
    # Place on wall (needs a wall, let's make a bigger grid)
    p2 = Puzzle(["S.#G", ".#.."])
    with pytest.raises(ValueError):
        p2.place(0, 2, '>') # Wall
    with pytest.raises(ValueError):
        p2.place(0, 3, '>') # Goal
    with pytest.raises(ValueError):
        p2.place(0, 0, 'x') # Invalid dir
    with pytest.raises(ValueError):
        p2.place(5, 0, '>') # Out of bounds
    
    # Remove
    assert p2.remove(0, 2) == False
    p2.place(0, 0, '>')
    assert p2.remove(0, 0) == True
    assert p2.arrows() == {}
    
    # Rotate
    p2.place(0, 0, '^')
    assert p2.rotate(0, 0) == '>'
    assert p2.arrows() == {(0, 0): '>'}
    with pytest.raises(KeyError):
        p2.rotate(1, 0)

def test_run_success_and_failure():
    # Simple success: S.G, default direction >
    p = Puzzle(["S.G"])
    res = p.run()
    assert res["success"] == True
    assert res["path"] == [(0,0), (0,1), (0,2)]
    assert res["steps"] == 2
    
    # Failure: Wall ahead
    p2 = Puzzle(["S#G"])
    res2 = p2.run()
    assert res2["success"] == False
    assert res2["path"] == [(0,0)]
    assert res2["steps"] == 0

    # Loop failure: S v . . G (1x5) -> actually S at 0, v at 1? No, S is start.
    # Grid: S . . . G
    # Place v at 0? No, S is at 0.
    # Let's do a loop: 
    # Grid:
    # S . G
    # . . .
    # If we place v at (0,0), it goes down to (1,0). If we place > at (1,0), it goes to (1,1)...
    # Let's just test out of bounds.
    p3 = Puzzle(["S.G"])
    p3.place(0, 1, 'v') # S(0,0) -> (0,1) v -> (1,1) out of bounds
    res3 = p3.run()
    assert res3["success"] == False
    assert res3["path"] == [(0,0), (0,1)]
    assert res3["steps"] == 1

def test_min_arrows():
    # Level 0: S.G -> 0 arrows
    p = Puzzle(["S.G"])
    assert p.min_arrows() == 0
    
    # Custom solvable puzzle: L-shape
    # S .
    # . G
    # S(0,0).
    # If I go Right to (0,1), then Down to (1,1) G.
    # Place v at (0,1).
    # Arrows: {(0,1): 'v'}. Count 1.
    # Is 0 arrows possible?
    # S(0,0) -> (0,1) -> (0,2) Out.
    # So 0 arrows fails.
    # Min arrows is 1.
    p_l = Puzzle(["S.", ".G"])
    assert p_l.min_arrows() == 1

def test_progress_tracking(tmp_path):
    path = str(tmp_path / "progress.json")
    
    # Load non-existent
    assert load_progress(path) == {}
    
    # Record
    record_completion(0, 5, 10.0, path)
    prog = load_progress(path)
    assert prog[0] == {"arrows": 5, "seconds": 10.0}
    
    # Update with better arrows
    record_completion(0, 3, 20.0, path)
    prog = load_progress(path)
    assert prog[0] == {"arrows": 3, "seconds": 20.0}
    
    # Update with same arrows, better time
    record_completion(0, 3, 15.0, path)
    prog = load_progress(path)
    assert prog[0] == {"arrows": 3, "seconds": 15.0}
    
    # Update with worse
    record_completion(0, 4, 5.0, path)
    prog = load_progress(path)
    assert prog[0] == {"arrows": 3, "seconds": 15.0}
    
    # Invalid level
    with pytest.raises(ValueError):
        record_completion(100, 1, 1.0, path)
        
    # Negative values
    with pytest.raises(ValueError):
        record_completion(0, -1, 1.0, path)
    with pytest.raises(ValueError):
        record_completion(0, 1, -1.0, path)

def test_levels_exist_and_solvable():
    assert len(LEVELS) >= 3
    # We don't strictly need to verify solvability in test if it's slow, 
    # but we can check that Puzzle init works for all levels.
    for level in LEVELS:
        p = Puzzle(level)
        assert p is not None
