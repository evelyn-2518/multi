import pytest
import copy
import subprocess
import sys
from main import Game, find_matches

def test_find_matches_horizontal_and_vertical():
    b = [
        "AABBB",
        "AABBB",
        "AABBB",
        ".....",
        "....."
    ]
    expected = set()
    for r in range(3):
        for c in [2, 3, 4]:
            expected.add((r, c))
    for r in range(3):
        for c in [0, 1]:
            expected.add((r, c))
    assert find_matches(b) == expected

def test_find_matches_no_match_and_dot():
    b1 = ["AB", "CD"]
    assert find_matches(b1) == set()
    b2 = ["A.A", "A.A", "A.A"]
    # A.A has A at 0, dot at 1, A at 2. No horizontal match.
    # Vertical: Col 0 is A,A,A (match), Col 2 is A,A,A (match).
    # So b2 DOES have matches.
    # The test name implies checking that dots don't form matches.
    # Let's use a board where dots break potential matches.
    b3 = ["A.A", "B.B", "C.C"]
    assert find_matches(b3) == set()
    
    # Check that dots themselves are not in matches
    b4 = ["AAA", "B.B", "CCC"]
    matches = find_matches(b4)
    assert (1, 1) not in matches

def test_game_init_validations():
    valid_board = ["AB", "CD"]
    with pytest.raises(ValueError):
        Game(valid_board, 0, 10)
    with pytest.raises(ValueError):
        Game(valid_board, 10, 0)
    with pytest.raises(ValueError):
        Game([], 10, 10)
    with pytest.raises(ValueError):
        Game(["AB", "C"], 10, 10)
    with pytest.raises(ValueError):
        Game(["A1"], 10, 10)
    with pytest.raises(ValueError):
        Game(["AAA"], 10, 10)
    
    original = ["AB", "CD"]
    original_copy = copy.deepcopy(original)
    try:
        Game(original, 10, 10)
    except ValueError:
        pass
    assert original == original_copy

def test_swap_success_and_score():
    board = [
        "BAC",
        "ADE",
        "AFG"
    ]
    game = Game(board, 10, 10)
    cleared = game.swap(0, 0, 0, 1)
    
    assert cleared == 3
    assert game.score == 30
    assert game.cleared == 3
    assert game.moves_left == 9
    assert game.status() == "playing"
    
    expected_board = [
        ".BC",
        ".DE",
        ".FG"
    ]
    assert game.board() == expected_board

def test_swap_invalid_conditions():
    board = [
        "AB",
        "CD"
    ]
    game = Game(board, 10, 10)
    
    with pytest.raises(ValueError):
        game.swap(0, 0, 1, 5)
    with pytest.raises(ValueError):
        game.swap(0, 0, 0, 1)
        
    assert game.board() == ["AB", "CD"]
    assert game.moves_left == 10

    board2 = [
        "A.",
        "CD"
    ]
    game2 = Game(board2, 10, 10)
    with pytest.raises(ValueError):
        game2.swap(0, 0, 0, 1)

def test_status_lost_and_runtime_error():
    board = [
        "BAC",
        "ADE",
        "AFG"
    ]
    game = Game(board, 1, 100)
    game.swap(0, 0, 0, 1)
    assert game.status() == "lost"
    assert game.moves_left == 0
    with pytest.raises(RuntimeError):
        game.swap(0, 0, 0, 1)

def test_board_snapshot():
    board = [
        "AB",
        "CD"
    ]
    game = Game(board, 10, 10)
    b1 = game.board()
    b1[0] = "XX"
    assert game.board() == ["AB", "CD"]

def test_cli_execution():
    result = subprocess.run(
        [sys.executable, "main.py", "--board", "A.B|C.D|E.F", "--moves", "10", "--target", "10"],
        capture_output=True,
        text=True
    )
    assert result.returncode == 0
    assert "Game initialized" in result.stdout

    result = subprocess.run(
        [sys.executable, "main.py", "--board", "AAA|BBB|CCC", "--moves", "10", "--target", "10"],
        capture_output=True,
        text=True
    )
    assert result.returncode != 0
    assert "Error" in result.stdout
