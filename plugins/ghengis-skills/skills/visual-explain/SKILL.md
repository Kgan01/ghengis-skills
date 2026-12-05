---
name: visual-explain
description: Use when an answer would otherwise be a wall of terminal text -- a table of 4+ rows or 3+ columns, an architecture or flow, a comparison of options, a plan, a review verdict with evidence, or anything the human asks to "see" -- writes one self-contained HTML page with the answer on top and figures doing the explaining, checks it, and replies with one line and the path
allowed-tools: Read Write Bash
---

# Visual Explain

Some answers are pictures. When the honest answer is a table, a flow or a comparison, a terminal wall makes the human do the drawing in their head. This skill writes a single page instead and keeps the chat reply to one line.

Inspired by Visual Explainer (Nico Bailon, MIT): the figures-first rule and the "turn big tables into pages" trigger come from it. The CSS kit, the checker and the page shapes here are this plugin's own and much smaller.

## When to Make a Page

- A table with 4 or more rows or 3 or more columns
- A system, flow, sequence or state machine
- Two or more options compared on several points
- A plan with phases, or a review with a verdict and evidence
- The human says "show me", "visualize", "draw", "make it a page"

## When NOT to

- A one-line or one-paragraph answer (see `terse`)
- Routine status ("done, tests pass"), raw command output, small code edits
- Content that must stay in the repo as text (docs, ADRs): write Markdown there; a page can link to it

## Page Rules

1. **First screen is the answer.** One sentence plus the main figure. No hero banner, no title-only screen.
2. **One claim per figure.** Each figure sits in `<figure>`; its `<figcaption>` states the claim in one sentence.
3. **Draw the mechanism.** Arrows carry verbs (`calls`, `writes`, `polls 30s`). A box called "cache" says less than a request path that misses it.
4. **Draw the difference.** For options, the same diagram per option with what each adds or removes marked.
5. **Never color alone.** Pair color with a label, shape or pattern so the page works in grayscale and for color-blind readers.
6. **Numbers get a picture** (a bar, a span, a sparkline) next to the number.
7. **Text is caption.** About a short paragraph per screen. A sentence that only describes the figure gets deleted.
8. **Self-contained.** One `.html` file. Inline the kit CSS. Scripts only from `cdn.jsdelivr.net`, `cdnjs.cloudflare.com` or `unpkg.com` (Mermaid, d3). No trackers, no fonts from elsewhere, no remote images.
9. **Light and dark.** The kit follows `prefers-color-scheme`; do not hard-code colors outside it.
10. **No secrets or private data.** Keys, tokens, personal or client records never go on a page, even a local one: pages get shared.

## Page Shapes

| Page | Order |
|------|-------|
| Explainer | question, picture that frames it, mechanism step by step, edge cases, what to remember |
| Comparison | the difference drawn side by side, trade-offs, recommendation |
| Review / audit | verdict, evidence figures, risks, next steps |
| Plan | goal, phases as a timeline, first step, what would change the plan |
| Single diagram | headline, one large figure, caption |

## Building a Page

1. Start from the kit: copy `assets/page.css` into a `<style>` block.
2. Diagrams: Mermaid for flows, sequences, ER and state (`<pre class="mermaid">` plus the jsdelivr script); d3 for graphs with many nodes; inline SVG for anything small and exact.
3. Save to `.pages/<slug>.html` in the project (add `.pages/` to `.gitignore`), or the path the human gives.
4. Check it: `python3 scripts/check_page.py .pages/<slug>.html`. Fix every `FAIL`. `WARN` is a judgement call.
5. Reply with one line: what the page shows and its path. Do not repeat the page in chat.

## Kit Classes (`assets/page.css`)

| Class | Use |
|-------|-----|
| `.answer` | the one-sentence answer at the top |
| `.grid-2`, `.grid-3` | side-by-side figures or cards; collapse to one column on phones |
| `.card` | a bordered panel |
| `.tag.ok`, `.tag.warn`, `.tag.bad` | status pills, each with a symbol so they do not rely on color |
| `.bar` + `style="--v:0.42"` | an inline bar for a number (0 to 1) |
| `.steps` | numbered step list for mechanisms and tours |
| `table.data` | a readable table (striped, sticky header, numbers right-aligned with `.num`) |
| `.muted`, `.mono` | secondary text, code-ish text |

## Related

- `terse`: the one-line chat reply that links the page
- `arch-diagram`: code-backed diagrams to put on a page
- `code-tour`, `code-map`: pages built from the code graph
