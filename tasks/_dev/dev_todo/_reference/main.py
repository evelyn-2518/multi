"""參考解答：待辦清單，資料存目前工作目錄的 todo.json。"""
import json
import os
import sys

DATA_FILE = "todo.json"


def _load():
    if not os.path.exists(DATA_FILE):
        return {"next_id": 1, "tasks": []}
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("tasks", [])
    data.setdefault("next_id", max((t["id"] for t in data["tasks"]), default=0) + 1)
    return data


def _save(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_FILE)


def add_task(title: str) -> int:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title 不可為空")
    data = _load()
    tid = data["next_id"]
    data["tasks"].append({"id": tid, "title": title.strip(), "done": False})
    data["next_id"] = tid + 1
    _save(data)
    return tid


def _update(tid, fn):
    data = _load()
    for i, t in enumerate(data["tasks"]):
        if t["id"] == tid:
            fn(data["tasks"], i)
            _save(data)
            return True
    return False


def delete_task(id: int) -> bool:
    return _update(id, lambda tasks, i: tasks.pop(i))


def complete_task(id: int) -> bool:
    return _update(id, lambda tasks, i: tasks[i].update(done=True))


def list_tasks() -> list:
    return sorted((dict(t) for t in _load()["tasks"]), key=lambda t: t["id"])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("用法：main.py add|done|delete|list ...", file=sys.stderr)
        return 2
    cmd, rest = argv[0], argv[1:]
    try:
        if cmd == "add" and len(rest) == 1:
            print(add_task(rest[0]))
            return 0
        if cmd == "list" and not rest:
            for t in list_tasks():
                print(f"{t['id']}. [{'x' if t['done'] else ' '}] {t['title']}")
            return 0
        if cmd in ("done", "delete") and len(rest) == 1:
            ok = (complete_task if cmd == "done" else delete_task)(int(rest[0]))
            if not ok:
                print(f"找不到 id {rest[0]}", file=sys.stderr)
                return 1
            return 0
    except ValueError as e:
        print(f"錯誤：{e}", file=sys.stderr)
        return 1
    print("用法：main.py add|done|delete|list ...", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
