import pytest
import os
import json
import main
from main import Puzzle, LEVELS, record_completion, load_progress

class TestPuzzleInit:
    def test_valid_grid(self):
        grid = ["S.G"]
        p = Puzzle(grid)
        assert p is not None

    def test_invalid_grid_empty(self):
        with pytest.raises(ValueError):
            Puzzle([])

    def test_invalid_grid_unequal_rows(self):
        with pytest.raises(ValueError):
            Puzzle(["S.G", "S"])

    def test_invalid_grid_chars(self):
        with pytest.raises(ValueError):
            Puzzle(["SxG"])

    def test_invalid_grid_no_start(self):
        with pytest.raises(ValueError):
            Puzzle([".G"])

    def test_invalid_grid_multiple_start(self):
        with pytest.raises(ValueError):
            Puzzle(["SSG"])

class TestPuzzleMethods:
    def setup_method(self):
        self.p = Puzzle(["S.G"])

    def test_place_and_arrows(self):
        self.p.place(0, 1, '^')
        arrows = self.p.arrows()
        assert arrows == {(0, 1): '^'}
        # Test copy
        arrows[(0, 1)] = 'v'
        assert self.p.arrows() == {(0, 1): '^'}

    def test_place_invalid(self):
        with pytest.raises(ValueError):
            self.p.place(0, 2, '^') # Goal
        with pytest.raises(ValueError):
            self.p.place(0, 1, 'x') # Invalid dir
        with pytest.raises(ValueError):
            self.p.place(1, 0, '^') # Out of bounds

    def test_rotate(self):
        self.p.place(0, 1, '^')
        assert self.p.rotate(0, 1) == '>'
        assert self.p.arrows() == {(0, 1): '>'}
        with pytest.raises(KeyError):
            self.p.rotate(0, 0)

    def test_remove(self):
        self.p.place(0, 1, '^')
        assert self.p.remove(0, 1) == True
        assert self.p.remove(0, 1) == False
        assert self.p.arrows() == {}

    def test_run_success(self):
        # S.G -> Move right to (0,1), then to (0,2) G
        res = self.p.run()
        assert res['success'] == True
        assert res['path'] == [(0, 0), (0, 1), (0, 2)]
        assert res['steps'] == 2

    def test_run_loop(self):
        # Grid:
        # S.
        # .G
        # Create a loop:
        # S(0,0) -> (0,1) 'v' -> (1,1) G? No, G is (1,1). 
        # Let's use a grid where G is not in the loop path.
        # Grid:
        # S..
        # ...
        # ..G
        # Place (0,1) 'v', (1,1) '<', (1,0) '^', (0,0) 'v' (Start arrow)
        # Start (0,0) dir 'v'.
        # Move to (1,0). Arrow '^'. Dir '^'.
        # Move to (0,0). Arrow 'v'. Dir 'v'.
        # State (0,0, 'v') is initial. Loop detected.
        grid = [
            "S..",
            "...",
            "..G"
        ]
        p = Puzzle(grid)
        p.place(0, 0, 'v')
        p.place(1, 0, '^')
        res = p.run()
        assert res['success'] == False
        # Path: (0,0) -> (1,0) -> (0,0)
        assert res['path'] == [(0, 0), (1, 0), (0, 0)]
        assert res['steps'] == 2

    def test_min_arrows_simple(self):
        # S.G -> 0 arrows
        p = Puzzle(["S.G"])
        assert p.min_arrows() == 0

    def test_min_arrows_turn(self):
        # S.
        # .G
        # S(0,0) -> (0,1) 'v' -> (1,1) G. 1 arrow.
        p = Puzzle(["S.", ".G"])
        assert p.min_arrows() == 1

    def test_min_arrows_unreachable(self):
        # S#G
        p = Puzzle(["S#G"])
        assert p.min_arrows() == -1

class TestLevels:
    def test_levels_count_and_solvability(self):
        assert len(LEVELS) >= 3
        for i, grid in enumerate(LEVELS):
            # Validate grid structure before creating Puzzle to ensure it's a valid input
            # If main.py LEVELS are invalid, this test fails correctly.
            p = Puzzle(grid)
            min_a = p.min_arrows()
            assert min_a >= 0, f"Level {i} is unsolvable"

class TestProgress:
    def test_record_and_load(self, tmp_path):
        path = str(tmp_path / "test.json")
        record_completion(0, 5, 10.0, path)
        prog = load_progress(path)
        assert prog[0] == {"arrows": 5, "seconds": 10.0}
        
        # Update with better time
        record_completion(0, 5, 8.0, path)
        prog = load_progress(path)
        assert prog[0] == {"arrows": 5, "seconds": 8.0}
        
        # Update with worse time (should not change)
        record_completion(0, 5, 12.0, path)
        prog = load_progress(path)
        assert prog[0] == {"arrows": 5, "seconds": 8.0}
        
        # Update with fewer arrows
        record_completion(0, 4, 20.0, path)
        prog = load_progress(path)
        assert prog[0] == {"arrows": 4, "seconds": 20.0}

    def test_record_invalid(self, tmp_path):
        path = str(tmp_path / "test.json")
        with pytest.raises(ValueError):
            record_completion(100, 1, 1.0, path)
        with pytest.raises(ValueError):
            record_completion(0, -1, 1.0, path)
        with pytest.raises(ValueError):
            record_completion(0, 1, -1.0, path)

    def test_load_nonexistent(self, tmp_path):
        path = str(tmp_path / "nonexistent.json")
        prog = load_progress(path)
        assert prog == {}
