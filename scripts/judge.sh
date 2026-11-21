#!/usr/bin/env bash
# Blind design review of each run's code by an LLM judge, against prompts/judge.md.
# PAID (small): about $0.05-0.15 per review on Sonnet 5.5; default 3 reviews per run, so
# roughly $1-2 for all 4 runs. Run it in a bench terminal (source scripts/bench-shell.sh) so it
# uses the bench key and the cost watcher can see it.
# Usage: scripts/judge.sh [--reps N] <run-id>... (runs must have been through quality.sh first)
# Blinding: each run's code is redacted of tool names and labelled with a random letter; the
# letter-to-run key is written to runs/judge/key.json and only joined in at the end.
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd); RUNS=$(realpath "${BENCH_RUNS:-$_R/runs}")
REPS=3; [ "${1:-}" = "--reps" ] && { REPS=$2; shift 2; }
[ $# -ge 1 ] || { echo "usage: scripts/judge.sh [--reps N] <run-id>..."; exit 1; }
case "$(command -v claude)" in */bench-bin/claude) ;; *) echo "Not a bench terminal: run 'source scripts/bench-shell.sh' first"; exit 1;; esac
J="$RUNS/judge"; mkdir -p "$J"
python3 -I "$_R/scripts/judge_bundle.py" "$RUNS" "$J" "$@"
PROMPT=$(cat "$_R/prompts/judge.md")
for B in "$J"/bundle-*.txt; do
  L=$(basename "$B" .txt); L=${L#bundle-}
  for i in $(seq 1 "$REPS"); do
    OUTF="$J/review-$L-$i.json"; [ -s "$OUTF" ] && continue
    echo "review $L #$i"
    claude -p --tools "" --output-format json "$PROMPT" < "$B" > "$OUTF" || echo "  review failed (kept $OUTF)"
  done
done
python3 -I "$_R/scripts/judge_summary.py" "$J"
