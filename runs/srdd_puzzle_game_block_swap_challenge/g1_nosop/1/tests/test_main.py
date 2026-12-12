import pytest
from main import find_matches, Game

def test_find_matches_horizontal():
    board = ["AAAB", "....", "...."]
    matches = find_matches(board)
    assert matches == {(0, 0), (0, 1), (0, 2)}

def test_find_matches_vertical():
    board = ["A..", "A..", "A..", "B.."]
    matches = find_matches(board)
    assert matches == {(0, 0), (1, 0), (2, 0)}

def test_find_matches_none():
    board = ["AB", "BA"]
    matches = find_matches(board)
    assert matches == set()

def test_find_matches_dots_ignored():
    board = ["A.A", "AAA"]
    matches = find_matches(board)
    # Row 1 has AAA
    assert (1, 0) in matches
    assert (1, 1) in matches
    assert (1, 2) in matches
    # Row 0 does not match because of dot
    assert (0, 0) not in matches
    assert (0, 2) not in matches

def test_game_init_valid():
    board = ["AB", "BA"]
    game = Game(board, 5, 10)
    assert game.status() == "playing"
    assert game.moves_left == 5
    assert game.cleared == 0
    assert game.score == 0

def test_game_init_invalid_moves():
    board = ["AB", "BA"]
    with pytest.raises(ValueError):
        Game(board, 0, 10)

def test_game_init_invalid_target():
    board = ["AB", "BA"]
    with pytest.raises(ValueError):
        Game(board, 5, 0)

def test_game_init_initial_match():
    board = ["AAA", "BBB"]
    with pytest.raises(ValueError):
        Game(board, 5, 10)

def test_swap_invalid_coords():
    board = ["AB", "BA"]
    game = Game(board, 5, 10)
    with pytest.raises(ValueError):
        game.swap(0, 0, 5, 5)

def test_swap_not_adjacent():
    board = ["AB", "BA"]
    game = Game(board, 5, 10)
    with pytest.raises(ValueError):
        game.swap(0, 0, 1, 1)

def test_swap_no_match():
    board = ["AB", "BA"]
    game = Game(board, 5, 10)
    # Swapping A and B in top row: BA / BA -> no match
    with pytest.raises(ValueError):
        game.swap(0, 0, 0, 1)

def test_swap_valid_elimination():
    # Board:
    # A B B
    # A C A
    # A B C
    # Swap (0,1) B and (1,1) C ->
    # A C B
    # A B A
    # A B C
    # Matches: Col 0: A, A, A (0,0), (1,0), (2,0).
    board = ["ABB", "ACA", "ABC"]
    game = Game(board, 5, 10)
    # Swap (0,1) and (1,1)
    cleared = game.swap(0, 1, 1, 1)
    assert cleared == 3
    assert game.moves_left == 4
    assert game.cleared == 3
    assert game.score == 3 * 10 * 1
    
    # Check board state after gravity
    # After clearing (0,0), (1,0), (2,0):
    # . C B
    # . B A
    # . B C
    # Gravity:
    # Col 0: All cleared. Becomes . . .
    # Col 1: C, B, B remain.
    # Col 2: B, A, C remain.
    # So board should be:
    # . . .
    # . C B
    # . B A
    
    expected_board = ["...", ".CB", ".BA"]
    assert game.board() == expected_board

def test_game_over_won():
    board = ["ABB", "ACA", "ABC"]
    game = Game(board, 5, 3)
    game.swap(0, 1, 1, 1)
    assert game.status() == "won"
    with pytest.raises(RuntimeError):
        game.swap(0, 0, 1, 0)

def test_game_over_lost():
    board = ["ABB", "ACA", "ABC"]
    game = Game(board, 1, 100)
    game.swap(0, 1, 1, 1)
    assert game.moves_left == 0
    assert game.cleared == 3
    assert game.status() == "lost"
    with pytest.raises(RuntimeError):
        game.swap(0, 0, 1, 0)
