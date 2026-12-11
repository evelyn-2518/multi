import json
import sys
import os
import argparse
import re
from datetime import datetime

DATA_FILE = "events.json"

def _load_events():
    if not os.path.exists(DATA_FILE):
        return []
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def _save_events(events):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(events, f, indent=2)

def _normalize_email(email):
    if not isinstance(email, str):
        raise ValueError("Invalid email")
    e = email.strip().lower()
    if e.count('@') != 1:
        raise ValueError("Invalid email")
    local, domain = e.split('@')
    if not local or not domain:
        raise ValueError("Invalid email")
    return e

def _validate_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date")

def _find_event(events, event_id):
    for e in events:
        if e["id"] == event_id:
            return e
    raise KeyError(f"Event {event_id} not found")

def create_event(name: str, date: str) -> int:
    name = name.strip()
    if not name:
        raise ValueError("Name cannot be empty")
    _validate_date(date)
    
    events = _load_events()
    max_id = max((e["id"] for e in events), default=0)
    new_id = max_id + 1
    
    new_event = {
        "id": new_id,
        "name": name,
        "date": date,
        "guests": {}
    }
    events.append(new_event)
    _save_events(events)
    return new_id

def invite(event_id: int, email: str) -> bool:
    email = _normalize_email(email)
    events = _load_events()
    event = _find_event(events, event_id)
    
    if email in event["guests"]:
        return False
    
    event["guests"][email] = "pending"
    _save_events(events)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    email = _normalize_email(email)
    response = response.strip().lower()
    valid_responses = {"yes", "no", "maybe"}
    if response not in valid_responses:
        raise ValueError(f"Invalid response: {response}")
        
    events = _load_events()
    event = _find_event(events, event_id)
    
    if email not in event["guests"]:
        raise ValueError(f"Guest {email} not in invitation list")
        
    event["guests"][email] = response
    _save_events(events)

def remove_guest(event_id: int, email: str) -> bool:
    email = _normalize_email(email)
    events = _load_events()
    event = _find_event(events, event_id)
    
    if email in event["guests"]:
        del event["guests"][email]
        _save_events(events)
        return True
    return False

def get_guests(event_id: int) -> list[dict]:
    events = _load_events()
    event = _find_event(events, event_id)
    
    guests = [{"email": e, "status": s} for e, s in event["guests"].items()]
    guests.sort(key=lambda x: x["email"])
    return guests

def pending_reminders(event_id: int) -> list[str]:
    events = _load_events()
    event = _find_event(events, event_id)
    
    reminders = [e for e, s in event["guests"].items() if s in ("pending", "maybe")]
    reminders.sort()
    return reminders

def attendance_report(event_id: int) -> dict:
    events = _load_events()
    event = _find_event(events, event_id)
    
    guests = event["guests"]
    invited = len(guests)
    yes = sum(1 for s in guests.values() if s == "yes")
    no = sum(1 for s in guests.values() if s == "no")
    maybe = sum(1 for s in guests.values() if s == "maybe")
    pending = sum(1 for s in guests.values() if s == "pending")
    
    if invited == 0:
        response_rate = 0.0
    else:
        response_rate = (yes + no + maybe) / invited
        
    return {
        "invited": invited,
        "yes": yes,
        "no": no,
        "maybe": maybe,
        "pending": pending,
        "response_rate": response_rate
    }

def upcoming_events(today: str) -> list[dict]:
    _validate_date(today)
    events = _load_events()
    
    upcoming = [e for e in events if e["date"] >= today]
    upcoming.sort(key=lambda x: (x["date"], x["id"]))
    
    return [{"id": e["id"], "name": e["name"], "date": e["date"]} for e in upcoming]

def _cli():
    parser = argparse.ArgumentParser(description="Office Event RSVP Tracker")
    subparsers = parser.add_subparsers(dest="command")
    
    report_parser = subparsers.add_parser("report")
    report_parser.add_argument("event_id", type=int)
    
    args = parser.parse_args()
    
    if args.command == "report":
        try:
            report = attendance_report(args.event_id)
            print(json.dumps(report))
            sys.exit(0)
        except KeyError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)

if __name__ == "__main__":
    _cli()
