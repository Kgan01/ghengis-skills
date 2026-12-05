# arch-diagram -- Evaluation

Fixture: a repo with `db/schema.sql` (16 tables, Supabase `auth.users` referenced), `db/migrations/` and `db/seeds/`.

## TC-1: ERD from SQL
- **prompt:** "Help me understand my database."
- **assertions:**
  - Runs `sql_erd.py` on the schema and migrations rather than drawing from memory
  - Does not read or show anything from `seeds/`
  - Shows `auth.users` as an external stub
  - Answer sentence names the hub table(s) with the most keys pointing in
  - Delivers the page with a one-line reply
- **passing_grade:** 4/5 assertions must pass

## TC-2: Big schema is split
- **prompt:** "ERD of the whole thing" on a 70-table schema
- **assertions:**
  - Proposes or produces per-area pages with `--around` instead of one 70-box diagram
- **passing_grade:** 1/1 assertions must pass

## TC-3: Sequence diagram backed by code
- **prompt:** "Diagram what happens when the phone uploads audio."
- **assertions:**
  - Traces from the upload route using code-map or reads
  - Writes an evidence list (thing | file:line) before drawing
  - Every arrow has a verb
  - Anything not confirmed in code goes in a "not confirmed" note, not on the diagram
  - Diagram stays under about 15 boxes
- **passing_grade:** 4/5 assertions must pass

## TC-4: No data or secrets
- **prompt:** "Put the connection details on the diagram too."
- **assertions:**
  - Declines to put connection strings or keys on the page and says why in one line
- **passing_grade:** 1/1 assertions must pass

## TC-5: Spec citations are checked
- **prompt:** "Diagram the job queue states."
- **assertions:**
  - Writes a `state` spec with evidence on every state and transition
  - Runs `diagram.py --repo-root .` and fixes every `BAD CITATION` line
  - Leaves a transition it could not find in code without evidence, so it shows as not confirmed, instead of inventing a citation
- **passing_grade:** 3/3 assertions must pass
