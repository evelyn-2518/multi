import json
import sys
import re
from datetime import datetime

DATA_FILE = 'events.json'
VALID_RESPONSES = ["yes", "no", "maybe"]

def _load():
    if not __import__('os').path.exists(DATA_FILE):
        return {"events": [], "next_id": 1}
    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {"events": [], "next_id": 1}

def _save(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f)

def _valid_email(email):
    if not isinstance(email, str):
        return False
    e = email.strip().lower()
    if e.count('@') != 1:
        return False
    parts = e.split('@')
    return len(parts) == 2 and len(parts[0]) > 0 and len(parts[1]) > 0

def _normalize_email(email):
    return email.strip().lower()

def _get_event(data, event_id):
    for ev in data['events']:
        if ev['id'] == event_id:
            return ev
    return None

def create_event(name: str, date: str) -> int:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Invalid name")
    if not isinstance(date, str):
        raise ValueError("Invalid date")
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format")

    data = _load()
    event = {
        "id": data['next_id'],
        "name": name.strip(),
        "date": date,
        "guests": []
    }
    data['events'].append(event)
    data['next_id'] += 1
    _save(data)
    return event['id']

def invite(event_id: int, email: str) -> bool:
    if not _valid_email(email):
        raise ValueError("Invalid email")
    norm_email = _normalize_email(email)
    
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
    
    for g in event['guests']:
        if g['email'] == norm_email:
            return False
            
    event['guests'].append({"email": norm_email, "status": "pending"})
    _save(data)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    if not isinstance(response, str) or response.lower() not in VALID_RESPONSES:
        raise ValueError("Invalid response")
    if not _valid_email(email):
        raise ValueError("Invalid email")
    norm_email = _normalize_email(email)
    norm_response = response.lower()
    
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    for g in event['guests']:
        if g['email'] == norm_email:
            g['status'] = norm_response
            _save(data)
            return
            
    raise ValueError("Guest not in list")

def remove_guest(event_id: int, email: str) -> bool:
    if not _valid_email(email):
        raise ValueError("Invalid email")
    norm_email = _normalize_email(email)
    
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    for i, g in enumerate(event['guests']):
        if g['email'] == norm_email:
            event['guests'].pop(i)
            _save(data)
            return True
            
    return False

def get_guests(event_id: int) -> list[dict]:
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    return sorted(event['guests'], key=lambda x: x['email'])

def pending_reminders(event_id: int) -> list[str]:
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    reminders = [g['email'] for g in event['guests'] if g['status'] in ['pending', 'maybe']]
    return sorted(reminders)

def attendance_report(event_id: int) -> dict:
    data = _load()
    event = _get_event(data, event_id)
    if event is None:
        raise KeyError(f"Event {event_id} not found")
        
    guests = event['guests']
    invited = len(guests)
    yes = sum(1 for g in guests if g['status'] == 'yes')
    no = sum(1 for g in guests if g['status'] == 'no')
    maybe = sum(1 for g in guests if g['status'] == 'maybe')
    pending = sum(1 for g in guests if g['status'] == 'pending')
    
    if invited == 0:
        rate = 0.0
    else:
        rate = (yes + no + maybe) / invited
        
    return {
        "invited": invited,
        "yes": yes,
        "no": no,
        "maybe": maybe,
        "pending": pending,
        "response_rate": rate
    }

def upcoming_events(today: str) -> list[dict]:
    if not isinstance(today, str):
        raise ValueError("Invalid today")
    try:
        today_date = datetime.strptime(today, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format")
        
    data = _load()
    results = []
    for ev in data['events']:
        try:
            ev_date = datetime.strptime(ev['date'], "%Y-%m-%d")
        except ValueError:
            continue
        if ev_date >= today_date:
            results.append({"id": ev['id'], "name": ev['name'], "date": ev['date']})
            
    results.sort(key=lambda x: (x['date'], x['id']))
    return results

def main():
    if len(sys.argv) < 3 or sys.argv[1] != 'report':
        sys.stderr.write("Usage: python main.py report <event_id>\n")
        sys.exit(1)
        
    try:
        event_id = int(sys.argv[2])
    except ValueError:
        sys.stderr.write("Invalid event_id\n")
        sys.exit(1)
        
    try:
        report = attendance_report(event_id)
        print(json.dumps(report))
        sys.exit(0)
    except KeyError as e:
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)
    except Exception as e:
        sys.stderr.write(str(e) + "\n")
        sys.exit(1)

if __name__ == '__main__':
    main()
