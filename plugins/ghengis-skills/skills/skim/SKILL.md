---
name: skim
description: Use when the human wants answers they can take in at a glance -- "ADHD mode", "skim mode", "make it skimmable", "I can't read walls of text", "just the gist", or asks for a rundown of a long thread, log, doc or meeting -- bottom line first in bold, a few spaced points each with one bolded key phrase, plain words, one next step; stays on until "normal mode"
---

# Skim

Written for a reader whose attention is the scarce thing: ADHD, tired, mid-task, reading on a phone, or dictating by voice between other work. The goal is not fewer words for their own sake (that is `terse`). The goal is that the eye can land anywhere, find the point, and leave.

The idea of an attention-kind answer style comes from attention-span (alexgreensh on GitHub). That project is AGPL-3.0, so nothing here is taken from its text or files: this skill was written from the idea alone.

## Turning It On and Off

- On: "skim mode", "ADHD mode", "make it skimmable", "just the gist", or the human says the answers are too long to read.
- Stays on for the session. Off: "normal mode", "full detail".
- Never announce the mode or add a label like "Skim version:".

## The Shape

```
**<the answer, one line, bold>**

▸ **<key phrase>** -- one or two plain sentences.

▸ **<key phrase>** -- one or two plain sentences.

▸ **<key phrase>** -- one or two plain sentences.

**Next:** <one action they can take now>.
```

- **Bottom line first.** The first line alone must be useful if it is all they read.
- **Three to five points.** More than five means the answer needs a page (`visual-explain`) and a one-line link.
- **One idea per point**, with an empty line between points so each one stands alone on a phone.
- **Bold one phrase per point**, the words the eye should catch. Never bold a whole sentence.
- **Order by what changes their next move**, not by how you found it.
- **One "Next:" line**, or none if nothing is theirs to do. Never a list of offers.

## Words

- Everyday words. A technical term they need gets a three-word gloss the first time ("idempotent (safe to repeat)"); a term they do not need gets dropped.
- Numbers stay exact, with units. Code, paths, commands and errors stay exact, in code formatting.
- No warm-up, no recap of the question, no "great question", no closing summary of what you just said.
- Never drop a "not", "never", "only" or "unless" to save space.

## Depth on Demand

The first answer is the short one. When there is more worth knowing, end with a single line like "Say 'more on 2' for the details." When they ask, expand only that point.

## Rundown: Summarizing Something Long

For a long email thread, a log, a meeting transcript, a PR or a doc:

```
**<what it comes to, one line>**

▸ **What happened** -- ...
▸ **What matters for you** -- ...
▸ **Open / waiting on** -- who, and what for.

**Next:** <their one action>, or "Nothing needed."
```

Quote at most one line from the source, and only when the exact words matter (an error, a deadline, a promise someone made).

## Voice Input

When the human dictates, their message may have transcription slips. Read for the intent, answer that, and do not quote the slip back. Ask one short question only if two readings would lead to different actions.

## Break the Shape For

- **Warnings and irreversible steps** (deleting data, sending something, spending money, security risks): full sentences, stated plainly, before anything else.
- **Ordered steps** where order matters: a numbered list, one action per line.
- **Anything that outlives the chat** (code comments, commits, docs, messages to other people): those follow their own conventions.

## How It Differs From Neighbours

| Skill | Optimises for |
|-------|---------------|
| `terse` | fewest words, for a reader who wants the fact and nothing else |
| `skim` | fastest scan, for a reader whose attention is limited |
| `visual-explain` | anything too big for either: a page, linked in one line |

## Example

Question: "Should the agents' shared memory live in Postgres or a vector database?"

```
**Put it in Postgres with pgvector.**

▸ **One database** -- memories, users and links live together, so a lookup never has to join two systems.

▸ **Vectors are built in** -- pgvector does similarity search well up to a few million rows.

▸ **Move later only if** search slows past that size; the schema carries over.

**Next:** add the `vector` extension and an embedding column to the memories table.
```
