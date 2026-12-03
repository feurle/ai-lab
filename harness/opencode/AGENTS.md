## Plan Mode

- Make the plan extremely concise. Sacrifice grammar for the sake of concision.
- At the end of each plan, give me a list of unresolved questions to answer, if any.
- End every plan with a numbered list of concrete steps. This should be the last thing visible in the terminal.

## Specs

Specs live in `docs/specs/<slug>.md` (created with the `write-spec` skill) and start with a `Status:` line.

- When you start implementing a spec: set `Status: **in progress**`.
- When all steps are done, the test plan passed and the listed docs are updated: set `Status: **implemented (<YYYY-MM-DD>)**`.
- If the whole spec is abandoned: set `Status: **dropped (<YYYY-MM-DD>)**` with a one-line reason. If only single changes are not implemented, strike them (`~~…~~`) and give the reason.
- When you move, rename or delete a file: search `docs/specs/` for the old path and fix it in specs that are `draft` or `in progress`. Leave `implemented` and `dropped` specs untouched, they are a historical record.
