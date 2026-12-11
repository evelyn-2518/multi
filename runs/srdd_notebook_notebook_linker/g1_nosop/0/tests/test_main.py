import os
import json
import pytest
import main

@pytest.fixture(autouse=True)
def setup_teardown(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    yield

def test_add_note():
    id1 = main.add_note("Note1", "Content1")
    assert id1 == 1
    id2 = main.add_note("Note2")
    assert id2 == 2
    
    with pytest.raises(ValueError):
        main.add_note("Note1")
        
    with pytest.raises(ValueError):
        main.add_note("  ")

def test_get_note():
    id1 = main.add_note("Test")
    note = main.get_note(id1)
    assert note == {"id": id1, "title": "Test", "content": ""}
    
    with pytest.raises(KeyError):
        main.get_note(999)

def test_delete_note():
    id1 = main.add_note("A")
    id2 = main.add_note("B")
    main.link(id1, id2)
    
    assert main.delete_note(id1) == True
    assert main.delete_note(id1) == False
    with pytest.raises(KeyError):
        main.get_note(id1)
    assert main.get_note(id2)["id"] == id2

def test_link_unlink():
    id1 = main.add_note("A")
    id2 = main.add_note("B")
    
    main.link(id1, id2, "dependency")
    links = main.get_links(id1)
    assert links == [{"to": id2, "kind": "dependency"}]
    
    main.link(id1, id2, "relevance")
    links = main.get_links(id1)
    assert links == [{"to": id2, "kind": "relevance"}]
    
    assert main.unlink(id1, id2) == True
    assert main.unlink(id1, id2) == False
    
    with pytest.raises(KeyError):
        main.link(999, id2)
    with pytest.raises(ValueError):
        main.link(id1, id1)
    with pytest.raises(ValueError):
        main.link(id1, id2, "invalid")

def test_related():
    id1 = main.add_note("A")
    id2 = main.add_note("B")
    id3 = main.add_note("C")
    
    main.link(id1, id2, "relevance")
    main.link(id3, id1, "dependency")
    
    assert main.related(id1) == [id2, id3]
    assert main.related(id1, "relevance") == [id2]
    assert main.related(id1, "dependency") == [id3]
    
    with pytest.raises(KeyError):
        main.related(999)

def test_find_path():
    id1 = main.add_note("A")
    id2 = main.add_note("B")
    id3 = main.add_note("C")
    
    assert main.find_path(id1, id1) == [id1]
    assert main.find_path(id1, id2) == []
    
    main.link(id1, id2)
    main.link(id2, id3)
    
    assert main.find_path(id1, id3) == [id1, id2, id3]
    assert main.find_path(id3, id1) == [id3, id2, id1]
    
    with pytest.raises(KeyError):
        main.find_path(999, id1)

def test_search():
    id1 = main.add_note("Hello", "World")
    id2 = main.add_note("HELLO", "Universe")
    id3 = main.add_note("Bye", "World")
    
    assert main.search("hello") == [id1, id2]
    assert main.search("world") == [id1, id3]
    assert main.search("universe") == [id2]
    assert main.search("nothing") == []

def test_persistence():
    id1 = main.add_note("Persist")
    with open(main.NOTES_FILE) as f:
        data = json.load(f)
    assert str(id1) in data["notes"]
    
    del data["notes"][str(id1)]
    data["next_id"] = 1
    with open(main.NOTES_FILE, "w") as f:
        json.dump(data, f)
        
    with pytest.raises(KeyError):
        main.get_note(id1)
