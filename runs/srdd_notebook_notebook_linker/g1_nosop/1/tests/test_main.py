import pytest
import os
import json
import main

@pytest.fixture(autouse=True)
def setup_teardown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    yield

def test_add_and_get_note():
    nid = main.add_note("Test Note", "Content")
    assert nid == 1
    note = main.get_note(1)
    assert note == {"id": 1, "title": "Test Note", "content": "Content"}

def test_add_note_duplicate_title():
    main.add_note("Hello")
    with pytest.raises(ValueError):
        main.add_note("hello")
    with pytest.raises(ValueError):
        main.add_note("  hello  ")

def test_add_note_empty_title():
    with pytest.raises(ValueError):
        main.add_note("   ")

def test_delete_note():
    nid = main.add_note("Delete Me")
    assert main.delete_note(nid) is True
    with pytest.raises(KeyError):
        main.get_note(nid)
    assert main.delete_note(nid) is False

def test_link_and_get_links():
    n1 = main.add_note("A")
    n2 = main.add_note("B")
    n3 = main.add_note("C")
    main.link(n1, n2, "relevance")
    main.link(n1, n3, "dependency")
    links = main.get_links(n1)
    assert links == [{"to": 2, "kind": "relevance"}, {"to": 3, "kind": "dependency"}]

def test_link_invalid():
    n1 = main.add_note("A")
    with pytest.raises(KeyError):
        main.link(1, 999)
    with pytest.raises(ValueError):
        main.link(1, 1)
    with pytest.raises(ValueError):
        main.link(1, 1, "invalid_kind")

def test_unlink():
    n1 = main.add_note("A")
    n2 = main.add_note("B")
    main.link(n1, n2)
    assert main.unlink(1, 2) is True
    assert main.unlink(1, 2) is False
    assert main.get_links(1) == []

def test_related():
    main.add_note("A")
    main.add_note("B")
    main.add_note("C")
    main.link(1, 2, "relevance")
    main.link(3, 1, "dependency")
    assert main.related(1) == [2, 3]
    assert main.related(1, "relevance") == [2]
    assert main.related(1, "dependency") == [3]

def test_find_path():
    main.add_note("A")
    main.add_note("B")
    main.add_note("C")
    main.link(1, 2)
    main.link(2, 3)
    assert main.find_path(1, 3) == [1, 2, 3]
    assert main.find_path(1, 1) == [1]
    main.add_note("D")
    assert main.find_path(1, 4) == []

def test_search():
    main.add_note("Python", "is great")
    main.add_note("JavaScript", "is also great")
    main.add_note("Ruby", "is great too")
    assert main.search("great") == [1, 2, 3]
    assert main.search("python") == [1]
    assert main.search("java") == [2]
