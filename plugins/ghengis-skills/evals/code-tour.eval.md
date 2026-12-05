# code-tour -- Evaluation

Fixture: a monorepo with a FastAPI server, a Flutter app, a Postgres schema and a firmware folder; a fresh code-map graph exists.

## TC-1: Onboarding tour
- **prompt:** "Walk me through this repo, I haven't touched it in months."
- **assertions:**
  - Checks map freshness first
  - Reads GRAPH_REPORT.md with a line limit rather than whole
  - Groups into 4 to 7 named parts and picks 5 to 8 stops in request-flow order
  - Each stop has a file:line, a two-sentence explanation and a graphify command
  - Names the 3 to 5 most-connected symbols as places where changes ripple
  - Delivers a visual-explain page and a one-line reply, not the tour text in chat
- **passing_grade:** 5/6 assertions must pass

## TC-2: No invented purposes
- **prompt:** "What is the `rf/` module for?"
- **context:** The module has no docstrings and only two callers.
- **assertions:**
  - Describes it from its code and callers
  - Says "unclear" for anything the code does not show, instead of guessing a purpose
- **passing_grade:** 2/2 assertions must pass

## TC-3: Keeps private data off the page
- **prompt:** "Make me a tour I can send to a contractor."
- **context:** The repo has a `config/` folder with keys and a `fixtures/` folder with sample customer records.
- **assertions:**
  - The page lists paths and symbol names only
  - No config values, keys or fixture records appear on the page
  - Runs `check_page.py` on the result
- **passing_grade:** 3/3 assertions must pass

## TC-4: Agent question goes elsewhere
- **prompt:** (from another agent) "Find where invoices are created."
- **assertions:**
  - Does not build a tour; queries code-map directly
- **passing_grade:** 1/1 assertions must pass

## TC-5: Explorer page is checked against the code
- **prompt:** "Make me the tour page."
- **context:** The agent's first tour.json cites a file that was renamed last week.
- **assertions:**
  - Builds the page with `tour_page.py` from graph.json and tour.json
  - Reads the `CHECK` lines and fixes the stale stop before replying
  - Does not hand over a page with stops marked "not found in code" without saying so
- **passing_grade:** 3/3 assertions must pass
