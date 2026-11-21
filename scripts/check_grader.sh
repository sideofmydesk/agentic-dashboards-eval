#!/usr/bin/env bash
# Free check that grading works on your machine: grades Web-Bench's own reference
# solution for the project. Expect 91/91 for fastify-react (59/59 for react). No model calls.
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
PROJECT=${1:-fastify-react}
WB=$(realpath "${WEB_BENCH:-$_R/vendor/web-bench}"); RUNS=${BENCH_RUNS:-$_R/runs}
REF="$RUNS/ref-$PROJECT"; rm -rf "$REF"; mkdir -p "$REF/repo"
(cd "$WB/projects/$PROJECT" && tar --exclude=test --exclude=node_modules -cf - .) | tar -C "$REF/repo" -xf -
# Use the package.json a real run starts from, so this check covers the same path as a run.
python3 -I "$_R/scripts/make_starter.py" "$WB/projects/$PROJECT" "$REF/repo" > /dev/null
bash "$_R/scripts/grade.sh" "ref-$PROJECT" repo "$PROJECT"
# Code-quality baseline: the same measurements on the human-written reference solution.
if [ -x "$_R/quality/node_modules/.bin/eslint" ]; then
  QUALITY_RUN_TESTS=0 bash "$_R/scripts/quality.sh" "ref-$PROJECT" repo
else
  echo "(skip the quality baseline: run  bash scripts/setup_quality.sh  first)"
fi
