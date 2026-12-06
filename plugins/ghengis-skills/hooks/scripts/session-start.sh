#!/usr/bin/env bash
# session-start.sh — Short ghengis-skills notice at session start.
#
# Keep the injected text SHORT: it goes into the context of every session.
# Until 2026-12-04 this injected the whole using-ghengis-skills SKILL.md (~14 KB) with a
# "1% chance -> MUST invoke" rule, which caused speculative skill loads and burned context.
# The full guide stays available as the ghengis-skills:using-ghengis-skills skill.
# Branch/commit info is not repeated here: Claude Code already injects git status.

set -euo pipefail

# Check for pending sync
pending_sync=""
if [ -f ".claude/pending_sync.md" ]; then
    pending_sync=$(cat .claude/pending_sync.md 2>/dev/null || true)
fi

# Escape string for JSON embedding
escape_for_json() {
    local s="$1"
    s="${s//\\/\\\\}"
    s="${s//\"/\\\"}"
    s="${s//$'\n'/\\n}"
    s="${s//$'\r'/\\r}"
    s="${s//$'\t'/\\t}"
    printf '%s' "$s"
}

pending_escaped=$(escape_for_json "$pending_sync")

session_context="ghengis-skills is installed. Its skills are listed with the Skill tool (prefix ghengis-skills:). Load a skill only when the task clearly matches its description or the user names it. Do not load skills speculatively: each one costs several thousand tokens of context. Small tasks need no skill."

# Team by default, only where the tri-model harness installed /adw.
if [ -f "${HOME:-}/.claude/commands/adw.md" ]; then
    session_context="${session_context}\n\nTeam by default: substantial code changes (build, fix, refactor) go through /adw (the adw skill). Its router picks the workflow and, for the task, which model builds and which reviews (Claude, Codex or Gemini); deterministic gates decide. Questions, explanations, routine test runs and small edits: do them directly."
fi

# Each message wakes the other session and re-sends its whole context, so messages stay rare.
session_context="${session_context}\n\nOther Claude sessions: always answer a direct request from one. Start a message only when you are blocked on a session, about to make an edit that could interfere with its work, or handing back a result it asked for. No status updates, no broadcasts, no replies that only say thanks or OK. Who is working on what: .claude/ghengis-chain/active-sessions.json (read it when you need it)."

# Add pending sync notice
if [ -n "$pending_sync" ]; then
    session_context="${session_context}\n\n${pending_escaped}\nRun /sync to update project docs."
fi

# Output context injection as JSON — matching the platform-specific format.
if [ -n "${CURSOR_PLUGIN_ROOT:-}" ]; then
    printf '{\n  "additional_context": "%s"\n}\n' "$session_context"
elif [ -n "${CLAUDE_PLUGIN_ROOT:-}" ] && [ -z "${COPILOT_CLI:-}" ]; then
    printf '{\n  "hookSpecificOutput": {\n    "hookEventName": "SessionStart",\n    "additionalContext": "%s"\n  }\n}\n' "$session_context"
else
    printf '{\n  "additionalContext": "%s"\n}\n' "$session_context"
fi

exit 0
