import os
import sys
import json
import pytest
from unittest.mock import patch
import main

@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    yield

def test_create_event_valid():
    eid = main.create_event("Test Event", "2023-10-01")
    assert eid == 1
    assert os.path.exists("events.json")

def test_create_event_invalid_date():
    with pytest.raises(ValueError):
        main.create_event("Test Event", "2023-13-01")

def test_invite_and_respond():
    eid = main.create_event("E1", "2023-10-01")
    assert main.invite(eid, "User@Example.COM ") is True
    assert main.invite(eid, "user@example.com") is False
    
    main.respond(eid, "user@example.com", "YES")
    guests = main.get_guests(eid)
    assert len(guests) == 1
    assert guests[0]["email"] == "user@example.com"
    assert guests[0]["status"] == "yes"

def test_invalid_email():
    eid = main.create_event("E1", "2023-10-01")
    with pytest.raises(ValueError):
        main.invite(eid, "invalid-email")

def test_nonexistent_event():
    with pytest.raises(KeyError):
        main.get_guests(999)

def test_response_rate():
    eid = main.create_event("E1", "2023-10-01")
    assert main.attendance_report(eid)["response_rate"] == 0.0
    
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.respond(eid, "a@b.com", "yes")
    
    report = main.attendance_report(eid)
    assert report["response_rate"] == 0.5

def test_pending_reminders():
    eid = main.create_event("E1", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.respond(eid, "a@b.com", "maybe")
    
    reminders = main.pending_reminders(eid)
    assert reminders == ["a@b.com", "c@d.com"]

def test_upcoming_events():
    main.create_event("E1", "2023-10-01")
    main.create_event("E2", "2023-09-01")
    
    events = main.upcoming_events("2023-09-30")
    assert len(events) == 1
    assert events[0]["id"] == 1

def test_cli_success():
    eid = main.create_event("E1", "2023-10-01")
    with patch.object(sys, 'argv', ['main.py', 'report', str(eid)]):
        with pytest.raises(SystemExit) as e:
            main._main()
        assert e.value.code == 0

def test_cli_failure():
    with patch.object(sys, 'argv', ['main.py', 'report', '999']):
        with pytest.raises(SystemExit) as e:
            main._main()
        assert e.value.code != 0
