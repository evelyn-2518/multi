import pytest
import os
import main

@pytest.fixture(autouse=True)
def setup_teardown(tmp_path, monkeypatch):
    # 切換工作目錄到 tmp_path 以隔離檔案操作
    monkeypatch.chdir(tmp_path)
    yield

def test_create_event_success():
    eid = main.create_event("Party", "2023-10-01")
    assert eid == 1
    assert os.path.exists("events.json")

def test_create_event_invalid_name():
    with pytest.raises(ValueError):
        main.create_event("   ", "2023-10-01")

def test_create_event_invalid_date():
    with pytest.raises(ValueError):
        main.create_event("Party", "2023-13-01")

def test_invite_and_get_guests():
    eid = main.create_event("Party", "2023-10-01")
    assert main.invite(eid, "User@Example.com ") == True
    assert main.invite(eid, "user@example.com") == False
    
    guests = main.get_guests(eid)
    assert len(guests) == 1
    assert guests[0]['email'] == "user@example.com"
    assert guests[0]['status'] == "pending"

def test_invite_invalid_email():
    eid = main.create_event("Party", "2023-10-01")
    with pytest.raises(ValueError):
        main.invite(eid, "invalid-email")

def test_respond():
    eid = main.create_event("Party", "2023-10-01")
    main.invite(eid, "user@example.com")
    main.respond(eid, "user@example.com", "YES")
    
    report = main.attendance_report(eid)
    assert report['yes'] == 1
    assert report['response_rate'] == 1.0

def test_respond_invalid():
    eid = main.create_event("Party", "2023-10-01")
    main.invite(eid, "user@example.com")
    # 測試非法 response
    with pytest.raises(ValueError):
        main.respond(eid, "user@example.com", "invalid")
    # 測試賓客不在名單中
    with pytest.raises(ValueError):
        main.respond(eid, "other@example.com", "yes")

def test_remove_guest():
    eid = main.create_event("Party", "2023-10-01")
    main.invite(eid, "user@example.com")
    assert main.remove_guest(eid, "user@example.com") == True
    assert main.remove_guest(eid, "user@example.com") == False

def test_upcoming_events():
    main.create_event("Party1", "2023-10-01")
    main.create_event("Party2", "2023-09-01")
    
    events = main.upcoming_events("2023-10-01")
    assert len(events) == 1
    assert events[0]['name'] == "Party1"
    
    events = main.upcoming_events("2023-09-01")
    assert len(events) == 2

def test_attendance_report_empty():
    eid = main.create_event("Party", "2023-10-01")
    report = main.attendance_report(eid)
    assert report['invited'] == 0
    assert report['response_rate'] == 0.0
