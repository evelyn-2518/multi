import json
import os
import sys
from datetime import datetime

DATA_FILE = "events.json"

def _load_events():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, IOError):
        return []

def _save_events(events):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(events, f, indent=2, ensure_ascii=False)

def _normalize_email(email):
    return email.strip().lower()

def _is_valid_email(email):
    e = _normalize_email(email)
    if e.count('@') != 1:
        return False
    local, domain = e.split('@')
    return len(local) > 0 and len(domain) > 0

def _validate_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
        return True
    except ValueError:
        return False

def create_event(name: str, date: str) -> int:
    name = name.strip()
    if not name:
        raise ValueError("Name cannot be empty")
    if not _validate_date(date):
        raise ValueError("Invalid date format")
    
    events = _load_events()
    new_id = max([e["id"] for e in events], default=0) + 1
    new_event = {
        "id": new_id,
        "name": name,
        "date": date,
        "guests": []
    }
    events.append(new_event)
    _save_events(events)
    return new_id

def invite(event_id: int, email: str) -> bool:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
    
    if not _is_valid_email(email):
        raise ValueError("Invalid email format")
        
    norm_email = _normalize_email(email)
    guest = next((g for g in event["guests"] if g["email"] == norm_email), None)
    if guest is not None:
        return False
        
    event["guests"].append({"email": norm_email, "status": "pending"})
    _save_events(events)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    norm_email = _normalize_email(email)
    guest = next((g for g in event["guests"] if g["email"] == norm_email), None)
    if guest is None:
        raise ValueError("Guest not found in event")
        
    resp = response.strip().lower()
    if resp not in ["yes", "no", "maybe"]:
        raise ValueError("Invalid response")
        
    guest["status"] = resp
    _save_events(events)

def remove_guest(event_id: int, email: str) -> bool:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    norm_email = _normalize_email(email)
    guest = next((g for g in event["guests"] if g["email"] == norm_email), None)
    if guest is None:
        return False
        
    event["guests"].remove(guest)
    _save_events(events)
    return True

def get_guests(event_id: int) -> list[dict]:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    return sorted(event["guests"], key=lambda x: x["email"])

def pending_reminders(event_id: int) -> list[str]:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    reminders = [g["email"] for g in event["guests"] if g["status"] in ["pending", "maybe"]]
    return sorted(reminders)

def attendance_report(event_id: int) -> dict:
    events = _load_events()
    event = next((e for e in events if e["id"] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    guests = event["guests"]
    invited = len(guests)
    yes = sum(1 for g in guests if g["status"] == "yes")
    no = sum(1 for g in guests if g["status"] == "no")
    maybe = sum(1 for g in guests if g["status"] == "maybe")
    pending = sum(1 for g in guests if g["status"] == "pending")
    
    response_rate = (yes + no + maybe) / invited if invited > 0 else 0.0
    
    return {
        "invited": invited,
        "yes": yes,
        "no": no,
        "maybe": maybe,
        "pending": pending,
        "response_rate": response_rate
    }

def upcoming_events(today: str) -> list[dict]:
    if not _validate_date(today):
        raise ValueError("Invalid date format")
        
    events = _load_events()
    upcoming = [e for e in events if e["date"] >= today]
    upcoming.sort(key=lambda x: (x["date"], x["id"]))
    return [{"id": e["id"], "name": e["name"], "date": e["date"]} for e in upcoming]

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "report":
        print("Usage: python main.py report <event_id>", file=sys.stderr)
        sys.exit(1)
        
    try:
        event_id = int(sys.argv[2])
    except ValueError:
        print("Invalid event_id", file=sys.stderr)
        sys.exit(1)
        
    try:
        report = attendance_report(event_id)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        sys.exit(0)
    except KeyError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)
