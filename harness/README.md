# Harness: Claude plan and GitHub Copilot in opencode

This sets up [opencode](https://opencode.ai) as a single coding harness for two subscriptions:

- **Claude** (Pro or Max plan), through the [`@openchamber/opencode-claude`](https://github.com/openchamber/opencode-claude) plugin. The plugin drives your local Claude Code CLI via the Claude Agent SDK, so that CLI is required even if you never use it directly.
- **GitHub Copilot**, through opencode's built-in provider.

```text
opencode
  ├─ provider "claude-code"    → opencode-claude plugin → claude CLI → Anthropic
  └─ provider "github-copilot" → GitHub Copilot
```

The plugin is an independent community project, not affiliated with Anthropic. Read the [terms of use section](https://github.com/openchamber/opencode-claude#terms-of-use-read-this-first) of its README before using it.

## Requirements

- Linux or macOS
- `bash`, `curl`, `tar`, `git`
- Node.js 22.20 or newer, including `npm`/`npx` (used to install the base skills)
- A Claude Pro or Max plan. An API key does not work with the plugin.
- A GitHub account with a Copilot subscription

## Install

> **Warning:** the script overwrites these files **without a backup**. Save anything you want to keep first.
>
> - `~/.config/opencode/opencode.json`
> - `~/.config/opencode/AGENTS.md`
> - `~/.claude/settings.json`

From the repository root:

```bash
harness/install-user.sh
```

It runs as your user (no `sudo`) and:

1. checks Node.js, before changing anything
2. installs the [Claude Code CLI](https://code.claude.com/docs) and [opencode 2](https://opencode.ai/v2/docs) with their official installers, only if they are missing. An existing opencode 1 is not upgraded; the script stops and tells you how to.
3. copies the configuration files listed above into your home directory
4. restores a [saved Copilot login](#keeping-the-copilot-login), if there is one
5. installs the [base skills](../docs/setup-base-skills.md) into `~/.agents/skills/`

The plugin itself is not installed by the script. It is listed in `opencode.json`, and opencode downloads it from npm when it starts.

If a CLI was just installed and your shell can't find it, open a new terminal and check that `~/.local/bin` and `~/.opencode/bin` are on your `PATH`.

## Sign in

Both logins are interactive and only needed once. Skip the Copilot login if the script restored a saved one.

```bash
claude auth login --claudeai          # Claude Pro or Max plan
opencode auth login github-copilot    # device flow: enter the shown code on github.com
```

Then restart opencode if it is already running:

```bash
opencode service restart
```

## Verify

```bash
claude auth status          # loggedIn: true, authMethod: claude.ai
opencode auth list          # lists GitHub Copilot
opencode models | grep -E '^(claude-code|github-copilot)/'
```

Both providers should show up in the model list. Then send one request to each (this counts against your plan limits):

```bash
opencode run "Reply with OK" --model claude-code/claude-sonnet-5-5
opencode run "Reply with OK" --model github-copilot/auto
```

Model ids change over time; pick any id from `opencode models`.

## Next steps

Run these **after** `install-user.sh`, from the repository root:

| What | Command | Docs |
| --- | --- | --- |
| chrome-devtools MCP server | `mcp-servers/chrome-devtools/install-user.sh` | [directory](../mcp-servers/chrome-devtools) |
| openHAB MCP server | `mcp-servers/openhab-python/install-user.sh` | [directory](../mcp-servers/openhab-python) |
| This repository's skills | `scripts/install-skills.sh` (choose option 2) | [root README](../README.md) |
| `/send-last` command | `commands/send-last/install-user.sh` | [README](../commands/send-last/README.md) |

The MCP installers write their entries into `~/.config/opencode/opencode.json`. Every run of `harness/install-user.sh` overwrites that file, so **run the MCP installers again** afterwards.

## What gets configured

| File in `harness/` | Target | Effect |
| --- | --- | --- |
| `opencode/opencode.json` | `~/.config/opencode/opencode.json` | see below |
| `opencode/AGENTS.md` | `~/.config/opencode/AGENTS.md` | your global agent instructions (plan-mode style, rules for `docs/specs/`) |
| `claude/settings.json` | `~/.claude/settings.json` | see below |
| `base-skills.txt` | `~/.agents/skills/` | skills available in every project |

`opencode.json`:

- `default_agent: "plan"`: sessions start in plan mode. You switch to build mode deliberately, after agreeing on a plan.
- `experimental.policies`: denies the provider `opencode` (OpenCode Zen), so only your two subscriptions are used and nothing gets billed through Zen by accident.
- `plugins`: loads the Claude plugin. The `@latest` suffix makes opencode keep it up to date; without a suffix it would stay on the first installed version.

`claude/settings.json` only contains keys that also take effect when Claude runs through the plugin:

- `autoMemoryEnabled: false`: Claude Code's auto memory is not added to your chats.
- `modelSettings.<model>.effortLevel`: the reasoning effort used when you pick no effort variant in opencode.

Other Claude Code settings such as the permission mode or the default model have no effect here, because opencode controls permissions and model selection.

## Updating

- **Configuration or base skills:** pull the repository, run `harness/install-user.sh` again, then re-run your MCP installers. Changes in `harness/` are copied, not linked, so they only apply after this.
- **Plugin:** opencode checks at startup and every 24 hours. To pin a version, replace `@latest` with e.g. `@1.7.0` in `harness/opencode/opencode.json` and re-install. `opencode plugin check` shows available updates.
- **CLIs:** `claude update` and `opencode upgrade`.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| No `claude-code/` models | Check that `plugins` in `~/.config/opencode/opencode.json` lists the plugin, then run `opencode service restart` |
| Claude authentication error | `claude auth status`. If signed out or on an API key, run `claude auth login --claudeai` |
| No `github-copilot/` models | `opencode auth login github-copilot`, and check your Copilot subscription |
| MCP server disappeared | Run its `install-user.sh` again (see [Next steps](#next-steps)) |
| Rate limit error with a reset time | Your plan limit was reached; wait for the reset |
| Anything else with Claude models | See the [plugin's troubleshooting](https://github.com/openchamber/opencode-claude#troubleshooting), including its debug log |

## Uninstall

> **Warning:** selected items are deleted **permanently**.

Close opencode and Claude Code, then run:

```bash
harness/uninstall-user.sh
```

Type numbers to toggle items, press Enter, then confirm with `yes`. `--yes` removes the default selection without asking.

| # | Item | Default |
| --- | --- | --- |
| 1 | Claude Code CLI, its cache and state | remove |
| 2 | Claude Code configuration and login (`~/.claude.json`, `~/.claude/` except sessions) | remove |
| 3 | Claude Code sessions (`~/.claude/projects/`, `~/.claude/history.jsonl`) | **keep** |
| 4 | opencode CLI (`~/.opencode/bin/`) | remove |
| 5 | opencode configuration (`~/.config/opencode/`) | remove |
| 6 | opencode sessions and logins, including Copilot (`~/.local/share/opencode/`) | **keep** |
| 7 | opencode cache and state, including prompt history | remove |
| 8 | Plugin debug log | remove |
| 9 | Base skills from `base-skills.txt` | remove |
| 10 | This repository's skills | **keep** |
| 11 | openHAB MCP server | **keep** |
| 12 | chrome-devtools MCP server | **keep** |
| 13 | `/send-last` command | **keep** |
| 14 | Everything else in `~/.opencode/` (e.g. saved plan files) | **keep** |

- To resume old Claude chats in opencode later, keep both **3 and 6**.
- Items 10 to 13 call the component's own uninstall script. Items 2 and 5 remove parts of those installations anyway (MCP registrations, skill links, commands).
- Never deleted: `~/.config/opencode-harness/` (a saved Copilot login), `~/.config/openhab-mcp/` and `~/.config/send-last/` (they may contain secrets), `~/.copilot/` (items 11 and 12 only remove their own registration there) and anything in `~/.agents/` apart from the selected skills.
- The GitHub Copilot authorization stays valid on GitHub's side. Revoke it under [Settings → Applications](https://github.com/settings/applications).

### Keeping the Copilot login

opencode stores logins in the same database as the sessions (`~/.local/share/opencode/opencode.db`). Item 6 removes both. If you select it, the script asks:

```text
Save the GitHub Copilot login to ~/.config/opencode-harness/copilot.json first? [Y/n]
```

- **Yes** (default): the login is exported before anything is removed. If the export fails, the script stops without removing anything.
- The next `install-user.sh` run imports the file and **deletes it** after a successful import. If the import fails, the file is kept. An imported login does not replace an active one.
- The file contains the token **in plain text** (mode 600). Never commit or share it. Delete it if you don't plan to reinstall.
- It is a snapshot. If the authorization was revoked on GitHub in the meantime, sign in again.

The same by hand:

```bash
mkdir -p -m 700 ~/.config/opencode-harness
(umask 077; opencode auth export github-copilot > ~/.config/opencode-harness/copilot.json)
opencode auth import ~/.config/opencode-harness/copilot.json    # later
```

To do the opposite, remove only the login and keep the sessions: `opencode auth logout github-copilot`.
