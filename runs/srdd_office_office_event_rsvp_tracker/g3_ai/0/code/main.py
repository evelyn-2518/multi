import json
import os
import sys
from datetime import datetime

DATA_FILE = "events.json"

def _load_events():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return []

def _save_events(events):
    with open(DATA_FILE, 'w') as f:
        json.dump(events, f, indent=2)

def _validate_date(date_str):
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"Invalid date format: {date_str}")

def _validate_email(email):
    normalized = email.strip().lower()
    if normalized.count('@') != 1:
        raise ValueError("Invalid email address")
    local, domain = normalized.split('@')
    if not local or not domain:
        raise ValueError("Invalid email address")
    return normalized

def create_event(name: str, date: str) -> int:
    if not name or not name.strip():
        raise ValueError("Event name cannot be empty")
    _validate_date(date)
    
    events = _load_events()
    if not events:
        new_id = 1
    else:
        new_id = max(event['id'] for event in events) + 1
        
    events.append({
        "id": new_id,
        "name": name.strip(),
        "date": date,
        "guests": []
    })
    _save_events(events)
    return new_id

def invite(event_id: int, email: str) -> bool:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    normalized_email = _validate_email(email)
    
    guest = next((g for g in event['guests'] if g['email'] == normalized_email), None)
    if guest is not None:
        return False
        
    event['guests'].append({
        "email": normalized_email,
        "status": "pending"
    })
    _save_events(events)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    normalized_email = _validate_email(email)
    status = response.strip().lower()
    
    if status not in ["yes", "no", "maybe"]:
        raise ValueError("Invalid response status")
        
    guest = next((g for g in event['guests'] if g['email'] == normalized_email), None)
    if guest is None:
        raise ValueError("Guest not in invitation list")
        
    guest['status'] = status
    _save_events(events)

def remove_guest(event_id: int, email: str) -> bool:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    normalized_email = _validate_email(email)
    
    guest = next((g for g in event['guests'] if g['email'] == normalized_email), None)
    if guest is None:
        return False
        
    event['guests'].remove(guest)
    _save_events(events)
    return True

def get_guests(event_id: int) -> list[dict]:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    guests = event['guests']
    return sorted([{"email": g['email'], "status": g['status']} for g in guests], key=lambda x: x['email'])

def pending_reminders(event_id: int) -> list[str]:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    guests = event['guests']
    reminders = [g['email'] for g in guests if g['status'] in ["pending", "maybe"]]
    return sorted(reminders)

def attendance_report(event_id: int) -> dict:
    events = _load_events()
    event = next((e for e in events if e['id'] == event_id), None)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    guests = event['guests']
    invited = len(guests)
    yes = sum(1 for g in guests if g['status'] == 'yes')
    no = sum(1 for g in guests if g['status'] == 'no')
    maybe = sum(1 for g in guests if g['status'] == 'maybe')
    pending = sum(1 for g in guests if g['status'] == 'pending')
    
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
    
    results = []
    for e in events:
        if e['date'] >= today:
            results.append({
                "id": e['id'],
                "name": e['name'],
                "date": e['date']
            })
            
    results.sort(key=lambda x: (x['date'], x['id']))
    return results

def _main():
    if len(sys.argv) != 3 or sys.argv[1] != "report":
        print("Error: Usage: python main.py report <event_id>", file=sys.stderr)
        sys.exit(1)
        
    try:
        event_id = int(sys.argv[2])
    except ValueError:
        print("Error: Invalid event_id. Must be an integer.", file=sys.stderr)
        sys.exit(1)
        
    try:
        report = attendance_report(event_id)
        print(json.dumps(report, indent=2))
        sys.exit(0)
    except KeyError as e:
        print(f"Error: Event with id {event_id} not found.", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    _main()
