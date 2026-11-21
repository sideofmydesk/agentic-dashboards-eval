#!/usr/bin/env bash
# Print the full prompt for a run: the tool's lines followed by the shared core.
# Usage: scripts/prompt.sh r02-agent-teams
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
grep -v '^<!--' "$_R/prompts/$1.md"
# Fan-out runs (f01 to f04) build three apps at once and use their own core prompt.
case "$1" in f0*) cat "$_R/prompts/fanout-core.md" ;; *) cat "$_R/prompts/core.md" ;; esac
