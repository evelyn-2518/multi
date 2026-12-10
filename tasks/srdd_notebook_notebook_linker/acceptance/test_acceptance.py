import json

import pytest

import main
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
    assert get_note(2)["title"] == "Plans"
    with pytest.raises(KeyError):
        get_note(99)


def test_invalid_titles():
    add_note("Ideas")
    with pytest.raises(ValueError):
        add_note("   ")
    with pytest.raises(ValueError):
        add_note("IDEAS")


def test_ids_not_reused_and_data_persisted(in_tmp_dir):
    a, b = make_notes(2)
    assert delete_note(b) is True
    assert delete_note(b) is False
    assert add_note("again") == 3
    assert (in_tmp_dir / "notes.json").exists()
    json.loads((in_tmp_dir / "notes.json").read_text(encoding="utf-8"))


def test_link_and_get_links():
    a, b, c = make_notes(3)
    link(a, c, "dependency")
    link(a, b)
    assert get_links(a) == [{"to": b, "kind": "relevance"}, {"to": c, "kind": "dependency"}]
    assert get_links(c) == []
    link(a, b, "association")  # 同一對再次建立：改種類，不重複
    assert get_links(a) == [{"to": b, "kind": "association"}, {"to": c, "kind": "dependency"}]


def test_link_errors():
    a, b = make_notes(2)
    with pytest.raises(KeyError):
        link(a, 42)
    with pytest.raises(ValueError):
        link(a, a)
    with pytest.raises(ValueError):
        link(a, b, "friendship")
    with pytest.raises(KeyError):
        get_links(42)


def test_related_both_directions_and_kind_filter():
    a, b, c, d = make_notes(4)
    link(a, b, "relevance")
    link(c, a, "dependency")
    link(b, d)
    assert related(a) == [b, c]
    assert related(a, "dependency") == [c]
    assert related(d) == [b]
    with pytest.raises(KeyError):
        related(99)


def test_unlink():
    a, b = make_notes(2)
    link(a, b)
    assert unlink(b, a) is False
    assert unlink(a, b) is True
    assert related(a) == []


def test_delete_note_removes_links():
    a, b, c = make_notes(3)
    link(a, b)
    link(b, c)
    delete_note(b)
    assert related(a) == [] and related(c) == []
    assert get_links(a) == []


def test_find_path_shortest():
    n = make_notes(6)
    link(n[0], n[1])
    link(n[1], n[2])
    link(n[2], n[3])
    link(n[4], n[0])   # 反方向的連結也可通行
    link(n[4], n[3])
    path = find_path(n[0], n[3])
    assert path[0] == n[0] and path[-1] == n[3]
    assert len(path) == 3   # n0 - n4 - n3
    for x, y in zip(path, path[1:]):
        assert y in related(x)
    assert find_path(n[2], n[2]) == [n[2]]
    assert find_path(n[0], n[5]) == []
    with pytest.raises(KeyError):
        find_path(n[0], 99)


def test_search():
    add_note("Python tips", "use list comprehensions")
    add_note("Shopping", "buy PYTHON book")
    add_note("Travel")
    assert search("python") == [1, 2]
    assert search("comprehension") == [1]
    assert search("nothing") == []
