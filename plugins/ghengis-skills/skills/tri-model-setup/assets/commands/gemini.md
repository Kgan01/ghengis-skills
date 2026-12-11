---
description: Ask the Gemini leg directly (agy, Hydrogen by default; --carbon / --neon to pick). "/gemini usage" shows quota evidence.
argument-hint: <question> | --hydrogen|--carbon|--neon <question> | usage
---

Gemini leg request: $ARGUMENTS

- If the argument is `usage`: read `~/.claude/tri-model/agy-usage.jsonl`, summarize calls/day, model split, total prompt+output chars this week, then remind: exact remaining quota lives in the agy TUI under `/usage`. Stop.
- Otherwise: strip a leading model flag — `--hydrogen`, `--carbon`, `--neon` (or `--pro`, which means neon), each optionally with an effort such as `--carbon-high` — and pass it as `-Model` without the dashes; with no flag use `-Model hydrogen`. Then run via PowerShell:
  `powershell -NoProfile -File "$HOME/.claude/scripts/agy-call.ps1" -Prompt "<the question>" -Model <hydrogen|carbon|neon>[-<effort>]`
  For questions longer than one line or containing quotes, write the prompt to a temp file in the scratchpad and use `-PromptFile` instead.
- Present Gemini's answer under a `[gemini/<model>]` header, verbatim. Add your own commentary only if the answer conflicts with something you know from this session — and label it as yours.
- If auth fails: tell the user to run `agy` once in a terminal and sign in with the PERSONAL Google account (AI Pro), not Workspace.
