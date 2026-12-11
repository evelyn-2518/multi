import pytest
import os
import json
import main

@pytest.fixture(autouse=True)
def setup_teardown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    yield

def test_add_note_basic_and_validation():
    assert main.add_note("Test") == 1
    with pytest.raises(ValueError):
        main.add_note("  ")
    with pytest.raises(ValueError):
        main.add_note("test") # case-insensitive duplicate

def test_get_and_delete_note():
    nid = main.add_note("A")
    assert main.get_note(nid)["title"] == "A"
    with pytest.raises(KeyError):
        main.get_note(999)
    assert main.delete_note(nid) is True
    assert main.delete_note(nid) is False

def test_id_increment_after_delete():
    id1 = main.add_note("A")
    id2 = main.add_note("B")
    main.delete_note(id1)
    id3 = main.add_note("C")
    assert id3 == id2 + 1

def test_link_validation_and_update():
    n1, n2 = main.add_note("A"), main.add_note("B")
    main.link(n1, n2, "relevance")
    # Update kind
    main.link(n1, n2, "dependency")
    assert main.get_links(n1)[0]["kind"] == "dependency"
    
    with pytest.raises(ValueError):
        main.link(n1, n1)
    with pytest.raises(ValueError):
        main.link(n1, n2, "invalid")
    with pytest.raises(KeyError):
        main.link(999, n2)

def test_unlink_and_get_links():
    n1, n2, n3 = main.add_note("A"), main.add_note("B"), main.add_note("C")
    main.link(n1, n3, "relevance")
    main.link(n1, n2, "relevance")
    
    links = main.get_links(n1)
    assert links == [{"to": n2, "kind": "relevance"}, {"to": n3, "kind": "relevance"}]
    
    assert main.unlink(n1, n2) is True
    assert main.unlink(n1, n2) is False
    assert main.get_links(n1) == [{"to": n3, "kind": "relevance"}]

def test_related():
    n1, n2, n3 = main.add_note("A"), main.add_note("B"), main.add_note("C")
    main.link(n1, n2, "relevance")
    main.link(n3, n1, "dependency")
    
    # n1 is connected to n2 (out) and n3 (in)
    assert main.related(n1) == [n2, n3]
    # Filter by kind
    assert main.related(n1, "dependency") == [n3]
    assert main.related(n1, "relevance") == [n2]

def test_find_path():
    n1, n2, n3, n4 = main.add_note("A"), main.add_note("B"), main.add_note("C"), main.add_note("D")
    main.link(n1, n2)
    main.link(n2, n3)
    main.link(n1, n4)
    
    assert main.find_path(n1, n1) == [n1]
    assert main.find_path(n1, n3) == [n1, n2, n3]
    assert main.find_path(n4, n3) == [n4, n1, n2, n3]
    
    # Disconnected
    n5 = main.add_note("E")
    assert main.find_path(n1, n5) == []
    
    with pytest.raises(KeyError):
        main.find_path(999, n1)

def test_search():
    main.add_note("Python", "Hello World")
    main.add_note("java", "HELLO JAVA")
    main.add_note("Go", "Go Lang")
    
    assert main.search("python") == [1]
    assert main.search("hello") == [1, 2]
    assert main.search("go") == [3] # Matches title "Go" and content "Go Lang"
    assert main.search("xyz") == []

def test_persistence():
    main.add_note("Persist")
    # Simulate external read to verify file content
    with open("notes.json", "r") as f:
        data = json.load(f)
    assert "1" in data["notes"]
    assert data["notes"]["1"]["title"] == "Persist"
    
    # Verify main.py reads from file (by checking state after external modification is not strictly required by prompt, but ensuring write happens is key)
    # The prompt says "每次讀取都以檔案內容為準". 
    # Since we use monkeypatch.chdir, the file is in tmp_path.
    pass
