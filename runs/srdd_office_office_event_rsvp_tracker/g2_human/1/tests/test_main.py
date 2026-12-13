import pytest
import json
import os
import sys
import subprocess
from unittest.mock import patch
import main

class TestMain:
    @pytest.fixture(autouse=True)
    def chdir_tmp(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        yield

    def test_create_event(self):
        eid = main.create_event("  Party  ", "2023-10-01")
        assert eid == 1
        assert main.create_event("Party2", "2023-10-02") == 2
        with pytest.raises(ValueError):
            main.create_event("   ", "2023-10-01")
        with pytest.raises(ValueError):
            main.create_event("Party", "2023-13-01")
        with pytest.raises(ValueError):
            main.create_event("Party", "10-01-2023")

    def test_invite(self):
        eid = main.create_event("E", "2023-10-01")
        assert main.invite(eid, " A@B.com ") is True
        assert main.invite(eid, "a@b.com") is False
        with pytest.raises(ValueError):
            main.invite(eid, "invalid")
        with pytest.raises(ValueError):
            main.invite(eid, "@b.com")
        with pytest.raises(KeyError):
            main.invite(999, "a@b.com")

    def test_respond(self):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "a@b.com")
        main.respond(eid, "A@B.com", "YES")
        assert main.get_guests(eid)[0]["status"] == "yes"
        main.respond(eid, "a@b.com", "MAYBE")
        assert main.get_guests(eid)[0]["status"] == "maybe"
        with pytest.raises(ValueError):
            main.respond(eid, "a@b.com", "invalid")
        with pytest.raises(ValueError):
            main.respond(eid, "new@b.com", "yes")
        with pytest.raises(KeyError):
            main.respond(999, "a@b.com", "yes")

    def test_remove_guest(self):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "a@b.com")
        assert main.remove_guest(eid, "a@b.com") is True
        assert main.remove_guest(eid, "a@b.com") is False
        with pytest.raises(KeyError):
            main.remove_guest(999, "a@b.com")

    def test_get_guests(self):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "b@b.com")
        main.invite(eid, "a@b.com")
        guests = main.get_guests(eid)
        assert guests[0]["email"] == "a@b.com"
        assert guests[1]["email"] == "b@b.com"
        with pytest.raises(KeyError):
            main.get_guests(999)

    def test_pending_reminders(self):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "a@b.com")
        main.invite(eid, "b@b.com")
        main.respond(eid, "a@b.com", "yes")
        main.respond(eid, "b@b.com", "maybe")
        assert main.pending_reminders(eid) == ["b@b.com"]
        with pytest.raises(KeyError):
            main.pending_reminders(999)

    def test_attendance_report(self):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "a@b.com")
        main.invite(eid, "b@b.com")
        main.invite(eid, "c@b.com")
        main.invite(eid, "d@b.com")
        main.respond(eid, "a@b.com", "yes")
        main.respond(eid, "b@b.com", "no")
        main.respond(eid, "c@b.com", "maybe")
        report = main.attendance_report(eid)
        assert report == {
            "invited": 4,
            "yes": 1,
            "no": 1,
            "maybe": 1,
            "pending": 1,
            "response_rate": 0.75
        }
        empty_eid = main.create_event("E2", "2023-10-02")
        assert main.attendance_report(empty_eid)["response_rate"] == 0.0
        with pytest.raises(KeyError):
            main.attendance_report(999)

    def test_upcoming_events(self):
        main.create_event("E1", "2023-10-05")
        main.create_event("E2", "2023-10-01")
        main.create_event("E3", "2023-10-05")
        events = main.upcoming_events("2023-10-03")
        assert len(events) == 2
        assert events[0]["id"] == 1
        assert events[1]["id"] == 3
        assert main.upcoming_events("2023-10-06") == []
        with pytest.raises(ValueError):
            main.upcoming_events("invalid")

    def test_cli_report_success(self, tmp_path):
        eid = main.create_event("E", "2023-10-01")
        main.invite(eid, "a@b.com")
        main.respond(eid, "a@b.com", "yes")
        main_py_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
        result = subprocess.run([sys.executable, main_py_path, "report", str(eid)], capture_output=True, text=True, cwd=os.getcwd())
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["yes"] == 1

    def test_cli_report_error(self, tmp_path):
        main_py_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
        result = subprocess.run([sys.executable, main_py_path, "report", "999"], capture_output=True, text=True, cwd=os.getcwd())
        assert result.returncode != 0
        assert result.stderr != ""
        result = subprocess.run([sys.executable, main_py_path, "report", "abc"], capture_output=True, text=True, cwd=os.getcwd())
        assert result.returncode != 0
