import pytest

from main import LEVELS, Puzzle, load_progress, record_completion

TURN = ["S..", "#.#", "#G#"]      # 在 (0,1) 放 v 即可到達終點


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_straight_path_without_arrows():
    result = Puzzle(["S..G"]).run()
    assert result["success"] is True
    assert [tuple(p) for p in result["path"]] == [(0, 0), (0, 1), (0, 2), (0, 3)]
    assert result["steps"] == 3


def test_fails_at_edge_without_arrows():
    result = Puzzle(TURN).run()
    assert result["success"] is False
    assert tuple(result["path"][0]) == (0, 0) and tuple(result["path"][-1]) == (0, 2)
    assert result["steps"] == 2


def test_arrow_changes_direction():
    p = Puzzle(TURN)
    p.place(0, 1, "v")
    result = p.run()
    assert result["success"] is True
    assert [tuple(x) for x in result["path"]] == [(0, 0), (0, 1), (1, 1), (2, 1)]


def test_arrow_on_start_sets_initial_direction():
    p = Puzzle(["S", ".", "G"])
    assert p.run()["success"] is False
    p.place(0, 0, "v")
    assert p.run()["success"] is True


def test_wall_stops_character():
    p = Puzzle(["S.#G"])
    result = p.run()
    assert result["success"] is False and tuple(result["path"][-1]) == (0, 1)


def test_loop_is_detected_as_failure():
    p = Puzzle(["S..", "...", "..G"])
    p.place(0, 0, ">")
    p.place(0, 1, "v")
    p.place(1, 1, "<")
    p.place(1, 0, "^")
    assert p.run()["success"] is False


@pytest.mark.parametrize("row,col,direction", [
    (0, 5, "v"),   # 超出地圖
    (1, 0, "v"),   # 牆
    (2, 1, "v"),   # 終點
    (0, 1, "x"),   # 方向不合法
])
def test_invalid_place(row, col, direction):
    p = Puzzle(TURN)
    with pytest.raises(ValueError):
        p.place(row, col, direction)
    assert p.arrows() == {}


def test_rotate_clockwise():
    p = Puzzle(TURN)
    p.place(0, 1, "^")
    assert p.rotate(0, 1) == ">"
    assert p.rotate(0, 1) == "v"
    assert p.run()["success"] is True
    assert p.rotate(0, 1) == "<"
    assert p.rotate(0, 1) == "^"
    with pytest.raises(KeyError):
        p.rotate(0, 2)


def test_place_replaces_and_remove():
    p = Puzzle(TURN)
    p.place(0, 1, "^")
    p.place(0, 1, "v")
    assert p.arrows() == {(0, 1): "v"}
    assert p.remove(0, 1) is True
    assert p.remove(0, 1) is False
    assert p.arrows() == {}


def test_arrows_returns_copy():
    p = Puzzle(TURN)
    p.place(0, 1, "v")
    a = p.arrows()
    a[(0, 2)] = "v"
    assert p.arrows() == {(0, 1): "v"}


@pytest.mark.parametrize("grid,expected", [
    (["S..G"], 0),
    (TURN, 1),
    (["S.#", "#.#", "#.G"], 2),
    (["S", ".", "G"], 1),
    (["S#G"], -1),
])
def test_min_arrows(grid, expected):
    assert Puzzle(grid).min_arrows() == expected


def test_min_arrows_ignores_current_arrows():
    p = Puzzle(["S.#", "#.#", "#.G"])
    p.place(0, 1, "^")
    assert p.min_arrows() == 2
    assert p.arrows() == {(0, 1): "^"}


@pytest.mark.parametrize("bad", [[], ["S.", "G"], ["S..", "..."], ["SSG"], ["S.GG"], ["S.x.G"]])
def test_invalid_grid(bad):
    with pytest.raises(ValueError):
        Puzzle(bad)


def test_grid_not_mutated():
    grid = list(TURN)
    p = Puzzle(grid)
    p.place(0, 1, "v")
    p.run()
    assert grid == TURN


def test_levels_solvable_and_increasing():
    assert len(LEVELS) >= 3
    counts = [Puzzle(level).min_arrows() for level in LEVELS]
    assert all(c >= 0 for c in counts)
    assert counts == sorted(counts) and counts[-1] > counts[0]


def test_progress_keeps_best_record(in_tmp_dir):
    assert load_progress() == {}
    record_completion(0, 2, 30.5)
    assert load_progress() == {0: {"arrows": 2, "seconds": 30.5}}
    record_completion(0, 3, 10.0)    # 箭頭較多：不更新
    assert load_progress()[0] == {"arrows": 2, "seconds": 30.5}
    record_completion(0, 2, 20.0)    # 箭頭相同、秒數較少：更新
    assert load_progress()[0] == {"arrows": 2, "seconds": 20.0}
    record_completion(0, 1, 99.0)    # 箭頭較少：更新
    record_completion(1, 4, 5.0)
    assert load_progress() == {0: {"arrows": 1, "seconds": 99.0}, 1: {"arrows": 4, "seconds": 5.0}}


def test_progress_custom_path_and_errors(in_tmp_dir):
    path = str(in_tmp_dir / "save.json")
    record_completion(1, 2, 3.0, path)
    assert load_progress(path) == {1: {"arrows": 2, "seconds": 3.0}}
    with pytest.raises(ValueError):
        record_completion(len(LEVELS), 1, 1.0)
    with pytest.raises(ValueError):
        record_completion(-1, 1, 1.0)
    with pytest.raises(ValueError):
        record_completion(0, -1, 1.0)
    with pytest.raises(ValueError):
        record_completion(0, 1, -2.0)
