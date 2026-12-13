import json
import sys
import os
import datetime

DATA_FILE = "events.json"

def load_data():
    if not os.path.exists(DATA_FILE):
        return {"events": []}
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"events": []}

def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)

def normalize_email(email):
    if not isinstance(email, str):
        raise ValueError("Email must be a string")
    e = email.strip().lower()
    if e.count('@') != 1:
        raise ValueError("Invalid email")
    local, domain = e.split('@')
    if not local or not domain:
        raise ValueError("Invalid email")
    return e

def validate_date(date):
    if not isinstance(date, str):
        raise ValueError("Date must be a string")
    try:
        datetime.datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format")

def get_event(data, event_id):
    for event in data["events"]:
        if event["id"] == event_id:
            return event
    raise KeyError(f"Event {event_id} not found")

def create_event(name: str, date: str) -> int:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Name cannot be empty")
    validate_date(date)
    
    data = load_data()
    max_id = 0
    for event in data["events"]:
        if event["id"] > max_id:
            max_id = event["id"]
    
    new_id = max_id + 1
    data["events"].append({
        "id": new_id,
        "name": name.strip(),
        "date": date,
        "guests": []
    })
    save_data(data)
    return new_id

def invite(event_id: int, email: str) -> bool:
    norm_email = normalize_email(email)
    data = load_data()
    event = get_event(data, event_id)
    
    for guest in event["guests"]:
        if guest["email"] == norm_email:
            return False
            
    event["guests"].append({"email": norm_email, "status": "pending"})
    save_data(data)
    return True

def respond(event_id: int, email: str, response: str) -> None:
    norm_email = normalize_email(email)
    if not isinstance(response, str):
        raise ValueError("Response must be a string")
    resp = response.strip().lower()
    if resp not in ["yes", "no", "maybe"]:
        raise ValueError("Invalid response")
        
    data = load_data()
    event = get_event(data, event_id)
    
    found = False
    for guest in event["guests"]:
        if guest["email"] == norm_email:
            guest["status"] = resp
            found = True
            break
            
    if not found:
        raise ValueError("Guest not in list")
        
    save_data(data)

def remove_guest(event_id: int, email: str) -> bool:
    norm_email = normalize_email(email)
    data = load_data()
    event = get_event(data, event_id)
    
    original_len = len(event["guests"])
    event["guests"] = [g for g in event["guests"] if g["email"] != norm_email]
    
    if len(event["guests"]) < original_len:
        save_data(data)
        return True
    return False

def get_guests(event_id: int) -> list[dict]:
    data = load_data()
    event = get_event(data, event_id)
    return sorted(event["guests"], key=lambda x: x["email"])

def pending_reminders(event_id: int) -> list[str]:
    data = load_data()
    event = get_event(data, event_id)
    return sorted([g["email"] for g in event["guests"] if g["status"] in ["pending", "maybe"]])

def attendance_report(event_id: int) -> dict:
    data = load_data()
    event = get_event(data, event_id)
    guests = event["guests"]
    total = len(guests)
    
    counts = {"yes": 0, "no": 0, "maybe": 0, "pending": 0}
    for g in guests:
        if g["status"] in counts:
            counts[g["status"]] += 1
            
    responded = counts["yes"] + counts["no"] + counts["maybe"]
    rate = (responded / total) if total > 0 else 0.0
    
    return {
        "invited": total,
        "yes": counts["yes"],
        "no": counts["no"],
        "maybe": counts["maybe"],
        "pending": counts["pending"],
        "response_rate": rate
    }

def upcoming_events(today: str) -> list[dict]:
    validate_date(today)
    data = load_data()
    results = []
    for event in data["events"]:
        if event["date"] >= today:
            results.append({
                "id": event["id"],
                "name": event["name"],
                "date": event["date"]
            })
    return sorted(results, key=lambda x: (x["date"], x["id"]))

def main():
    if len(sys.argv) != 3:
        print("Usage: python main.py report <event_id>", file=sys.stderr)
        sys.exit(1)
        
    cmd = sys.argv[1]
    if cmd != "report":
        print("Unknown command", file=sys.stderr)
        sys.exit(1)
        
    try:
        event_id = int(sys.argv[2])
    except ValueError:
        print("Invalid event_id", file=sys.stderr)
        sys.exit(1)
        
    try:
        report = attendance_report(event_id)
        print(json.dumps(report))
        sys.exit(0)
    except KeyError as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
