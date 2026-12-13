import json
import os
from collections import deque

DATA_FILE = "notes.json"
VALID_KINDS = {"relevance", "dependency", "association"}

def _load():
    if not os.path.exists(DATA_FILE):
        return {"next_id": 1, "notes": {}, "links": []}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return {"next_id": 1, "notes": {}, "links": []}
        if "next_id" not in data:
            data["next_id"] = 1
        if "notes" not in data:
            data["notes"] = {}
        if "links" not in data:
            data["links"] = []
        return data

def _save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

def add_note(title: str, content: str = "") -> int:
    data = _load()
    stripped_title = title.strip()
    if not stripped_title:
        raise ValueError("Title cannot be empty")
    
    existing_titles = {n["title"].lower() for n in data["notes"].values()}
    if stripped_title.lower() in existing_titles:
        raise ValueError("Title already exists")
        
    note_id = data["next_id"]
    data["notes"][str(note_id)] = {"title": title, "content": content}
    data["next_id"] += 1
    _save(data)
    return note_id

def get_note(note_id: int) -> dict:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
    return {
        "id": note_id,
        "title": data["notes"][key]["title"],
        "content": data["notes"][key]["content"]
    }

def delete_note(note_id: int) -> bool:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        return False
    
    del data["notes"][key]
    
    original_links = data["links"]
    data["links"] = [l for l in original_links if l["src"] != note_id and l["dst"] != note_id]
    
    _save(data)
    return True

def link(src: int, dst: int, kind: str = "relevance") -> None:
    data = _load()
    src_key = str(src)
    dst_key = str(dst)
    
    if src_key not in data["notes"] or dst_key not in data["notes"]:
        raise KeyError("Source or Destination note not found")
        
    if src == dst:
        raise ValueError("Cannot link a note to itself")
        
    if kind not in VALID_KINDS:
        raise ValueError("Invalid link kind")
        
    found = False
    for l in data["links"]:
        if l["src"] == src and l["dst"] == dst:
            l["kind"] = kind
            found = True
            break
            
    if not found:
        data["links"].append({"src": src, "dst": dst, "kind": kind})
        
    _save(data)

def unlink(src: int, dst: int) -> bool:
    data = _load()
    original_links = data["links"]
    new_links = []
    found = False
    for l in original_links:
        if l["src"] == src and l["dst"] == dst:
            found = True
        else:
            new_links.append(l)
            
    if found:
        data["links"] = new_links
        _save(data)
    return found

def get_links(note_id: int) -> list:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
        
    links = [l for l in data["links"] if l["src"] == note_id]
    links.sort(key=lambda x: x["dst"])
    return [{"to": l["dst"], "kind": l["kind"]} for l in links]

def related(note_id: int, kind: str = None) -> list:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
        
    ids = set()
    for l in data["links"]:
        if kind is not None and l["kind"] != kind:
            continue
        if l["src"] == note_id:
            ids.add(l["dst"])
        if l["dst"] == note_id:
            ids.add(l["src"])
            
    return sorted(ids)

def find_path(start: int, end: int) -> list:
    data = _load()
    start_key = str(start)
    end_key = str(end)
    
    if start_key not in data["notes"] or end_key not in data["notes"]:
        raise KeyError("Start or End note not found")
        
    if start == end:
        return [start]
        
    graph = {i: [] for i in data["notes"].keys()}
    for l in data["links"]:
        s, d = str(l["src"]), str(l["dst"])
        graph[s].append(d)
        graph[d].append(s)
        
    visited = {start_key}
    queue = deque([(start_key, [start])])
    
    while queue:
        current, path = queue.popleft()
        for neighbor in graph[current]:
            if neighbor == end_key:
                return path + [int(neighbor)]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [int(neighbor)]))
                
    return []

def search(keyword: str) -> list:
    data = _load()
    kw_lower = keyword.lower()
    results = []
    for note_id_str, note in data["notes"].items():
        if kw_lower in note["title"].lower() or kw_lower in note["content"].lower():
            results.append(int(note_id_str))
    return sorted(results)
