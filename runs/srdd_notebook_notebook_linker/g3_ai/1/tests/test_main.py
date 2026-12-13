import pytest
import os
import sys
import json
import shutil

# 確保在測試時使用 tmp_path 作為工作目錄，並正確匯入 main
def setup_module(module):
    pass

@pytest.fixture(autouse=True)
def chdir_tmp(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # 重新載入模組以確保 DATA_FILE 路徑指向 tmp_path (雖然 main.py 使用相對路徑 "notes.json"，
    # 但為了安全起見，我們確保 sys.path 包含當前目錄，且沒有殘留的 notes.json)
    if os.path.exists("notes.json"):
        os.remove("notes.json")
    yield

def test_add_note_basic_and_duplicate():
    from main import add_note, get_note
    id1 = add_note("Test Note")
    assert id1 == 1
    assert get_note(1) == {"id": 1, "title": "Test Note", "content": ""}
    
    # 標題重複 (不分大小寫)
    with pytest.raises(ValueError):
        add_note("test note")
        
    # 空白標題
    with pytest.raises(ValueError):
        add_note("   ")

def test_delete_note_and_id_reuse():
    from main import add_note, delete_note, get_note
    id1 = add_note("A")
    id2 = add_note("B")
    assert delete_note(1) is True
    assert delete_note(1) is False
    
    # 刪除後 id 不重複
    id3 = add_note("C")
    assert id3 == 3
    with pytest.raises(KeyError):
        get_note(1)

def test_link_unlink_and_validation():
    from main import add_note, link, unlink, get_links
    add_note("A")
    add_note("B")
    add_note("C")
    
    # 非法 kind
    with pytest.raises(ValueError):
        link(1, 2, "invalid_kind")
        
    # src == dst
    with pytest.raises(ValueError):
        link(1, 1)
        
    # 不存在的 id
    with pytest.raises(KeyError):
        link(1, 99)
        
    # 正常連結
    link(1, 2, "relevance")
    link(2, 3, "dependency")
    
    # 重複連結改 kind
    link(1, 2, "association")
    links_1 = get_links(1)
    assert links_1 == [{"to": 2, "kind": "association"}]
    
    # unlink
    assert unlink(1, 2) is True
    assert unlink(1, 2) is False
    assert get_links(1) == []

def test_get_links_and_related():
    from main import add_note, link, get_links, related
    add_note("A")
    add_note("B")
    add_note("C")
    
    link(1, 2, "relevance")
    link(3, 1, "dependency") # 3 -> 1
    link(1, 3, "association") # 1 -> 3
    
    # get_links: 依 to 排序
    assert get_links(1) == [{"to": 2, "kind": "relevance"}, {"to": 3, "kind": "association"}]
    assert get_links(2) == []
    
    # related: 不分方向, 去重, 排序
    assert related(1) == [2, 3]
    assert related(2) == [1]
    
    # related with kind filter
    assert related(1, "dependency") == [3]
    assert related(1, "relevance") == [2]
    assert related(1, "association") == [3]

def test_find_path():
    from main import add_note, link, find_path
    add_note("A")
    add_note("B")
    add_note("C")
    add_note("D")
    
    link(1, 2)
    link(2, 3)
    link(3, 4)
    
    # 正常路徑
    assert find_path(1, 4) == [1, 2, 3, 4]
    assert find_path(4, 1) == [4, 3, 2, 1]
    
    # start == end
    assert find_path(1, 1) == [1]
    
    # 不相通
    add_note("E") # id 5, 孤立
    assert find_path(1, 5) == []
    assert find_path(5, 1) == []
    
    # KeyError
    with pytest.raises(KeyError):
        find_path(1, 99)

def test_search_case_insensitive():
    from main import add_note, search
    add_note("Python", "Is great")
    add_note("Java", "Is also great")
    add_note("Go", "Small language")
    
    assert search("python") == [1]
    assert search("PY") == [1]
    assert search("great") == [1, 2]
    assert search("nonexistent") == []

def test_persistence_and_file_integrity():
    from main import add_note, get_note, link, get_links
    
    # 寫入
    id1 = add_note("Note A")
    id2 = add_note("Note B")
    link(id1, id2, "dependency")
    
    # 模擬重新載入 (直接讀取檔案驗證)
    with open("notes.json", "r") as f:
        data = json.load(f)
        
    assert len(data["notes"]) == 2
    assert len(data["links"]) == 1
    assert data["links"][0]["src"] == 1
    assert data["links"][0]["dst"] == 2
    assert data["links"][0]["kind"] == "dependency"
    
    # 再次讀取函式確認一致性
    assert get_note(1)["title"] == "Note A"
    assert get_links(1) == [{"to": 2, "kind": "dependency"}]

def test_edge_cases_empty_title_and_invalid_ids():
    from main import add_note, get_note, delete_note
    # 空標題
    with pytest.raises(ValueError):
        add_note("")
        
    # 不存在的 get_note
    with pytest.raises(KeyError):
        get_note(100)
        
    # 不存在的 delete_note
    assert delete_note(100) is False
