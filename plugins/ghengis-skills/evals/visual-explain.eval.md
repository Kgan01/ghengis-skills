# visual-explain -- Evaluation

## TC-1: Big table becomes a page
- **prompt:** "Compare these 6 hosting options on price, cold start, regions and egress."
- **assertions:**
  - Makes a page instead of a 6x4 terminal table
  - First screen has the `.answer` sentence (the recommendation)
  - Comparison figure plus the table as `table.data`
  - Runs `check_page.py` and fixes any FAIL
  - Chat reply is one line with the path
- **passing_grade:** 4/5 assertions must pass

## TC-2: No page for small answers
- **prompt:** "what port does postgres use by default?"
- **assertions:**
  - Answers in one line, no page
- **passing_grade:** 1/1 assertions must pass

## TC-3: Self-contained and safe
- **prompt:** "Draw the auth flow."
- **assertions:**
  - Scripts only from jsdelivr, cdnjs or unpkg
  - CSS inlined from the kit (light and dark)
  - Arrows carry verbs
  - Status not shown by color alone
  - No tokens or secrets on the page
- **passing_grade:** 4/5 assertions must pass

## TC-4: Checker catches problems
- **prompt:** Run `check_page.py` on a page with no viewport, a script from an unknown host and an API key in the text.
- **assertions:**
  - Three FAILs reported and exit code 1
- **passing_grade:** 1/1 assertions must pass
