import pytest
import os
import main

class TestGame:
    def test_init_valid(self):
        level = [
            "###",
            "PE#",
            "###"
        ]
        g = main.Game(level)
        assert g.player_position() == (1, 0)
        assert g.is_won() is False
        assert g.moves == 0

    def test_init_invalid_length(self):
        level = [
            "###",
            "PE"
        ]
        with pytest.raises(ValueError):
            main.Game(level)

    def test_init_invalid_chars(self):
        level = [
            "###",
            "PX#"
        ]
        with pytest.raises(ValueError):
            main.Game(level)

    def test_move_simple(self):
        level = [
            "###",
            "PE#",
            "###"
        ]
        g = main.Game(level)
        assert g.move("right") is True
        assert g.player_position() == (1, 1)
        assert g.is_won() is True
        assert g.moves == 1
        assert g.move("left") is False # Won, so all moves fail

    def test_move_block(self):
        level = [
            "#####",
            "#PBE#",
            "#####"
        ]
        g = main.Game(level)
        # P at (1,1), B at (1,2), E at (1,3)
        # Move right: P pushes B. B slides to (1,3)? No, E is at (1,3). Block cannot enter E.
        # So B stops before E? "until front is wall, another block, exit...". 
        # If front is Exit, it stops. So B stays at (1,2) if it can't move?
        # Rule: "block slides until front is... exit". So if front is exit, it stops.
        # If it doesn't move even one step, move fails.
        # Here B is at (1,2). Front is (1,3) which is E. So B cannot move.
        # Move fails.
        assert g.move("right") is False
        assert g.player_position() == (1, 1)
        assert g.moves == 0

    def test_move_block_slides(self):
        level = [
            "######",
            "#PBE.#",
            "######"
        ]
        g = main.Game(level)
        # P(1,1), B(1,2), E(1,3), .(1,4)
        # Move right. B pushes. B moves to (1,3)? No, E is there.
        # Wait, E is at (1,3). B is at (1,2). Front of B is E. B cannot move.
        # Let's try a case where block can move.
        level2 = [
            "######",
            "#PB.E#",
            "######"
        ]
        g2 = main.Game(level2)
        # P(1,1), B(1,2), .(1,3), E(1,4)
        # Move right. P pushes B. B slides to (1,3). Front of B is E. Stops.
        # B moves from (1,2) to (1,3). P moves to (1,2).
        assert g2.move("right") is True
        assert g2.player_position() == (1, 2)
        assert g2.grid()[1][3] == 'B'
        assert g2.grid()[1][2] == 'P'
        assert g2.is_won() is False

    def test_grid_unchanged_on_fail(self):
        level = [
            "###",
            "P#E",
            "###"
        ]
        g = main.Game(level)
        initial_grid = g.grid()
        assert g.move("right") is False
        assert g.grid() == initial_grid
        assert g.moves == 0

    def test_reset(self):
        level = [
            "###",
            "PE#",
            "###"
        ]
        g = main.Game(level)
        g.move("right")
        assert g.is_won() is True
        g.reset()
        assert g.is_won() is False
        assert g.moves == 0
        assert g.player_position() == (1, 0)

    def test_save_load_progress(self, tmp_path):
        path = str(tmp_path / "test_progress.json")
        main.save_progress(2, path)
        assert main.load_progress(path) == 2
        
        main.save_progress(0, path)
        assert main.load_progress(path) == 0
        
        # Invalid range
        with pytest.raises(ValueError):
            main.save_progress(100, path)
            
        # Non-existent file
        assert main.load_progress(str(tmp_path / "nonexist.json")) == 0
        
        # Corrupt file
        with open(path, 'w') as f:
            f.write("not json")
        assert main.load_progress(path) == 0

    def test_invalid_direction(self):
        level = [
            "###",
            "PE#",
            "###"
        ]
        g = main.Game(level)
        with pytest.raises(ValueError):
            g.move("diagonal")
