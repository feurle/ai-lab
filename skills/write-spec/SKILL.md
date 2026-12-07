---
name: write-spec
description: Write a rudimentary spec to docs/specs/<slug>.md from the plan and conversation so far. Use only when the user explicitly asks for it, typically right after a plan was agreed. No interview, just synthesis.
disable-model-invocation: true
---

Turn the current conversation and plan into a short spec file in the project. Do NOT interview the user: synthesize what is already known. Anything still open goes into `Unresolved questions`.

If there is no plan or concrete topic in the conversation yet, stop and tell the user so instead of writing a thin spec.

The rules for working with specs afterwards (status changes, keeping paths current) live in the user's global `AGENTS.md`, section "Specs". Do not repeat them in the spec.

## Process

1. **Pick the file.** `docs/specs/<kebab-slug>.md` in the current project, slug from the topic. No date or number in the name, so a later run on the same topic finds the file and links to it stay valid. Create `docs/specs/` if missing. If a spec on this topic already exists, update it instead of creating a new one: keep what is still valid, and when a decision changed, strike the old text (`~~old~~`) and add the reason, so readers can see what was rejected and why.
2. **Check the facts in the repo.** Whoever implements the spec will trust it, so read the files you are about to mention and fill `Current state` only with what you verified, dated today. Do not run commands against real systems (SSH, deploys, service restarts): writing a spec must not change or disturb anything.
3. **Link related specs.** Look through `docs/specs/` for related specs and link them under `Why` with relative links, e.g. `[other.md](other.md)`.
4. **Write the spec** in English, whatever language the conversation used, because it lives in the repo next to code and docs. Use the template below. Before saving, check consistency: every change ID appears in `Test plan` and in `Steps`, and no test or step refers to an unknown ID.
5. **Stop.** No branch, no commit: the user reviews the draft first, and branching belongs to implementation. Tell the user the path and list the unresolved questions.

## When the plan and reality do not line up

- **A path from the conversation does not exist** (and is not meant to be created): do not copy it into the spec as fact. Search for what was meant, use the real path, and point out the difference under `Unresolved questions` and in your reply.
- **A fact can only be checked on a real system** (device state, server config, deployed version): put it under `Unresolved questions` together with how to check it.
- **Only part of the plan is decided:** decided parts become `Changes`. Open parts become `Unresolved questions`, without a change ID, so nobody implements a guess.

## Template

```markdown
# Spec: <Title>

Status: **draft**

## Why
- Problem and motivation, short bullets. Link related specs.

## Current state (<YYYY-MM-DD>)
<Only if useful. Table of part → verified state.>

## Concepts
<Only if useful. Terms or decisions needed to understand the changes.>

## Changes
| ID | Where | Change |
|---|---|---|
| X1 | `path/or/system` | What changes. |

## Test plan
1. X1: how to verify it, observable behaviour only.

## Doc updates when implementing
- `path/to/doc.md`: what to update.

## Unresolved questions
- Q1 Open question, with a recommendation if there is one.

## Steps
1. Concrete, ordered step.
```

## Rules for the content

- **Required sections:** `Why`, `Changes`, `Test plan`, `Steps`. Optional, only when they add something: `Current state`, `Concepts`, `Doc updates when implementing`, `Unresolved questions`. Add further sections only if the topic needs them.
- **Status** starts as `draft`. Valid values: `draft`, `in progress`, `implemented (<date>)`, `dropped (<date>)`.
- **Change IDs:** a short prefix from the topic plus a number (`G1`, `S2`, `Z3`). `Test plan` and `Steps` refer to these IDs.
- **Paths** are welcome (`scripts/temp.sh`), they make the spec concrete. Only mention paths you verified. Files the change will create do not exist yet: mark them `(new)` and verify the parent directory instead.
- **Test plan:** every change ID needs at least one entry with observable behaviour. A spec without verification criteria is just a plan.
- **Steps** are a plain numbered list without checkboxes and are the last section. Progress is tracked by the spec's status and by git history.
- Keep it short. Decisions and facts, no prose padding, no user stories.
