"""track_session_activity.py: many sessions writing the board at once must not erase each other."""
import json
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "hooks" / "scripts" / "track_session_activity.py"


def start(tmp_path, sid, file):
    p = subprocess.Popen([sys.executable, str(HOOK)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p.stdin.write(json.dumps({"cwd": str(tmp_path), "session_id": sid, "tool_input": {"file_path": file}}))
    p.stdin.close()
    return p


def board(tmp_path):
    return json.loads((tmp_path / ".claude" / "ghengis-chain" / "active-sessions.json").read_text(encoding="utf-8"))


def test_sixteen_sessions_writing_at_once_all_land(tmp_path):
    procs = [start(tmp_path, f"s{i:02d}", f"f{i}.py") for i in range(16)]
    assert all(p.wait(timeout=60) == 0 for p in procs), [p.stderr.read() for p in procs]
    assert sorted(board(tmp_path)) == [f"s{i:02d}" for i in range(16)]


def test_odd_board_entries_are_dropped_not_a_crash(tmp_path):
    d = tmp_path / ".claude" / "ghengis-chain"; d.mkdir(parents=True)
    (d / "active-sessions.json").write_text(json.dumps({"bad": None, "list": [1], "worse": {"last_active": 5}}), encoding="utf-8")
    assert start(tmp_path, "me", "a.py").wait(timeout=30) == 0
    assert list(board(tmp_path)) == ["me"]


def test_no_temp_file_is_left_behind(tmp_path):
    assert start(tmp_path, "me", "a.py").wait(timeout=30) == 0
    names = sorted(p.name for p in (tmp_path / ".claude" / "ghengis-chain").iterdir())
    assert names == ["active-sessions.json", "active-sessions.lock"]      # the lock file stays; the OS lock does not
