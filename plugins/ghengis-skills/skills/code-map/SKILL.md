---
name: code-map
description: Use when working in a repo large enough that reading files blind wastes context -- builds and keeps one shared code graph (via graphify) that agents query before reading and that the human can open as a live map, with freshness checks, a token budget on answers, a trail of what agents looked at, and multi-repo merging
allowed-tools: Read Grep Glob Bash
---

# Code Map

One map of the code, shared by every agent and the human. Agents ask the map before they open files; the human opens the same map in a browser and sees what the agents have been looking at.

The engine is [graphify](https://pypi.org/project/graphifyy/) (Apache-2.0), used as a dependency, not vendored. This skill adds the working rules, a freshness check, a budgeted ask, a human-sized map page and an agent trail on top.

## When to Use

- A repo with more than a few hundred files, or one you have not worked in this session
- Before a change that touches code you have not read ("who calls this?", "where does X live?")
- When the human asks "show me how this is laid out" or "what have the agents been touching?"
- When work spans several repos that should be read as one system

## When NOT to Use

- A small repo or a single known file: just read it
- Questions about text content (docs, data files): grep is faster
- When graphify is not installed and the human has not agreed to install it (installs on their machine need their yes)

## Setup (once per repo)

```bash
uv tool install "graphifyy[sql]"          # or: pipx install "graphifyy[sql]"
python3 scripts/codemap.py install        # hooks + CLAUDE.md section + trail hook
python3 scripts/codemap.py build          # graphify-out/ is local; keep it gitignored
```

`install` runs `graphify claude install`, rewrites any absolute path it wrote to the bare `graphify` command (so the settings file works on every machine), adds the trail hook, and adds `graphify-out/` to `.gitignore`.

Noisy folders (vendored JS, sprites, generated code) go in `.graphifyignore`, one glob per line, same syntax as `.gitignore`.

## The Rules for Agents

1. **Ask before you read.** For "where/what/who calls" questions, run the map first:
   `graphify query "<question>" --budget 1500`, `graphify def <Name>`, `graphify callers <Name>`, `graphify outline <file>`.
   Read a file only after the map points at it, and read the lines it points at, not the whole file.
2. **Check freshness first.** `python3 scripts/codemap.py status`. If it says stale, run `graphify update .` (seconds, no model cost) before trusting answers about changed files.
3. **Keep answers small.** Always pass a `--budget`. Start at 1500 tokens; raise it only when the answer is cut off and you still need it.
4. **Trust levels.** Edges marked `EXTRACTED` come from the parser. `INFERRED` edges are guesses with a confidence score: verify them in the source before you act on one.
5. **Say what the map said.** When the map answered, say so in one line ("map: 3 callers, all in api/"). The human can then open the same view.
6. **Update after edits.** After a batch of changes, `graphify update .` so the next agent sees them.

## For the Human: the Live Map

```bash
python3 scripts/mapview.py graphify-out/graph.json -o graphify-out/map.html
```

One self-contained page:

- Modules (folders, cut at whatever depth gives a readable 25 to 60 modules; `--depth N` to force one) as circles sized by symbol count, lines weighted by calls and imports between them
- Search box; click a module to see its files, its busiest symbols and ready-to-paste `graphify` commands
- **Agent trail overlay**: modules agents have read or queried recently glow, so you can see where the work has been
- Light and dark modes follow the system

`graphify export html` still gives the full symbol-level graph; it is too dense to read on a big repo, which is why `mapview.py` exists.

## Agent Trail

`scripts/trail.py` is a PostToolUse hook. When an agent reads a file, greps, or runs a `graphify` command in a repo that has `graphify-out/`, it appends one JSON line to `graphify-out/trail.jsonl`. It is silent, never blocks a tool, and does nothing in repos without a map. `mapview.py` reads the trail to draw the overlay. Delete the file to reset it.

## Several Repos as One System

```bash
(cd repo-a && graphify . && graphify cluster-only .)
(cd repo-b && graphify . && graphify cluster-only .)
graphify merge-graphs repo-a/graphify-out/graph.json repo-b/graphify-out/graph.json --out merged/graph.json
python3 scripts/mapview.py merged/graph.json -o merged/map.html
```

## Naming Communities With a Local Model

Community names default to the busiest symbol or file. For human-readable names without sending code anywhere, `python3 scripts/codemap.py build --label ollama` labels them with a local Ollama model. Never point the labeler at a hosted model for private or client code without the human's yes.

## Commands at a Glance

| Need | Command |
|------|---------|
| Is the map current? | `codemap.py status` |
| Budgeted answer | `codemap.py ask "<question>" --budget 1500` |
| Definition / callers / callees | `graphify def X` / `graphify callers X` / `graphify callees X` |
| File outline | `graphify outline path/to/file` |
| How two things connect | `graphify path A B` |
| Refresh after edits | `graphify update .` |
| Human map | `mapview.py graphify-out/graph.json -o graphify-out/map.html` |

## Related Skills

- `code-tour`: turns this map into a guided walkthrough for a person
- `arch-diagram`: diagrams of one slice (a schema, a flow) backed by the code
- `code-intelligence`: the reasoning method; this skill is the tool it reaches for
- `visual-explain`: the page conventions `mapview.py` follows
