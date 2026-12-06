"""inject_active_sessions.py speaks only when another live session touched a file this session touched."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "scripts" / "inject_active_sessions.py"
now = lambda minutes=0: (datetime.now(timezone.utc) - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(tmp_path, sessions, me="me-session"):
    board = tmp_path / ".claude" / "ghengis-chain"
    board.mkdir(parents=True)
    (board / "active-sessions.json").write_text(json.dumps(sessions), encoding="utf-8")
    r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps({"cwd": str(tmp_path), "session_id": me}),
                       capture_output=True, text=True, check=True)
    return r.stdout


def test_silent_when_no_other_session_shares_a_file(tmp_path):
    out = run(tmp_path, {"me-session": {"last_active": now(), "recent_files": ["a.py"]},
                         "other-session": {"last_active": now(), "recent_files": ["b.py", "c.py"]}})
    assert out == ""


def test_silent_when_this_session_has_touched_nothing(tmp_path):
    assert run(tmp_path, {"other-session": {"last_active": now(), "recent_files": ["a.py"]}}) == ""


def test_names_only_the_shared_files_and_the_session_holding_them(tmp_path):
    out = run(tmp_path, {"me-session": {"last_active": now(), "recent_files": ["src/a.py", "b.py"]},
                         "other-session": {"last_active": now(), "recent_files": [str(tmp_path / "src" / "a.py"), "z.py"]},
                         "third-session": {"last_active": now(), "recent_files": ["y.py"]}})
    assert "other-se" in out and "a.py" in out
    assert "z.py" not in out and "third-se" not in out and "b.py" not in out


def test_odd_board_entries_never_crash_or_match(tmp_path):
    out = run(tmp_path, {"me-session": {"last_active": now(), "recent_files": ["a.py", 42, None]},
                         "null-session": None, "list-session": [1, 2],
                         "none-files": {"last_active": now(), "recent_files": None},
                         "string-files": {"last_active": now(), "recent_files": "a"},
                         "mixed-files": {"last_active": now(), "recent_files": [42, "a.py"]}})
    assert "mixed-fi" in out and "string-f" not in out and "null-ses" not in out


def test_a_git_bash_path_matches_the_same_windows_path(tmp_path):
    if sys.platform != "win32":
        return
    drive, rest = str(tmp_path / "a.py").split(":", 1)
    bash = f"/{drive.lower()}{rest.replace(chr(92), '/')}"
    out = run(tmp_path, {"me-session": {"last_active": now(), "recent_files": [str(tmp_path / "A.py")]},
                         "other-session": {"last_active": now(), "recent_files": [bash]}})
    assert "other-se" in out


def test_a_stale_session_is_not_a_conflict(tmp_path):
    out = run(tmp_path, {"me-session": {"last_active": now(), "recent_files": ["a.py"]},
                         "other-session": {"last_active": now(45), "recent_files": ["a.py"]}})
    assert out == ""
