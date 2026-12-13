import json
import os
from collections import deque

DATA_FILE = "notes.json"

def _load_data() -> dict:
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and "next_id" in data and "notes" in data and "links" in data:
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return {"next_id": 1, "notes": {}, "links": []}

def _save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _build_adjacency(data: dict) -> dict:
    adj = {}
    for note_id in data["notes"]:
        adj[int(note_id)] = []
    for link in data["links"]:
        src, dst = link["src"], link["dst"]
        if src in adj:
            adj[src].append(dst)
        if dst in adj:
            adj[dst].append(src)
    return adj

def add_note(title: str, content: str = "") -> int:
    data = _load_data()
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Title cannot be empty")
        
    existing_titles = [n["title"].lower() for n in data["notes"].values()]
    if clean_title.lower() in existing_titles:
        raise ValueError("Duplicate title")
        
    note_id = data["next_id"]
    data["notes"][str(note_id)] = {"title": clean_title, "content": content}
    data["next_id"] += 1
    _save_data(data)
    return note_id

def get_note(note_id: int) -> dict:
    data = _load_data()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
    note = data["notes"][str(note_id)]
    return {"id": note_id, "title": note["title"], "content": note["content"]}

def delete_note(note_id: int) -> bool:
    data = _load_data()
    if str(note_id) not in data["notes"]:
        return False
    del data["notes"][str(note_id)]
    data["links"] = [l for l in data["links"] if l["src"] != note_id and l["dst"] != note_id]
    _save_data(data)
    return True

def link(src: int, dst: int, kind: str = "relevance") -> None:
    valid_kinds = {"relevance", "dependency", "association"}
    if kind not in valid_kinds:
        raise ValueError("Invalid link kind")
    if src == dst:
        raise ValueError("Source and destination cannot be the same")
        
    data = _load_data()
    if str(src) not in data["notes"] or str(dst) not in data["notes"]:
        raise KeyError("Note ID not found")
        
    for i, l in enumerate(data["links"]):
        if l["src"] == src and l["dst"] == dst:
            data["links"][i]["kind"] = kind
            _save_data(data)
            return
            
    data["links"].append({"src": src, "dst": dst, "kind": kind})
    _save_data(data)

def unlink(src: int, dst: int) -> bool:
    data = _load_data()
    initial_len = len(data["links"])
    data["links"] = [l for l in data["links"] if not (l["src"] == src and l["dst"] == dst)]
    if len(data["links"]) < initial_len:
        _save_data(data)
        return True
    return False

def get_links(note_id: int) -> list:
    data = _load_data()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
        
    links = [{"to": l["dst"], "kind": l["kind"]} for l in data["links"] if l["src"] == note_id]
    links.sort(key=lambda x: x["to"])
    return links

def related(note_id: int, kind=None) -> list:
    data = _load_data()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note {note_id} not found")
        
    related_ids = set()
    for l in data["links"]:
        if kind is not None and l["kind"] != kind:
            continue
        if l["src"] == note_id:
            related_ids.add(l["dst"])
        elif l["dst"] == note_id:
            related_ids.add(l["src"])
            
    return sorted(related_ids)

def find_path(start: int, end: int) -> list:
    data = _load_data()
    if str(start) not in data["notes"] or str(end) not in data["notes"]:
        raise KeyError("Note ID not found")
        
    if start == end:
        return [start]
        
    adj = _build_adjacency(data)
    queue = deque([(start, [start])])
    visited = {start}
    
    while queue:
        node, path = queue.popleft()
        for neighbor in adj.get(node, []):
            if neighbor == end:
                return path + [end]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
                
    return []

def search(keyword: str) -> list:
    data = _load_data()
    kw_lower = keyword.lower()
    result = []
    for note_id, note in data["notes"].items():
        if kw_lower in note["title"].lower() or kw_lower in note["content"].lower():
            result.append(int(note_id))
    return sorted(result)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Notebook Linker")
    subparsers = parser.add_subparsers(dest="command")

    p_add = subparsers.add_parser("add")
    p_add.add_argument("title")
    p_add.add_argument("content", nargs="?", default="")

    p_get = subparsers.add_parser("get")
    p_get.add_argument("id", type=int)

    p_del = subparsers.add_parser("delete")
    p_del.add_argument("id", type=int)

    p_link = subparsers.add_parser("link")
    p_link.add_argument("src", type=int)
    p_link.add_argument("dst", type=int)
    p_link.add_argument("kind", default="relevance")

    p_unlink = subparsers.add_parser("unlink")
    p_unlink.add_argument("src", type=int)
    p_unlink.add_argument("dst", type=int)

    p_links = subparsers.add_parser("links")
    p_links.add_argument("id", type=int)

    p_rel = subparsers.add_parser("related")
    p_rel.add_argument("id", type=int)
    p_rel.add_argument("kind", nargs="?", default=None)

    p_path = subparsers.add_parser("path")
    p_path.add_argument("start", type=int)
    p_path.add_argument("end", type=int)

    p_search = subparsers.add_parser("search")
    p_search.add_argument("keyword")

    args = parser.parse_args()

    try:
        if args.command == "add":
            print(add_note(args.title, args.content))
        elif args.command == "get":
            print(get_note(args.id))
        elif args.command == "delete":
            print(delete_note(args.id))
        elif args.command == "link":
            link(args.src, args.dst, args.kind)
            print("Linked")
        elif args.command == "unlink":
            print(unlink(args.src, args.dst))
        elif args.command == "links":
            print(get_links(args.id))
        elif args.command == "related":
            print(related(args.id, args.kind))
        elif args.command == "path":
            print(find_path(args.start, args.end))
        elif args.command == "search":
            print(search(args.keyword))
        else:
            parser.print_help()
    except (ValueError, KeyError) as e:
        print(f"Error: {e}")
