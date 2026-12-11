import os
import sys
import json
import pytest
from datetime import datetime

# Ensure main module is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import main

def setup_function(function):
    # Clean up events.json before each test to ensure isolation
    if os.path.exists('events.json'):
        os.remove('events.json')

def teardown_function(function):
    # Clean up events.json after each test
    if os.path.exists('events.json'):
        os.remove('events.json')

def test_create_event_valid():
    eid = main.create_event("Team Lunch", "2023-10-01")
    assert eid == 1
    assert os.path.exists('events.json')
    with open('events.json') as f:
        data = json.load(f)
    assert len(data) == 1
    assert data[0]['name'] == "Team Lunch"

def test_create_event_invalid():
    with pytest.raises(ValueError):
        main.create_event("   ", "2023-10-01")
    with pytest.raises(ValueError):
        main.create_event("Event", "2023-10-32") # Invalid date
    with pytest.raises(ValueError):
        main.create_event("Event", "2023/10/01") # Invalid format

def test_invite_and_get_guests():
    eid = main.create_event("Event", "2023-10-01")
    assert main.invite(eid, "  Alice@Example.COM  ") is True
    assert main.invite(eid, "alice@example.com") is False # Duplicate
    assert main.invite(eid, "Bob@Example.COM") is True
    
    guests = main.get_guests(eid)
    assert len(guests) == 2
    assert guests[0] == {"email": "alice@example.com", "status": "pending"}
    assert guests[1] == {"email": "bob@example.com", "status": "pending"}

def test_invite_errors():
    with pytest.raises(KeyError):
        main.invite(999, "a@b.com")
    with pytest.raises(ValueError):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "invalid-email")

def test_respond_and_report():
    eid = main.create_event("E", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.invite(eid, "e@f.com")
    
    main.respond(eid, "a@b.com", "YES")
    main.respond(eid, "c@d.com", "no")
    main.respond(eid, "e@f.com", "MAYBE")
    
    report = main.attendance_report(eid)
    assert report["invited"] == 3
    assert report["yes"] == 1
    assert report["no"] == 1
    assert report["maybe"] == 1
    assert report["pending"] == 0
    assert report["response_rate"] == 1.0

def test_respond_errors():
    eid = main.create_event("E", "2023-10-01")
    with pytest.raises(ValueError):
        main.respond(eid, "x@y.com", "yes") # Guest not invited
    with pytest.raises(ValueError):
        main.respond(eid, "x@y.com", "invalid") # Invalid response
    with pytest.raises(KeyError):
        main.respond(999, "x@y.com", "yes")

def test_remove_and_pending():
    eid = main.create_event("E", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.respond(eid, "c@d.com", "maybe")
    
    assert main.remove_guest(eid, "a@b.com") is True
    assert main.remove_guest(eid, "a@b.com") is False
    
    reminders = main.pending_reminders(eid)
    assert reminders == ["c@d.com"] # Only 'maybe' is pending reminder target here

def test_upcoming_events():
    e1 = main.create_event("E1", "2023-10-01")
    e2 = main.create_event("E2", "2023-09-01")
    e3 = main.create_event("E3", "2023-10-01")
    
    result = main.upcoming_events("2023-10-01")
    assert len(result) == 2
    assert result[0]["id"] == e1
    assert result[1]["id"] == e3
    
    with pytest.raises(ValueError):
        main.upcoming_events("invalid-date")

def test_cli_report():
    eid = main.create_event("E", "2023-10-01")
    main.invite(eid, "a@b.com")
    
    # Mock sys.argv
    sys.argv = ["main.py", "report", str(eid)]
    # Capture stdout
    import io
    from contextlib import redirect_stdout
    f = io.StringIO()
    try:
        with redirect_stdout(f):
            main.main()
    except SystemExit as e:
        assert e.code == 0
        output = f.getvalue()
        data = json.loads(output)
        assert data["invited"] == 1

    # Error case: Invalid ID
    sys.argv = ["main.py", "report", "not_an_int"]
    import io
    from contextlib import redirect_stderr
    f_err = io.StringIO()
    try:
        with redirect_stderr(f_err):
            main.main()
    except SystemExit as e:
        assert e.code != 0
        # The program outputs "Invalid event_id, must be an integer"
        # We just need to verify that *something* was printed to stderr
        assert f_err.getvalue() != ""
