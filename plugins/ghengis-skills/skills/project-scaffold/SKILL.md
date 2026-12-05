---
name: project-scaffold
description: Use when starting a new project or organizing an existing one — creates self-documenting 4-layer project structure with MEMORY.md, CONTEXT.md, an AGENTS.md entry file every model reads, workspace routing, and a code map with a live map page that agents and the human share
allowed-tools: Read Write Edit Bash(mkdir *) Bash(python3 *) Bash(graphify *) Glob
---

# Project Scaffold (Van Clief 4-Layer Structure)

## When This Applies

Starting a new project from scratch, organizing an existing project that lacks structure, or retrofitting Claude Code configuration into a project missing `.claude/` setup.

## Process

Follow these steps in order when this skill is invoked. In an existing project, read Step 10 first: its rules
decide what Steps 3 to 8b may create or change.

**Local standard.** If `~/.claude/project-standard.md` exists, read it before Step 1. It is the user's own standard
for this machine, not part of this skill. Where it changes a step, do that step its way, and run its extra steps
where it places them. If the file does not exist, follow this skill as written.

### Step 1 — Gather Requirements

Ask the user:
1. **What type of project?** (code / client / service / hardware / research / business)
2. **Project name and one-line description?**
3. **What is the goal?** (one sentence)
4. **Client name?** (only for client/service types)
5. **Primary languages/frameworks?** (determines which `.claude/rules/` files to generate)

If the user provides enough context to infer these answers, skip the questions and proceed.

### Step 2 — Choose Project Type

Each type defines its workspace directories and canonical files:

| Type | Label | Workspaces | Key Files |
|------|-------|-----------|-----------|
| **code** | Software Project | `src/`, `tests/`, `docs/` | `.env.example` |
| **client** | Client Project | `src/`, `client/`, `deliverables/`, `docs/` | `client/CONTRACT.md`, `client/COMMUNICATION.md` |
| **service** | API/Microservice | `src/`, `infrastructure/`, `client/`, `docs/` | `infrastructure/ARCHITECTURE.md`, `DEPLOYMENT.md`, `RUNBOOK.md`, `docs/HANDOFF.md` |
| **hardware** | Firmware/Electronics | `firmware/`, `schematics/`, `stl/`, `docs/` | `docs/BOM.md` |
| **research** | Research Project | `research/`, `experiments/`, `docs/` | `docs/THESIS.md` |
| **business** | Business/Revenue | `pipeline/`, `operations/`, `finances/`, `docs/` | `pipeline/LEADS.md`, `operations/PRICING.md`, `finances/REVENUE.md` |

### Step 3 — Generate Layer 0 (MEMORY.md)

The "DNS of the project." Always read first by any agent or session. Target ~800 tokens.

The template **includes the `AUTO:project-map` markers** so `auto-project-sync` Phase 1 can later drop a generated Project Map block into the file without touching the hand-written content.

```markdown
# {Project Name}

> {One-line description}

**Type:** {Project Type Label}
**Stage:** IDEA
**Goal:** {Goal statement}
**Client:** {Client name, if applicable}
**Created:** {YYYY-MM-DD}

## Project Memory

<!-- Hand-written session summaries go here. Dated bullets, append-only.
     auto-project-sync writes the auto-generated Project Map below this section. -->

## Folder Map

- `src/` — Source code
- `tests/` — Test suite
- `docs/` — Documentation and plans

## Conventions

- Project slug: `{slugified-name}`
- Canonical sources are marked with `(canonical)` in CONTEXT.md files
- Dependencies flow one way only (see CONTEXT.md for routing)

## Current State

- Stage: IDEA
- Blockers: none
- Next action: Review CONTEXT.md and begin work

<!-- AUTO:project-map:start -->
<!-- AUTO:project-map:end -->
```

### Step 4 — Generate Layer 1 (CONTEXT.md)

The "routing table." Pure task-to-workspace mapping. Target ~300 tokens. Does NO work itself.

The template **includes the `AUTO:routing-table` markers** so `auto-project-sync` Phase 1 can later drop the community-derived workspace table into the file.

```markdown
# Project Routing

> This file routes tasks to the right workspace.
> Read this once per session. Do not perform work here.

## Task Routing

| Task related to source code | -> `src/` |
| Task related to test suite | -> `tests/` |
| Task related to documentation | -> `docs/` |

## Rules

1. Every fact lives in ONE file (canonical source). Never duplicate.
2. Dependencies flow one way. If A references B, B must not reference A.
3. Load specific sections, not entire files. See workspace CONTEXT.md for guidance.

<!-- AUTO:routing-table:start -->
<!-- AUTO:routing-table:end -->
```

### Step 5 — Generate Layer 2 (workspace/CONTEXT.md files)

Each workspace gets its own CONTEXT.md (200-500 tokens) specifying:
- When to route here
- What to load when working in this workspace
- Key files with their canonical designations

Example for `src/CONTEXT.md`:
```markdown
## Workspace: src/

Code implementation lives here.

### When to route here
- Writing, reading, or modifying code
- Debugging or fixing bugs
- Adding features

### What to load
- README.md (if exists)
- Relevant source files by task
- tests/ for related test files
```

### Step 6 — Generate AGENTS.md, CLAUDE.md and .claude/

`AGENTS.md` is the entry file every model reads: Claude (through CLAUDE.md), Codex, Gemini/agy and pi all load it.
Write the project's instructions there once. In a new project `CLAUDE.md` holds the one line `@AGENTS.md` (an
existing CLAUDE.md: Step 10). Do not write `GEMINI.md` or any other per-model copy (agy already loads AGENTS.md; a
pointer would load it twice).

```
project/
├── AGENTS.md              # Entry file for every model: what this is, where things are, how to build and test
├── CLAUDE.md              # One line: @AGENTS.md
├── MEMORY.md              # Layer 0 — project identity
├── CONTEXT.md             # Layer 1 — workspace routing
├── graphify-out/          # Code map + live map (Step 8b; gitignored, local only)
├── .claude/
│   ├── docs/              # Referenced documentation (AGENTS.md @-includes these; code-graph.md from Step 8b)
│   ├── rules/             # Language/domain rules
│   └── settings.json      # Permission configuration
└── [workspaces]/
    └── CONTEXT.md         # Layer 2 — per-workspace guidance
```

**AGENTS.md format rules:**
- Keep under 150 lines total
- Use `@.claude/docs/<topic>.md` includes for detailed content
- Never inline content longer than 3 lines — it belongs in a referenced doc
- One fact, one place — cross-reference instead of duplicating
- Update counts when agents/tools/modules change

Example AGENTS.md:
```markdown
# {Project Name}

> {One-line description}. **{Language/framework}.**

## Documentation

@.claude/docs/architecture.md
@.claude/docs/conventions.md
@.claude/docs/code-graph.md

## Quick Commands

```bash
# start dev server
npm run dev

# run tests
npm test
```

## Key Files

1. `src/index.ts` — Entry point
2. `MEMORY.md` — Project identity (read first)
3. `CONTEXT.md` — Workspace routing
```

### Step 7 — Generate .claude/rules/ Files

Based on detected or specified languages/frameworks, generate relevant rule files:

- **Python projects:** `.claude/rules/python.md` — type hints, pathlib, async patterns, logging
- **TypeScript projects:** `.claude/rules/typescript.md` — strict mode, interfaces, const defaults, nullish coalescing
- **Dart/Flutter projects:** `.claude/rules/flutter.md` — widget conventions, state management, platform channels
- **C++/Firmware projects:** `.claude/rules/firmware.md` — memory allocation, ISR safety, task pinning
- **All projects:** `.claude/rules/tests.md` — test isolation, descriptive names, specific assertions

### Step 8 — Required Memory Files + Opt-in Artifacts

**Always create** these 5 files if they don't already exist (they're the backbone of every project):

| File | Why | Seed content |
|---|---|---|
| `MEMORY.md` | Project DNS, Layer 0 | Already generated in Step 3 |
| `CONTEXT.md` | Routing, Layer 1 | Already generated in Step 4 |
| `AGENTS.md` + `CLAUDE.md` | Instructions for every model | Already generated in Step 6 |
| `TODO.md` (or `docs/TODO.md` if `docs/` exists) | Task tracker | `# TODO\n\n- [ ] [YYYY-MM-DD] (none yet)\n` |
| `CHANGELOG.md` | Change log | `# Changelog\n\nAll notable changes to this project.\n` |

**Interactively offer** opt-in artifacts (ask Y/N for each; only ask if existing project doesn't already have one):

| Artifact | Default | What it is |
|---|---|---|
| `docs/lessons-learned.md` | **Y** | Per-session takeaways, auto-appended by sync |
| `docs/JOURNAL.md` | N | Free-form working journal (longer than lessons) |
| `docs/PROBLEMS.md` | N | Running list of open problems |
| `docs/plans/` directory + `docs/plans/README.md` | **Y** | Multi-step plan documents (Van Clief) |
| Per-workspace `CONTEXT.md` in each Layer 2 dir | N for v1 | Mentioned in Step 5, but mark as future option |

After Y/N round, **write `.jarvis/memory-files.json`** capturing the chosen registry. Shape:

```json
{
  "version": 1,
  "memory_files": [
    {"path": "MEMORY.md", "role": "project_dns", "auto_block": true},
    {"path": "CONTEXT.md", "role": "routing", "auto_block": true},
    {"path": "AGENTS.md", "role": "instructions", "auto_block": false},
    {"path": "TODO.md", "role": "todo", "append_dated": true},
    {"path": "CHANGELOG.md", "role": "changelog", "append_dated": true},
    {"path": "docs/lessons-learned.md", "role": "lessons", "append_dated": true},
    {"path": "docs/plans", "role": "plans_dir"},
    {"path": "graphify-out", "role": "code_map"}
  ]
}
```

Only include entries for files/dirs that actually got created (or already existed). Future runs of `auto-project-sync` consult this registry — never re-scan.
The `code_map` entry is added by Step 8b, only once `graphify-out/graph.json` exists.

### Step 8b — Code map and live map (projects with source code)

Every project that holds source code gets a code map, so agents ask the map before they grep and the human can open
the same map as a page. This uses the `code-map` skill's scripts and graphify (`graphifyy` on PyPI, Apache-2.0).
Skip this step for projects with no source files yet (a fresh `business` or `research` project); a later
auto-project-sync picks it up once there is code and the step is run.

```bash
CODEMAP="$PLUGIN_DIR/skills/code-map/scripts/codemap.py"   # PLUGIN_DIR: see auto-project-sync Phase 1
python3 "$CODEMAP" install .    # graphify hooks, trail hook, .gitignore + .graphifyignore entries,
                                # rules in .claude/docs/code-graph.md, included from AGENTS.md
python3 "$CODEMAP" refresh .    # graph, .jarvis/code-graph.json sidecar, graphify-out/map.html
```

1. **Is graphify installed?** `refresh` prints `"status": "skipped"` when it is not. Installing it changes the
   human's machine, so ask once, in one line, and install only on their yes:
   `uv tool install "graphifyy[sql]"` (or `pipx install "graphifyy[sql]"`). On a no, skip the rest of this step
   and say in the report that the code map is not set up.
2. **Install, then refresh**, as above. `install` moves graphify's rules out of CLAUDE.md into
   `.claude/docs/code-graph.md` and adds `@.claude/docs/code-graph.md` to AGENTS.md's Documentation list, so every
   model reads the same rules (a CLAUDE.md that does not point at AGENTS.md keeps them where graphify put them).
3. **Register** `{"path": "graphify-out", "role": "code_map"}` in `.jarvis/memory-files.json`.
4. **Report** the live map's path, `graphify-out/map.html`, as something the human can open. It stays on their
   machine: `graphify-out/` is gitignored and nothing is uploaded.

No model is called: the graph is built from the code's syntax with `GRAPHIFY_BACKEND=none`. Human-readable
community names are opt-in through a local model (`codemap.py build --label ollama`); never point the labeler at
a hosted model for private or client code without the human's yes.

### Step 9 — Run auto-project-sync once

After scaffolding finishes, **invoke `auto-project-sync` exactly once** to populate the AUTO blocks. Step 8b wrote
the code graph sidecar at `.jarvis/code-graph.json`, so Phase 1 fills in the Project Map and Routing Table now. If
Step 8b was skipped, the AUTO blocks stay empty; that's fine, they fill on a later run once a code map exists
(Step 8b, or JARVIS's `analyze_codebase`, which writes the same sidecar).

Skip this step if scaffolding into an existing project that already has its own sync workflow.

### Step 10 — Handle Existing Projects (Cautious Retrofit)

When scaffolding into an existing project:

1. **Scan** for existing MEMORY.md, CONTEXT.md, .claude/ directory
2. **Never overwrite** existing files — only fill gaps
3. **Preserve** any existing structure that already serves the same purpose
4. **Report** what was created vs. what was skipped (with reasons)
5. **Suggest** improvements to existing files without modifying them
6. **Entry file** (always): when the project has an `AGENTS.md` (written by Step 6 or already there; an existing
   one is kept as it is), an existing `CLAUDE.md` that does not include it gets `@AGENTS.md` as its first line
   (nothing else changes), and an existing `.jarvis/memory-files.json` is updated by the registry
   rule in `auto-project-sync` Phase 0. These two are exceptions to "never overwrite".
7. **Code map** (Step 8b): offer it once in the report when the project has source code and no
   `graphify-out/graph.json`, and run it on the human's yes. `install` merges into an existing
   `.claude/settings.json` and `.gitignore` and adds one include line to AGENTS.md; say so before you run it. A
   `.jarvis/code-graph.json` that another tool wrote (no `"source": "graphify"`) is kept: `refresh` leaves it
   alone and reports `"sidecar": "skipped"`. A project that already has `graphify-out/` only needs `refresh`.

## Project Lifecycle Stages

Projects progress through these stages (update MEMORY.md as they advance):

1. **IDEA** — Concept, not started
2. **PLANNING** — Scoping, designing
3. **ACTIVE** — In development / execution
4. **REVIEW** — Client review or QA
5. **DELIVERED** — Handed off to client
6. **MAINTENANCE** — Ongoing support
7. **ARCHIVED** — No longer active

## Key Principles

- **Canonical sources**: every fact lives in ONE place, marked with `(canonical)`
- **One-way dependencies**: A can reference B, but B must never reference A back
- **Selective loading**: load specific sections of files, never dump entire files into context
- **Layer discipline**: MEMORY.md is identity, CONTEXT.md is routing, workspace CONTEXT.md is guidance, content files are the work
- **Token budgets**: Layer 0 ~800 tokens, Layer 1 ~300 tokens, Layer 2 200-500 tokens each
