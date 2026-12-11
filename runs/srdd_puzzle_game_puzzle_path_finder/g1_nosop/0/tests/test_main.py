import pytest
import json
import os
import main

def test_puzzle_init_valid():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    assert p.start == (0, 0)
    assert p.goal == (0, 2)

def test_puzzle_init_invalid():
    with pytest.raises(ValueError):
        main.Puzzle([])
    with pytest.raises(ValueError):
        main.Puzzle(["S.G", "##"])
    with pytest.raises(ValueError):
        main.Puzzle(["S.X"])
    with pytest.raises(ValueError):
        main.Puzzle(["S"]) # No G

def test_place_and_rotate():
    p = main.Puzzle(["S.G"])
    p.place(0, 1, '^')
    assert p.arrows() == {(0, 1): '^'}
    new_dir = p.rotate(0, 1)
    assert new_dir == '>'
    assert p.arrows() == {(0, 1): '>'}
    
    with pytest.raises(KeyError):
        p.rotate(0, 0)
        
    with pytest.raises(ValueError):
        p.place(0, 2, '>') # Goal
    with pytest.raises(ValueError):
        p.place(0, 0, 'x') # Invalid dir

def test_remove():
    p = main.Puzzle(["S.G"])
    assert p.remove(0, 1) == False
    p.place(0, 1, '^')
    assert p.remove(0, 1) == True
    assert p.arrows() == {}

def test_run_success():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    # Default direction is '>'. Path: S(0,0) -> .(0,1) -> G(0,2)
    res = p.run()
    assert res['success'] == True
    assert res['path'] == [(0, 0), (0, 1), (0, 2)]
    assert res['steps'] == 2

def test_run_failure_wall():
    grid = ["S#G"]
    p = main.Puzzle(grid)
    res = p.run()
    assert res['success'] == False
    assert res['path'] == [(0, 0)]
    assert res['steps'] == 0

def test_run_failure_loop():
    # 3x3 grid
    # S . .
    # . . .
    # . . G
    # 
    # Arrows:
    # (0,1): 'v'
    # (1,1): '<'
    # (1,0): '^'
    # (0,0): '>' (Start arrow)
    
    grid = [
        "S..",
        "...",
        "..G"
    ]
    p = main.Puzzle(grid)
    p.place(0, 1, 'v')
    p.place(1, 1, '<')
    p.place(1, 0, '^')
    p.place(0, 0, '>')
    
    # Trace:
    # Start (0,0), arrow '>' -> dir '>'
    # 1. Move to (0,1). Arrow 'v' -> dir 'v'
    # 2. Move to (1,1). Arrow '<' -> dir '<'
    # 3. Move to (1,0). Arrow '^' -> dir '^'
    # 4. Move to (0,0). Arrow '>' -> dir '>'
    #    State (0,0, '>') was visited at start (step 0).
    #    Loop detected.
    res = p.run()
    assert res['success'] == False
    assert res['steps'] == 4
    # Path should be [(0,0), (0,1), (1,1), (1,0), (0,0)]
    assert res['path'] == [(0,0), (0,1), (1,1), (1,0), (0,0)]

def test_min_arrows():
    grid = ["S.G"]
    p = main.Puzzle(grid)
    assert p.min_arrows() == 0
    
    grid2 = [
        "S#G"
    ]
    p2 = main.Puzzle(grid2)
    assert p2.min_arrows() == -1

def test_record_and_load_progress(tmp_path):
    path = str(tmp_path / "progress.json")
    main.record_completion(0, 5, 10.0, path)
    prog = main.load_progress(path)
    assert prog == {0: {'arrows': 5, 'seconds': 10.0}}
    
    # Update with better score
    main.record_completion(0, 4, 10.0, path)
    prog = main.load_progress(path)
    assert prog == {0: {'arrows': 4, 'seconds': 10.0}}
    
    # Update with worse score
    main.record_completion(0, 5, 10.0, path)
    prog = main.load_progress(path)
    assert prog == {0: {'arrows': 4, 'seconds': 10.0}}
    
    # Same arrows, better time
    main.record_completion(0, 4, 9.0, path)
    prog = main.load_progress(path)
    assert prog == {0: {'arrows': 4, 'seconds': 9.0}}
    
    # Invalid level
    with pytest.raises(ValueError):
        main.record_completion(100, 1, 1.0, path)
        
    # Negative values
    with pytest.raises(ValueError):
        main.record_completion(0, -1, 1.0, path)

def test_levels_have_solution():
    for i, level in enumerate(main.LEVELS):
        p = main.Puzzle(level)
        min_a = p.min_arrows()
        assert min_a >= 0, f"Level {i} has no solution"
