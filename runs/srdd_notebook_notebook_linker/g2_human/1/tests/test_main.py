import pytest
import os
import sys
import subprocess
import json

# 將 main.py 加入路徑以便匯入
sys.path.append(os.path.dirname(__file__))
import main

@pytest.fixture
def mock_data(tmp_path, monkeypatch):
    """使用 tmp_path 模擬 notes.json 環境"""
    monkeypatch.chdir(tmp_path)
    # 確保 main 模組讀取的是 tmp_path 下的檔案
    main.DATA_FILE = str(tmp_path / "notes.json")
    return tmp_path

def test_add_and_get_note(mock_data):
    n1 = main.add_note("Test Note", "Content")
    assert n1 == 1
    note = main.get_note(1)
    assert note == {"id": 1, "title": "Test Note", "content": "Content"}
    
    # 邊界：重複標題（不分大小寫）
    with pytest.raises(ValueError):
        main.add_note("test note")
    
    # 邊界：空白標題
    with pytest.raises(ValueError):
        main.add_note("   ")

def test_delete_note_and_id_reuse(mock_data):
    n1 = main.add_note("A")
    n2 = main.add_note("B")
    assert main.delete_note(1) == True
    assert main.delete_note(1) == False
    
    # ID 不重複使用
    n3 = main.add_note("C")
    assert n3 == 3

def test_link_unlink_and_get_links(mock_data):
    main.add_note("A")
    main.add_note("B")
    main.add_note("C")
    
    main.link(1, 2, "dependency")
    main.link(1, 3, "association")
    
    links = main.get_links(1)
    assert links == [{"to": 2, "kind": "dependency"}, {"to": 3, "kind": "association"}]
    
    # 更新連結種類
    main.link(1, 2, "relevance")
    links = main.get_links(1)
    assert links[0]["kind"] == "relevance"
    
    # 邊界：src == dst
    with pytest.raises(ValueError):
        main.link(1, 1)
        
    # 邊界：不存在的 id
    with pytest.raises(KeyError):
        main.link(1, 99)

def test_related_and_find_path(mock_data):
    main.add_note("A")
    main.add_note("B")
    main.add_note("C")
    main.link(1, 2, "dependency")
    main.link(2, 3, "association")
    
    # related 雙向
    assert main.related(2) == [1, 3]
    assert main.related(2, "dependency") == [1]
    
    # find_path
    assert main.find_path(1, 3) == [1, 2, 3]
    assert main.find_path(1, 1) == [1]
    
    # 不相通
    main.add_note("D")
    assert main.find_path(1, 4) == []

def test_search(mock_data):
    main.add_note("Python", "Learning Python")
    main.add_note("Java", "Coffee")
    
    assert main.search("python") == [1]
    assert main.search("coff") == [2]
    assert main.search("xyz") == []

def test_cli_add_and_get(mock_data):
    main_py_path = os.path.join(os.path.dirname(__file__), "main.py")
    # 執行 CLI add
    subprocess.run([sys.executable, main_py_path, "add", "CLI Note", "CLI Content"], cwd=mock_data, check=True)
    # 執行 CLI get
    result = subprocess.run([sys.executable, main_py_path, "get", "1"], cwd=mock_data, capture_output=True, text=True)
    assert "CLI Note" in result.stdout

def test_cli_error_handling(mock_data):
    main_py_path = os.path.join(os.path.dirname(__file__), "main.py")
    # 測試 CLI 處理 KeyError (get 不存在的 id)
    result = subprocess.run([sys.executable, main_py_path, "get", "999"], cwd=mock_data, capture_output=True, text=True)
    assert "Error" in result.stdout
