#!/usr/bin/env bash
# Everything to do after a fan-out run, in order. Free: no model calls (judge.sh is separate).
# Usage: scripts/after_run.sh <run-id> [repo|origin|git-url]   e.g. scripts/after_run.sh f03-gastown origin
# Takes 10 to 30 minutes, most of it in history_grade.py; set HISTORY_EVERY=0 to skip that step.
set -uo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd); HERE="$_R/scripts"
RUN_ID="$1"; SRC=${2:-repo}
RUN="${BENCH_RUNS:-$_R/runs}/$RUN_ID"
step() { echo; echo "== $*"; }
if ss -ltn 2>/dev/null | grep -qE ':(3005|3006|3007|3211) '; then
  echo "A dev server is still listening on 3005, 3006, 3007 or 3211. Stop it first (ss -ltnp), then run this again."; exit 1
fi
step "1/6 hidden tests, per app, and the shared changelog";  bash "$HERE/grade_fanout.sh" "$RUN_ID" "$SRC"
step "2/6 tasks done by minute";                            python3 -I "$HERE/task_times.py" "$RUN_ID" "$SRC"
step "3/6 code quality, per app"
if [ -x "$_R/quality/node_modules/.bin/eslint" ]; then
  for d in "$RUN"/app-*/; do a=$(basename "$d"); bash "$HERE/quality.sh" "$RUN_ID/$a" repo | tail -1 | sed "s/^/$a: /"; done
else
  echo "skipped: run  bash scripts/setup_quality.sh  once first"
fi
step "4/6 concurrency and cost split"
BL=${BENCH_BASELINE:-f01-control}  # round 2: BENCH_BASELINE=f05-control
BASE=(); [ "$RUN_ID" != "$BL" ] && [ -f "${BENCH_RUNS:-$_R/runs}/$BL/run_metrics.json" ] && BASE=(--baseline "$BL")
python3 -I "$HERE/run_metrics.py" "$RUN_ID" "${BASE[@]}"
step "5/6 regressions and merge conflicts along main"
if [ "${HISTORY_EVERY:-2}" = 0 ]; then
  python3 -I "$HERE/history_grade.py" "$RUN_ID" "$SRC" --only-merges
else
  python3 -I "$HERE/history_grade.py" "$RUN_ID" "$SRC" --every "${HISTORY_EVERY:-2}"
fi
step "6/6 copy the numbers into results/results.csv";        python3 -I "$HERE/fill_results.py" "$RUN_ID"
