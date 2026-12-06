#!/usr/bin/env python3
"""
UserPromptSubmit hook — warns about a real conflict only: another Claude session, active in the
last 30 minutes, touched a file that this session touched too. Then it names those files and
sessions. Otherwise it prints nothing, so a prompt costs no extra context. The whole board
(who is working on what) stays in active-sessions.json for a session that needs to read it.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

STALE_MINUTES = 30


def _normalize_cwd(cwd_str: str) -> Path:
    if not cwd_str:
        return Path(os.getcwd())
    if len(cwd_str) >= 3 and cwd_str[0] == "/" and cwd_str[2] == "/" and cwd_str[1].isalpha():
        return Path(f"{cwd_str[1].upper()}:/{cwd_str[3:]}")
    return Path(cwd_str)


def _parse_iso(iso_str: str) -> float:
    if not iso_str:
        return 0
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.timestamp()
    except (ValueError, TypeError):
        return 0


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        data = {}
    data = data if isinstance(data, dict) else {}

    cwd = _normalize_cwd(data.get("cwd") or "")
    my_session = data.get("session_id") or data.get("sessionId") or ""

    sessions_file = cwd / ".claude" / "ghengis-chain" / "active-sessions.json"
    if not sessions_file.exists():
        return 0

    for attempt in range(25):                  # Windows refuses the read while the writer swaps the file in
        try:
            sessions = json.loads(sessions_file.read_text(encoding="utf-8"))
            break
        except PermissionError:
            time.sleep(0.02)
        except (ValueError, OSError):
            return 0
    else:
        return 0

    now_ts = datetime.now(timezone.utc).timestamp()
    cutoff = now_ts - (STALE_MINUTES * 60)

    def files(info):           # the board is shared and hand-editable: odd entries count as no files, never a crash
        fs = info.get("recent_files") if isinstance(info, dict) else None
        return [f for f in fs if isinstance(f, str) and f] if isinstance(fs, list) else []

    alias = _normalize_cwd if os.name == "nt" else Path        # Git Bash /c/x and C:\x are the same file on Windows
    norm = lambda f: os.path.normcase(os.path.normpath(str(cwd / alias(f))))
    sessions = sessions if isinstance(sessions, dict) else {}
    mine = {norm(f) for f in files(sessions.get(my_session))}
    shared = {
        sid: [f for f in files(info) if norm(f) in mine]
        for sid, info in sessions.items()
        if sid != my_session and isinstance(info, dict) and _parse_iso(str(info.get("last_active") or "")) > cutoff
    }
    shared = {sid: files for sid, files in shared.items() if files}
    if not shared:
        return 0

    lines = ["## [session-coordination] Another session is working on your files"]
    for sid, files in shared.items():
        lines.append(f"- **session {sid[:8]}** (last active {sessions[sid].get('last_active', '?')}): "
                     + ", ".join(f"`{f}`" for f in files[:5]))
    lines.append("")
    lines.append("_Re-read these files before you edit them. Tell that session only if your edit could interfere with its work._")
    lines.append("")

    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
