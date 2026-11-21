#!/usr/bin/env bash
# One-time setup check, run inside WSL Ubuntu from the repo folder. Free: no model calls.
# Downloads Web-Bench at the pinned commit into vendor/ and checks the tools the pilot needs.
set -uo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
WB_COMMIT=7b31ca2b786eef120dd49ce63dd03d0c0006046d
if [ ! -d "$_R/vendor/web-bench/.git" ]; then
  git clone --filter=blob:none https://github.com/bytedance/web-bench.git "$_R/vendor/web-bench"
fi
git -C "$_R/vendor/web-bench" checkout -q "$WB_COMMIT" && echo "web-bench at $WB_COMMIT"
ok=0
chk() { if command -v "$1" >/dev/null 2>&1; then printf '  ok   %-8s %s\n' "$1" "$($2 2>&1 | head -1)"; else printf '  MISSING %s  (%s)\n' "$1" "$3"; ok=1; fi; }
echo "Needed for every run:"
chk git    "git --version"    "sudo apt install git"
chk node   "node -v"          "Node 22: see README step 2"
chk npm    "npm -v"           "comes with Node"
chk python3 "python3 --version" "sudo apt install python3"
chk claude "claude --version" "npm install -g @anthropic-ai/claude-code"
echo "Needed for the Gas Town run:"
chk gt     "gt --version"     "README step 7"
chk bd     "bd --version"     "README step 7"
chk dolt   "dolt version"     "README step 7"
chk tmux   "tmux -V"          "sudo apt install tmux"
chk sqlite3 "sqlite3 --version" "sudo apt install sqlite3"
echo "Needed for the Orchestrator.inc run:"
chk ao     "ao version"       "README step 8 (the desktop app installs it)"
[ -s "${DASHBOARDS_EVAL_HOME:-$HOME/.config/dashboards-eval}/api-key" ] && echo "  ok   bench API key file present" || { echo "  MISSING bench API key file (README step 3)"; ok=1; }
exit $ok
