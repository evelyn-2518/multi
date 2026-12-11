import pytest
import os
import sys
import main

@pytest.fixture(autouse=True)
def setup_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(main, "DATA_FILE", "notes.json")
    yield

def test_add_note_basic_and_error():
    assert main.add_note("A") == 1
    assert main.add_note("B", "Content") == 2
    with pytest.raises(ValueError):
        main.add_note("  ")
    with pytest.raises(ValueError):
        main.add_note("a")

def test_get_delete_note():
    id1 = main.add_note("Test")
    assert main.get_note(id1)["title"] == "Test"
    assert main.delete_note(id1) is True
    assert main.delete_note(id1) is False
    with pytest.raises(KeyError):
        main.get_note(id1)

def test_link_unlink_and_errors():
    a = main.add_note("A")
    b = main.add_note("B")
    main.link(a, b, "relevance")
    assert main.get_links(a) == [{"to": b, "kind": "relevance"}]
    assert main.unlink(a, b) is True
    assert main.unlink(a, b) is False
    
    with pytest.raises(ValueError):
        main.link(a, a)
    with pytest.raises(ValueError):
        main.link(a, b, "invalid")
    with pytest.raises(KeyError):
        main.link(100, b)

def test_link_override():
    a = main.add_note("A")
    b = main.add_note("B")
    main.link(a, b, "relevance")
    main.link(a, b, "dependency")
    assert main.get_links(a)[0]["kind"] == "dependency"
    assert len(main.get_links(a)) == 1

def test_related_and_filter():
    a = main.add_note("A")
    b = main.add_note("B")
    c = main.add_note("C")
    main.link(a, b, "relevance")
    main.link(c, a, "dependency")
    
    assert main.related(a) == [b, c]
    assert main.related(a, "dependency") == [c]
    assert main.related(a, "relevance") == [b]
    with pytest.raises(KeyError):
        main.related(999)

def test_find_path_bfs():
    a = main.add_note("A")
    b = main.add_note("B")
    c = main.add_note("C")
    d = main.add_note("D")
    
    main.link(a, b, "relevance")
    main.link(b, c, "relevance")
    main.link(c, d, "relevance")
    
    assert main.find_path(a, a) == [a]
    assert main.find_path(a, d) == [a, b, c, d]
    
    with pytest.raises(KeyError):
        main.find_path(a, 999)
    with pytest.raises(KeyError):
        main.find_path(100, 200)
        
    e = main.add_note("E")
    assert main.find_path(a, e) == []

def test_search_case_insensitive():
    main.add_note("Python", "Code")
    main.add_note("Java", "Code")
    main.add_note("Go", "Code")
    
    assert main.search("python") == [1]
    assert main.search("code") == [1, 2, 3]
    assert main.search("JAVA") == [2]
    assert main.search("xyz") == []

def test_persistence():
    id1 = main.add_note("Persist")
    assert main.get_note(id1)["title"] == "Persist"
    assert os.path.exists("notes.json")

def test_cli_basic(monkeypatch):
    inputs = ["add TestCLI", "exit"]
    monkeypatch.setattr("builtins.input", lambda *args: inputs.pop(0))
    main.main()
    assert os.path.exists("notes.json")
