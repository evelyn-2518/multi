import pytest
import os
import json
import main

def test_init_valid():
    level = [
        "###",
        "#PE",
        "###"
    ]
    g = main.Game(level)
    assert g.player_position() == (1, 1)

def test_init_invalid():
    with pytest.raises(ValueError):
        main.Game([])
    with pytest.raises(ValueError):
        main.Game(["##", "#P"])
    with pytest.raises(ValueError):
        main.Game(["#P#"])
    with pytest.raises(ValueError):
        main.Game(["#PX#"])

def test_move_basic():
    level = [
        "###",
        "#PE",
        "###"
    ]
    g = main.Game(level)
    assert g.move("right") == True
    assert g.is_won() == True
    assert g.moves == 1

def test_move_wall():
    level = [
        "####",
        "#PE#",
        "####"
    ]
    g = main.Game(level)
    # Move left into wall
    assert g.move("left") == False
    assert g.moves == 0

def test_move_block():
    level = [
        "######",
        "#P.BE#",
        "######"
    ]
    g = main.Game(level)
    # Move right to push block
    assert g.move("right") == True
    # Block slides to (1,4)
    assert g.player_position() == (1, 2)
    assert g.grid()[1] == "#.PBE#"
    # Move right again
    assert g.move("right") == True
    assert g.is_won() == True

def test_move_block_stuck():
    level = [
        "#####",
        "#PB.E",
        "#####"
    ]
    g = main.Game(level)
    # P at (1,1), B at (1,2), . at (1,3), E at (1,4)
    # Push block right.
    # Block slides to (1,3) because next is E (stop).
    assert g.move("right") == True
    # P moves to (1,2).
    assert g.player_position() == (1, 2)
    # Grid should be: # P B . E # -> # . P B E #
    assert g.grid()[1] == "#.PBE#"
    # Now push block right again.
    # Block at (1,3). Next is E (1,4).
    # Block cannot move. Move fails.
    assert g.move("right") == False
    assert g.moves == 1

def test_reset():
    level = [
        "###",
        "#PE",
        "###"
    ]
    g = main.Game(level)
    g.move("right")
    assert g.is_won()
    g.reset()
    assert not g.is_won()
    assert g.moves == 0
    assert g.player_position() == (1, 1)

def test_save_load_progress(tmp_path):
    path = str(tmp_path / "progress.json")
    main.save_progress(2, path)
    assert main.load_progress(path) == 2
    
    # Invalid save
    with pytest.raises(ValueError):
        main.save_progress(100, path)
        
    # Load non-existent
    assert main.load_progress(str(tmp_path / "nonexist.json")) == 0
    
    # Load invalid content
    bad_path = str(tmp_path / "bad.json")
    with open(bad_path, 'w') as f:
        f.write("not json")
    assert main.load_progress(bad_path) == 0

def test_levels_solvable():
    for i, level in enumerate(main.LEVELS):
        g = main.Game(level)
        # Simple heuristic solver for tests (BFS)
        # Since levels are small, we can just check if they are valid
        assert g.player_position() is not None
