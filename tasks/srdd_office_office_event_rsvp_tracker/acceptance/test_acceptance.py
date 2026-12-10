import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import main
from main import (attendance_report, create_event, get_guests, invite, pending_reminders,
                  remove_guest, respond, upcoming_events)

MAIN_PY = str(Path(main.__file__).resolve())
ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


@pytest.fixture(autouse=True)
def in_tmp_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_create_event_ids_and_persistence(in_tmp_dir):
    assert create_event("Year-end party", "2026-12-20") == 1
    assert create_event("Team lunch", "2026-11-05") == 2
    assert (in_tmp_dir / "events.json").exists()


@pytest.mark.parametrize("name,date", [
    ("  ", "2026-12-20"), ("Party", "2026-02-30"), ("Party", "20-12-2026"), ("Party", "tomorrow"),
])
def test_create_event_invalid(name, date):
    with pytest.raises(ValueError):
        create_event(name, date)


def test_invite_normalizes_and_deduplicates():
    eid = create_event("Party", "2026-12-20")
    assert invite(eid, " Alice@Example.com ") is True
    assert invite(eid, "alice@example.com") is False
    assert invite(eid, "bob@example.com") is True
    assert get_guests(eid) == [
        {"email": "alice@example.com", "status": "pending"},
        {"email": "bob@example.com", "status": "pending"},
    ]


def test_invite_errors():
    eid = create_event("Party", "2026-12-20")
    with pytest.raises(KeyError):
        invite(99, "a@b.com")
    for bad in ["no-at-sign", "@example.com", "alice@", "a@b@c.com"]:
        with pytest.raises(ValueError):
            invite(eid, bad)


def test_respond_and_change_response():
    eid = create_event("Party", "2026-12-20")
    invite(eid, "a@x.com")
    respond(eid, "A@X.com", "YES")
    assert get_guests(eid)[0]["status"] == "yes"
    respond(eid, "a@x.com", "no")
    assert get_guests(eid)[0]["status"] == "no"


def test_respond_errors():
    eid = create_event("Party", "2026-12-20")
    invite(eid, "a@x.com")
    with pytest.raises(ValueError):
        respond(eid, "a@x.com", "attending")
    with pytest.raises(ValueError):
        respond(eid, "stranger@x.com", "yes")
    with pytest.raises(KeyError):
        respond(99, "a@x.com", "yes")


def test_pending_reminders():
    eid = create_event("Party", "2026-12-20")
    for e in ["c@x.com", "a@x.com", "b@x.com", "d@x.com"]:
        invite(eid, e)
    respond(eid, "a@x.com", "yes")
    respond(eid, "b@x.com", "maybe")
    respond(eid, "d@x.com", "no")
    assert pending_reminders(eid) == ["b@x.com", "c@x.com"]


def test_remove_guest():
    eid = create_event("Party", "2026-12-20")
    for e in ["c@x.com", "b@x.com", "d@x.com"]:
        invite(eid, e)
    with pytest.raises(KeyError):
        remove_guest(99, "c@x.com")
    assert remove_guest(eid, "C@x.com") is True
    assert remove_guest(eid, "c@x.com") is False
    assert pending_reminders(eid) == ["b@x.com", "d@x.com"]


def test_attendance_report():
    eid = create_event("Party", "2026-12-20")
    assert attendance_report(eid) == {"invited": 0, "yes": 0, "no": 0, "maybe": 0, "pending": 0,
                                      "response_rate": 0.0}
    for e in ["a@x.com", "b@x.com", "c@x.com", "d@x.com"]:
        invite(eid, e)
    respond(eid, "a@x.com", "yes")
    respond(eid, "b@x.com", "yes")
    respond(eid, "c@x.com", "maybe")
    rep = attendance_report(eid)
    assert {k: rep[k] for k in ("invited", "yes", "no", "maybe", "pending")} == \
        {"invited": 4, "yes": 2, "no": 0, "maybe": 1, "pending": 1}
    assert rep["response_rate"] == pytest.approx(0.75)
    with pytest.raises(KeyError):
        attendance_report(99)


def test_events_are_independent():
    e1 = create_event("A", "2026-12-20")
    e2 = create_event("B", "2026-12-21")
    invite(e1, "a@x.com")
    assert get_guests(e2) == []
    assert attendance_report(e1)["invited"] == 1


def test_upcoming_events():
    create_event("Late", "2027-01-10")
    create_event("Past", "2026-10-01")
    create_event("Today", "2026-12-01")
    create_event("Also today", "2026-12-01")
    assert upcoming_events("2026-12-01") == [
        {"id": 3, "name": "Today", "date": "2026-12-01"},
        {"id": 4, "name": "Also today", "date": "2026-12-01"},
        {"id": 1, "name": "Late", "date": "2027-01-10"},
    ]
    with pytest.raises(ValueError):
        upcoming_events("2026-13-01")


def test_cli_report(in_tmp_dir):
    eid = create_event("Party", "2026-12-20")
    invite(eid, "a@x.com")
    respond(eid, "a@x.com", "yes")
    ok = subprocess.run([sys.executable, MAIN_PY, "report", str(eid)], cwd=in_tmp_dir, capture_output=True,
                        text=True, stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    assert ok.returncode == 0
    rep = json.loads(ok.stdout)
    assert rep["invited"] == 1 and rep["yes"] == 1
    bad = subprocess.run([sys.executable, MAIN_PY, "report", "99"], cwd=in_tmp_dir, capture_output=True,
                         text=True, stdin=subprocess.DEVNULL, timeout=10, env=ENV)
    assert bad.returncode != 0 and bad.stderr.strip()
