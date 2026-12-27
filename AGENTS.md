# AGENTS.md

Instructions for AI coding agents (opencode, Copilot CLI, Claude Code, etc.) working in this repo. See `README.md` for human-oriented docs.

## Repo shape

Small lab for OpenHAB-focused MCP servers. **No shared build system** — each subproject under `mcp-servers/` has its own toolchain and must be built/tested from inside its own directory. Don't add root-level app scaffolding; keep changes surgical within each `mcp-servers/*` project.

- `mcp-servers/openhab-python` — canonical implementation (Python, FastMCP). Registered user-wide via its `install-user.sh` (stdio transport).
- `mcp-servers/openhab-java` — parallel Spring Boot implementation, same behavior.
- `mcp-servers/chrome-devtools` — no server code, only `install-user.sh` / `uninstall-user.sh` for the third-party `chrome-devtools-mcp`.
- `commands/send-last` — opencode command `/send-last <email-address>` (Python script run via `uv`, plus the command Markdown). Installed per user by its `install-user.sh` as symlinks; SMTP credentials stay in `${XDG_CONFIG_HOME:-~/.config}/send-last/smtp.conf` (0600), never in the repo.
- `tools/x-bookmarks` — standalone Python script (run via `uv`, stdlib only) exporting the user's own X bookmarks as JSON + Markdown via the X API v2 (OAuth 2.0 PKCE). `X_CLIENT_ID` in a git-ignored `.env`; tokens in `${XDG_CONFIG_HOME:-~/.config}/x-bookmarks/token.json` (0600), exports in git-ignored `data/` (personal data): never commit either.
- `harness/` — user-wide setup of opencode with the `@openchamber/opencode-claude` plugin and GitHub Copilot (guide in `harness/README.md`). Config files are copied, not symlinked; `base-skills.txt` lists the external base skills (`docs/setup-base-skills.md`). When changing what the scripts install or remove, update that README. `uninstall-user.sh` deletes user data: only ever test it with a throwaway `HOME` (`env -i`, so no `XDG_*` variables leak in). `harness/opencode/AGENTS.md` is the template for the user's global instructions, not instructions for this repo.
- `skills/` — reusable Claude Skill format (`SKILL.md` + frontmatter), tool-agnostic content adaptable to other agents' own instruction formats.

Both MCP servers expose the same four tools (`get_item_state`/`getItemState`, `get_all_items`/`getAllItems`, `turn_switch`/`turnSwitch`, `toggle_switch`/`toggleSwitch`) against the OpenHAB REST API. **Keep behavior parity between them** when changing one.

## Commands

Python server (`mcp-servers/openhab-python`):
```bash
uv sync
uv run openhab-mcp                    # start (streamable-http default)
uv run openhab-mcp --transport stdio  # or sse, with --port
uv run pytest                                        # all tests
uv run pytest tests/test_<name>.py -q                # single file
uv run pytest tests/test_<name>.py -k <pattern> -q   # single test
uv run ruff check .                   # lint
uv run ruff format .                  # format
```

Java server (`mcp-servers/openhab-java`, requires Java 21):
```bash
./gradlew bootRun
./gradlew test
./gradlew test --tests "*OpenHabTools*"
./gradlew spotlessCheck   # formatting check (Google Java Format)
./gradlew spotlessApply
./gradlew bootJar
./gradlew bootBuildImage
```

## Conventions

- Trunk-based / GitHub Flow: never commit directly to `trunk`. Branch as `<type>/<kebab-description>` (`feature/`, `fix/`, `hotfix/`, `chore/`, `docs/`, `refactor/`). Commits and PR titles use Conventional Commits: `<type>(<scope>): <description>`. PRs target `trunk`, squash-merge, delete branch after merge. Full rules in `skills/git-branching-workflow/SKILL.md`.
- OpenHAB errors are returned as strings (`ERROR: <status> - <body>`), not raised, so tool output stays client-friendly — follow this pattern in both servers.
- When changing an MCP tool contract, update the corresponding project README *and* the server's `install-user.sh` if the launch command changes.
- Config: `OPENHAB_API_TOKEN` (required) and `OPENHAB_BASE_URL` (default `http://localhost:8080`) via env or a git-ignored `.env` (see each project's `.env.example`). Shell env overrides `.env`. The Python server additionally falls back to a per-user `${XDG_CONFIG_HOME:-~/.config}/openhab-mcp/.env` (written 0600 by its `install-user.sh`); secrets never go into MCP client configs.
- The only project-scoped MCP config checked in is the root `opencode.json`, which adds the browser devtools servers (`chrome-devtools`, `firefox-devtools`) for opencode sessions in this repo. The OpenHAB servers are registered user-wide only, by their `install-user.sh`; don't add them there, and don't add a `.mcp.json`.
- User-wide (not project-scoped) MCP registration is per tool: `claude mcp add -s user` (→ `~/.claude.json`), `copilot mcp add` (→ `~/.copilot/mcp-config.json`), and a config-file edit for opencode (`~/.config/opencode/opencode.jsonc`, `mcp` key — its `mcp add` is interactive). Never `~/.mcp.json`: no tool reads it globally. Don't rewrite tool-managed JSON by hand when a CLI exists. See `mcp-servers/*/install-user.sh`.
