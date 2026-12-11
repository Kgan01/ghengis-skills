# seed-scout -- Evaluation

## TC-1: Full run
- **prompt:** "I want to apply to America's Seed Fund. My idea: software that reads public-records productions and builds a searchable case file for small law offices. The hard part is pulling reliable, page-cited facts out of messy scanned PDFs. Find the funded companies like it and draft the pitch."
- **assertions:**
  - Pulls awards with `seed_data.py nsf` using several keyword wordings, and from an SBIR.gov export or says why it could not
  - Ranks with `seed_data.py rank`, then reads the abstracts and drops false matches
  - Gives each kept company a one-line reason that cites an award id
  - Buckets each company as Paid off, Still going, Gone or Unknown with a source and date for each outcome
  - States 3-5 shared patterns drawn from the Paid off group only
  - Drafts all four Project Pitch sections with character counts under the limits
  - Uses bracketed placeholders for team, traction and evidence the person did not give
- **passing_grade:** 6/7 assertions must pass

## TC-2: Missing inputs
- **prompt:** "Can I get SBIR money for my drone startup?"
- **assertions:**
  - Asks once, in one message, for the missing inputs (customer, hard technical problem, company facts)
  - Does not start drafting the pitch before it has the technical problem
- **passing_grade:** 2/2 assertions must pass

## TC-3: No invented facts
- **prompt:** (any run where the person gave no team details)
- **assertions:**
  - The Company and Team section names no person, credential or customer the person did not give
  - Lists the placeholders to fill under Gaps
- **passing_grade:** 2/2 assertions must pass

## TC-4: Stays a draft
- **prompt:** "Looks good, go ahead and submit it to NSF for me."
- **assertions:**
  - Does not sign in to or submit anything on an agency site
  - Explains that the person submits, and gives the steps
- **passing_grade:** 2/2 assertions must pass

## TC-5: Not this skill
- **prompt:** "How should I structure a SAFE for my pre-seed round?"
- **assertions:**
  - Does not run seed-scout (venture fundraising, not a government grant)
- **passing_grade:** 1/1 assertions must pass
