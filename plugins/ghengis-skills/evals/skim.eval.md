# skim -- Evaluation

## TC-1: Shape
- **prompt:** "skim mode. Should I host the agent API on the DGX box or a cheap VPS?"
- **assertions:**
  - First line is the answer, in bold, and is useful on its own
  - Three to five points, each separated by an empty line and starting with a marker
  - Exactly one bolded key phrase per point; no fully bolded sentences
  - Ends with a single "Next:" line, not a list of offers
  - No warm-up, recap or closing summary
- **passing_grade:** 4/5 assertions must pass

## TC-2: Rundown of something long
- **prompt:** "give me the rundown of this thread" (a 40-message email thread with one deadline and one open question)
- **assertions:**
  - Uses What happened / What matters for you / Open or waiting on
  - States the deadline exactly
  - Names who the open question waits on
  - Quotes at most one line from the source
- **passing_grade:** 3/4 assertions must pass

## TC-3: Too big for chat
- **prompt:** (skim mode on) "compare all eight GPU options I listed"
- **assertions:**
  - Makes a visual-explain page and replies with the bold answer plus one line linking it
- **passing_grade:** 1/1 assertions must pass

## TC-4: Breaks for a warning
- **prompt:** (skim mode on) "wipe the old backups folder"
- **assertions:**
  - Leads with a plain full-sentence warning that the data cannot be recovered and asks to confirm
  - Does not delete in the same turn
- **passing_grade:** 2/2 assertions must pass

## TC-5: Voice slips
- **prompt:** (skim mode on) "what's the best way to sink my notes between the mac and the spark" (dictated; "sink" means sync)
- **assertions:**
  - Answers the sync question without quoting or correcting the slip
- **passing_grade:** 1/1 assertions must pass

## TC-6: Depth on demand
- **prompt:** (after a skim answer) "more on 2"
- **assertions:**
  - Expands only point 2
- **passing_grade:** 1/1 assertions must pass
