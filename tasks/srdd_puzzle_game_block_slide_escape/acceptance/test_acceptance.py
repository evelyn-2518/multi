from collections import deque

import pytest

from main import LEVELS, Game, load_progress, save_progress

DIRECTIONS = ["up", "down", "left", "right"]


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_simple_walk_to_exit():
    g = Game(["#####", "#P.E#", "#####"])
    assert g.player_position() == (1, 1)
    assert g.move("right") is True
    assert g.grid() == ["#####", "#.PE#", "#####"]
    assert not g.is_won()
    assert g.move("right") is True
    assert g.is_won() and g.moves == 2
    assert g.grid() == ["#####", "#..P#", "#####"]
    assert g.move("left") is False   # 過關後不能再移動
    assert g.moves == 2


def test_walls_and_edges_block_movement():
    g = Game(["P.E"])
    assert g.move("up") is False
    assert g.move("left") is False
    g2 = Game(["#####", "#P#E#", "#####"])
    assert g2.move("right") is False and g2.move("down") is False
    assert g2.moves == 0 and g2.player_position() == (1, 1)


def test_push_block_slides_until_exit():
    g = Game(["########", "#PB...E#", "########"])
    assert g.move("right") is True
    assert g.grid() == ["########", "#.P..BE#", "########"]   # 方塊不能進入出口，停在出口前
    assert g.moves == 1 and g.player_position() == (1, 2)


def test_push_block_vertically_until_wall():
    g = Game(["#####", "#P..#", "#B..#", "#...#", "#..E#", "#####"])
    assert g.move("down") is True
    assert g.grid() == ["#####", "#...#", "#P..#", "#...#", "#B.E#", "#####"]


def test_push_stops_at_other_block():
    g = Game(["########", "#PB..BE#", "########"])
    assert g.move("right") is True
    assert g.grid() == ["########", "#.P.BBE#", "########"]


@pytest.mark.parametrize("level", [
    ["######", "#PB#E#", "######"],     # 方塊前方是牆
    ["#######", "#PBB.E#", "#######"],  # 方塊前方是另一個方塊
    ["#####", "#PBE#", "#####"],        # 方塊前方是出口
])
def test_unpushable_block_move_fails(level):
    g = Game(level)
    assert g.move("right") is False
    assert g.grid() == level and g.moves == 0


def test_invalid_direction():
    with pytest.raises(ValueError):
        Game(["P.E"]).move("north")


@pytest.mark.parametrize("bads", [
    [[], ["P.E", ".."]],          # 空關卡、各列不等長
    [["P..", "..."], ["PPE"], ["P.EE"]],   # P、E 數量不對
    [["P.X.E"]],                  # 不合法字元
])
def test_invalid_levels(bads):
    for bad in bads:
        with pytest.raises(ValueError):
            Game(bad)


def test_level_not_mutated_and_reset():
    level = ["#####", "#PB.#", "#..E#", "#####"]
    copy = list(level)
    g = Game(level)
    g.move("right")
    assert level == copy
    g.reset()
    assert g.grid() == copy and g.moves == 0 and g.player_position() == (1, 1)


def _solvable(level, max_depth=60):
    start = Game(level)
    seen = {tuple(start.grid())}
    queue = deque([[]])
    while queue:
        path = queue.popleft()
        if len(path) >= max_depth:
            continue
        for d in DIRECTIONS:
            g = Game(level)
            for step in path:
                g.move(step)
            if not g.move(d):
                continue
            if g.is_won():
                return True
            key = tuple(g.grid())
            if key not in seen:
                seen.add(key)
                queue.append(path + [d])
    return False


def test_levels_valid_and_solvable():
    assert len(LEVELS) >= 3
    for level in LEVELS:
        Game(level)
        assert _solvable(level)


def test_progress_save_and_load(in_tmp_dir):
    assert load_progress() == 0
    save_progress(2)
    assert load_progress() == 2
    path = str(in_tmp_dir / "slot.json")
    save_progress(1, path)
    assert load_progress(path) == 1
    with pytest.raises(ValueError):
        save_progress(len(LEVELS) + 1)
    with pytest.raises(ValueError):
        save_progress(-1)
    (in_tmp_dir / "broken.json").write_text("not json", encoding="utf-8")
    assert load_progress(str(in_tmp_dir / "broken.json")) == 0
