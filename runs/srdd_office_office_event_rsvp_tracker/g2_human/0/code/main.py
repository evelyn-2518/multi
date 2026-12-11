import json
import os
import sys
from datetime import datetime

DATA_FILE = "events.json"

def _load_data():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return []
    except (json.JSONDecodeError, Exception):
        return []

def _save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def _validate_email(email):
    if not isinstance(email, str):
        raise ValueError("Invalid email")
    cleaned = email.strip().lower()
    if cleaned.count('@') != 1:
        raise ValueError("Invalid email")
    local, domain = cleaned.split('@')
    if not local or not domain:
        raise ValueError("Invalid email")
    return cleaned

def _validate_date(date_str):
    if not isinstance(date_str, str):
        raise ValueError("Invalid date")
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date")

def _get_event(data, event_id):
    for event in data:
        if event.get('id') == event_id:
            return event
    raise KeyError(f"Event {event_id} not found")

def create_event(name: str, date: str) -> int:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Name cannot be empty")
    _validate_date(date)
    
    data = _load_data()
    new_id = max((e['id'] for e in data), default=0) + 1
    new_event = {
        "id": new_id,
        "name": name,
        "date": date,
        "guests": []
    }
    data.append(new_event)
    _save_data(data)
    return new_id

def invite(event_id: int, email: str) -> bool:
    data = _load_data()
    event = _get_event(data, event_id)
    clean_email = _validate_email(email)
    
    for guest in event['guests']:
        if guest['email'] == clean_email:
            return False
            
    event['guests'].append({
        "email": clean_email,
        "status": "pending"
    })
    _save_data(data)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    data = _load_data()
    event = _get_event(data, event_id)
    clean_email = _validate_email(email)
    
    if not isinstance(response, str):
        raise ValueError("Invalid response")
    clean_response = response.strip().lower()
    
    if clean_response not in ["yes", "no", "maybe"]:
        raise ValueError("Invalid response")
        
    for guest in event['guests']:
        if guest['email'] == clean_email:
            guest['status'] = clean_response
            _save_data(data)
            return
            
    raise ValueError("Guest not found in invite list")

def remove_guest(event_id: int, email: str) -> bool:
    data = _load_data()
    event = _get_event(data, event_id)
    clean_email = _validate_email(email)
    
    for i, guest in enumerate(event['guests']):
        if guest['email'] == clean_email:
            event['guests'].pop(i)
            _save_data(data)
            return True
            
    return False

def get_guests(event_id: int) -> list[dict]:
    data = _load_data()
    event = _get_event(data, event_id)
    guests = sorted(event['guests'], key=lambda x: x['email'])
    return [{"email": g["email"], "status": g["status"]} for g in guests]

def pending_reminders(event_id: int) -> list[str]:
    data = _load_data()
    event = _get_event(data, event_id)
    emails = [g['email'] for g in event['guests'] if g['status'] in ["pending", "maybe"]]
    return sorted(emails)

def attendance_report(event_id: int) -> dict:
    data = _load_data()
    event = _get_event(data, event_id)
    guests = event['guests']
    invited = len(guests)
    
    counts = {"yes": 0, "no": 0, "maybe": 0, "pending": 0}
    for g in guests:
        if g['status'] in counts:
            counts[g['status']] += 1
            
    responded = counts["yes"] + counts["no"] + counts["maybe"]
    rate = (responded / invited) if invited > 0 else 0.0
    
    return {
        "invited": invited,
        "yes": counts["yes"],
        "no": counts["no"],
        "maybe": counts["maybe"],
        "pending": counts["pending"],
        "response_rate": rate
    }

def upcoming_events(today: str) -> list[dict]:
    _validate_date(today)
    data = _load_data()
    
    results = []
    for event in data:
        if event['date'] >= today:
            results.append({
                "id": event['id'],
                "name": event['name'],
                "date": event['date']
            })
            
    results.sort(key=lambda x: (x['date'], x['id']))
    return results

def main():
    if len(sys.argv) != 3 or sys.argv[1] != "report":
        print("Usage: python main.py report <event_id>", file=sys.stderr)
        sys.exit(1)
        
    try:
        event_id = int(sys.argv[2])
    except ValueError:
        print("Invalid event_id, must be an integer", file=sys.stderr)
        sys.exit(1)
        
    try:
        report = attendance_report(event_id)
        print(json.dumps(report))
        sys.exit(0)
    except KeyError:
        print(f"Error: Event {event_id} not found", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
