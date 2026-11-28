#!/usr/bin/env bash
# Sets up the opencode harness (Claude plan + GitHub Copilot in opencode) for
# the CURRENT USER ONLY (no sudo):
#
#   1. installs the Claude Code CLI and opencode 2 if they are missing
#   2. copies opencode/opencode.json, opencode/AGENTS.md and claude/settings.json
#      into your home directory, OVERWRITING existing files without backup
#   3. restores a GitHub Copilot login saved by uninstall-user.sh, if there is
#      one, and then deletes that file
#   4. installs the base skills listed in base-skills.txt
#
# It never signs you in anywhere. Safe to re-run; re-run it after changing
# anything in this directory.
set -euo pipefail

src_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
opencode_dir="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
claude_dir="$HOME/.claude"
skills_list="$src_dir/base-skills.txt"
skills_home="$HOME/.agents/skills"
# Written by uninstall-user.sh; keep both scripts in sync.
cred_dir="${XDG_CONFIG_HOME:-$HOME/.config}/opencode-harness"
cred_file="$cred_dir/copilot.json"

# Where the official installers put the binaries; a fresh shell may not have
# these on PATH yet.
export PATH="$PATH:$HOME/.local/bin:$HOME/.opencode/bin"

die() {
  echo "ERROR: $*" >&2
  exit 1
}

# --- prerequisites (checked before anything is changed) -----------------------
command -v curl >/dev/null 2>&1 || die "'curl' not found."
command -v node >/dev/null 2>&1 || die "'node' not found. The base skills need Node.js >= 22.20: https://nodejs.org/"
command -v npx >/dev/null 2>&1 || die "'npx' not found. Install npm (it ships with Node.js)."
node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 20) ? 0 : 1)' ||
  die "Node.js $(node --version) is too old. The base skills need >= 22.20."
[ -f "$skills_list" ] || die "Missing $skills_list"
bad_lines="$(awk '{ sub(/#.*/, "") } NF && NF != 2 { print NR }' "$skills_list" | tr '\n' ' ')"
[ -z "$bad_lines" ] || die "$skills_list: expected '<source> <skill-name>' on line(s): $bad_lines"

# --- 1. CLIs ------------------------------------------------------------------
echo "== CLIs"
if command -v claude >/dev/null 2>&1; then
  echo "  Claude Code present: $(command -v claude)"
else
  echo "  Installing Claude Code ..."
  curl -fsSL https://claude.ai/install.sh | bash
  hash -r
  command -v claude >/dev/null 2>&1 || die "Claude Code installation failed: 'claude' not found."
fi

if command -v opencode >/dev/null 2>&1; then
  echo "  opencode present: $(command -v opencode)"
else
  echo "  Installing opencode 2 ..."
  curl -fsSL https://opencode.ai/v2/install | bash
  hash -r
  command -v opencode >/dev/null 2>&1 || die "opencode installation failed: 'opencode' not found."
fi

version_output="$(opencode --version 2>/dev/null || true)"
major="$(printf '%s\n' "$version_output" | sed -n 's/^[^0-9]*\([0-9][0-9]*\)\..*/\1/p' | head -n 1)"
if [ -z "$major" ] || [ "$major" -lt 2 ]; then
  die "opencode 2 or newer is required, found '${version_output:-unknown}'.
Upgrade with 'opencode upgrade --major' or: curl -fsSL https://opencode.ai/v2/install | bash"
fi

# --- 2. configuration ---------------------------------------------------------
copy() {
  local src="$1" dst="$2"
  mkdir -p "$(dirname "$dst")"
  # Remove first so that a symlink at the destination is replaced, not followed.
  rm -f "$dst"
  cp "$src" "$dst"
  chmod 600 "$dst"
  echo "  $dst"
}

echo
echo "== Configuration (existing files are overwritten)"
copy "$src_dir/opencode/opencode.json" "$opencode_dir/opencode.json"
copy "$src_dir/opencode/AGENTS.md" "$opencode_dir/AGENTS.md"
copy "$src_dir/claude/settings.json" "$claude_dir/settings.json"
if [ -e "$opencode_dir/opencode.jsonc" ]; then
  echo "  WARNING: $opencode_dir/opencode.jsonc also exists. opencode and the MCP"
  echo "           installers read it too -- check or remove it."
fi

# --- 3. saved login -----------------------------------------------------------
restore_failed=false
if [ -f "$cred_file" ]; then
  echo
  echo "== Saved GitHub Copilot login"
  if (cd "$HOME" && opencode auth import "$cred_file" --standalone </dev/null); then
    rm -f "$cred_file"
    rmdir "$cred_dir" 2>/dev/null || true
    echo "  restored, deleted $cred_file"
  else
    echo "  ERROR: import failed, kept $cred_file" >&2
    restore_failed=true
  fi
fi

# --- 4. base skills -----------------------------------------------------------
echo
echo "== Base skills"
entries="$(awk '{ sub(/#.*/, "") } NF == 2 { print $1, $2 }' "$skills_list")"
if [ -z "$entries" ]; then
  echo "  none listed in $skills_list"
else
  for source in $(printf '%s\n' "$entries" | awk '!seen[$1]++ { print $1 }'); do
    names="$(printf '%s\n' "$entries" | awk -v s="$source" '$1 == s { print $2 }' | tr '\n' ' ')"
    echo "  $source: $names"
    # $names is split on purpose: one argument per skill. Run from $HOME so that
    # nothing in the current directory influences npx.
    # shellcheck disable=SC2086
    (cd "$HOME" && DISABLE_TELEMETRY=1 npx -y skills add "$source" --skill $names -g -a opencode -y </dev/null) ||
      die "Installing skills from $source failed."
    for name in $names; do
      [ -f "$skills_home/$name/SKILL.md" ] || die "Skill '$name' is missing in $skills_home after installation."
    done
  done
fi

cat <<'EOT'

Done. Remaining manual steps:
  1. Sign in (once):
       claude auth login --claudeai          # Claude Pro or Max plan
       opencode auth login github-copilot    # GitHub Copilot subscription
     Skip a login that still exists or was restored above ('opencode auth list').
  2. opencode.json was overwritten, so MCP entries in it are gone. (Re-)run the
     MCP installers you use: mcp-servers/*/install-user.sh
  3. Restart opencode ('opencode service restart') if it is already running.
If 'claude' or 'opencode' is not found, open a new terminal and check that
~/.local/bin and ~/.opencode/bin are on your PATH.
EOT
if $restore_failed; then
  echo
  echo "ERROR: the saved GitHub Copilot login was not restored (see above)." >&2
  exit 1
fi
