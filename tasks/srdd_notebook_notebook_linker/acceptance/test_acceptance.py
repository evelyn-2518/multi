import json

import pytest

from main import add_note, delete_note, find_path, get_links, get_note, link, related, search, unlink


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def make_notes(n):
    return [add_note(f"note {i}") for i in range(1, n + 1)]


def test_add_and_get_note():
    assert add_note("Ideas", "first thoughts") == 1
    assert add_note("  Plans  ") == 2
    assert get_note(1) == {"id": 1, "title": "Ideas", "content": "first thoughts"}
    assert get_note(2) == {"id": 2, "title": "Plans", "content": ""}


def test_get_missing_note_raises():
    with pytest.raises(KeyError):
        get_note(99)


def test_invalid_or_duplicate_title():
    add_note("Ideas")
    for title in ["   ", "", "IDEAS", " ideas "]:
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


def test_link_default_kind_and_get_links_sorted():
    a, b, c = make_notes(3)
    link(a, c, "dependency")
    link(a, b)
    assert get_links(a) == [{"to": b, "kind": "relevance"}, {"to": c, "kind": "dependency"}]


def test_links_are_directed_and_relink_replaces_kind():
    a, b = make_notes(2)
    link(a, b)
    assert get_links(b) == []
    link(a, b, "association")
    assert get_links(a) == [{"to": b, "kind": "association"}]


def test_link_errors():
    make_notes(2)
    for args, error in [((1, 42), KeyError), ((42, 1), KeyError), ((1, 1), ValueError),
                        ((1, 2, "friendship"), ValueError)]:
        with pytest.raises(error):
            link(*args)
    with pytest.raises(KeyError):
        get_links(42)


def test_unlink():
    a, b = make_notes(2)
    link(a, b)
    assert unlink(b, a) is False
    assert unlink(a, b) is True
    assert get_links(a) == []


def test_related_both_directions_without_duplicates():
    a, b, c, d = make_notes(4)
    link(a, b)
    link(b, a, "dependency")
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


def test_delete_note_removes_its_links():
    a, b, c = make_notes(3)
    link(a, b)
    link(b, c)
    delete_note(b)
    assert related(a) == [] and related(c) == []
    assert get_links(a) == []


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


def test_find_path_special_cases():
    a, b = make_notes(2)
    assert find_path(a, a) == [a]
    assert find_path(a, b) == []
    with pytest.raises(KeyError):
        find_path(a, 99)


def test_search_title_and_content_case_insensitive():
    add_note("Python tips", "use list comprehensions")
    add_note("Shopping", "buy PYTHON book")
    add_note("Travel")
    assert search("python") == [1, 2]
    assert search("COMPREHENSION") == [1]
    assert search("nothing") == []
