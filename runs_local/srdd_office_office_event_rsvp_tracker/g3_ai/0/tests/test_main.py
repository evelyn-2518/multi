import json
import pytest
from datetime import datetime

def load_json(filename):
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_json(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

def setup_module(module):
    save_json('events.json', [])
    save_json('attendees.json', [])

def teardown_module(module):
    save_json('events.json', [])
    save_json('attendees.json', [])

def test_create_event():
    assert create_event("Meeting", "2023-10-01") == 1
    assert create_event("Party", "2023-10-02") == 2
    with pytest.raises(ValueError):
        create_event("", "2023-10-03")
    with pytest.raises(ValueError):
        create_event("Event", "2022-10-03")

def test_invite():
    create_event("Event", "2023-10-01")
    assert invite(1, "alice@example.com") == True
    assert invite(1, "alice@example.com") == False
    with pytest.raises(KeyError):
        invite(2, "bob@example.com")
    with pytest.raises(ValueError):
        invite(1, "invalid_email@.com")

def test_respond():
    create_event("Event", "2023-10-01")
    invite(1, "alice@example.com")
    assert respond(1, "alice@example.com", "yes") is None
    assert respond(1, "alice@example.com", "no") is None
    assert respond(1, "alice@example.com", "maybe") is None
    with pytest.raises(KeyError):
        respond(2, "alice@example.com", "yes")
    with pytest.raises(ValueError):
        respond(1, "bob@example.com", "invalid")
    with pytest.raises(ValueError):
        respond(1, "alice@example.com", "invalid_response")

def test_remove_guest():
    create_event("Event", "2023-10-01")
    invite(1, "alice@example.com")
    assert remove_guest(1, "alice@example.com") == True
    assert remove_guest(1, "alice@example.com") == False
    with pytest.raises(KeyError):
        remove_guest(2, "alice@example.com")

def test_get_guests():
    create_event("Event", "2023-10-01")
    invite(1, "alice@example.com")
    invite(1, "bob@example.com")
    assert get_guests(1) == [{'email': 'alice@example.com', 'status': 'pending'}, {'email': 'bob@example.com', 'status': 'pending'}]
    with pytest.raises(KeyError):
        get_guests(2)

def test_pending_reminders():
    create_event("Event", "2023-10-01")
    invite(1, "alice@example.com")
    invite(1, "bob@example.com")
    assert pending_reminders(1) == ['alice@example.com', 'bob@example.com']
    respond(1, "alice@example.com", "yes")
    assert pending_reminders(1) == ['bob@example.com']
    with pytest.raises(KeyError):
        pending_reminders(2)

def test_attendance_report():
    create_event("Event", "2023-10-01")
    invite(1, "alice@example.com")
    invite(1, "bob@example.com")
    respond(1, "alice@example.com", "yes")
    respond(1, "bob@example.com", "no")
    assert attendance_report(1) == {
        'invited': 2,
        'yes': 1,
        'no': 1,
        'maybe': 0,
        'pending': 0,
        'response_rate': 0.5
    }
    with pytest.raises(KeyError):
        attendance_report(2)

def test_upcoming_events():
    create_event("Event1", "2023-10-01")
    create_event("Event2", "2023-10-02")
    create_event("Event3", "2023-10-03")
    assert upcoming_events("2023-10-01") == [{'id': 1, 'name': 'Event1', 'date': '2023-10-01'}, {'id': 2, 'name': 'Event2', 'date': '2023-10-02'}, {'id': 3, 'name': 'Event3', 'date': '2023-10-03'}]
    assert upcoming_events("2023-10-02") == [{'id': 2, 'name': 'Event2', 'date': '2023-10-02'}, {'id': 3, 'name': 'Event3', 'date': '2023-10-03'}]
    assert upcoming_events("2023-10-03") == [{'id': 3, 'name': 'Event3', 'date': '2023-10-03'}]
    with pytest.raises(ValueError):
        upcoming_events("2022-10-03")
