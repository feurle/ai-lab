#!/usr/bin/env bash
# Removes the opencode harness for the CURRENT USER. You pick what goes; the
# selected paths are deleted PERMANENTLY, there is no backup.
#
# Usage: uninstall-user.sh          interactive selection and confirmation
#        uninstall-user.sh --yes    remove the default selection without asking
#
# When opencode sessions and logins are selected, it offers to save the GitHub
# Copilot login first; install-user.sh restores it.
#
# Close opencode and Claude Code before running this.
set -euo pipefail

src_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$src_dir/.." && pwd)"
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
cache_home="${XDG_CACHE_HOME:-$HOME/.cache}"
state_home="${XDG_STATE_HOME:-$HOME/.local/state}"
skills_list="$src_dir/base-skills.txt"
skills_home="$HOME/.agents/skills"
# Read by install-user.sh; keep both scripts in sync. Never removed here.
cred_dir="$config_home/opencode-harness"
cred_file="$cred_dir/copilot.json"

export PATH="$PATH:$HOME/.local/bin:$HOME/.opencode/bin"

assume_yes=false
case "${1:-}" in
  "") ;;
  --yes) assume_yes=true ;;
  -h | --help)
    sed -n '2,/^set -euo/p' "${BASH_SOURCE[0]}" | sed '$d; s/^# \{0,1\}//'
    exit 0
    ;;
  *)
    echo "Unknown argument: $1 (see --help)" >&2
    exit 2
    ;;
esac
[ "$#" -le 1 ] || {
  echo "Too many arguments (see --help)" >&2
  exit 2
}

# Index = number shown in the menu. selected: 1 = remove by default.
count=14
label[1]="Claude Code CLI           ~/.local/bin/claude, its versions, cache and state"
label[2]="Claude Code config+login  ~/.claude.json, ~/.claude/ except sessions"
label[3]="Claude Code sessions      ~/.claude/projects/, ~/.claude/history.jsonl"
label[4]="opencode CLI              ~/.opencode/bin/"
label[5]="opencode config           $config_home/opencode/"
label[6]="opencode sessions+logins  $data_home/opencode/ (includes the Copilot login)"
label[7]="opencode cache+state      $cache_home/opencode/, $state_home/opencode/"
label[8]="Plugin debug log          $data_home/opencode-claude/"
label[9]="Base skills               those listed in base-skills.txt"
label[10]="Repo skills               scripts/uninstall-skills.sh"
label[11]="openhab MCP server        mcp-servers/openhab-python/uninstall-user.sh"
label[12]="chrome-devtools MCP       mcp-servers/chrome-devtools/uninstall-user.sh"
label[13]="/send-last command        commands/send-last/uninstall-user.sh"
label[14]="opencode plans etc.       ~/.opencode/ except bin/"
selected=(0 1 1 0 1 1 0 1 1 1 0 0 0 0 0)

show_menu() {
  local i mark
  echo
  echo "Select what to remove ([x] = will be removed):"
  for ((i = 1; i <= count; i++)); do
    mark=" "
    [ "${selected[$i]}" = 1 ] && mark="x"
    printf '  [%s] %2d  %s\n' "$mark" "$i" "${label[$i]}"
  done
  echo "Resuming an old Claude chat in opencode needs both 3 and 6 to be kept."
}

if ! $assume_yes; then
  while true; do
    show_menu
    read -r -p "Numbers to toggle, Enter to continue, q to quit: " answer || {
      echo
      echo "Aborted, nothing removed."
      exit 1
    }
    [ -n "$answer" ] || break
    if [ "$answer" = q ]; then
      echo "Aborted, nothing removed."
      exit 0
    fi
    read -r -a tokens <<<"${answer//,/ }"
    for token in ${tokens[@]+"${tokens[@]}"}; do
      valid=false
      for ((i = 1; i <= count; i++)); do
        if [ "$token" = "$i" ]; then
          selected[i]=$((1 - selected[i]))
          valid=true
        fi
      done
      $valid || echo "Ignoring '$token': not a number between 1 and $count."
    done
  done
fi

is_selected() { [ "${selected[$1]}" = 1 ]; }

any=false
echo
echo "To be removed:"
for ((i = 1; i <= count; i++)); do
  if is_selected "$i"; then
    echo "  ${label[$i]}"
    any=true
  fi
done
if ! $any; then
  echo "  nothing"
  exit 0
fi

# --yes never selects item 6 (not a default), so there is nothing to ask then.
save_login=false
if ! $assume_yes && is_selected 6 && [ -d "$data_home/opencode" ]; then
  echo
  while true; do
    read -r -p "Save the GitHub Copilot login to $cred_file first? [Y/n] " answer || {
      echo
      echo "Aborted, nothing removed."
      exit 1
    }
    case "$answer" in
      "" | y | Y | yes)
        save_login=true
        break
        ;;
      n | N | no) break ;;
    esac
  done
fi

if ! $assume_yes; then
  echo
  read -r -p "This cannot be undone. Type 'yes' to proceed: " confirm || confirm=""
  if [ "$confirm" != yes ]; then
    echo "Aborted, nothing removed."
    exit 1
  fi
fi

login_saved=false
# Writes through a temporary file, so a failed export never damages an earlier one.
save_copilot_login() {
  local tmp
  command -v opencode >/dev/null 2>&1 || {
    echo "  'opencode' not found" >&2
    return 1
  }
  mkdir -p "$cred_dir" && chmod 700 "$cred_dir" || return 1
  tmp="$(mktemp "$cred_dir/.copilot.XXXXXX")" || return 1 # mode 600
  if ! (cd "$HOME" && opencode auth export github-copilot --standalone </dev/null >"$tmp"); then
    rm -f "$tmp"
    return 1
  fi
  if [ "$(tr -d '[:space:]' <"$tmp")" = "[]" ]; then
    rm -f "$tmp"
    echo "  no GitHub Copilot login stored, nothing to save"
    return 0
  fi
  if ! grep -q '"github-copilot"' "$tmp" || ! mv -f "$tmp" "$cred_file"; then
    rm -f "$tmp"
    return 1
  fi
  login_saved=true
  echo "  saved to $cred_file"
}

# Has to happen before anything is removed.
if $save_login; then
  echo
  echo "== Saving the GitHub Copilot login"
  if ! save_copilot_login; then
    echo "ERROR: could not save the login. Nothing was removed." >&2
    exit 1
  fi
fi

failures=()

remove() {
  local path
  for path in "$@"; do
    case "$path" in
      "" | / | "$HOME" | "$HOME/")
        echo "  REFUSING to remove '$path'" >&2
        failures+=("refused: '$path'")
        continue
        ;;
    esac
    if [ -e "$path" ] || [ -L "$path" ]; then
      if rm -rf -- "$path"; then
        echo "  removed $path"
      else
        failures+=("could not remove $path")
      fi
    fi
  done
}

# Remove everything directly inside $1 except the names given after it.
remove_except() {
  local dir="$1" entry name keep skip
  shift
  [ -d "$dir" ] || return 0
  for entry in "$dir"/* "$dir"/.[!.]* "$dir"/..?*; do
    [ -e "$entry" ] || [ -L "$entry" ] || continue
    name="${entry##*/}"
    skip=false
    for keep in "$@"; do
      [ "$name" = "$keep" ] && skip=true
    done
    $skip || remove "$entry"
  done
}

run_script() {
  echo
  echo "== $1"
  if ! bash "$repo_root/$1"; then
    failures+=("$1 failed")
  fi
}

# Stop the opencode background server before touching its files.
if { is_selected 4 || is_selected 5 || is_selected 6 || is_selected 7; } &&
  command -v opencode >/dev/null 2>&1; then
  echo
  echo "== Stopping the opencode background server"
  opencode service stop || echo "  could not stop it (continuing)"
fi

# Repo components first: their scripts need the CLIs and config files.
if is_selected 10; then
  echo
  echo "== scripts/uninstall-skills.sh"
  # Answers its prompt with "3" = both skill directories.
  echo 3 | bash "$repo_root/scripts/uninstall-skills.sh" || failures+=("scripts/uninstall-skills.sh failed")
fi
if is_selected 11; then run_script mcp-servers/openhab-python/uninstall-user.sh; fi
if is_selected 12; then run_script mcp-servers/chrome-devtools/uninstall-user.sh; fi
if is_selected 13; then run_script commands/send-last/uninstall-user.sh; fi

if is_selected 9; then
  echo
  echo "== Base skills"
  installed=""
  if [ -f "$skills_list" ]; then
    names="$(awk '{ sub(/#.*/, "") } NF == 2 { print $2 }' "$skills_list")"
    for name in $names; do
      if [ -e "$skills_home/$name" ]; then installed="$installed $name"; fi
    done
  fi
  if [ -z "$installed" ]; then
    echo "  none installed"
  elif ! command -v npx >/dev/null 2>&1; then
    failures+=("base skills not removed: 'npx' not found")
  else
    # shellcheck disable=SC2086
    (cd "$HOME" && DISABLE_TELEMETRY=1 npx -y skills remove -g $installed -y </dev/null) ||
      failures+=("removing the base skills failed")
  fi
fi

echo
echo "== Files"

if is_selected 2; then
  # On macOS the login lives in the Keychain, so deleting files is not enough.
  if command -v claude >/dev/null 2>&1; then
    claude auth logout </dev/null || echo "  'claude auth logout' failed (continuing)"
  fi
  remove "$HOME/.claude.json" "$HOME/.claude.json.backup"
fi
if is_selected 2 && is_selected 3; then
  remove "$HOME/.claude"
elif is_selected 2; then
  remove_except "$HOME/.claude" projects history.jsonl
elif is_selected 3; then
  remove "$HOME/.claude/projects" "$HOME/.claude/history.jsonl"
fi
if is_selected 1; then
  remove "$HOME/.local/bin/claude" "$data_home/claude" "$cache_home/claude" \
    "$cache_home/claude-cli-nodejs" "$state_home/claude"
fi

if is_selected 4 && is_selected 14; then
  remove "$HOME/.opencode"
elif is_selected 4; then
  remove "$HOME/.opencode/bin"
elif is_selected 14; then
  remove_except "$HOME/.opencode" bin
fi
if is_selected 5; then remove "$config_home/opencode"; fi
if is_selected 6; then remove "$data_home/opencode"; fi
if is_selected 7; then remove "$cache_home/opencode" "$state_home/opencode"; fi
if is_selected 8; then remove "$data_home/opencode-claude"; fi

hash -r
for pair in 1:claude 4:opencode; do
  if is_selected "${pair%%:*}" && command -v "${pair#*:}" >/dev/null 2>&1; then
    echo "  NOTE: '${pair#*:}' is still on PATH at $(command -v "${pair#*:}") (installed another way?)"
  fi
done

echo
if $login_saved; then
  echo "$cred_file contains your Copilot token in plain text."
  echo "install-user.sh restores it and then deletes the file."
fi
if is_selected 6; then
  echo "The GitHub Copilot OAuth grant is still valid. Revoke it under"
  echo "https://github.com/settings/applications if you want it gone."
fi
if is_selected 4; then
  echo "A PATH line for ~/.opencode/bin may remain in your shell rc file."
fi
if [ "${#failures[@]}" -gt 0 ]; then
  echo "Finished with errors:" >&2
  printf '  - %s\n' "${failures[@]}" >&2
  exit 1
fi
echo "Done."
