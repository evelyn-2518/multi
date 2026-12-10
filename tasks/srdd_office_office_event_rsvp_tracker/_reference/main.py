import datetime
import json
import os
import sys

DATA_FILE = "events.json"
RESPONSES = {"yes", "no", "maybe"}


def _load():
    if not os.path.exists(DATA_FILE):
        return {"next_id": 1, "events": {}}
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def _save(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False)


def _date(text):
    try:
        if len(text) != 10:
            raise ValueError
        return datetime.date.fromisoformat(text)
    except (TypeError, ValueError):
        raise ValueError(f"invalid date: {text!r}")


def _email(text):
    e = text.strip().lower()
    local, sep, domain = e.partition("@")
    if not sep or not local or not domain or "@" in domain:
        raise ValueError(f"invalid email: {text!r}")
    return e


def _event(db, event_id):
    ev = db["events"].get(str(event_id))
    if ev is None:
        raise KeyError(event_id)
    return ev


def create_event(name, date):
    name = name.strip()
    if not name:
        raise ValueError("empty name")
    _date(date)
    db = _load()
    eid = db["next_id"]
    db["events"][str(eid)] = {"name": name, "date": date, "guests": {}}
    db["next_id"] = eid + 1
    _save(db)
    return eid


def invite(event_id, email):
    db = _load()
    ev = _event(db, event_id)
    e = _email(email)
    if e in ev["guests"]:
        return False
    ev["guests"][e] = "pending"
    _save(db)
    return True


def respond(event_id, email, response):
    db = _load()
    ev = _event(db, event_id)
    e = email.strip().lower()
    r = str(response).strip().lower()
    if r not in RESPONSES or e not in ev["guests"]:
        raise ValueError("invalid response or guest not invited")
    ev["guests"][e] = r
    _save(db)


def remove_guest(event_id, email):
    db = _load()
    ev = _event(db, event_id)
    e = email.strip().lower()
    if e not in ev["guests"]:
        return False
    del ev["guests"][e]
    _save(db)
    return True


def get_guests(event_id):
    ev = _event(_load(), event_id)
    return [{"email": e, "status": s} for e, s in sorted(ev["guests"].items())]


def pending_reminders(event_id):
    ev = _event(_load(), event_id)
    return sorted(e for e, s in ev["guests"].items() if s in ("pending", "maybe"))


def attendance_report(event_id):
    ev = _event(_load(), event_id)
    statuses = list(ev["guests"].values())
    rep = {"invited": len(statuses)}
    for s in ("yes", "no", "maybe", "pending"):
        rep[s] = statuses.count(s)
    responded = rep["yes"] + rep["no"] + rep["maybe"]
    rep["response_rate"] = responded / rep["invited"] if rep["invited"] else 0.0
    return rep


def upcoming_events(today):
    t = _date(today)
    db = _load()
    out = [{"id": int(i), "name": ev["name"], "date": ev["date"]}
           for i, ev in db["events"].items() if _date(ev["date"]) >= t]
    return sorted(out, key=lambda x: (x["date"], x["id"]))


def main(argv):
    if len(argv) != 2 or argv[0] != "report":
        print("usage: python main.py report <event_id>", file=sys.stderr)
        return 2
    try:
        rep = attendance_report(int(argv[1]))
    except (KeyError, ValueError) as e:
        print(f"Error: event not found or invalid id ({e})", file=sys.stderr)
        return 1
    print(json.dumps(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
