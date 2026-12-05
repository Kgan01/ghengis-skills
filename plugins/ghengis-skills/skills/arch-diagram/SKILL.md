---
name: arch-diagram
description: Use when the human wants a diagram of a real system -- database schema / ERD, request sequence, data flow, component architecture, state machine -- and it must match the code, not memory; traces the code, cites file:line for every box and arrow and checks the citations with diagram.py, generates schema diagrams straight from SQL with sql_erd.py, and delivers an explorable page
allowed-tools: Read Grep Glob Bash Write
---

# Arch Diagram

Diagrams that are true to the code. Every box and every arrow comes from something you read, and the page says where.

Inspired by Archify (tt-a1i, Apache-2.0): diagrams typed by question (architecture, sequence, data flow, state, ERD) and backed by repository evidence. This skill keeps that idea with its own lighter tools: `diagram.py` checks a diagram spec against the repo and renders it with Mermaid, and `sql_erd.py` generates the diagram people ask for most, the database.

## Pick the Diagram From the Question

| Question | Diagram | Mermaid |
|----------|---------|---------|
| "What tables do we have / how is the data shaped?" | ERD | `erDiagram` (use `sql_erd.py`) |
| "What happens when X is called?" | Sequence | `sequenceDiagram` |
| "Where does this data go?" | Data flow | `flowchart LR` |
| "What are the parts and how do they talk?" | Architecture | `flowchart TB` with `subgraph` per boundary |
| "What states can an order/job/ticket be in?" | State | `stateDiagram-v2` |
| "What depends on what?" | Dependency | use `code-map`'s live map instead; it scales past what Mermaid can draw |

## Database: Generate, Don't Draw

```bash
python3 scripts/sql_erd.py path/to/schema.sql path/to/migrations/ -o .pages/erd.html --title "App database"
python3 scripts/sql_erd.py db/ --around orders --hops 1 -o .pages/orders.html   # one corner of a big schema
python3 scripts/sql_erd.py db/ --mermaid      # raw Mermaid, to paste into docs
python3 scripts/sql_erd.py db/ --json         # parsed tables and keys, for an agent to reason over
```

- Reads `CREATE TABLE`, `ALTER TABLE ... ADD COLUMN / ADD CONSTRAINT / DROP COLUMN` and `DROP TABLE`, in file-name order, so a migrations folder replays correctly.
- Skips `seeds/` and `fixtures/` folders: those hold data, and data does not go on pages.
- Tables referenced but defined elsewhere (for example `auth.users` in Supabase) show as stubs.
- Keys are always shown; other columns are capped with `--max-cols` so big tables stay readable.
- Above about 30 tables, make one page per area with `--around` rather than one unreadable diagram.
- ORM models instead of SQL (Prisma, SQLAlchemy, Django)? Read the model files and write the `erDiagram` by hand, same rules below.

Then read the page's summary table: the tables with the most keys pointing in are the hubs of the data model, and the ones to be careful changing.

## Other Diagrams: Trace, Write a Spec, Render

1. **Scope.** One question, one diagram. "The login flow", not "the backend".
2. **Trace in the code.** Start at the entry point (route, handler, CLI command). Use `code-map` (`graphify callees <handler>`, `graphify path A B`) to follow it; read only the lines it points to.
3. **Write a spec as you trace** (`flow`, `sequence` or `state`; schema at the top of `scripts/diagram.py`). Every box and arrow gets `"evidence": "path/to/file.py:42"`. Arrows get a verb (`calls`, `writes`, `publishes`, `polls 30s`). Boundaries (process, network, trust) are groups. Something you believe but cannot point to keeps no evidence: it will be drawn dashed and listed as not confirmed.
4. **Render and check:**
   ```bash
   python3 scripts/diagram.py .pages/upload.json --repo-root . -o .pages/upload.html
   ```
   It refuses a broken spec (unknown ids, arrows without verbs, more than 30 boxes), checks each cited file exists and the line is inside it, and prints `BAD CITATION` for any that do not. Fix those, then re-run. `--strict` also fails on anything unconfirmed; `--mermaid` prints the Mermaid text for docs.
5. **The page** has the answer sentence, the figure (dashed = not confirmed), and an evidence table. Clicking a box jumps to its evidence row. Run `check_page.py`.
6. **Reply** with one line and the path.

The idea of typed, validated, repository-backed diagrams comes from Archify; `diagram.py` is this plugin's own, much smaller renderer on top of Mermaid.

## Rules

- **Code over memory.** If the code and a doc or your recollection disagree, draw the code and note the difference.
- **No data, no secrets.** Names of tables, columns, functions and services only. Never sample rows, connection strings, keys or values from config.
- **Mermaid IDs are plain words.** Replace dots and dashes in names (`auth.users` becomes `auth_users`); put the real name in a label.
- **Say what is missing.** Dynamic dispatch, reflection, config-driven routing and cross-repo calls often hide edges. Say so under the figure instead of drawing a confident line.

## Related

- `code-map`: the graph used to trace calls; the live map for whole-repo dependency views
- `visual-explain`: page rules and the CSS kit `sql_erd.py` inlines
- `code-tour`: a guided walkthrough that can embed these diagrams
