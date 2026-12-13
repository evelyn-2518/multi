import json
import os
import sys
from collections import deque
from typing import Optional, Union

NOTES_FILE = "notes.json"

def _load_data():
    if os.path.exists(NOTES_FILE):
        with open(NOTES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"notes": {}, "links": {}, "next_id": 1}

def _save_data(data):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

def add_note(title: str, content: str = "") -> int:
    data = _load_data()
    t = title.strip()
    if not t:
        raise ValueError("Title cannot be empty")
    for nid, note in data["notes"].items():
        if note["title"].lower() == t.lower():
            raise ValueError(f"Title '{t}' already exists")
    nid = data["next_id"]
    data["next_id"] += 1
    data["notes"][str(nid)] = {"id": nid, "title": t, "content": content}
    _save_data(data)
    return nid

def get_note(note_id: int) -> dict:
    data = _load_data()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(note_id)
    return data["notes"][key]

def delete_note(note_id: int) -> bool:
    data = _load_data()
    key = str(note_id)
    if key not in data["notes"]:
        return False
    del data["notes"][key]
    links_to_remove = []
    for lk in data["links"]:
        src, dst = lk.split("->")
        if src == key or dst == key:
            links_to_remove.append(lk)
    for lk in links_to_remove:
        del data["links"][lk]
    _save_data(data)
    return True

def link(src: int, dst: int, kind: str = "relevance") -> None:
    data = _load_data()
    src_key = str(src)
    dst_key = str(dst)
    if src_key not in data["notes"]:
        raise KeyError(src)
    if dst_key not in data["notes"]:
        raise KeyError(dst)
    if src == dst:
        raise ValueError("Cannot link a note to itself")
    if kind not in ("relevance", "dependency", "association"):
        raise ValueError(f"Invalid kind: {kind}")
    link_key = f"{src_key}->{dst_key}"
    data["links"][link_key] = {"src": src, "dst": dst, "kind": kind}
    _save_data(data)

def unlink(src: int, dst: int) -> bool:
    data = _load_data()
    link_key = f"{str(src)}->{str(dst)}"
    if link_key in data["links"]:
        del data["links"][link_key]
        _save_data(data)
        return True
    return False

def get_links(note_id: int) -> list:
    data = _load_data()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(note_id)
    results = []
    for lk, info in data["links"].items():
        if info["src"] == note_id:
            results.append({"to": info["dst"], "kind": info["kind"]})
    results.sort(key=lambda x: x["to"])
    return results

def related(note_id: int, kind: Optional[str] = None) -> list:
    data = _load_data()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(note_id)
    related_ids = set()
    for lk, info in data["links"].items():
        if kind is not None and info["kind"] != kind:
            continue
        if info["src"] == note_id:
            related_ids.add(info["dst"])
        elif info["dst"] == note_id:
            related_ids.add(info["src"])
    return sorted(related_ids)

def find_path(start: int, end: int) -> list:
    data = _load_data()
    if str(start) not in data["notes"]:
        raise KeyError(start)
    if str(end) not in data["notes"]:
        raise KeyError(end)
    if start == end:
        return [start]
    
    adj = {str(nid): [] for nid in data["notes"]}
    for lk, info in data["links"].items():
        adj[str(info["src"])].append(str(info["dst"]))
        adj[str(info["dst"])].append(str(info["src"]))
    
    visited = {str(start)}
    parent = {}
    queue = deque([str(start)])
    
    while queue:
        curr = queue.popleft()
        if curr == str(end):
            path = []
            node = curr
            while node in parent:
                path.append(int(node))
                node = parent[node]
            path.append(int(start))
            path.reverse()
            return path
        
        for neighbor in adj[curr]:
            if neighbor not in visited:
                visited.add(neighbor)
                parent[neighbor] = curr
                queue.append(neighbor)
    
    return []

def search(keyword: str) -> list:
    data = _load_data()
    kw = keyword.lower()
    results = []
    for nid, note in data["notes"].items():
        if kw in note["title"].lower() or kw in note["content"].lower():
            results.append(note["id"])
    return sorted(results)

def main():
    print("Notebook Linker CLI")
    print("Available commands:")
    print("  add <title> [content]")
    print("  get <id>")
    print("  delete <id>")
    print("  link <src> <dst> [kind]")
    print("  unlink <src> <dst>")
    print("  links <id>")
    print("  related <id> [kind]")
    print("  path <start> <end>")
    print("  search <keyword>")
    print("  quit")
    
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        
        try:
            if cmd == "quit" or cmd == "exit":
                break
            elif cmd == "add":
                if len(parts) < 2:
                    print("Usage: add <title> [content]")
                    continue
                title = parts[1]
                content = " ".join(parts[2:]) if len(parts) > 2 else ""
                nid = add_note(title, content)
                print(f"Added note with id {nid}")
            elif cmd == "get":
                if len(parts) < 2:
                    print("Usage: get <id>")
                    continue
                nid = int(parts[1])
                note = get_note(nid)
                print(json.dumps(note, ensure_ascii=False))
            elif cmd == "delete":
                if len(parts) < 2:
                    print("Usage: delete <id>")
                    continue
                nid = int(parts[1])
                res = delete_note(nid)
                print(f"Deleted: {res}")
            elif cmd == "link":
                if len(parts) < 3:
                    print("Usage: link <src> <dst> [kind]")
                    continue
                src = int(parts[1])
                dst = int(parts[2])
                kind = parts[3] if len(parts) > 3 else "relevance"
                link(src, dst, kind)
                print(f"Linked {src} -> {dst} ({kind})")
            elif cmd == "unlink":
                if len(parts) < 3:
                    print("Usage: unlink <src> <dst>")
                    continue
                src = int(parts[1])
                dst = int(parts[2])
                res = unlink(src, dst)
                print(f"Unlinked: {res}")
            elif cmd == "links":
                if len(parts) < 2:
                    print("Usage: links <id>")
                    continue
                nid = int(parts[1])
                links = get_links(nid)
                print(json.dumps(links, ensure_ascii=False))
            elif cmd == "related":
                if len(parts) < 2:
                    print("Usage: related <id> [kind]")
                    continue
                nid = int(parts[1])
                kind = parts[2] if len(parts) > 2 else None
                res = related(nid, kind)
                print(json.dumps(res, ensure_ascii=False))
            elif cmd == "path":
                if len(parts) < 3:
                    print("Usage: path <start> <end>")
                    continue
                start = int(parts[1])
                end = int(parts[2])
                res = find_path(start, end)
                print(json.dumps(res, ensure_ascii=False))
            elif cmd == "search":
                if len(parts) < 2:
                    print("Usage: search <keyword>")
                    continue
                kw = " ".join(parts[1:])
                res = search(kw)
                print(json.dumps(res, ensure_ascii=False))
            else:
                print(f"Unknown command: {cmd}")
        except (ValueError, KeyError) as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
