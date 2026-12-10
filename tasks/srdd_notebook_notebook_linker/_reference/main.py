import json
import os
from collections import deque

DATA_FILE = "notes.json"
KINDS = {"relevance", "dependency", "association"}


def _load():
    if not os.path.exists(DATA_FILE):
        return {"next_id": 1, "notes": {}, "links": []}
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def _save(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False)


def _require(db, *ids):
    for i in ids:
        if str(i) not in db["notes"]:
            raise KeyError(i)


def add_note(title, content=""):
    db = _load()
    t = title.strip()
    if not t or any(n["title"].lower() == t.lower() for n in db["notes"].values()):
        raise ValueError("empty or duplicate title")
    nid = db["next_id"]
    db["notes"][str(nid)] = {"title": t, "content": content}
    db["next_id"] = nid + 1
    _save(db)
    return nid


def get_note(note_id):
    db = _load()
    _require(db, note_id)
    n = db["notes"][str(note_id)]
    return {"id": note_id, "title": n["title"], "content": n["content"]}


def delete_note(note_id):
    db = _load()
    if str(note_id) not in db["notes"]:
        return False
    del db["notes"][str(note_id)]
    db["links"] = [l for l in db["links"] if note_id not in (l["src"], l["dst"])]
    _save(db)
    return True


def link(src, dst, kind="relevance"):
    db = _load()
    _require(db, src, dst)
    if src == dst or kind not in KINDS:
        raise ValueError("invalid link")
    db["links"] = [l for l in db["links"] if not (l["src"] == src and l["dst"] == dst)]
    db["links"].append({"src": src, "dst": dst, "kind": kind})
    _save(db)


def unlink(src, dst):
    db = _load()
    before = len(db["links"])
    db["links"] = [l for l in db["links"] if not (l["src"] == src and l["dst"] == dst)]
    if len(db["links"]) == before:
        return False
    _save(db)
    return True


def get_links(note_id):
    db = _load()
    _require(db, note_id)
    out = [{"to": l["dst"], "kind": l["kind"]} for l in db["links"] if l["src"] == note_id]
    return sorted(out, key=lambda x: x["to"])


def _neighbors(db, note_id, kind=None):
    res = set()
    for l in db["links"]:
        if kind is not None and l["kind"] != kind:
            continue
        if l["src"] == note_id:
            res.add(l["dst"])
        elif l["dst"] == note_id:
            res.add(l["src"])
    return res


def related(note_id, kind=None):
    db = _load()
    _require(db, note_id)
    return sorted(_neighbors(db, note_id, kind))


def find_path(start, end):
    db = _load()
    _require(db, start, end)
    if start == end:
        return [start]
    prev = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        for nb in sorted(_neighbors(db, cur)):
            if nb not in prev:
                prev[nb] = cur
                if nb == end:
                    path = [end]
                    while prev[path[-1]] is not None:
                        path.append(prev[path[-1]])
                    return path[::-1]
                q.append(nb)
    return []


def search(keyword):
    db = _load()
    k = keyword.lower()
    return sorted(int(i) for i, n in db["notes"].items()
                  if k in n["title"].lower() or k in n["content"].lower())
