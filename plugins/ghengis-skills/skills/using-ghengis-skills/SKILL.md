---
name: using-ghengis-skills
description: Reference for how to find and use ghengis-skills - load it only when unsure how the skills work. Load a ghengis skill when it clearly fits the task or the user names it, never speculatively.
---

<SUBAGENT-STOP>
If you were dispatched as a subagent to execute a specific task, skip this skill.
</SUBAGENT-STOP>

## Context budget (read first)

Every skill you load costs several thousand tokens of context, and chains load more. Kaegan's sessions were
running out of context because of speculative skill loads (2026-12-04), so:

- Load a ghengis skill when the task **clearly** matches its description, or the user names it.
- Do NOT load a skill "just in case", on a 1% hunch, or to double-check something you already know how to do.
- When unsure whether a skill fits, don't load it. Do the work; load the skill if you hit the problem it solves.
- Small tasks (a quick edit, a lookup, a question) need no skill.

## Why This Skill Exists

Ghengis skills are domain expertise and operational reliability tools that complement (not replace) workflow skills like superpowers. Without an autoloader, they get crowded out by skills that DO autoload. This skill ensures ghengis skills get equal priority treatment.

## Instruction Priority

Ghengis skills override default system prompt behavior, but **user instructions always take precedence**:

1. **User's explicit instructions** (CLAUDE.md, GEMINI.md, AGENTS.md, direct requests) — highest priority
2. **Ghengis skills** — override default system behavior where they conflict
3. **Other autoloaded skill systems** (e.g., superpowers) — coexist; both should be checked
4. **Default system prompt** — lowest priority

If both ghengis-skills and superpowers offer skills for the same task, prefer the more specific one. If user says "don't use X," follow the user.

## How to Access Skills

Use the `Skill` tool. Invoke with the qualified name: `ghengis-skills:<skill-name>`. When invoked, the skill content loads — follow it directly. Never use Read on skill files.

# When to Invoke Ghengis Skills

## The Rule

**Invoke a skill when it clearly fits the task or the user asks for it.** Not on a hunch: see Context budget above.

## Decision Flow

```dot
digraph ghengis_skill_flow {
    "User message received" [shape=doublecircle];
    "About to dispatch a subagent?" [shape=diamond];
    "Use meta-prompting + pql-validation" [shape=box];
    "Subagent claims done?" [shape=diamond];
    "Use completion-enforcer" [shape=box];
    "Doing complex/iterative research?" [shape=diamond];
    "Use deep-research" [shape=box];
    "Working with FastAPI/React/Flutter/ESP32?" [shape=diamond];
    "Use the matching domain skill" [shape=box];
    "Long session or context drift suspected?" [shape=diamond];
    "Use context-health" [shape=box];
    "Multiple parallel agents needed?" [shape=diamond];
    "Use agent-teams or oort-cascade" [shape=box];
    "Reviewing AI output for accuracy?" [shape=diamond];
    "Use hallucination-detector" [shape=box];
    "Other ghengis-skill might apply?" [shape=diamond];
    "Invoke it" [shape=box];
    "Respond" [shape=doublecircle];

    "User message received" -> "About to dispatch a subagent?";
    "About to dispatch a subagent?" -> "Use meta-prompting + pql-validation" [label="yes"];
    "About to dispatch a subagent?" -> "Subagent claims done?" [label="no"];
    "Use meta-prompting + pql-validation" -> "Subagent claims done?";
    "Subagent claims done?" -> "Use completion-enforcer" [label="yes"];
    "Subagent claims done?" -> "Doing complex/iterative research?" [label="no"];
    "Use completion-enforcer" -> "Doing complex/iterative research?";
    "Doing complex/iterative research?" -> "Use deep-research" [label="yes"];
    "Doing complex/iterative research?" -> "Working with FastAPI/React/Flutter/ESP32?" [label="no"];
    "Use deep-research" -> "Working with FastAPI/React/Flutter/ESP32?";
    "Working with FastAPI/React/Flutter/ESP32?" -> "Use the matching domain skill" [label="yes"];
    "Working with FastAPI/React/Flutter/ESP32?" -> "Long session or context drift suspected?" [label="no"];
    "Use the matching domain skill" -> "Long session or context drift suspected?";
    "Long session or context drift suspected?" -> "Use context-health" [label="yes"];
    "Long session or context drift suspected?" -> "Multiple parallel agents needed?" [label="no"];
    "Use context-health" -> "Multiple parallel agents needed?";
    "Multiple parallel agents needed?" -> "Use agent-teams or oort-cascade" [label="yes"];
    "Multiple parallel agents needed?" -> "Reviewing AI output for accuracy?" [label="no"];
    "Use agent-teams or oort-cascade" -> "Reviewing AI output for accuracy?";
    "Reviewing AI output for accuracy?" -> "Use hallucination-detector" [label="yes"];
    "Reviewing AI output for accuracy?" -> "Other ghengis-skill might apply?" [label="no"];
    "Use hallucination-detector" -> "Other ghengis-skill might apply?";
    "Other ghengis-skill might apply?" -> "Invoke it" [label="clearly fits"];
    "Other ghengis-skill might apply?" -> "Respond" [label="no"];
    "Invoke it" -> "Respond";
}
```

## Mandatory Trigger Map

Use the listed skill when the situation clearly matches and the task is big enough to need it:

| Situation | Required Skill |
|---|---|
| About to write a prompt for a subagent | `ghengis-skills:meta-prompting` (use a role template) |
| About to dispatch a subagent with a custom prompt | `ghengis-skills:pql-validation` (verify prompt quality FIRST) |
| Subagent reports DONE / completes | `ghengis-skills:completion-enforcer` (verify it actually finished) |
| User asks for research that needs depth/iteration | `ghengis-skills:deep-research` |
| User asks for quick lookup | `ghengis-skills:general-research` |
| Startup idea + SBIR/STTR, NSF "America's Seed Fund" or other government seed grants | `ghengis-skills:seed-scout` (draft only; never submits) |
| Working with FastAPI code | `ghengis-skills:fastapi` |
| Working with React/Next.js code | `ghengis-skills:react-nextjs` |
| Working with Flutter/Dart code | `ghengis-skills:flutter-dart` |
| Working with ESP32/IoT firmware | `ghengis-skills:esp32` |
| Working with 3D models / STL files | `ghengis-skills:3d-modeling` |
| Working with MCP servers | `ghengis-skills:mcp-patterns` |
| Setting up DevOps / CI/CD / Docker | `ghengis-skills:devops` |
| Security review / vulnerability assessment | `ghengis-skills:security-testing` |
| Data analysis / visualization | `ghengis-skills:data-analysis` |
| Writing reports / structured docs | `ghengis-skills:report-writing` |
| Writing content / blog posts / docs | `ghengis-skills:content-writing` |
| Need multiple creative perspectives, parallel ideation, or comparing 2+ approaches | **`ghengis-skills:agent-teams` (AUTO-FIRE)** |
| Multi-step pipeline with role decomposition | `ghengis-skills:oort-cascade` |
| Noticed a repeated multi-step workflow done 2+ times (e.g., research→spec→plan→execute happens regularly) | **`ghengis-skills:blueprint-compilation` (AUTO-FIRE)** |
| Reviewing AI/agent output for hallucinations | `ghengis-skills:hallucination-detector` |
| Building agentic workflow | `ghengis-skills:constitutional-ai` (safety boundaries) |
| Long-running session, context degradation | `ghengis-skills:context-health` |
| Task too large for one session | `ghengis-skills:execution-harness` |
| Repeated workflow you might want to automate | `ghengis-skills:blueprint-compilation` |
| Setting up scheduled/cron tasks | `ghengis-skills:proactive-rituals` |
| Need to learn from past tasks | `ghengis-skills:skill-memory` |
| Building agent that needs accountability | `ghengis-skills:audit-ledger` |
| Hitting rate limits / cost ceilings | `ghengis-skills:compute-adaptation` |
| Starting new project | `ghengis-skills:project-scaffold` |
| Organizing files / cleanup | `ghengis-skills:file-organization` |
| Tracking goals across multi-step work | `ghengis-skills:goal-tracking` |
| Tracking tasks/projects/priorities | `ghengis-skills:task-tracking` |
| Major work batch completed (plan execution, feature build, multi-task subagent run) | `ghengis-skills:auto-project-sync` |
| User runs `/sync` slash command | `ghengis-skills:auto-project-sync` |
| Adapting agent behavior to user style | `ghengis-skills:agent-identity` |
| Codebase exploration / architecture analysis | `ghengis-skills:code-intelligence` |
| Large repo, "where is / who calls" questions, keeping a shared code graph fresh | `ghengis-skills:code-map` (query the graph before reading files) |
| "Walk me through this repo", onboarding a person to a codebase | `ghengis-skills:code-tour` |
| Diagram of a real system: ERD / schema, sequence, data flow, architecture, state | `ghengis-skills:arch-diagram` |
| Answer would be a big table, a flow or a comparison; "show me", "visualize" | `ghengis-skills:visual-explain` |
| "Be brief", "terse", "shorter answers" | `ghengis-skills:terse` (stays on until "normal mode") |
| "ADHD mode", "skim mode", "make it skimmable", "just the gist", rundown of a long thread or log | `ghengis-skills:skim` (stays on until "normal mode") |
| Costly open design or naming question with several viable answers; "diverge", "wild options" | `ghengis-skills:diverge` (gate first; skip for quick questions) |
| Formatting output for specific destination | `ghengis-skills:output-formatting` |
| Teaching / explaining concepts | `ghengis-skills:tutoring` |
| Building learning curriculum | `ghengis-skills:learning-paths` |
| Time/calendar/routine design | `ghengis-skills:scheduling` |
| Smart light/ambiance design | `ghengis-skills:home-lighting` |
| Music discovery / playlist creation | `ghengis-skills:music-curation` |
| Purchase decisions / product research | `ghengis-skills:shopping` |
| Financial record-keeping / tax prep | `ghengis-skills:bookkeeping` |
| Client/freelance project management | `ghengis-skills:crm-patterns` |
| ANY task that writes, fixes, refactors or reviews code, or picks a dependency | **`ghengis-skills:ponytail` (AUTO-FIRE, stays on for the session)** |
| Reviewing a diff / PR / "is this ready to merge" | `ghengis-skills:ponytail-review`; contested or high-stakes → `ghengis-skills:interrogate` |
| "Audit this repo", "what should we fix first" | `ghengis-skills:ponytail-audit` |
| Collecting deferred `shortcut:` comments | `ghengis-skills:ponytail-debt` |
| Small-looking change that could break something elsewhere | `ghengis-skills:blast-radius` |
| Agents keep repeating the same mistake in a repo | `ghengis-skills:correct` |
| Reporting or acting on a benchmark / speedup / regression number | `ghengis-skills:benchmark-checklist` |
| "How does X work", walkthrough before changing code | `ghengis-skills:how` (broad architecture mapping → `code-intelligence`) |
| "Why is X built this way", design rationale, regressions | `ghengis-skills:why` |
| Project has no scripted way to prove the app works | `ghengis-skills:create-verification-skill` → later `maintain-verification-skill` |
| Large migration or unattended work with no fitting playbook | `ghengis-skills:figure-it-out` + `ghengis-skills:show-me-your-work` |
| Choosing core types, boundaries, idempotency, test shape | `ghengis-skills:engineering-principles` (read only the principle that applies) |
| Shipped binary / APK / Electron app / firmware / website with no source | `reverse-engineer-anything` skill + REA MCP tools (`mcp__rea__*`) |

## Proactive Skills

These skills may fire without user prompting, but only when the condition clearly matches AND the work is
large enough to justify the context cost. For a one-off small subagent prompt or a single small task, skip them:

### agent-teams — Auto-fire when:
- User asks "what are some options for X" or "compare approaches"
- Brainstorming session with 2+ candidate directions
- Creative output where divergence-then-synthesis would help
- User says "give me different angles" or similar
- Architecture decision with multiple valid paths

### blueprint-compilation — Auto-fire when:
- You've executed the same multi-step workflow 2+ times in the project
  (e.g., "research → spec → plans → subagent execution" pattern)
- User has a repeated process they manually trigger each time
- Detecting "this feels like something we just did"
- After completing any multi-phase build, ask: "Should I blueprint this?"

### auto-project-sync — Auto-fire when:
- subagent-driven-development reports all tasks complete
- `superpowers:finishing-a-development-branch` invoked
- 5+ commits since last sync (check `.claude/last_sync`)
- User signals a major phase done ("Phase X complete", "all done", "great work")

### meta-prompting — Auto-fire when:
- About to write a complex or multi-agent subagent prompt (simple one-off dispatches don't need it)

### pql-validation — Auto-fire when:
- Just generated a subagent prompt (validate before dispatch)
- About to send a complex prompt to an LLM
- Reviewing prompts written by user or other agents

### completion-enforcer — Auto-fire when:
- Subagent reports DONE, COMPLETE, or similar
- About to mark a task done in TaskUpdate
- Before claiming "all tasks complete" to the user

## Red Flags

Both directions cost something:

| Thought | Reality |
|---|---|
| "A skill might apply, load it to be safe" | Each load costs thousands of tokens. Load only when it clearly fits. |
| "This is a quick task" | Then it needs no skill. Do it. |
| "This is a big multi-agent job, I'll freehand it" | meta-prompting + completion-enforcer earn their cost here. Use them. |
| "A subagent claims a big job is done" | completion-enforcer catches false completions. Use it for multi-task jobs. |

## Coexistence with Superpowers

Both autoload systems are valid. They overlap intentionally — pick the more specific skill:

| Task | Pick |
|---|---|
| Brainstorming a feature | `superpowers:brainstorming` (workflow skill) |
| Writing a sub-agent prompt during brainstorming | `ghengis-skills:meta-prompting` (specific tool) |
| Writing implementation plans | `superpowers:writing-plans` |
| Building FastAPI endpoints in that plan | `ghengis-skills:fastapi` (domain expertise) |
| Executing plans with subagents | `superpowers:subagent-driven-development` |
| Verifying each subagent's completion | `ghengis-skills:completion-enforcer` |
| Researching a library | `ghengis-skills:deep-research` (or `general-research` for quick) |
| TDD discipline | `superpowers:test-driven-development` |
| Reviewing finished work | `superpowers:requesting-code-review` |
| Checking for hallucinations in agent output | `ghengis-skills:hallucination-detector` |

## When NOT to Invoke

- During subagent execution (`<SUBAGENT-STOP>` above)
- When the user has explicitly told you not to use skills for this task
- When invoking would create infinite recursion (skill calling itself)

## How to Announce Use

When invoking a ghengis skill, announce briefly:
> "Using `ghengis-skills:meta-prompting` to write the subagent prompt."

This keeps the user informed without verbose explanation.
