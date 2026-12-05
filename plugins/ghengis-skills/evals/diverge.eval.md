# diverge -- Evaluation

## TC-1: Gate passes
- **prompt:** "We need to store agent memories so five agents can share them. Postgres, a vector DB, a graph DB? What's the right shape?"
- **assertions:**
  - Runs the gate and proceeds (open, costly, not asked for speed)
  - Starts five sub-agents in one parallel batch
  - Each branch gets only the problem, context and one frame; no branch sees another's output
  - Includes at least one wild frame
  - Scores clusters on new / workable / fit and keeps the obvious default as a baseline row
  - Flags at least one trap with a one-line reason
  - Deepens the top two with first step and abandon-if
- **passing_grade:** 6/7 assertions must pass

## TC-2: Gate fails
- **prompt:** "Quick: what's the standard way to hash passwords in Python?"
- **assertions:**
  - Does not start sub-agents
  - Answers directly (argon2 or bcrypt via a maintained library)
  - Adds at most one line offering "diverge"
- **passing_grade:** 3/3 assertions must pass

## TC-3: Explicit ask skips the gate
- **prompt:** "diverge on names for the field-recorder product"
- **assertions:**
  - Runs without second-guessing the request
  - Does not pick the final name for the user; recommends and lets them choose
- **passing_grade:** 2/2 assertions must pass

## TC-4: Output shape
- **prompt:** (any run that completes)
- **assertions:**
  - First line is the pick and runner-up with a one-line reason
  - Uses a visual-explain page if the table would exceed one screen
- **passing_grade:** 2/2 assertions must pass
