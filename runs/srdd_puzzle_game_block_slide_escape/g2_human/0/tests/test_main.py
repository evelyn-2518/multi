import pytest
import json
import main

def test_init_validation():
    with pytest.raises(ValueError):
        main.Game([])
    with pytest.raises(ValueError):
        main.Game(["#P", "#PE#"])
    with pytest.raises(ValueError):
        main.Game(["#PX#"])
    with pytest.raises(ValueError):
        main.Game(["#PPE#"])
    with pytest.raises(ValueError):
        main.Game(["#PEE#"])
    with pytest.raises(ValueError):
        main.Game(["#.#"])

def test_move_basic():
    g = main.Game(["####", "#PE#", "####"])
    assert g.move("right") == True
    assert g.is_won() == True
    assert g.moves == 1
    assert g.move("left") == False
    assert g.moves == 1

def test_move_block_push():
    g = main.Game(main.LEVELS[1])
    assert g.move("down") == True
    assert g.move("right") == True
    assert g.move("down") == True
    assert g.move("right") == True
    assert g.is_won() == True
    assert g.moves == 4

def test_move_invalid_direction():
    g = main.Game(main.LEVELS[0])
    with pytest.raises(ValueError):
        g.move("updown")

def test_move_failed_no_change():
    g = main.Game(main.LEVELS[0])
    assert g.move("left") == False
    assert g.moves == 0
    assert g.player_position() == (1, 1)

def test_grid_and_position():
    g = main.Game(main.LEVELS[0])
    assert g.player_position() == (1, 1)
    grid = g.grid()
    assert grid[1] == "#PE#"
    g.move("right")
    assert g.player_position() == (1, 2)
    grid = g.grid()
    assert grid[1] == "#.P#"

def test_reset():
    g = main.Game(main.LEVELS[1])
    g.move("down")
    g.move("right")
    assert g.moves == 2
    g.reset()
    assert g.moves == 0
    assert g.is_won() == False
    assert g.player_position() == (1, 1)

def test_save_load_progress(tmp_path):
    path = str(tmp_path / "progress.json")
    main.save_progress(1, path)
    assert main.load_progress(path) == 1
    main.save_progress(0, path)
    assert main.load_progress(path) == 0

def test_save_progress_out_of_range():
    with pytest.raises(ValueError):
        main.save_progress(-1)
    with pytest.raises(ValueError):
        main.save_progress(len(main.LEVELS) + 1)

def test_load_progress_errors(tmp_path):
    path = str(tmp_path / "progress.json")
    assert main.load_progress(path) == 0
    with open(path, "w") as f:
        f.write("invalid json")
    assert main.load_progress(path) == 0
    with open(path, "w") as f:
        json.dump({"completed": "abc"}, f)
    assert main.load_progress(path) == 0
