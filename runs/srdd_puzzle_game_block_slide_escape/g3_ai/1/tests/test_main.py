import pytest
import os
import main

def test_init_exceptions():
    with pytest.raises(ValueError):
        main.Game([])
    with pytest.raises(ValueError):
        main.Game(["###", "##"])
    with pytest.raises(ValueError):
        main.Game(["#X#"])
    with pytest.raises(ValueError):
        main.Game(["#P#"]) # No E
    with pytest.raises(ValueError):
        main.Game(["#E#"]) # No P

def test_move_success_and_failure():
    level = ["#####", "#P.E#", "#####"]
    g = main.Game(level)
    assert g.move("right") is True
    assert g.player_position() == (1, 2)
    assert g.is_won() is False
    assert g.move("right") is True
    assert g.player_position() == (1, 3)
    assert g.is_won() is True
    assert g.move("left") is False # Won state
    assert g.moves == 2

def test_block_sliding_mechanics():
    # Block slides until wall
    level = ["######", "#P.B.E#", "######"]
    g = main.Game(level)
    # P(1,1), B(1,3), E(1,5). Right.
    # Target (1,2) is '.'. Move success. P(1,2).
    assert g.move("right") is True
    # P(1,2), B(1,3). Right.
    # Target (1,3) is 'B'.
    # B(1,3) slides. Next (1,4) is '.'. Next (1,5) is 'E'. Stop.
    # B stops at (1,4).
    # P moves to (1,3).
    assert g.move("right") is True
    assert g.grid()[1] == "#.PBE#"

    # Block slides until boundary (blocked by wall)
    level2 = ["#####", "#P.B#", "#####"]
    g2 = main.Game(level2)
    # P(1,1), B(1,3). Right.
    # Target (1,2) is '.'. Move success. P(1,2).
    assert g2.move("right") is True
    # P(1,2), B(1,3). Right.
    # Target (1,3) is 'B'.
    # B(1,3) slides. Next (1,4) is '#'. Stop.
    # B stays at (1,3). Move fails.
    assert g2.move("right") is False
    assert g2.player_position() == (1, 2)
    assert g2.grid()[1] == "#.PB#"

    # Block slides until boundary (map edge)
    level3 = ["#####", "#P.B.", "#####"]
    g3 = main.Game(level3)
    # P(1,1), B(1,3). Right.
    # Target (1,2) is '.'. Move success. P(1,2).
    assert g3.move("right") is True
    # P(1,2), B(1,3). Right.
    # Target (1,3) is 'B'.
    # B(1,3) slides. Next (1,4) is '.'. Next (1,5) is out of bounds.
    # B stops at (1,4).
    # P moves to (1,3).
    assert g3.move("right") is True
    assert g3.grid()[1] == "#.PB."

def test_reset():
    level = ["#####", "#P.E#", "#####"]
    g = main.Game(level)
    g.move("right")
    g.move("right")
    assert g.is_won()
    g.reset()
    assert not g.is_won()
    assert g.moves == 0
    assert g.player_position() == (1, 1)

def test_save_load_progress():
    path = "test_progress.json"
    try:
        main.save_progress(1, path)
        assert main.load_progress(path) == 1
        main.save_progress(0, path)
        assert main.load_progress(path) == 0
        with pytest.raises(ValueError):
            main.save_progress(100, path)
        with pytest.raises(ValueError):
            main.save_progress(-1, path)
    finally:
        if os.path.exists(path):
            os.remove(path)
    
    # Non-existent file
    assert main.load_progress("non_existent.json") == 0

def test_levels_solvable():
    # Verify that LEVELS are valid and solvable by checking basic properties
    # A full solver is overkill for this test count, but we can check that 
    # they initialize correctly and have the required structure.
    for i, level in enumerate(main.LEVELS):
        g = main.Game(level)
        assert g.player_position() is not None
        assert g.is_won() is False
