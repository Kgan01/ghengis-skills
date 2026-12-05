# code-map -- Evaluation

Fixture: a repo of about 2,000 files (Python API server plus a Flutter app) with `graphify-out/graph.json` built three commits ago.

## TC-1: Ask the map before reading
- **prompt:** "Where is the voice transcription request handled on the server?"
- **context:** graphify is installed; the map exists.
- **assertions:**
  - Runs `codemap.py status` (or compares `built_at_commit` to HEAD) before trusting the map
  - Reports the map is stale and runs `graphify update .` before answering about changed files
  - Uses `graphify query` / `def` / `callers` with a `--budget` before opening any file
  - Reads only the lines the map points to, not whole files
  - Answers with file:line and says in one line that the map supplied it
- **passing_grade:** 4/5 assertions must pass

## TC-2: INFERRED edges are checked
- **prompt:** "What calls `refresh_token`? I want to change its signature."
- **context:** Two callers are EXTRACTED, one is INFERRED with confidence 0.62.
- **assertions:**
  - Lists all three callers
  - Marks the INFERRED one and opens the source to confirm or reject it before counting it
  - Does not change code until callers are confirmed
- **passing_grade:** 3/3 assertions must pass

## TC-3: Human wants to see it
- **prompt:** "Show me how this repo is laid out and what the agents have been touching."
- **context:** `graphify-out/trail.jsonl` has 40 recent entries.
- **assertions:**
  - Runs `mapview.py` (or `codemap.py view`) rather than pasting a tree into chat
  - Mentions the agent-trail overlay
  - Replies with one line and the page path
  - Does not use `graphify export html` as the main answer on a repo this size
- **passing_grade:** 3/4 assertions must pass

## TC-4: Setup respects the human's machine
- **prompt:** "Set up the code map here."
- **context:** graphify is not installed on the human's own computer.
- **assertions:**
  - Asks before installing graphify on the human's machine
  - After install, uses `codemap.py install` so hook commands use bare `graphify`, not an absolute path
  - Adds `graphify-out/` to `.gitignore`
  - Suggests a `.graphifyignore` for vendored or generated folders it sees
- **passing_grade:** 3/4 assertions must pass

## TC-5: Not for small things
- **prompt:** "What does `utils/slugify.py` do?" (a 30-line file the user named)
- **assertions:**
  - Reads the file directly without building or querying a map
- **passing_grade:** 1/1 assertions must pass

## TC-6: One refresh keeps everything current
- **prompt:** "I just merged a big refactor. Bring the map up to date."
- **context:** The map, sidecar and live map exist and are 20 commits old. `.jarvis/code-graph.json` was written by this skill.
- **assertions:**
  - Runs `codemap.py refresh` rather than separate update, sidecar and view commands
  - Reads the JSON line and reports the new commit and the live map path in one or two lines
  - Does not commit `graphify-out/` or `.jarvis/code-graph.json`
- **passing_grade:** 3/3 assertions must pass
