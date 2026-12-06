#!/bin/bash
# Pick a Python interpreter without spawning one to test it.
#
# On Windows (Git Bash), `python3` is often the Microsoft Store app alias under
# ...\Microsoft\WindowsApps. Starting it can take 30+ s (it did on 2026-12-05 and
# stalled every hook), so on Windows prefer `python` and skip WindowsApps aliases.
# On Unix (macOS, Linux), python3 is the standard name.

case "$(uname -s 2>/dev/null)" in
    MINGW*|MSYS*|CYGWIN*) candidates="python python3 py" ;;
    *) candidates="python3 python" ;;
esac

for name in $candidates; do
    path=$(command -v "$name" 2>/dev/null) || continue
    case "$path" in
        */WindowsApps/*) continue ;;
    esac
    if [ "$name" = "py" ]; then
        exec py -3 "$@"
    fi
    exec "$path" "$@"
done

echo "[ghengis-skills] No usable Python interpreter found on PATH (tried: $candidates; Microsoft Store aliases skipped). Install Python 3.x to enable hook scripts." >&2
exit 127
