import json

import pytest

from main import add_note, delete_note, find_path, get_links, get_note, link, related, search, unlink


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def make_notes(n):
    return [add_note(f"note {i}") for i in range(1, n + 1)]


# ---- 筆記 ----

def test_add_note_returns_incrementing_ids():
    assert add_note("Ideas", "first thoughts") == 1
    assert add_note("Plans") == 2


def test_get_note_strips_title_and_defaults_content():
    add_note("  Plans  ")
    assert get_note(1) == {"id": 1, "title": "Plans", "content": ""}


def test_get_missing_note_raises():
    with pytest.raises(KeyError):
        get_note(99)


@pytest.mark.parametrize("title", ["   ", "", "IDEAS", " ideas "])
def test_invalid_or_duplicate_title(title):
    add_note("Ideas")
    with pytest.raises(ValueError):
        add_note(title)


def test_delete_note_and_ids_not_reused():
    a, b = make_notes(2)
    assert delete_note(b) is True
    assert delete_note(b) is False
    assert add_note("again") == 3
    with pytest.raises(KeyError):
        get_note(b)


def test_data_persisted_to_json_file(in_tmp_dir):
    add_note("Ideas", "x")
    path = in_tmp_dir / "notes.json"
    assert path.exists()
    json.loads(path.read_text(encoding="utf-8"))


# ---- 連結 ----

def test_link_default_kind_and_get_links_sorted():
    a, b, c = make_notes(3)
    link(a, c, "dependency")
    link(a, b)
    assert get_links(a) == [{"to": b, "kind": "relevance"}, {"to": c, "kind": "dependency"}]


def test_links_are_directed():
    a, b = make_notes(2)
    link(a, b, "association")
    assert get_links(b) == []


def test_relinking_same_pair_replaces_kind():
    a, b = make_notes(2)
    link(a, b)
    link(a, b, "association")
    assert get_links(a) == [{"to": b, "kind": "association"}]


@pytest.mark.parametrize("args,error", [
    ((1, 42), KeyError), ((42, 1), KeyError), ((1, 1), ValueError), ((1, 2, "friendship"), ValueError),
])
def test_link_errors(args, error):
    make_notes(2)
    with pytest.raises(error):
        link(*args)


def test_get_links_missing_note():
    with pytest.raises(KeyError):
        get_links(42)


def test_unlink():
    a, b = make_notes(2)
    link(a, b)
    assert unlink(b, a) is False
    assert unlink(a, b) is True
    assert get_links(a) == []


def test_related_both_directions():
    a, b, c, d = make_notes(4)
    link(a, b)
    link(c, a, "dependency")
    link(b, d)
    assert related(a) == [b, c]
    assert related(d) == [b]


def test_related_kind_filter_and_missing():
    a, b, c = make_notes(3)
    link(a, b, "relevance")
    link(c, a, "dependency")
    assert related(a, "dependency") == [c]
    assert related(a, "association") == []
    with pytest.raises(KeyError):
        related(99)


def test_related_no_duplicates_for_two_way_links():
    a, b = make_notes(2)
    link(a, b)
    link(b, a, "dependency")
    assert related(a) == [b]


def test_delete_note_removes_its_links():
    a, b, c = make_notes(3)
    link(a, b)
    link(b, c)
    delete_note(b)
    assert related(a) == [] and related(c) == []
    assert get_links(a) == []


# ---- 路徑與搜尋 ----

def test_find_path_shortest_and_undirected():
    n = make_notes(5)
    link(n[0], n[1])
    link(n[1], n[2])
    link(n[2], n[3])
    link(n[4], n[0])   # 反方向的連結也可通行
    link(n[4], n[3])
    path = find_path(n[0], n[3])
    assert path[0] == n[0] and path[-1] == n[3] and len(path) == 3
    for x, y in zip(path, path[1:]):
        assert y in related(x)


def test_find_path_same_note_and_unreachable():
    a, b = make_notes(2)
    assert find_path(a, a) == [a]
    assert find_path(a, b) == []


def test_find_path_missing_note():
    a, = make_notes(1)
    with pytest.raises(KeyError):
        find_path(a, 99)


def test_search_title_and_content_case_insensitive():
    add_note("Python tips", "use list comprehensions")
    add_note("Shopping", "buy PYTHON book")
    add_note("Travel")
    assert search("python") == [1, 2]
    assert search("COMPREHENSION") == [1]
    assert search("nothing") == []
