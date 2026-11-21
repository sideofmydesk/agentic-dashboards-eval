#!/usr/bin/env bash
# Grade one finished run with the project's hidden Playwright tests. Free: no model calls.
# Usage: scripts/grade.sh <run-id> [source] [project]     e.g. scripts/grade.sh r03-gastown origin
#   source = "repo" (default: the run's working folder, after a final commit)
#          | "origin" (main branch of the run's bare origin.git, e.g. Gas Town after merges)
#          | a git URL (e.g. the private GitHub repo used by Orchestrator.inc; its main branch)
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
RUN_ID="$1"; SRC=${2:-repo}; PROJECT=${3:-react}
WB=$(realpath "${WEB_BENCH:-$_R/vendor/web-bench}"); RUN=$(realpath "${BENCH_RUNS:-$_R/runs}/$RUN_ID")
HERE=$(cd "$(dirname "$0")" && pwd)
P="$WB/projects/$PROJECT"
G="$RUN/grade"; rm -rf "$G"; mkdir -p "$G"
bash "$HERE/fetch_run_source.sh" "$RUN" "$SRC" "$G/app"
cd "$G/app"
git -C "$RUN/repo" rev-parse HEAD > "$G/graded_commit.txt" 2>/dev/null || true
# The grader's fixed interface: original tests, Playwright config and Vite config.
rm -rf test && cp -r "$P/test" test
cp "$P/playwright.config.js" "$P/vite.config.ts" .
python3 -I - "$G/app/package.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
dev = d.setdefault("devDependencies", {})
dev["@playwright/test"] = "1.57.0"
dev.pop("@web-bench/test-util", None)
d.get("dependencies", {}).pop("@web-bench/test-util", None)
json.dump(d, open(p, "w"), indent=2)
PY
npm install --no-audit --no-fund --loglevel=error > "$G/npm_install.log" 2>&1 || { echo "npm install failed (see $G/npm_install.log): scoring 0"; }
# test-util goes inside node_modules so it shares the app's single copy of Playwright.
mkdir -p node_modules/@web-bench && rm -rf node_modules/@web-bench/test-util && cp -r "$WB/libraries/test-util" node_modules/@web-bench/test-util
npx playwright install chromium > "$G/playwright_install.log" 2>&1 || true
set +e
IS_EVAL_PRODUCTION=1 EVAL_PROJECT_ROOT=src MAX_TEST_WORKERS=${MAX_TEST_WORKERS:-2} \
  npx playwright test test/ --reporter=json > "$G/results.json" 2> "$G/playwright_stderr.log"
set -e
python3 -I "$HERE/score.py" "$G/results.json" "$P/test" | tee "$G/score.json"
