import pytest
import main
import os
import json

@pytest.fixture(autouse=True)
def cleanup(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    yield
    if os.path.exists("events.json"):
        os.remove("events.json")

def test_create_event():
    eid = main.create_event("Test Event", "2023-10-01")
    assert eid == 1
    eid2 = main.create_event("Test Event 2", "2023-10-02")
    assert eid2 == 2

def test_create_event_invalid_date():
    with pytest.raises(ValueError):
        main.create_event("Test", "2023-13-01")

def test_invite():
    eid = main.create_event("Test", "2023-10-01")
    assert main.invite(eid, "user@example.com") == True
    assert main.invite(eid, "user@example.com") == False
    assert main.invite(eid, "USER@EXAMPLE.COM") == False

def test_invite_invalid_email():
    eid = main.create_event("Test", "2023-10-01")
    with pytest.raises(ValueError):
        main.invite(eid, "invalid-email")
    with pytest.raises(ValueError):
        main.invite(eid, "@example.com")
    with pytest.raises(ValueError):
        main.invite(eid, "user@")

def test_respond():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "user@example.com")
    main.respond(eid, "user@example.com", "yes")
    main.respond(eid, "user@example.com", "no")
    guests = main.get_guests(eid)
    assert guests[0]["status"] == "no"

def test_respond_invalid():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "user@example.com")
    with pytest.raises(ValueError):
        main.respond(eid, "user@example.com", "invalid")
    with pytest.raises(ValueError):
        main.respond(eid, "unknown@example.com", "yes")

def test_remove_guest():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "user@example.com")
    assert main.remove_guest(eid, "user@example.com") == True
    assert main.remove_guest(eid, "user@example.com") == False

def test_get_guests():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "b@example.com")
    main.invite(eid, "a@example.com")
    guests = main.get_guests(eid)
    assert guests[0]["email"] == "a@example.com"
    assert guests[1]["email"] == "b@example.com"

def test_pending_reminders():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@example.com")
    main.invite(eid, "b@example.com")
    main.invite(eid, "c@example.com")
    main.respond(eid, "a@example.com", "yes")
    main.respond(eid, "b@example.com", "maybe")
    reminders = main.pending_reminders(eid)
    assert "a@example.com" not in reminders
    assert "b@example.com" in reminders
    assert "c@example.com" in reminders

def test_attendance_report():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@example.com")
    main.invite(eid, "b@example.com")
    main.invite(eid, "c@example.com")
    main.respond(eid, "a@example.com", "yes")
    main.respond(eid, "b@example.com", "no")
    report = main.attendance_report(eid)
    assert report["invited"] == 3
    assert report["yes"] == 1
    assert report["no"] == 1
    assert report["maybe"] == 0
    assert report["pending"] == 1
    assert report["response_rate"] == pytest.approx(2/3)

def test_upcoming_events():
    main.create_event("Event1", "2023-10-01")
    main.create_event("Event2", "2023-10-05")
    main.create_event("Event3", "2023-09-30")
    upcoming = main.upcoming_events("2023-10-01")
    assert len(upcoming) == 2
    assert upcoming[0]["name"] == "Event1"
    assert upcoming[1]["name"] == "Event2"

def test_key_error():
    with pytest.raises(KeyError):
        main.get_guests(999)
    with pytest.raises(KeyError):
        main.attendance_report(999)
