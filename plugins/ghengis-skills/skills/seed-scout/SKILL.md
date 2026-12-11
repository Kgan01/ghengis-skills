---
name: seed-scout
description: Use when someone wants US government seed money for a startup idea -- SBIR/STTR, "America's Seed Fund", NSF, NASA, DoD, USDA or NIH small-business grants -- finds the funded companies most like the idea in public award data, checks what became of each, places the idea against the ones that paid off, and drafts the NSF Project Pitch with placeholders instead of invented facts. Skip for venture rounds, loans or general fundraising advice
---

# Seed Scout

Every SBIR and STTR award is public: who got it, when, how much, and the abstract they wrote. That makes the shape of a winning application something you can look up rather than guess. This skill looks it up for one idea, follows the winners forward to see which ones turned into real companies, and drafts the first application from that pattern, using only facts the person gives.

SBIR/STTR money is a grant or contract, not equity and not a loan. NSF calls its program America's Seed Fund and starts every application with a short Project Pitch.

The idea came from a short social video that demoed a single prompt for this. No text or code was copied; the steps, script, rules and output here are this plugin's own.

## Before you start

You need four things. Ask once, in one message, for any that are missing:

1. **The idea** in one sentence.
2. **Who it is for** (the customer who pays, not every user).
3. **The hard technical problem.** NSF funds risky R&D, not engineering that is known to work.
4. **Facts about the company** the draft may use: team, stage, customers spoken to, anything already built. Whatever is not given stays a placeholder.

Default agency is NSF. If the person names another, use it for steps 1 to 3 and say that step 5 follows NSF's pitch format.

## Step 1: Gather the awards

`scripts/seed_data.py` (standard library only) turns both public sources into the same JSON lines shape. Each record keeps its source and award id so every later claim can cite it.

- **NSF Award Search API.** Run 3 to 6 searches with different wordings: the idea's own words, the technical core, the customer's field, and one broader term.
  ```
  python seed_data.py nsf --keyword "laser weeding" --keyword "weed detection robot" --keyword "precision agriculture" --since 2015 -o nsf.jsonl
  ```
  The API gives 25 results a page; the script pages and keeps only SBIR/STTR programs.
- **SBIR.gov, all agencies.** Export the award search at sbir.gov/awards (filter by year, and agency if useful) and normalize the file:
  ```
  python seed_data.py sbir awards.csv --since 2015 -o sbir.jsonl
  ```
  SBIR.gov's own API has been under maintenance at times; the export works without it.

If a source cannot be reached from where you run, say which one and carry on with the other. Never fill the gap with awards you remember.

## Step 2: Find the closest funded companies

```
python seed_data.py rank nsf.jsonl sbir.jsonl --idea "<the one-sentence idea plus the technical problem>" --top 40 -o candidates.json
```

The ranking is a word-overlap first pass, grouped by company. Read the top abstracts yourself, drop false matches, and keep up to 30. For each one write one line on **why it matches**, citing the award id. Fewer than 30 real matches is a finding, not a failure: say so.

## Step 3: Follow each company forward

For each company, check what happened after the award. Use the award data first (later phases, more awards), then the web. Run these checks in parallel batches (see `agent-teams`), one company per branch.

| Check | Evidence that counts |
|-------|----------------------|
| Reached Phase II | A Phase II award in the data |
| Raised outside money | A press release, filing or the investor's own page |
| Acquired | The buyer's or the company's announcement |
| Still selling | A live product page with a price or a way to buy |
| Gone | A dead site, a dissolution record, or a shutdown notice |

Put each company in one bucket: **Paid off** (Phase II plus at least one of money raised, acquired, still selling), **Still going**, **Gone**, or **Unknown**. Give the source and the date you read it for every outcome. An outcome you could not confirm is Unknown, never a guess. Keep the Gone ones in the table: they show what not to copy.

## Step 4: Place the idea

1. **What the winners share.** From the Paid off group only: how they framed the risk, who the first customer was, team makeup, which agency and topic, typical Phase I amount. Three to five patterns, each backed by at least two companies.
2. **Where the idea sits.** Score the idea and each Paid off company from 1 to 5 on technical risk and on market size, with one line of reason each, and chart it (`visual-explain`, or a scatter page). Say plainly where the idea is crowded, where it is thin, and what would set it apart.

## Step 5: Draft the NSF Project Pitch

Four sections, each held to NSF's character limit. Check seedfund.nsf.gov/project-pitch for the current limits before drafting; at the time of writing they are:

| Section | Limit |
|---------|-------|
| The Technology Innovation | 3,500 characters |
| The Technical Objectives and Challenges | 3,500 characters |
| The Market Opportunity | 1,750 characters |
| The Company and Team | 1,750 characters |

Count characters with code, not by eye. Then write a Phase I proposal outline in the shape the Paid off group used.

**The facts rule.** Every fact about the person's company comes from them. Anything else is a placeholder in brackets that says what is needed: `[TEAM: who leads the R&D, and their relevant background]`, `[EVIDENCE: number of growers interviewed]`. Never invent a team member, customer, pilot, patent, letter of support, revenue figure or test result. Facts about the field may come from the research, with their source.

## Output

Answer first, then the parts.

```
<One line: how crowded the field is, how the idea compares with the ones that paid off, and the one change that would most help its odds.>

Closest funded companies (n): table of company, agency, phase, years, amount, why it matches, outcome, source
What the winners share: 3-5 patterns
Where the idea sits: chart + 2-3 lines
Project Pitch draft: 4 sections with character counts, placeholders marked
Phase I outline
Gaps: sources that failed, outcomes left Unknown, placeholders to fill
```

Put a long table or the draft in a page or document rather than the terminal.

## Rules

- **Draft only.** Never create an account on, sign in to, or submit to NSF or any agency site. The person submits. NSF takes one pending pitch per company at a time, so a careless submission costs a cycle.
- **Cite award ids** for every match, and a source and date for every outcome.
- **Public data only.** No scraping behind sign-ins.
- **Large files stay out of git.** The SBIR.gov export runs to hundreds of megabytes; keep it in a data folder the project ignores.

## Related

- `deep-research`: use its gap analysis and red-team pass on the outcomes in step 3.
- `general-research`: quick look-ups for a single company.
- `agent-teams`: how to run the step 3 branches in parallel.
- `visual-explain`: the chart in step 4 and long tables.
- `report-writing`: when the result becomes a document for someone else.
