---
name: code-tour
description: Use when a person (the owner, a new teammate, a client reviewer) needs to understand how a codebase hangs together -- "walk me through this repo", "onboard me", "what are the main parts", "where would I start" -- builds a short guided tour from the code-map graph and delivers it as one visual page, reading outlines rather than whole files
allowed-tools: Read Grep Glob Bash Write
---

# Code Tour

A tour of a codebase for a person, built from the same graph the agents use. It answers "what are the parts, how do they talk, and where do I start" in one page they can read in five minutes.

Inspired by Understand Anything (MIT), which builds an LLM-written knowledge graph with layers, a guided tour and an explorer dashboard. This skill reaches the same goal differently: it reuses the parser-built `code-map` graph (no model cost to build, no extra graph to keep fresh), the agent writes only the tour, and `tour_page.py` is this plugin's own explorer page, which checks every stop against the graph.

## When to Use

- Someone new to the repo, including the owner after months away
- Before a big change, to agree on what the parts are called
- A reviewer or stakeholder who wants the shape, not the code

## When NOT to Use

- An agent that needs an answer: it should query `code-map` directly
- One function or one file: just explain it
- No graph yet and the human has not agreed to install graphify: fall back to `code-intelligence` (manual layer classification)

## Steps

1. **Fresh map.** `python3 ../code-map/scripts/codemap.py status`. If stale, `graphify update .`. If none, `codemap.py build`.
2. **Find the spine.** Read `graphify-out/GRAPH_REPORT.md`: the summary, the community hubs and the "god nodes" (most-connected symbols). Those are the candidate stops. Read the report with a line limit; it can be long.
3. **Group into 4 to 7 parts.** Merge communities into parts a person would name ("API server", "mobile app", "agents", "storage"). Use `code-intelligence`'s six layers as a check: every part should sit in one layer.
4. **Pick 5 to 8 stops**, in the order a request or a user action flows through the system (entry point first, storage last). For each stop:
   - `graphify outline <file>` for its shape; read only the 20 to 40 lines that matter.
   - `graphify callers <Symbol>` / `graphify callees <Symbol>` for how it connects.
   - Write what it does in two sentences and why it matters in one.
5. **Find the hazards.** The 3 to 5 most-connected symbols or largest modules are where changes ripple. Name them and say why.
6. **Write `tour.json`** (schema at the top of `scripts/tour_page.py`): title, the one-sentence answer, the parts (name, layer, modules, summary), the stops (title, file, symbol, what, why), hazards and read-first files.
7. **Build the explorer page:**
   ```bash
   python3 scripts/tour_page.py graphify-out/graph.json .pages/tour.json -o .pages/tour.html
   ```
   The page shows the answer, a module map coloured by part with the current stop ringed, and a step-through of the stops (arrow keys work). Each stop shows its real callers and callees from the graph, so the tour can be checked against the code by clicking.
8. **Fix every `CHECK` line it prints.** A stop whose file or symbol is not in the graph is marked "not found in code" on the page; correct the path or symbol, or drop the stop. Exit code 1 means something did not match.
9. **Run `check_page.py`, then reply with one line and the page path.** No tour text in the chat. Link the live map (`code-map`'s `mapview.py`) for exploring beyond the tour.

## Rules

- **Facts come from the graph or the code, not guesses.** If a part's purpose is unclear from the code, say "unclear" rather than invent one.
- **INFERRED edges get checked** in the source before they appear as arrows on the page.
- **Names: the code's own.** Use the names in the code and docs, not new ones, so the tour matches what people will grep for.
- **Small.** 5 to 8 stops. A tour that covers everything is a listing.
- **No secrets or client data on the page.** Config values, keys, sample records and anything under data or fixtures folders stay out. Paths and symbol names only.

## Output Skeleton

```
<one-sentence answer>
[diagram: parts and how they talk]
Tour
 1. <Part> -- path/to/entry.py:L40 -- what it does / why it matters -- `graphify callers X`
 ...
Where changes ripple: <symbol> (N links), ...
Read first: 1) ... 2) ... 3) ...
Explore: map.html
```

## Related

- `code-map`: the graph and live map this builds on
- `arch-diagram`: deeper diagrams of one slice (a schema, a sequence)
- `visual-explain`: page rules
