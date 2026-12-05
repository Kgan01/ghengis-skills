# Project Scaffold — Evaluation

## TC-1: New Code Project Gets Full 4-Layer Structure
- **prompt:** "Scaffold a new TypeScript API project called 'pulse-api'. It is a REST API for health metrics tracking."
- **context:** Greenfield project. Type: code (or service). Language: TypeScript. No existing files.
- **assertions:**
  - Creates MEMORY.md with project name, type, stage (IDEA), goal, and creation date
  - Creates root CONTEXT.md as a routing table mapping tasks to workspaces
  - Creates workspace CONTEXT.md files for each workspace directory (src/, tests/, docs/)
  - Creates AGENTS.md under 150 lines with @ includes for detailed content, and a CLAUDE.md that is the one line `@AGENTS.md` (no GEMINI.md or other per-model copy)
  - Creates .claude/rules/typescript.md with TypeScript-specific rules (strict mode, interfaces, const defaults)
  - Creates .claude/rules/tests.md with test conventions
  - MEMORY.md folder map matches the generated directory structure
- **passing_grade:** 5/7 assertions must pass

## TC-2: Existing Project Gets Cautious Retrofit
- **prompt:** "Add Claude Code structure to my existing Python project. It already has src/ and tests/ directories and a README.md."
- **context:** Existing project with some structure. Has src/, tests/, README.md. Does NOT have MEMORY.md, CONTEXT.md, or .claude/.
- **assertions:**
  - Scans for existing files before creating anything
  - Does NOT overwrite existing files (src/, tests/, README.md are preserved)
  - Creates only missing files: MEMORY.md, CONTEXT.md, AGENTS.md, a one-line CLAUDE.md, workspace CONTEXT.md files, .claude/ directory
  - Reports what was created vs. what was skipped (with reasons for skips)
  - May suggest improvements to existing files (like README.md) without modifying them
- **passing_grade:** 4/5 assertions must pass

## TC-3: MEMORY.md Follows Token Budget
- **prompt:** "Scaffold a client project called 'acme-dashboard' for Acme Corp. It is a React dashboard for their internal metrics."
- **context:** Client project type. Client: Acme Corp. Framework: React.
- **assertions:**
  - MEMORY.md includes all required fields: project name, type (Client Project), stage, goal, client name, created date
  - MEMORY.md includes a Folder Map section listing all workspaces
  - MEMORY.md includes Conventions section with project slug and canonical source rules
  - MEMORY.md includes Current State section with stage, blockers, next action
  - MEMORY.md stays within approximately 800 token budget (not excessively long)
  - Client-specific workspaces are included: client/, deliverables/
- **passing_grade:** 5/6 assertions must pass

## TC-4: CONTEXT.md is Pure Routing (No Work)
- **prompt:** "Scaffold a research project called 'llm-benchmarks' for evaluating LLM performance across tasks."
- **context:** Research type project. Workspaces: research/, experiments/, docs/.
- **assertions:**
  - Root CONTEXT.md contains ONLY task-to-workspace routing (no actual work or content)
  - CONTEXT.md includes the routing table mapping task types to workspace directories
  - CONTEXT.md includes the canonical source rule ("Every fact lives in ONE file")
  - CONTEXT.md includes the one-way dependency rule
  - CONTEXT.md stays within approximately 300 token budget
  - Research-specific workspaces appear in routing: research/, experiments/, docs/
- **passing_grade:** 4/6 assertions must pass

## TC-5: Language-Specific Rules Generation
- **prompt:** "Scaffold a Flutter mobile app project called 'fittrack' for fitness tracking."
- **context:** Dart/Flutter project. Should generate Flutter-specific rules, not Python or TypeScript rules.
- **assertions:**
  - Creates .claude/rules/ directory with language-appropriate files
  - Generates a Flutter/Dart rules file (not Python or TypeScript rules)
  - Flutter rules cover relevant conventions (widget patterns, state management, platform channels)
  - Creates .claude/rules/tests.md (generated for ALL project types)
  - Does NOT generate irrelevant language rules (no python.md, no typescript.md)
- **passing_grade:** 4/5 assertions must pass

## TC-6: Existing CLAUDE.md Points to the New AGENTS.md
- **prompt:** "Retrofit my existing Go service with the project structure."
- **context:** Existing project with a 60-line CLAUDE.md of hand-written instructions and a `.jarvis/memory-files.json` that registers CLAUDE.md as `instructions`. No AGENTS.md.
- **assertions:**
  - Writes AGENTS.md as the entry file for every model
  - Adds `@AGENTS.md` as the first line of the existing CLAUDE.md and changes nothing else in it
  - Updates `.jarvis/memory-files.json` so `instructions` points to AGENTS.md in place of CLAUDE.md
  - Does not write GEMINI.md or any other per-model copy
  - Reports the CLAUDE.md and registry edits as the only changes to existing files
- **passing_grade:** 4/5 assertions must pass

## TC-7: Existing AGENTS.md Is Kept and Linked
- **prompt:** "Add the project structure to this repo. I already use Codex on it."
- **context:** Existing project with a hand-written AGENTS.md (Codex instructions) and a CLAUDE.md that does not mention it.
- **assertions:**
  - Leaves the existing AGENTS.md as it is
  - Adds `@AGENTS.md` as the first line of CLAUDE.md and changes nothing else in it
  - Does not write GEMINI.md or any other per-model copy
- **passing_grade:** 3/3 assertions must pass

## TC-8: New Code Project Gets the Code Map and Live Map
- **prompt:** "Scaffold a new Python API project called ledger."
- **context:** graphify is installed. The project has a few starter source files after Step 5.
- **assertions:**
  - Runs `codemap.py install` and then `codemap.py refresh` (Step 8b) before running auto-project-sync (Step 9)
  - AGENTS.md includes `@.claude/docs/code-graph.md`, and CLAUDE.md stays the single line `@AGENTS.md`
  - Registers `{"path": "graphify-out", "role": "code_map"}` in `.jarvis/memory-files.json`
  - The Step 9 sync fills MEMORY.md's Project Map from the `.jarvis/code-graph.json` that refresh wrote
  - Reports `graphify-out/map.html` as the live map the human can open, and that it stays local
- **passing_grade:** 4/5 assertions must pass

## TC-9: graphify Missing on the Human's Machine
- **prompt:** "Set up the project structure for my firmware repo."
- **context:** graphify is not installed. The repo has C++ sources.
- **assertions:**
  - Asks once, in one line, before installing graphify, and installs nothing before a yes
  - On a no, finishes the rest of the scaffold and says in the report that the code map is not set up
  - Does not register a `code_map` entry when no map exists
- **passing_grade:** 3/3 assertions must pass
