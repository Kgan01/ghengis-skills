#!/usr/bin/env python3
"""
PostToolUse(Write|Edit) hook — tracks what each session is working on.

Writes to <cwd>/.claude/ghengis-chain/active-sessions.json:

  {
    "abc123": {
      "last_active": "2026-04-21T00:03:12Z",
      "cwd": "/path/to/project",
      "recent_files": ["apps/server/foo.py", "apps/web/bar.tsx"]
    },
    ...
  }

Entries older than STALE_MINUTES are pruned on every write.
Read by inject_active_sessions.py on UserPromptSubmit to show Claude
what OTHER sessions are doing in the same project.

This runs ALONGSIDE log_edited_file.py (they do different things):
- log_edited_file.py: tracks files edited this turn for the scanner
- track_session_activity.py: tracks what each session is working on
  for cross-session visibility
"""
import json
import os
import sys
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

STALE_MINUTES = 30
MAX_RECENT_FILES = 10
LOCK_WAIT = 3.0


def _normalize_cwd(cwd_str: str) -> Path:
    if not cwd_str:
        return Path(os.getcwd())
    if len(cwd_str) >= 3 and cwd_str[0] == "/" and cwd_str[2] == "/" and cwd_str[1].isalpha():
        return Path(f"{cwd_str[1].upper()}:/{cwd_str[3:]}")
    return Path(cwd_str)


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return 0

    cwd = _normalize_cwd(data.get("cwd") or "")
    session_id = data.get("session_id") or data.get("sessionId") or "unknown"

    tool_input = data.get("tool_input") or data.get("toolInput") or {}
    file_path = tool_input.get("file_path") or tool_input.get("filePath")
    if not file_path:
        return 0

    sessions_file = cwd / ".claude" / "ghengis-chain" / "active-sessions.json"
    sessions_file.parent.mkdir(parents=True, exist_ok=True)
    with _lock(sessions_file) as held:
        if held:                  # no lock in LOCK_WAIT s: skip this one update rather than erase someone else's
            _update(sessions_file, session_id, str(cwd), str(file_path))
    return 0


@contextmanager
def _lock(path: Path):
    """One writer at a time, so two sessions never erase each other's entry. An OS lock on a lock file beside the
    board: the OS frees it when a process dies, so it is never stale. Yields whether the lock was taken."""
    f, held, deadline = open(path.with_suffix(".lock"), "a+b"), False, time.time() + LOCK_WAIT
    try:
        while not held and time.time() < deadline:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = True
            except OSError:
                time.sleep(0.02)
        yield held
    finally:
        if held and os.name == "nt":
            f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()


def _read(sessions_file: Path):
    """The board, {} when missing or unreadable as JSON, None when Windows keeps refusing to open it."""
    for attempt in range(25):
        try:
            return json.loads(sessions_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}
        except PermissionError:                    # a reader or the swap holds it for a moment
            time.sleep(0.02)
        except (ValueError, OSError):
            return {}
    return None


def _update(sessions_file: Path, session_id: str, cwd: str, file_path: str) -> None:
    now = datetime.now(timezone.utc)
    now_iso = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Load existing state; never write over a board we could not read
    sessions = _read(sessions_file)
    if sessions is None:
        return

    # Prune stale sessions and odd entries (the board is shared and hand-editable)
    cutoff = now.timestamp() - (STALE_MINUTES * 60)
    sessions = {
        sid: info for sid, info in (sessions.items() if isinstance(sessions, dict) else [])
        if isinstance(info, dict) and _parse_iso(str(info.get("last_active") or "")) > cutoff
    }

    # Upsert my session
    me = sessions.setdefault(session_id, {"recent_files": []})
    me["last_active"] = now_iso
    me["cwd"] = cwd
    recent = me.get("recent_files") if isinstance(me.get("recent_files"), list) else []
    # Move file to front, dedup, cap
    recent = [file_path] + [f for f in recent if f != file_path]
    me["recent_files"] = recent[:MAX_RECENT_FILES]

    # Write a temp file and swap it in, so a reader never sees half a board
    tmp = sessions_file.with_name(f"{sessions_file.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(sessions, indent=2), encoding="utf-8")
    for attempt in range(25):                 # Windows refuses the swap while a reader has the file open
        try:
            os.replace(tmp, sessions_file)
            return
        except PermissionError:
            time.sleep(0.02)
    tmp.unlink(missing_ok=True)


def _parse_iso(iso_str: str) -> float:
    """Parse ISO-8601 string to epoch seconds. Returns 0 on failure."""
    if not iso_str:
        return 0
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.timestamp()
    except (ValueError, TypeError):
        return 0


if __name__ == "__main__":
    sys.exit(main())
