import json
import os
import sys
from collections import deque

DATA_FILE = "notes.json"
VALID_KINDS = ["relevance", "dependency", "association"]

def _default_data():
    return {"next_id": 1, "notes": {}, "links": []}

def _load():
    if not os.path.exists(DATA_FILE):
        return _default_data()
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "next_id" not in data or "notes" not in data or "links" not in data:
            return _default_data()
        return data
    except (json.JSONDecodeError, Exception):
        return _default_data()

def _save(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def add_note(title: str, content: str = "") -> int:
    if not title or not title.strip():
        raise ValueError("Title cannot be empty")
    
    data = _load()
    title_lower = title.strip().lower()
    
    for key, note in data["notes"].items():
        if note["title"].lower() == title_lower:
            raise ValueError(f"Title '{title}' already exists")
            
    new_id = data["next_id"]
    data["next_id"] += 1
    data["notes"][str(new_id)] = {"title": title.strip(), "content": content}
    _save(data)
    return new_id

def get_note(note_id: int) -> dict:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        raise KeyError(f"Note with id {note_id} not found")
    note = data["notes"][key]
    return {"id": note_id, "title": note["title"], "content": note["content"]}

def delete_note(note_id: int) -> bool:
    data = _load()
    key = str(note_id)
    if key not in data["notes"]:
        return False
        
    del data["notes"][key]
    data["links"] = [link for link in data["links"] if link["src"] != note_id and link["dst"] != note_id]
    _save(data)
    return True

def link(src: int, dst: int, kind: str = "relevance") -> None:
    if src == dst:
        raise ValueError("Source and destination cannot be the same")
    if kind not in VALID_KINDS:
        raise ValueError(f"Invalid kind '{kind}'")
        
    data = _load()
    if str(src) not in data["notes"] or str(dst) not in data["notes"]:
        raise KeyError("Source or destination note does not exist")
        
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

def get_links(note_id: int) -> list:
    data = _load()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note with id {note_id} not found")
        
    result = []
    for l in data["links"]:
        if l["src"] == note_id:
            result.append({"to": l["dst"], "kind": l["kind"]})
            
    result.sort(key=lambda x: x["to"])
    return result

def related(note_id: int, kind: str = None) -> list:
    data = _load()
    if str(note_id) not in data["notes"]:
        raise KeyError(f"Note with id {note_id} not found")
        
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
    data = _load()
    if str(start) not in data["notes"] or str(end) not in data["notes"]:
        raise KeyError("Start or end note does not exist")
        
    if start == end:
        return [start]
        
    graph = {}
    for l in data["links"]:
        src, dst = l["src"], l["dst"]
        if src not in graph:
            graph[src] = []
        if dst not in graph:
            graph[dst] = []
        graph[src].append(dst)
        graph[dst].append(src)
        
    visited = {start}
    queue = deque([(start, [start])])
    
    while queue:
        current, path = queue.popleft()
        for neighbor in graph.get(current, []):
            if neighbor == end:
                return path + [neighbor]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
                
    return []

def search(keyword: str) -> list:
    data = _load()
    keyword_lower = keyword.lower()
    result = []
    for key, note in data["notes"].items():
        if keyword_lower in note["title"].lower() or keyword_lower in note["content"].lower():
            result.append(int(key))
    return sorted(result)

def main():
    print("Notebook Linker CLI")
    print("Commands:")
    print("  add <title> [content] : Add a new note")
    print("  get <id>              : Get note details")
    print("  delete <id>           : Delete a note")
    print("  link <src> <dst> [kind]: Create a link (kind: relevance, dependency, association)")
    print("  unlink <src> <dst>    : Remove a link")
    print("  links <id>            : Get outgoing links from a note")
    print("  related <id> [kind]   : Get related notes (bidirectional)")
    print("  path <start> <end>    : Find shortest path between two notes")
    print("  search <keyword>      : Search notes by keyword")
    print("  exit                  : Exit the program")
    
    while True:
        try:
            line = input("\n> ").strip()
            if not line:
                continue
                
            parts = line.split(maxsplit=1)
            cmd = parts[0].lower()
            args = parts[1].split() if len(parts) > 1 else []
            
            if cmd == "exit" or cmd == "quit":
                break
            elif cmd == "add" and len(args) >= 1:
                title = args[0]
                content = " ".join(args[1:]) if len(args) > 1 else ""
                try:
                    note_id = add_note(title, content)
                    print(f"Note added with id: {note_id}")
                except ValueError as e:
                    print(f"Error: {e}")
            elif cmd == "get" and len(args) == 1:
                try:
                    note_id = int(args[0])
                    note = get_note(note_id)
                    print(json.dumps(note, indent=2, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
            elif cmd == "delete" and len(args) == 1:
                try:
                    note_id = int(args[0])
                    success = delete_note(note_id)
                    print("Note deleted" if success else "Note not found")
                except ValueError:
                    print("Error: Invalid id")
            elif cmd == "link" and len(args) >= 2:
                try:
                    src = int(args[0])
                    dst = int(args[1])
                    kind = args[2] if len(args) > 2 else "relevance"
                    link(src, dst, kind)
                    print(f"Link created: {src} -> {dst} ({kind})")
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
            elif cmd == "unlink" and len(args) == 2:
                try:
                    src = int(args[0])
                    dst = int(args[1])
                    success = unlink(src, dst)
                    print("Link removed" if success else "Link not found")
                except ValueError:
                    print("Error: Invalid ids")
            elif cmd == "links" and len(args) == 1:
                try:
                    note_id = int(args[0])
                    links = get_links(note_id)
                    print(json.dumps(links, indent=2, ensure_ascii=False))
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
            elif cmd == "related" and len(args) >= 1:
                try:
                    note_id = int(args[0])
                    kind = args[1] if len(args) > 1 else None
                    rel_ids = related(note_id, kind)
                    print(rel_ids)
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
            elif cmd == "path" and len(args) == 2:
                try:
                    start = int(args[0])
                    end = int(args[1])
                    path = find_path(start, end)
                    print(path)
                except (ValueError, KeyError) as e:
                    print(f"Error: {e}")
            elif cmd == "search" and len(args) == 1:
                keyword = args[0]
                results = search(keyword)
                print(results)
            else:
                print("Unknown command or invalid arguments. Type 'help' for usage.")
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Unexpected error: {e}")

if __name__ == "__main__":
    main()
