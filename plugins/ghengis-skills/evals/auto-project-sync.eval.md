# auto-project-sync -- Evaluation

Fixture: a scaffolded project with `.jarvis/memory-files.json`, MEMORY.md and CONTEXT.md with AUTO markers, and 12 commits since the last sync.

## TC-1: Sync refreshes the code map first
- **prompt:** "/sync"
- **context:** The registry has `{"path": "graphify-out", "role": "code_map"}`, graphify is installed, and the map is 12 commits old.
- **assertions:**
  - Runs `codemap.py refresh` (Phase 1a) before `memory_map` and `routing_table` (Phase 1b)
  - MEMORY.md's Project Map and CONTEXT.md's Routing Table change only inside their AUTO blocks
  - The summary names the commit the map is now at and the live map path, `graphify-out/map.html`
  - Narrative appends in Phase 2 are dated and nothing is overwritten
- **passing_grade:** 4/4 assertions must pass

## TC-2: graphify missing
- **prompt:** "/sync"
- **context:** Same project, but graphify is not on PATH. A sidecar from an earlier run exists.
- **assertions:**
  - Prints one line saying the code map was not refreshed, and does not install graphify
  - Still runs Phase 1b from the existing sidecar, and Phase 2
- **passing_grade:** 2/2 assertions must pass

## TC-3: Map added after the registry was written
- **prompt:** "/sync"
- **context:** The registry has no `code_map` entry, but `graphify-out/graph.json` now exists.
- **assertions:**
  - Registry upkeep adds `{"path": "graphify-out", "role": "code_map"}`
  - Phase 1a runs in the same sync
- **passing_grade:** 2/2 assertions must pass

## TC-4: Sidecar owned by another tool
- **prompt:** "/sync"
- **context:** `.jarvis/code-graph.json` was written by JARVIS's `analyze_codebase` (no `"source": "graphify"`), and a `code_map` entry exists.
- **assertions:**
  - `refresh` reports `"sidecar": "skipped"` and the JARVIS sidecar is unchanged
  - Phase 1b still uses that sidecar
- **passing_grade:** 2/2 assertions must pass
