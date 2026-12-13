import pytest
import os
import sys
import json
import subprocess

# 確保 main.py 可以被匯入
sys.path.insert(0, os.path.dirname(__file__))
import main

@pytest.fixture(autouse=True)
def setup_env(tmp_path, monkeypatch):
    # 切換工作目錄到 tmp_path，讓 events.json 建立在那裡
    monkeypatch.chdir(tmp_path)
    # 確保沒有殘留檔案
    if os.path.exists("events.json"):
        os.remove("events.json")
    yield

def test_email_normalization_and_invite():
    eid = main.create_event("Test", "2023-10-01")
    assert main.invite(eid, "  User@Example.COM  ") is True
    guests = main.get_guests(eid)
    assert guests[0]["email"] == "user@example.com"
    assert guests[0]["status"] == "pending"
    # 重複邀請
    assert main.invite(eid, "user@example.com") is False
    assert len(main.get_guests(eid)) == 1

def test_invalid_email_and_date():
    eid = main.create_event("Test", "2023-10-01")
    with pytest.raises(ValueError):
        main.invite(eid, "invalid-email")
    with pytest.raises(ValueError):
        main.invite(eid, "@domain.com")
    with pytest.raises(ValueError):
        main.create_event("Test2", "2023-02-30") # 非法日期
    with pytest.raises(ValueError):
        main.create_event("  ", "2023-10-01") # 空名稱

def test_respond_and_overwrite():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.respond(eid, "a@b.com", "yes")
    assert main.get_guests(eid)[0]["status"] == "yes"
    
    # 覆蓋回覆
    main.respond(eid, "a@b.com", "maybe")
    assert main.get_guests(eid)[0]["status"] == "maybe"
    
    # 不合法回覆
    with pytest.raises(ValueError):
        main.respond(eid, "a@b.com", "invalid")
        
    # 賓客不存在
    with pytest.raises(ValueError):
        main.respond(eid, "c@d.com", "yes")

def test_key_errors():
    with pytest.raises(KeyError):
        main.invite(999, "a@b.com")
    with pytest.raises(KeyError):
        main.respond(999, "a@b.com", "yes")
    with pytest.raises(KeyError):
        main.get_guests(999)
    with pytest.raises(KeyError):
        main.pending_reminders(999)
    with pytest.raises(KeyError):
        main.attendance_report(999)

def test_remove_guest():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@b.com")
    assert main.remove_guest(eid, "a@b.com") is True
    assert main.remove_guest(eid, "a@b.com") is False
    assert len(main.get_guests(eid)) == 0

def test_pending_reminders():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.respond(eid, "a@b.com", "maybe")
    main.respond(eid, "c@d.com", "yes")
    reminders = main.pending_reminders(eid)
    assert reminders == ["a@b.com"]

def test_attendance_report():
    eid = main.create_event("Test", "2023-10-01")
    main.invite(eid, "a@b.com")
    main.invite(eid, "c@d.com")
    main.invite(eid, "e@f.com")
    main.respond(eid, "a@b.com", "yes")
    main.respond(eid, "c@d.com", "no")
    # e@f.com 保持 pending
    
    report = main.attendance_report(eid)
    assert report["invited"] == 3
    assert report["yes"] == 1
    assert report["no"] == 1
    assert report["maybe"] == 0
    assert report["pending"] == 1
    assert report["response_rate"] == pytest.approx(2/3)
    
    # 除零檢查
    eid2 = main.create_event("Empty", "2023-10-01")
    report2 = main.attendance_report(eid2)
    assert report2["response_rate"] == 0.0

def test_upcoming_events():
    e1 = main.create_event("Past", "2023-01-01")
    e2 = main.create_event("Today", "2023-10-01")
    e3 = main.create_event("Future", "2023-10-02")
    e4 = main.create_event("FutureSameDate", "2023-10-02")
    
    # 測試排序：先日期，再 ID
    upcoming = main.upcoming_events("2023-10-01")
    assert upcoming[0]["id"] == e2
    assert upcoming[1]["id"] == e3
    assert upcoming[2]["id"] == e4
    
    # 測試 today 驗證
    with pytest.raises(ValueError):
        main.upcoming_events("invalid-date")

def test_cli_report_success(tmp_path):
    # 使用絕對路徑呼叫 main.py，避免工作目錄問題
    main_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
    
    eid = main.create_event("CLI Test", "2023-10-01")
    main.invite(eid, "a@b.com")
    
    # 執行 CLI
    result = subprocess.run(
        [sys.executable, main_path, "report", str(eid)],
        capture_output=True,
        text=True,
        cwd=str(tmp_path) # 確保在 tmp_path 執行以讀取 events.json
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["invited"] == 1

def test_cli_report_errors(tmp_path):
    main_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "main.py"))
    
    # 不存在的活動
    result = subprocess.run(
        [sys.executable, main_path, "report", "999"],
        capture_output=True,
        text=True,
        cwd=str(tmp_path)
    )
    assert result.returncode != 0
    assert "not found" in result.stderr
    
    # 參數不合法
    result = subprocess.run(
        [sys.executable, main_path, "report", "abc"],
        capture_output=True,
        text=True,
        cwd=str(tmp_path)
    )
    assert result.returncode != 0
    assert "Invalid event_id" in result.stderr
