#!/usr/bin/env python3
"""PostToolUse hook: record what agents looked at, for the code-map trail overlay.

Reads the hook JSON on stdin. Appends {ts, tool, target} to graphify-out/trail.jsonl
when the project has a graphify-out/ folder. Silent; always exits 0 so it can
never block or slow a tool call in a visible way.
"""
import json
import os
import sys
import time


def main():
    try:
        ev = json.load(sys.stdin)
    except Exception:
        return
    cwd = ev.get("cwd") or os.getcwd()
    out = os.path.join(cwd, "graphify-out")
    if not os.path.isdir(out):
        return
    tool = ev.get("tool_name", "")
    ti = ev.get("tool_input") or {}
    target = None
    if tool == "Read":
        target = ti.get("file_path")
    elif tool == "Grep":
        target = ti.get("path") or ti.get("glob") or ti.get("pattern")
        tool = "Grep"
    elif tool == "Bash":
        cmd = (ti.get("command") or "").strip()
        if cmd.startswith("graphify ") or " graphify " in cmd or "codemap.py" in cmd:
            target = cmd[:200]
            tool = "map"
    if not target:
        return
    if os.path.isabs(target):
        try:
            rel = os.path.relpath(target, cwd)
            if not rel.startswith(".."):
                target = rel
        except ValueError:
            pass
    rec = {"ts": int(time.time()), "tool": tool, "target": target}
    with open(os.path.join(out, "trail.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
