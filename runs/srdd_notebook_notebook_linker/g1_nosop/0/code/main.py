import json
import os
import sys
from collections import deque
from typing import Optional, List, Dict, Any

NOTES_FILE = "notes.json"
VALID_KINDS = {"relevance", "dependency", "association"}

def _load():
    if not os.path.exists(NOTES_FILE):
        return {"notes": {}, "links": [], "next_id": 1}
    with open(NOTES_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if "notes" not in data:
        data["notes"] = {}
    if "links" not in data:
        data["links"] = []
    if "next_id" not in data:
        data["next_id"] = 1
    return data

def _save(data):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def add_note(title: str, content: str = "") -> int:
    data = _load()
    title_stripped = title.strip()
    if not title_stripped:
        raise ValueError("Title cannot be empty")
    
    for nid, note in data["notes"].items():
        if note["title"].lower() == title_stripped.lower():
            raise ValueError(f"Note with title '{title_stripped}' already exists")
            
    new_id = data["next_id"]
    data["notes"][str(new_id)] = {
        "id": new_id,
        "title": title_stripped,
        "content": content
    }
    data["next_id"] += 1
    _save(data)
    return new_id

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
    if str(src) not in data["notes"] or str(dst) not in data["notes"]:
        raise KeyError("Source or destination note does not exist")
    if src == dst:
        raise ValueError("Source and destination cannot be the same")
    if kind not in VALID_KINDS:
        raise ValueError(f"Invalid link kind: {kind}")
        
    for i, l in enumerate(data["links"]):
        if l["src"] == src and l["dst"] == dst:
            data["links"][i]["kind"] = kind
            _save(data)
            return
            
    data["links"].append({"src": src, "dst": dst, "kind": kind})
    _save(data)

def unlink(src: int, dst: int) -> bool:
    data = _load()
    for i, l in enumerate(data["links"]):
        if l["src"] == src and l["dst"] == dst:
            data["links"].pop(i)
            _save(data)
            return True
    return False

def get_links(note_id: int) -> List[Dict]:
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

def related(note_id: int, kind: Optional[str] = None) -> List[int]:
    data = _load()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
        
    ids = set()
    for l in data["links"]:
        if kind is not None and l["kind"] != kind:
            continue
        if l["src"] == note_id:
            ids.add(l["dst"])
        elif l["dst"] == note_id:
            ids.add(l["src"])
            
    return sorted(ids)

def find_path(start: int, end: int) -> List[int]:
    data = _load()
    if str(start) not in data["notes"] or str(end) not in data["notes"]:
        raise KeyError("Start or end note does not exist")
        
    if start == end:
        return [start]
        
    graph = {}
    for l in data["links"]:
        graph.setdefault(l["src"], []).append(l["dst"])
        graph.setdefault(l["dst"], []).append(l["src"])
        
    queue = deque([(start, [start])])
    visited = {start}
    
    while queue:
        node, path = queue.popleft()
        for neighbor in graph.get(node, []):
            if neighbor == end:
                return path + [end]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
                
    return []

def search(keyword: str) -> List[int]:
    data = _load()
    kw_lower = keyword.lower()
    results = []
    for nid, note in data["notes"].items():
        if kw_lower in note["title"].lower() or kw_lower in note["content"].lower():
            results.append(note["id"])
    return sorted(results)

def main():
    print("Notebook Linker CLI")
    while True:
        try:
            user_input = input("Command: ").strip()
            if not user_input:
                continue
                
            parts = user_input.split()
            cmd = parts[0].lower()
            
            if cmd == "add":
                if len(parts) < 2:
                    print("Usage: add <title> [content]")
                    continue
                title = parts[1]
                content = " ".join(parts[2:]) if len(parts) > 2 else ""
                try:
                    nid = add_note(title, content)
                    print(f"Added note with id: {nid}")
                except ValueError as e:
                    print(f"Error: {e}")
                    
            elif cmd == "get":
                if len(parts) < 2:
                    print("Usage: get <id>")
                    continue
                try:
                    nid = int(parts[1])
                    note = get_note(nid)
                    print(json.dumps(note, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
                    
            elif cmd == "delete":
                if len(parts) < 2:
                    print("Usage: delete <id>")
                    continue
                try:
                    nid = int(parts[1])
                    res = delete_note(nid)
                    print("Deleted" if res else "Not found")
                except ValueError as e:
                    print(f"Error: {e}")
                    
            elif cmd == "link":
                if len(parts) < 3:
                    print("Usage: link <src> <dst> [kind]")
                    continue
                try:
                    src = int(parts[1])
                    dst = int(parts[2])
                    kind = parts[3] if len(parts) > 3 else "relevance"
                    link(src, dst, kind)
                    print(f"Linked {src} -> {dst} ({kind})")
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
                    
            elif cmd == "unlink":
                if len(parts) < 3:
                    print("Usage: unlink <src> <dst>")
                    continue
                try:
                    src = int(parts[1])
                    dst = int(parts[2])
                    res = unlink(src, dst)
                    print("Unlinked" if res else "Link not found")
                except ValueError as e:
                    print(f"Error: {e}")
                    
            elif cmd == "links":
                if len(parts) < 2:
                    print("Usage: links <id>")
                    continue
                try:
                    nid = int(parts[1])
                    links = get_links(nid)
                    print(json.dumps(links, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
                    
            elif cmd == "related":
                if len(parts) < 2:
                    print("Usage: related <id> [kind]")
                    continue
                try:
                    nid = int(parts[1])
                    kind = parts[2] if len(parts) > 2 else None
                    res = related(nid, kind)
                    print(json.dumps(res, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
                    
            elif cmd == "path":
                if len(parts) < 3:
                    print("Usage: path <start> <end>")
                    continue
                try:
                    start = int(parts[1])
                    end = int(parts[2])
                    res = find_path(start, end)
                    print(json.dumps(res, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
                    
            elif cmd == "search":
                if len(parts) < 2:
                    print("Usage: search <keyword>")
                    continue
                keyword = " ".join(parts[1:])
                res = search(keyword)
                print(json.dumps(res, ensure_ascii=False))
                
            elif cmd == "quit" or cmd == "exit":
                break
            else:
                print("Unknown command")
                
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()
