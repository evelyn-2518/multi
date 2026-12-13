import json
from datetime import datetime

def normalize_email(email: str) -> str:
    email = email.strip().lower()
    if email.count('@') != 1 or email[0] == '@' or email[-1] == '@':
        raise ValueError("Invalid email format")
    return email

def create_event(name: str, date: str) -> int:
    events = load_events()
    event_id = max(events, key=lambda e: e['id'], default=0) + 1
    if not name.strip() or not datetime.strptime(date, '%Y-%m-%d'):
        raise ValueError("Invalid name or date format")
    events.append({'id': event_id, 'name': name.strip(), 'date': date})
    save_events(events)
    return event_id

def invite(event_id: int, email: str) -> bool:
    events = load_events()
    guests = load_guests()
    email = normalize_email(email)
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    if any(g['email'] == email and g['event_id'] == event_id for g in guests):
        return False
    guests.append({'event_id': event_id, 'email': email, 'status': 'pending'})
    save_guests(guests)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    events = load_events()
    guests = load_guests()
    email = normalize_email(email)
    response = response.strip().lower()
    if response not in ['yes', 'no', 'maybe']:
        raise ValueError("Invalid response")
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    if any(g['email'] == email and g['event_id'] == event_id for g in guests):
        for g in guests:
            if g['email'] == email and g['event_id'] == event_id:
                g['status'] = response
                save_guests(guests)
                return
    raise ValueError("Guest not invited")

def remove_guest(event_id: int, email: str) -> bool:
    events = load_events()
    guests = load_guests()
    email = normalize_email(email)
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    if any(g['email'] == email and g['event_id'] == event_id for g in guests):
        guests = [g for g in guests if not (g['email'] == email and g['event_id'] == event_id)]
        save_guests(guests)
        return True
    return False

def get_guests(event_id: int) -> list[dict]:
    events = load_events()
    guests = load_guests()
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    return sorted([{'email': g['email'], 'status': g['status']} for g in guests if g['event_id'] == event_id], key=lambda g: g['email'])

def pending_reminders(event_id: int) -> list[str]:
    events = load_events()
    guests = load_guests()
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    return sorted([g['email'] for g in guests if g['event_id'] == event_id and g['status'] in ['pending', 'maybe']])

def attendance_report(event_id: int) -> dict:
    events = load_events()
    guests = load_guests()
    if event_id not in [e['id'] for e in events]:
        raise KeyError("Event not found")
    total_invited = len(guests)
    responses = {'yes': 0, 'no': 0, 'maybe': 0, 'pending': 0}
    for g in guests:
        if g['event_id'] == event_id:
            responses[g['status']] += 1
    response_rate = sum(responses.values()) / total_invited if total_invited > 0 else 0.0
    return {
        'invited': total_invited,
        'yes': responses['yes'],
        'no': responses['no'],
        'maybe': responses['maybe'],
        'pending': responses['pending'],
        'response_rate': response_rate
    }

def upcoming_events(today: str) -> list[dict]:
    events = load_events()
    if not datetime.strptime(today, '%Y-%m-%d'):
        raise ValueError("Invalid date format")
    return sorted([{'id': e['id'], 'name': e['name'], 'date': e['date']} for e in events if datetime.strptime(e['date'], '%Y-%m-%d') >= datetime.strptime(today, '%Y-%m-%d')], key=lambda e: (e['date'], e['id']))

def load_events() -> list[dict]:
    try:
        with open('events.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_events(events: list[dict]) -> None:
    with open('events.json', 'w') as f:
        json.dump(events, f, indent=2)

def load_guests() -> list[dict]:
    try:
        with open('attendees.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_guests(guests: list[dict]) -> None:
    with open('attendees.json', 'w') as f:
        json.dump(guests, f, indent=2)

if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == 'report':
        event_id = int(sys.argv[2])
        try:
            report = attendance_report(event_id)
            print(json.dumps(report, indent=2))
            sys.exit(0)
        except KeyError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print("Usage: python main.py report <event_id>", file=sys.stderr)
        sys.exit(1)
