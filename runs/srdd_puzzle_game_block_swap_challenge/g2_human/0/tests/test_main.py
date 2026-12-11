import pytest
from main import find_matches, Game

def test_find_matches_horizontal_and_vertical():
    board = [
        "AAB.",
        "A.A.",
        "A.B.",
        "BBB."
    ]
    # Row 0: AA at (0,0),(0,1) -> no match (len 2)
    # Col 0: AAA at (0,0),(1,0),(2,0) -> match
    # Row 3: BBB at (3,0),(3,1),(3,2) -> match
    expected = {(0,0), (1,0), (2,0), (3,0), (3,1), (3,2)}
    assert find_matches(board) == expected

def test_game_init_validation():
    # Empty board
    with pytest.raises(ValueError):
        Game([], 1, 1)
    # Uneven rows
    with pytest.raises(ValueError):
        Game(["A.", "A"], 1, 1)
    # Invalid char
    with pytest.raises(ValueError):
        Game(["A1"], 1, 1)
    # Initial match
    with pytest.raises(ValueError):
        Game(["AAA"], 1, 1)
    # moves < 1
    with pytest.raises(ValueError):
        Game(["A."], 0, 1)
    # target < 1
    with pytest.raises(ValueError):
        Game(["A."], 1, 0)
    # Input list not modified
    original = ["A."]
    Game(original, 1, 1)
    assert original == ["A."]

def test_game_swap_valid_and_scoring():
    # Board:
    # A B C
    # A D E
    # A F G
    # Col 0 has A, A, A initially? No, wait.
    # If Col 0 is A, A, A, it's an initial match and Game init fails.
    # We need a board with NO initial matches.
    #
    # Let's try:
    # A B C
    # D A E
    # F A G
    # Col 1: B, A, A -> No match (len 2)
    # Swap (0,1) B and (1,1) A?
    # Result:
    # A A C
    # D B E
    # F A G
    # Col 1: A, B, A -> No match.
    # Row 0: A, A, C -> No match.
    #
    # Let's try:
    # A B C
    # D A E
    # F G A
    # Swap (0,1) B and (1,1) A?
    # Result:
    # A A C
    # D B E
    # F G A
    # Col 1: A, B, G -> No.
    # Row 0: A, A, C -> No.
    #
    # Let's try a simpler setup.
    # A B C
    # D E A
    # F G A
    # Col 2: C, A, A -> No.
    # Swap (0,2) C and (1,2) A?
    # Result:
    # A B A
    # D E C
    # F G A
    # No match.
    #
    # How about:
    # A B C
    # D A E
    # F A G
    # Swap (0,1) B and (0,2) C?
    # Result:
    # A C B
    # D A E
    # F A G
    # Col 1: C, A, A -> No.
    #
    # Okay, let's construct a valid swap that creates a match.
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (0,1) B with (1,1) A?
    # Result:
    # A A C
    # D B E
    # F A G
    # No match.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (0,2) C with (1,2) E?
    # Result:
    # A B E
    # D A C
    # F A G
    # Col 1: B, A, A -> No.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (1,1) A with (2,1) A? Same char, no change.
    #
    # Let's use different letters.
    # A B C
    # D E A
    # F A G
    # Swap (0,1) B and (1,1) E?
    # Result:
    # A E C
    # D B A
    # F A G
    # Col 1: E, B, A -> No.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (0,0) A and (1,0) D?
    # Result:
    # D B C
    # A A E
    # F A G
    # Row 1: A, A, E -> No.
    # Col 0: D, A, F -> No.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (0,1) B and (1,1) A?
    # Result:
    # A A C
    # D B E
    # F A G
    # Col 1: A, B, A -> No.
    #
    # It is hard to create a match without having an initial match.
    #
    # Let's try:
    # A B C
    # D A E
    # F A G
    # Swap (0,2) C and (1,2) E?
    # Result:
    # A B E
    # D A C
    # F A G
    # Col 2: E, C, G -> No.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (1,0) D and (1,1) A?
    # Result:
    # A B C
    # A D E
    # F A G
    # Col 0: A, A, F -> No.
    #
    # Board:
    # A B C
    # D A E
    # F A G
    # Swap (0,0) A and (0,1) B?
    # Result:
    # B A C
    # D A E
    # F A G
    # Col 1: A, A, A -> Match!
    #
    # Initial Board:
    # A B C
    # D A E
    # F A G
    # Check initial matches:
    # Row 0: A, B, C (No)
    # Row 1: D, A, E (No)
    # Row 2: F, A, G (No)
    # Col 0: A, D, F (No)
    # Col 1: B, A, A (No)
    # Col 2: C, E, G (No)
    # Valid initial board.
    #
    # Swap (0,0) A and (0,1) B.
    # New Board:
    # B A C
    # D A E
    # F A G
    # Matches: Col 1 has A, A, A at (0,1), (1,1), (2,1).
    # Clear 3 blocks.
    # Score: 3 * 10 * 1 = 30.
    # Gravity:
    # Col 0: B, D, F -> Unchanged.
    # Col 1: ., ., . -> All cleared.
    # Col 2: C, E, G -> Unchanged.
    # Result Board:
    # B . C
    # D . E
    # F . G

    board = [
        "ABC",
        "DAE",
        "FAG"
    ]
    g = Game(board, 10, 100)
    cleared = g.swap(0, 0, 0, 1)
    assert cleared == 3
    assert g.score == 30
    assert g.cleared == 3
    assert g.moves_left == 9
    assert g.status() == "playing"
    
    expected_board = ["B.C", "D.E", "F.G"]
    assert g.board() == expected_board

def test_game_swap_invalid_cases():
    board = [
        "AB.",
        "CD.",
        "EF."
    ]
    g = Game(board, 10, 100)
    
    # Out of bounds
    with pytest.raises(ValueError):
        g.swap(0, 0, 5, 0)
    # Not adjacent
    with pytest.raises(ValueError):
        g.swap(0, 0, 0, 2)
    # Swap with empty
    with pytest.raises(ValueError):
        g.swap(0, 0, 0, 2) # (0,2) is '.'
    # No match formed
    # Swap A and B
    with pytest.raises(ValueError):
        g.swap(0, 0, 0, 1)
        
    # State should be unchanged
    assert g.board() == board
    assert g.moves_left == 10

def test_game_status_won_and_lost():
    # Won scenario
    board = [
        "ABC",
        "DAE",
        "FAG"
    ]
    g = Game(board, 10, 3) # Target 3
    g.swap(0, 0, 0, 1) # Clears 3
    assert g.status() == "won"
    
    # Lost scenario
    # Use the same board, but target 100, moves 1.
    g2 = Game([
        "ABC",
        "DAE",
        "FAG"
    ], 1, 100)
    g2.swap(0, 0, 0, 1) # Clears 3
    assert g2.status() == "lost"
    assert g2.moves_left == 0

def test_game_swap_after_end():
    board = [
        "ABC",
        "DAE",
        "FAG"
    ]
    g = Game(board, 1, 3)
    g.swap(0, 0, 0, 1) # Won
    with pytest.raises(RuntimeError):
        g.swap(0, 0, 0, 1) # Try to swap again

def test_board_copy_independence():
    board = [
        "AB.",
        "CD.",
        "EF."
    ]
    g = Game(board, 10, 100)
    b = g.board()
    b[0] = "XXX"
    assert g.board()[0] == "AB."
