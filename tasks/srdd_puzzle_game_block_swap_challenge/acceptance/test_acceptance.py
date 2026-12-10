import pytest

from main import Game, find_matches

SIMPLE = ["BCD", "ABA", "CAC"]          # 交換 (1,1)、(2,1) → 第 1 列 AAA
CHAIN = ["BDE", "ACD", "AEC", "DBB", "ACE"]  # 交換 (3,0)、(4,0) → 第 0 行 AAA，掉落後第 3 列 BBB


@pytest.mark.parametrize("board,expected", [
    (["AAAB", "BCDB", "CCDB"], {(0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3)}),
    (["AAAA"], {(0, 0), (0, 1), (0, 2), (0, 3)}),
    (["AAA", "A..", "A.."], {(0, 0), (0, 1), (0, 2), (1, 0), (2, 0)}),
    (["...", "ABC"], set()),
    (["AAB", "BBA"], set()),
])
def test_find_matches(board, expected):
    assert set(find_matches(board)) == expected


def test_initial_state():
    g = Game(SIMPLE, moves=5, target=3)
    assert g.board() == SIMPLE
    assert (g.score, g.moves_left, g.cleared, g.status()) == (0, 5, 0, "playing")


def test_swap_eliminates_and_applies_gravity():
    g = Game(SIMPLE, moves=5, target=100)
    assert g.swap(1, 1, 2, 1) == 3
    assert g.board() == ["...", "BCD", "CBC"]
    assert (g.score, g.moves_left, g.cleared) == (30, 4, 3)


def test_swap_order_of_cells_does_not_matter():
    g = Game(SIMPLE, moves=5, target=100)
    assert g.swap(2, 1, 1, 1) == 3
    assert g.board() == ["...", "BCD", "CBC"]


def test_chain_reaction_scores_more():
    g = Game(CHAIN, moves=5, target=100)
    assert g.swap(3, 0, 4, 0) == 6
    assert g.board() == ["...", ".DE", ".CD", ".EC", "DCE"]
    assert g.score == 3 * 10 * 1 + 3 * 10 * 2
    assert g.cleared == 6


@pytest.mark.parametrize("coords", [
    (0, 0, 0, 2),   # 不相鄰
    (0, 0, 1, 1),   # 斜角
    (2, 2, 3, 2),   # 超出盤面
    (0, 0, 0, 1),   # 交換後沒有配對
])
def test_invalid_swap_leaves_state_unchanged(coords):
    g = Game(SIMPLE, moves=5, target=100)
    with pytest.raises(ValueError):
        g.swap(*coords)
    assert g.board() == SIMPLE and g.moves_left == 5 and g.score == 0


def test_cannot_swap_empty_cell():
    g = Game(SIMPLE, moves=5, target=100)
    g.swap(1, 1, 2, 1)   # 盤面變成 ["...", "BCD", "CBC"]
    with pytest.raises(ValueError):
        g.swap(0, 0, 1, 0)


def test_win():
    g = Game(SIMPLE, moves=1, target=3)
    g.swap(1, 1, 2, 1)
    assert g.status() == "won"
    with pytest.raises(RuntimeError):
        g.swap(1, 0, 1, 1)


def test_lose():
    g = Game(SIMPLE, moves=1, target=10)
    g.swap(1, 1, 2, 1)
    assert g.status() == "lost"
    with pytest.raises(RuntimeError):
        g.swap(1, 0, 1, 1)


@pytest.mark.parametrize("board,moves,target", [
    ([], 5, 3), (["AB", "A"], 5, 3), (["AAA"], 5, 3), (["AbC"], 5, 3), (["A1C"], 5, 3),
    (SIMPLE, 0, 3), (SIMPLE, 5, 0),
])
def test_invalid_game_setup(board, moves, target):
    with pytest.raises(ValueError):
        Game(board, moves, target)


def test_board_copy_and_input_not_mutated():
    original = list(SIMPLE)
    g = Game(original, moves=5, target=100)
    b = g.board()
    b[0] = "ZZZ"
    assert g.board() == SIMPLE
    g.swap(1, 1, 2, 1)
    assert original == SIMPLE
