import pytest
import main

def test_game_init_validation():
    with pytest.raises(ValueError):
        main.Game([])
    with pytest.raises(ValueError):
        main.Game(["#.P", "#E"])
    with pytest.raises(ValueError):
        main.Game(["#.PX", "#E"])
    with pytest.raises(ValueError):
        main.Game(["#.P", "#E", "#P"])
    with pytest.raises(ValueError):
        main.Game(["#.P", "#E", "#.E"])
    # Valid level
    main.Game(["#P#", "#E#"])

def test_move_invalid_direction():
    g = main.Game(["#P#", "#E#"])
    with pytest.raises(ValueError):
        g.move("diagonal")

def test_move_boundaries_and_walls():
    g = main.Game([
        "#####",
        "#P.E#",
        "#####"
    ])
    assert g.move("up") == False
    assert g.move("down") == False
    assert g.move("left") == False
    assert g.moves == 0

def test_move_to_exit():
    g = main.Game([
        "###",
        "PE#",
        "###"
    ])
    assert g.move("right") == True
    assert g.is_won() == True
    assert g.moves == 1
    # Move after win should fail
    assert g.move("left") == False
    assert g.moves == 1

def test_block_sliding():
    # Block slides right until wall
    g = main.Game([
        "#####",
        "#PB.E",
        "#####"
    ])
    assert g.move("right") == True
    # Block should be at (1,3), Player at (1,2)
    grid = g.grid()
    assert grid[1] == "#P.BE"
    
    # Test a case where block slides multiple steps
    g2 = main.Game([
        "#####",
        "#P.BE",
        "#####"
    ])
    assert g2.move("right") == True
    # Player moves to 2. Block is at 3.
    # Next move right: Target is B at 3.
    # Block slides right: Next is E at 4. Block cannot move.
    # So move right should fail.
    assert g2.move("right") == False
    assert g2.moves == 1

def test_block_sliding_success():
    # Block slides right until wall
    g = main.Game([
        "#####",
        "#P.BE",
        "#####"
    ])
    # P at 1, B at 3, E at 4.
    # Move right: P 1->2.
    assert g.move("right") == True
    # Move right: P 2->3 (push block).
    # Block at 3. Next is E at 4. Block cannot move.
    # So move right should fail.
    assert g.move("right") == False
    assert g.moves == 1
    
    # Let's try a case where it succeeds
    g3 = main.Game([
        "######",
        "#P.B.E",
        "######"
    ])
    # P at 1, B at 3, . at 4, E at 5.
    # Move right: P 1->2.
    assert g3.move("right") == True
    # Move right: P 2->3 (push block).
    # Block at 3. Next is . at 4. Block moves to 4.
    # Next is E at 5. Block stops.
    # Player moves to 3.
    assert g3.move("right") == True
    grid = g3.grid()
    assert grid[1] == "#.PB.E"
    assert g3.moves == 2

def test_reset():
    g = main.Game([
        "###",
        "PE#",
        "###"
    ])
    g.move("right")
    assert g.is_won()
    g.reset()
    assert not g.is_won()
    assert g.moves == 0
    assert g.player_position() == (1, 0)
    assert g.grid() == ["###", "PE#", "###"]

def test_progress_save_load(tmp_path):
    path = str(tmp_path / "test_progress.json")
    
    # Save valid
    main.save_progress(1, path)
    assert main.load_progress(path) == 1
    
    # Save invalid
    with pytest.raises(ValueError):
        main.save_progress(-1, path)
    with pytest.raises(ValueError):
        main.save_progress(100, path) # len(LEVELS) is 3

    # Load non-existent
    assert main.load_progress(str(tmp_path / "non_existent.json")) == 0
    
    # Load invalid JSON
    bad_path = str(tmp_path / "bad.json")
    with open(bad_path, 'w') as f:
        f.write("not json")
    assert main.load_progress(bad_path) == 0

def test_levels_solvability():
    # Just ensure levels are loaded and valid
    assert len(main.LEVELS) >= 3
    for level in main.LEVELS:
        g = main.Game(level)
        # We don't solve them here, just ensure they init without error
        assert g.is_won() == False

def test_grid_display():
    g = main.Game([
        "###",
        "PE#",
        "###"
    ])
    assert g.grid() == ["###", "PE#", "###"]
    g.move("right")
    # Player is on E. Grid should show P at that position.
    assert g.grid() == ["###", "P##", "###"]
