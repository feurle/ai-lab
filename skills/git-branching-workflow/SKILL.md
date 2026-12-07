---
name: "git-branching-workflow"
description: "The user's Git workflow for all their projects: trunk-based / GitHub Flow with short-lived typed branches (feature/, fix/, hotfix/, chore/, docs/, refactor/), Conventional Commits, PRs against the default branch, squash-merge. Use it whenever you touch Git: creating or naming a branch, staging and committing, writing a commit message or PR title, pushing, opening or merging a pull request, tagging a release. Also use it when the user just says things like \"commit das\", \"mach einen PR\", \"push mal\", \"neuer Branch für …\", \"wrap this up\" or asks how to name a branch or phrase a commit, even if they never mention a workflow."
---

# Git branching & commit workflow

This is how the user wants Git used in all their projects. A project's own rules win over this file: check for `CONTRIBUTING.md`, `AGENTS.md` / `CLAUDE.md`, a commitlint config, `.gitmessage` or a PR template. If one of them defines branch names, commit format or base branch, follow it and say so. Whatever it doesn't cover still follows this skill.

## First: look before you act

1. **Find the default branch.** Run `git symbolic-ref --short refs/remotes/origin/HEAD` and strip `origin/`. If there is no remote or no `origin/HEAD`, take whichever of `trunk`, `main`, `master` exists. This file calls it `<default>`. For a repo you create yourself, use `trunk` (`git init -b trunk`). Don't assume `trunk` in an existing repo: branching from or opening PRs against the wrong branch breaks the flow.
2. **Check where you stand.** Run `git status` and `git branch --show-current`, and look at `git log --oneline -10` to see the scopes and tone the project already uses.

## Branches

The point: `<default>` stays deployable at all times, and each change gets reviewed and merged as one topic.

- **Don't commit on `<default>`.** If you are on it and the changes are already in the working tree, run `git switch -c <branch>`. That carries the uncommitted changes over, so there is no need to stash or reset.
- **Branch from an up-to-date `<default>`** when you start new work from a clean tree: `git switch <default> && git pull --ff-only` (if there's a remote), then `git switch -c <branch>`.
- **One branch = one topic.** If you're on a branch for a different topic, start a new branch from `<default>` for the new work. If it's unclear whether the work belongs to the current branch, ask.
- **Keep branches short-lived** (days, not weeks). Bring in `<default>` regularly: rebase if only you work on the branch, merge if it's shared.

Name: `<type>/<short-description-in-kebab-case>`, optionally `<type>/<TICKET-ID>-<description>`. Use English and keep it short (2–5 words).

| Prefix | Use for | Commit type |
|---|---|---|
| `feature/` | new functionality | `feat` |
| `fix/` | bug fix, not urgent | `fix` |
| `hotfix/` | urgent fix that must reach production fast | `fix` |
| `chore/` | maintenance, dependencies, tooling, config | `chore` / `build` / `ci` |
| `docs/` | documentation only | `docs` |
| `refactor/` | restructuring without behaviour change | `refactor` |

Examples: `feature/add-login`, `fix/null-check-user-service`, `chore/bump-node-20`.

## Commits: Conventional Commits

```
<type>(<scope>): <description>

[optional body: why, not what]

[optional footer(s)]
```

- **type**: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `build`, `ci`, `revert`. Usually it matches the branch prefix (table above).
- **scope** (optional): the module, subproject or area touched, spelled the way `git log` already spells it. Leave it out if the change spans everything.
- **description**: English, imperative, lower case, no trailing period, ≤ 72 characters. Write "add x", not "added x" or "adds x".
- **Breaking change**: `feat!: …` or a footer `BREAKING CHANGE: <explanation>`.

```
feat(auth): add password reset flow
fix(api): handle null response from payment service
chore: update dependencies to latest minor versions
docs(readme): clarify local setup steps
```

**Stage deliberately.** Add the files that belong to this topic by path, then check with `git diff --staged`. Avoid `git add -A` / `git add .`: working trees often hold scratch files, local config or secrets (`.env`, keys, tokens) that must never land in history. Tell the user what you left out.

**Mixed changes.** If the working tree holds unrelated changes, split them: separate commits, and separate branches if the topics are independent. If you can't tell which change belongs where, ask instead of guessing.

**History.** Small "wip" commits on a branch are fine; squash-merge cleans them up. Don't amend, rebase or force-push commits that are already pushed unless the user asks. Never force-push `<default>`. Don't skip hooks (`--no-verify`).

## What you may do without asking

- **Go ahead**: create a branch and commit locally, as part of the work the user asked for.
- **Only when the user asked for that step**: push, open a PR, merge, delete remote branches, push tags. These are visible to others and hard to undo.

An explicit request ("push und mach einen PR") covers exactly those steps and not the next one: opening a PR doesn't mean merging it. If a step wasn't requested, stop and propose it, naming the branch, the PR title and the command you would run.

## Pull requests

```bash
git push -u origin <branch>
gh pr create --base <default> --title "<conventional title>" --body "<what & why, how it was tested>"
```

- **Title**: Conventional Commits format. It becomes the squash commit on `<default>` and later a changelog line, so make it read well on its own.
- **Body**: never empty. Short context (what and why) plus testing notes. Only claim tests you actually ran.
- **Stacked PRs**: if the branch builds on another unmerged branch, use that branch as `--base` and mention it in the body. Retarget to `<default>` once the parent is merged.

**Merge** after approval and green CI:

```bash
gh pr merge <pr> --squash --delete-branch --subject "<conventional title>"
git switch <default> && git pull --ff-only
```

**Squash-merge is the default.** It gives one commit per PR and a linear history, and the PR title becomes the commit subject even if the branch commits were messy. Use rebase-merge only when the individual commits were deliberately structured to be kept. Don't create merge commits.

## Hotfixes

Same flow as a fix: a `hotfix/<description>` branch from `<default>`, fast review, squash-merge, then tag a release if the project releases by tag.

## Releases & tags

No release branches. To release, tag the squash commit on `<default>` with SemVer: `git tag -a v1.4.0 -m "v1.4.0"`.
