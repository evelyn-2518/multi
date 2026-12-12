import pytest
import os
import json
import copy
from main import Game, LEVELS, save_progress, load_progress

def test_init_validation():
    with pytest.raises(ValueError):
        Game([])
    with pytest.raises(ValueError):
        Game(["#P.", "#E"])
    with pytest.raises(ValueError):
        Game(["#PX#"])
    with pytest.raises(ValueError):
        Game(["#E#"])
    with pytest.raises(ValueError):
        Game(["#P#"])
    with pytest.raises(ValueError):
        Game(["#PP#"])
    with pytest.raises(ValueError):
        Game(["#EE#"])

def test_move_basic_and_win():
    level = ["####", "#PE#", "####"]
    g = Game(level)
    assert g.move("right") is True
    assert g.is_won() is True
    assert g.moves == 1
    assert g.player_position() == (1, 2)
    assert g.grid() == ["####", "#.P#", "####"]
    assert g.move("left") is False
    assert g.moves == 1

def test_move_block_sliding():
    level = [
        "#####",
        "#...#",
        "#PB.#",
        "#..E#",
        "#####"
    ]
    g = Game(level)
    # Player at (2,1), Block at (2,2). Move Right.
    # Block slides until it hits a wall/block/exit/boundary.
    # Next cell (2,3) is '.' -> slide.
    # Next cell (2,4) is '#' -> stop.
    # Block ends at (2,3). Player moves to (2,2).
    assert g.move("right") is True
    assert g.player_position() == (2, 2)
    # Row 2 becomes: # (0) . (1) P (2) B (3) # (4)
    assert g.grid()[2] == "#.PB#"
    assert g.moves == 1

def test_move_block_fail():
    level = [
        "#####",
        "#PBE#",
        "#####"
    ]
    g = Game(level)
    # Player at (1,1), Block at (1,2). Move Right.
    # Block next cell (1,3) is 'E'. Block cannot enter E.
    # So block slides 0 steps. Move fails.
    assert g.move("right") is False
    assert g.moves == 0
    assert g.player_position() == (1, 1)

def test_move_invalid_direction():
    level = ["####", "#PE#", "####"]
    g = Game(level)
    with pytest.raises(ValueError):
        g.move("upright")

def test_reset():
    level = [
        "#####",
        "#...#",
        "#PB.#",
        "#..E#",
        "#####"
    ]
    g = Game(level)
    g.move("right")
    assert g.moves == 1
    g.reset()
    assert g.moves == 0
    assert g.player_position() == (2, 1)
    assert g.grid() == level

def test_save_load_progress(tmp_path):
    path = str(tmp_path / "test_progress.json")
    save_progress(2, path)
    assert load_progress(path) == 2
    with pytest.raises(ValueError):
        save_progress(100, path)
    with pytest.raises(ValueError):
        save_progress(-1, path)
    assert load_progress(str(tmp_path / "nonexistent.json")) == 0
    bad_path = str(tmp_path / "bad.json")
    with open(bad_path, 'w') as f:
        f.write("{invalid json}")
    assert load_progress(bad_path) == 0

def test_levels_solvable():
    for i, level in enumerate(LEVELS):
        g = Game(level)
        assert not g.is_won()
    
    # Level 0:
    # #####
    # #P..#
    # #...#
    # #..E#
    # #####
    g1 = Game(LEVELS[0])
    assert g1.move("right") is True   # P(1,1)->(1,2)
    assert g1.move("right") is True   # P(1,2)->(1,3)
    assert g1.move("down") is True    # P(1,3)->(2,3)
    assert g1.move("down") is True    # P(2,3)->(3,3)
    assert g1.is_won() is True        # P is at (3,3) which is E

    # Level 1:
    # #####
    # #...#
    # #PB.#
    # #..E#
    # #####
    g2 = Game(LEVELS[1])
    assert g2.move("right") is True   # Push B. B(2,2)->(2,3). P(2,1)->(2,2)
    assert g2.move("down") is True    # P(2,2)->(3,2)
    assert g2.move("right") is True   # P(3,2)->(3,3)
    assert g2.is_won() is True        # P is at (3,3) which is E

    # Level 2:
    # #####
    # #.B.#
    # #P.B#
    # #..E#
    # #####
    g3 = Game(LEVELS[2])
    assert g3.move("up") is True      # P(2,1)->(1,1)
    assert g3.move("right") is True   # Push B(1,2). B slides to (1,3). P(1,1)->(1,2)
    assert g3.move("down") is True    # P(1,2)->(2,2)
    assert g3.move("right") is True   # Push B(2,3). B slides to (2,4). P(2,2)->(2,3)
    assert g3.move("down") is True    # P(2,3)->(3,3)
    assert g3.is_won() is True        # P is at (3,3) which is E

def test_init_does_not_modify_input():
    level = [
        "####",
        "#PE#",
        "####"
    ]
    original = copy.deepcopy(level)
    g = Game(level)
    g.move("right")
    assert level == original
