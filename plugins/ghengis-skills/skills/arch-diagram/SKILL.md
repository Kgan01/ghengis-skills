---
name: arch-diagram
description: Use when the human wants a diagram of a real system -- database schema / ERD, request sequence, data flow, component architecture, state machine -- and it must match the code, not memory; traces the code first, cites file:line for every box and arrow, generates schema diagrams straight from SQL with sql_erd.py, and delivers a Mermaid diagram on a visual page
allowed-tools: Read Grep Glob Bash Write
---

# Arch Diagram

Diagrams that are true to the code. Every box and every arrow comes from something you read, and the page says where.

Inspired by Archify (tt-a1i, Apache-2.0): diagrams typed by question (architecture, sequence, data flow, state, ERD) and backed by repository evidence. This skill keeps that idea and drops the heavy renderer: Mermaid on a `visual-explain` page, plus one generator for the diagram people ask for most, the database.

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

## Other Diagrams: Trace, Then Draw

1. **Scope.** One question, one diagram. "The login flow", not "the backend".
2. **Trace in the code.** Start at the entry point (route, handler, CLI command). Use `code-map` (`graphify callees <handler>`, `graphify path A B`) to follow it; read only the lines it points to.
3. **Write an evidence list first**, one line per box or arrow: `api/auth.py:42 login() calls AuthService.verify()`. Anything you cannot point to does not get drawn. Guesses go in a separate "not confirmed" note under the figure.
4. **Draw.** Arrows carry verbs (`calls`, `writes`, `publishes`, `polls 30s`). Boundaries (process, network, trust) are `subgraph`s. Keep it under about 15 boxes; split if bigger.
5. **Page.** Put the diagram on a `visual-explain` page: the answer sentence on top, the figure, then the evidence list as a table (`thing | file:line`). Run `check_page.py`.
6. **Reply** with one line and the path.

## Rules

- **Code over memory.** If the code and a doc or your recollection disagree, draw the code and note the difference.
- **No data, no secrets.** Names of tables, columns, functions and services only. Never sample rows, connection strings, keys or values from config.
- **Mermaid IDs are plain words.** Replace dots and dashes in names (`auth.users` becomes `auth_users`); put the real name in a label.
- **Say what is missing.** Dynamic dispatch, reflection, config-driven routing and cross-repo calls often hide edges. Say so under the figure instead of drawing a confident line.

## Related

- `code-map`: the graph used to trace calls; the live map for whole-repo dependency views
- `visual-explain`: page rules and the CSS kit `sql_erd.py` inlines
- `code-tour`: a guided walkthrough that can embed these diagrams
