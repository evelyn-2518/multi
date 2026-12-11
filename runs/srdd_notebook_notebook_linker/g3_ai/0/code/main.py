import json
import os
from collections import deque

DATA_FILE = "notes.json"
VALID_KINDS = {"relevance", "dependency", "association"}

def _load():
    if not os.path.exists(DATA_FILE):
        return {"notes": {}, "links": [], "next_id": 1}
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if "next_id" not in data:
                data["next_id"] = 1
            return data
    except (json.JSONDecodeError, FileNotFoundError):
        return {"notes": {}, "links": [], "next_id": 1}

def _save(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def add_note(title: str, content: str = "") -> int:
    data = _load()
    if not title or not title.strip():
        raise ValueError("Title cannot be empty")
    
    # Check for duplicate title (case-insensitive)
    for note in data["notes"].values():
        if note["title"].lower() == title.strip().lower():
            raise ValueError(f"Note with title '{title.strip()}' already exists")
    
    note_id = data["next_id"]
    data["notes"][str(note_id)] = {
        "id": note_id,
        "title": title.strip(),
        "content": content
    }
    data["next_id"] += 1
    _save(data)
    return note_id

def get_note(note_id: int) -> dict:
    data = _load()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
    return data["notes"][str(note_id)]

def delete_note(note_id: int) -> bool:
    data = _load()
    if str(note_id) not in data["notes"]:
        return False
    
    del data["notes"][str(note_id)]
    data["links"] = [
        link for link in data["links"] 
        if link["src"] != note_id and link["dst"] != note_id
    ]
    _save(data)
    return True

def link(src: int, dst: int, kind: str = "relevance") -> None:
    data = _load()
    
    if str(src) not in data["notes"]:
        raise KeyError(f"Source note {src} not found")
    if str(dst) not in data["notes"]:
        raise KeyError(f"Destination note {dst} not found")
    
    if src == dst:
        raise ValueError("Cannot link a note to itself")
    if kind not in VALID_KINDS:
        raise ValueError(f"Invalid link kind: {kind}")
    
    # Check if link exists, update kind if so, else add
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
    for i, l in enumerate(data["links"]):
        if l["src"] == src and l["dst"] == dst:
            del data["links"][i]
            _save(data)
            return True
    return False

def get_links(note_id: int) -> list[dict]:
    data = _load()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
    
    links = [
        {"to": l["dst"], "kind": l["kind"]} 
        for l in data["links"] 
        if l["src"] == note_id
    ]
    links.sort(key=lambda x: x["to"])
    return links

def related(note_id: int, kind: str | None = None) -> list[int]:
    data = _load()
    if str(note_id) not in data["notes"]:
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

def find_path(start: int, end: int) -> list[int]:
    data = _load()
    
    if str(start) not in data["notes"]:
        raise KeyError(f"Start note {start} not found")
    if str(end) not in data["notes"]:
        raise KeyError(f"End note {end} not found")
        
    if start == end:
        return [start]
        
    # Build adjacency list (undirected)
    adj = {str(nid): set() for nid in data["notes"].keys()}
    for l in data["links"]:
        adj[str(l["src"])].add(l["dst"])
        adj[str(l["dst"])].add(l["src"])
        
    # BFS
    queue = deque([(start, [start])])
    visited = {start}
    
    while queue:
        node, path = queue.popleft()
        for neighbor in adj.get(str(node), []):
            if neighbor == end:
                return path + [neighbor]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
                
    return []

def search(keyword: str) -> list[int]:
    data = _load()
    kw = keyword.lower()
    results = []
    for note in data["notes"].values():
        if kw in note["title"].lower() or kw in note["content"].lower():
            results.append(note["id"])
    return sorted(results)
