import pytest
import os
import json
from main import Puzzle, LEVELS, record_completion, load_progress

class TestPuzzle:
    def test_init_validation(self):
        with pytest.raises(ValueError):
            Puzzle([])
        with pytest.raises(ValueError):
            Puzzle(["S.G", "S"])
        with pytest.raises(ValueError):
            Puzzle(["S.X"])
        with pytest.raises(ValueError):
            Puzzle(["S.S"])
        with pytest.raises(ValueError):
            Puzzle(["S"])
        p = Puzzle(["S.G"])
        assert p.start == (0, 0)
        assert p.goal == (0, 2)

    def test_place_remove_rotate(self):
        p = Puzzle(["S..G"])
        p.place(0, 1, ">")
        assert p.arrows() == {(0, 1): ">"}
        assert p.rotate(0, 1) == "v"
        assert p.arrows() == {(0, 1): "v"}
        assert p.remove(0, 1) is True
        assert p.remove(0, 1) is False
        with pytest.raises(ValueError):
            p.place(0, 3, ">")
        with pytest.raises(ValueError):
            p.place(0, 0, "x")
        with pytest.raises(KeyError):
            p.rotate(0, 0)

    def test_run_success_and_fail(self):
        p = Puzzle(["S.G"])
        res = p.run()
        assert res["success"] is True
        assert res["path"] == [(0, 0), (0, 1), (0, 2)]
        assert res["steps"] == 2

        p2 = Puzzle(["S#G"])
        res2 = p2.run()
        assert res2["success"] is False
        assert res2["steps"] == 0

        # Test loop failure
        p3 = Puzzle(["S.G"])
        p3.place(0, 1, "^")
        res3 = p3.run()
        assert res3["success"] is False
        assert res3["steps"] == 1
        assert res3["path"] == [(0, 0), (0, 1)]

    def test_min_arrows(self):
        p = Puzzle(["S.G"])
        assert p.min_arrows() == 0
        # Simple 2-step path
        p2 = Puzzle(["S..", "###", "..G"])
        assert p2.min_arrows() == 2
        p3 = Puzzle(["S#G"])
        assert p3.min_arrows() == -1

    def test_levels_valid(self):
        for level in LEVELS:
            p = Puzzle(level)
            assert p.min_arrows() != -1

class TestProgress:
    def test_record_load(self, tmp_path):
        path = str(tmp_path / "test_progress.json")
        
        record_completion(0, 5, 10.0, path)
        progress = load_progress(path)
        assert progress == {0: {"arrows": 5, "seconds": 10.0}}
        
        record_completion(0, 5, 8.0, path)
        progress = load_progress(path)
        assert progress[0]["seconds"] == 8.0
        
        record_completion(0, 4, 20.0, path)
        progress = load_progress(path)
        assert progress[0]["arrows"] == 4
        assert progress[0]["seconds"] == 20.0
        
        with pytest.raises(ValueError):
            record_completion(99, 1, 1.0, path)
        with pytest.raises(ValueError):
            record_completion(0, -1, 1.0, path)
        with pytest.raises(ValueError):
            record_completion(0, 1, -1.0, path)
            
        assert load_progress("non_existent_file.json") == {}
