#!/usr/bin/env bash
# Gas Town run only. Gas Town starts every agent (Refinery, each polecat) in its own git worktree
# under the town folder, and Claude Code asks "do you trust this folder?" once per git root. Gas
# Town expects that prompt to be skipped; it is not, so the agent would wait forever. This answers
# "Yes, I trust this folder" for folders under the town folder only, and logs each answer.
# Usage: bash scripts/gt_trust_watch.sh [town-dir] [log-file]      (run it in its own terminal)
TOWN=$(realpath "${1:-$HOME/gt}"); LOG=${2:-/dev/stdout}
echo "$(date -u +%H:%M:%SZ) watching Gas Town sessions for trust prompts under $TOWN" >> "$LOG"
while :; do
  for sock in /tmp/tmux-"$(id -u)"/gt-*; do
    [ -S "$sock" ] || continue
    n=$(basename "$sock")
    for s in $(tmux -L "$n" ls -F '#S' 2>/dev/null); do
      P=$(tmux -L "$n" capture-pane -p -t "$s" 2>/dev/null) || continue
      if grep -q 'Yes, I trust this folder' <<<"$P"; then
        dir=$(awk '/Accessing workspace/{f=1;next} f && /^[[:space:]]*\//{gsub(/[[:space:]]/,""); print; exit}' <<<"$P")
        case "$dir/" in
          "$TOWN"/*) tmux -L "$n" send-keys -t "$s" Down; sleep 0.4; tmux -L "$n" send-keys -t "$s" Enter
                     echo "$(date -u +%H:%M:%SZ) trusted $dir (session $s)" >> "$LOG"; sleep 2 ;;
          *)         echo "$(date -u +%H:%M:%SZ) NOT answering trust prompt for $dir (session $s): outside $TOWN" >> "$LOG"; sleep 5 ;;
        esac
      fi
    done
  done
  sleep 2
done
