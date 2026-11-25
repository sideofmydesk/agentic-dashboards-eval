#!/usr/bin/env bash
# Start the control or Agent Teams run in this terminal (interactive Claude Code).
# Run this in a bench terminal (source scripts/bench-shell.sh), with the cost watcher
# already running in a second bench terminal.
# Usage: scripts/start_run.sh r01-control | r02-agent-teams | f01-control | f02-agent-teams | f05-control | f06-agent-teams
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
RUN_ID="$1"; RUN="${BENCH_RUNS:-$_R/runs}/$RUN_ID"
[ -d "$RUN/repo" ] || { echo "Prepare it first: scripts/prepare_run.sh $RUN_ID"; exit 1; }
case "$(command -v claude)" in */bench-bin/claude) ;; *) echo "Not a bench terminal: run 'source scripts/bench-shell.sh' first"; exit 1;; esac
PROMPT=$(bash "$_R/scripts/prompt.sh" "$RUN_ID")
date -u +%Y-%m-%dT%H:%M:%SZ > "$RUN/tool_started_at.txt"
cd "$RUN/repo"
case "$RUN_ID" in
  r01-control|f01-control|f05-control)             exec claude --disallowedTools Agent -- "$PROMPT" ;;
  r02-agent-teams|f02-agent-teams|f06-agent-teams) CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 exec claude -- "$PROMPT" ;;
  *) echo "Gas Town and Orchestrator.inc are started by hand: see README steps 7 and 8"; exit 1 ;;
esac
