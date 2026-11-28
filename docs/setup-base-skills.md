# Setup: base skills

Base skills are third-party [agent skills](https://agentskills.io) that should be available in **every** project. They are installed per user into `~/.agents/skills/`, where opencode discovers them. They are separate from this repository's own skills under [`skills/`](../skills).

## The list

[`harness/base-skills.txt`](../harness/base-skills.txt) holds one skill per line as `<source> <skill-name>`. Lines starting with `#` are comments.

| Source | Skill | Purpose |
| --- | --- | --- |
| [`mattpocock/skills`](https://github.com/mattpocock/skills) | `grill-me` | entry point: interviews you about a plan or idea |
| [`mattpocock/skills`](https://github.com/mattpocock/skills) | `grilling` | the interview technique that `grill-me` calls; install both |

## Install

[`harness/install-user.sh`](../harness/README.md#install) installs them as one of its steps. It needs Node.js 22.20 or newer and uses the [`skills` CLI](https://github.com/vercel-labs/skills), per source:

```bash
npx skills add mattpocock/skills --skill grill-me grilling -g -a opencode -y
```

`-g` installs for the user instead of the current project. The script disables the CLI's telemetry.

Verify with `npx skills list -g`.

> Skills run with the agent's full permissions. The latest version of each source is installed, so only add sources you trust and review what they contain.

## Add a skill

1. Add a line to `harness/base-skills.txt`, e.g. `<owner>/<repo> <skill-name>`.
2. Run `harness/install-user.sh` again. It also overwrites the harness configuration; see [Updating](../harness/README.md#updating). To install only the new skill, run the `npx skills add` command above instead.
3. Add it to the table on this page.

## Update and remove

Re-running the install script updates the listed skills.

Deleting a line from the list does not uninstall the skill. Remove it with:

```bash
npx skills remove -g <skill-name>
```

`harness/uninstall-user.sh` (item 9) removes all skills that are currently listed.
