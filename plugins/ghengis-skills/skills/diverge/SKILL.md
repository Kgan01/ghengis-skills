---
name: diverge
description: Use when a design or naming question has several viable answers and the obvious one might be wrong -- architecture choices, public API or schema shape, product naming, a fuzzy bug with no known cause; runs isolated parallel idea branches under different frames, then scores, flags traps and deepens the best two. Skip for quick or canonical questions
---

# Diverge

The first three answers to a design question are the ones anyone would give in thirty seconds. Sometimes they are right. When the decision is expensive to get wrong, it is worth paying to look past them.

This skill splits the thinking into two phases that never mix: a wide generation phase with no critic, run as isolated parallel branches, then a focus phase that scores, prunes traps and deepens the winners.

Adapted from ADHD by Udit Akhourii (MIT). The two-phase loop and the isolation rule come from it; the frames, gate, scoring and output here are this plugin's own.

## Gate: Is It Worth It?

A run costs about 6 sub-agent calls and several times a normal answer. Run the gate first.

- **Explicit ask** ("diverge on this", "give me wild options", "/diverge"): skip the gate and run.
- Otherwise run only if **all three** hold:
  1. **Open.** A senior engineer would name more than one viable answer.
  2. **Costly if wrong.** Architecture, data model, public interface, a name customers will see, a bug whose cause is unknown after a first look.
  3. **Not asked for speed.** The human did not say quick, just, standard, simple, one-line.
- If the gate fails, answer directly. Add one line at most: "Say 'diverge' if you want a wider look."

## Phase 1: Generate (no critic)

1. Pick **five frames** from the table: at least three that fit the problem and at least one wild one.
2. Start **five sub-agents in parallel, in one message** (see `agent-teams`). Each one gets only: the problem, the context the human gave, its one frame, and this instruction:

   > Generate 6 short, distinct ideas from this frame. One sentence each. Do not judge, rank or hedge. Skip the three answers anyone would give first. Reply with a JSON array only: `[{"idea": "...", "why_this_frame": "..."}]`

3. **Isolation is the method.** Never run branches one after another, and never show one branch another branch's output. Branches that see each other converge, and you are back to one opinion with more steps.

### Frames

| Frame | Vantage |
|-------|---------|
| Deletion | What if the feature, layer or service did not exist? What breaks, and does it matter? |
| Operator at 3 a.m. | Who gets paged when this fails, and what would they have wanted built? |
| Ten times the load | Same design at 10x users, data or agents. What gives first? |
| Zero budget | No new services, no new dependencies, no money. |
| Offline first | The network is gone or slow. What still works? |
| Adversary | Someone wants to misuse or break this. Where do they push? |
| Newcomer in six months | Someone new has to change this without you. What do they need? |
| Data outlives code | The schema and the records will last longer than every line of code. Design for that. |
| Another field | How would a librarian, a logistics planner or a nurse triage this? |
| Reverse it | Flip the main assumption (push vs pull, sync vs async, client vs server). |
| Wild: a child explains it | Explain the system in words a ten-year-old uses. What is unnecessary? |
| Wild: speedrunner | The shortest path to done, rules bent but not broken. |

## Phase 2: Focus (critic on)

After every branch returns:

1. **Merge and cluster.** Combine near-duplicates. Note which frames produced the same idea independently: that is signal.
2. **Score** each cluster 0 to 10 on three axes: **new** (distance from the default answer), **workable** (could ship with what exists), **fit** (solves the stated problem). Keep the obvious default in the list as a baseline row.
3. **Flag traps.** An idea that looks good but hides a cost: false savings, a scale cliff, an abstraction with one user, an ops burden nobody owns. One line each.
4. **Deepen the top two** (by workable + fit, new breaks ties). For each: how it would work here, the first concrete step, what would make you abandon it.

## Output

Answer first, then the table. If it does not fit on one screen, put the table in a `visual-explain` page and give the link.

```
Pick: <idea> -- <one-line reason>. Runner-up: <idea>.

| Idea | Frames | New | Workable | Fit | Trap? |
|------|--------|-----|----------|-----|-------|
| (default) ... | - | 2 | 9 | 7 | |
| ... | Deletion, Zero budget | 7 | 8 | 8 | |
| ... | Ten times the load | 9 | 4 | 6 | scale cliff at write path |

Deepened:
1. <idea>: how, first step, abandon if ...
2. <idea>: how, first step, abandon if ...
```

The human decides. Recommend, do not choose for them when the choice is costly or hard to undo.

## Related

- `brainstorming`: single-thread, collaborative ideation with the human; use it when the problem is still being defined.
- `agent-teams`: how to start parallel sub-agents correctly.
- `interrogate`: adversarial review of the change once the chosen idea is built.
