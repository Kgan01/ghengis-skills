---
name: code-tour
description: Use when a person (the owner, a new teammate, a client reviewer) needs to understand how a codebase hangs together -- "walk me through this repo", "onboard me", "what are the main parts", "where would I start" -- builds a short guided tour from the code-map graph and delivers it as one visual page, reading outlines rather than whole files
allowed-tools: Read Grep Glob Bash Write
---

# Code Tour

A tour of a codebase for a person, built from the same graph the agents use. It answers "what are the parts, how do they talk, and where do I start" in one page they can read in five minutes.

Inspired by Understand Anything (MIT), which builds an LLM-written knowledge graph with layers and a guided tour. This skill reaches the same goal differently: it reuses the parser-built `code-map` graph (no model cost to build, no extra graph to keep fresh) and writes only the tour itself.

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
6. **Draw it.** One `visual-explain` page:
   - Top: the answer in one sentence ("A FastAPI server routes requests to agents, which store memory in Postgres; the Flutter app talks only to the server.") and a diagram of the parts with verb-labelled arrows.
   - Then the stops as numbered steps, each with its file path and line, the two sentences, and the `graphify` command to dig further.
   - Then hazards, then "first three things to read".
   - Link the live map (`code-map`'s `map.html`) for exploring beyond the tour.
7. **Reply with one line and the page path.** No tour text in the chat.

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
