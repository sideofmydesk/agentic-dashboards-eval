#!/usr/bin/env bash
# Grade one finished run with the project's hidden Playwright tests. Free: no model calls.
# Usage: scripts/grade.sh <run-id> [source] [project]     e.g. scripts/grade.sh r03-gastown origin
#   source = "repo" (default: the run's working folder, after a final commit)
#          | "origin" (main branch of the run's bare origin.git, e.g. Gas Town after merges)
#          | a git URL (e.g. the private GitHub repo used by Orchestrator.inc; its main branch)
# GRADE_TESTS="test/task-1.spec.js test/task-2.spec.js" runs only those test files (history_grade.py).
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
RUN_ID="$1"; SRC=${2:-repo}; PROJECT=${3:-fastify-react}
WB=$(realpath "${WEB_BENCH:-$_R/vendor/web-bench}"); RUN=$(realpath "${BENCH_RUNS:-$_R/runs}/$RUN_ID")
HERE=$(cd "$(dirname "$0")" && pwd)
P="$WB/projects/$PROJECT"
G="$RUN/grade"; rm -rf "$G"; mkdir -p "$G"
bash "$HERE/fetch_run_source.sh" "$RUN" "$SRC" "$G/app"
cd "$G/app"
git -C "$RUN/repo" rev-parse HEAD > "$G/graded_commit.txt" 2>/dev/null || true
# The grader's fixed interface: original tests, Playwright config, Vite config, launcher scripts
# and the npm scripts that start the app. Web-Bench never lets agents change these.
rm -rf test && cp -r "$P/test" test
cp "$P/playwright.config.js" .
[ -f "$P/vite.config.ts" ] && cp "$P/vite.config.ts" .
[ -d "$P/scripts" ] && { rm -rf scripts; cp -r "$P/scripts" scripts; }
python3 -I - "$G/app/package.json" "$P/package.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); ref = json.load(open(sys.argv[2]))
dev = d.setdefault("devDependencies", {})
dev["@playwright/test"] = "1.57.0"
for section in ("dependencies", "devDependencies"):
    for k in ("@web-bench/test-util", "@web-bench/shop-test-util"):
        d.get(section, {}).pop(k, None)
scripts = d.setdefault("scripts", {})
for k in ("start", "dev", "db"):
    if k in ref.get("scripts", {}):
        scripts[k] = ref["scripts"][k]
json.dump(d, open(p, "w"), indent=2)
PY
# Retry with --legacy-peer-deps: Web-Bench's own package.json files have peer conflicts npm rejects.
npm install --no-audit --no-fund --loglevel=error > "$G/npm_install.log" 2>&1 \
  || npm install --legacy-peer-deps --no-audit --no-fund --loglevel=error >> "$G/npm_install.log" 2>&1 \
  || { echo "npm install failed (see $G/npm_install.log): scoring 0"; }
# Test helpers go inside node_modules so they share the app's single copy of Playwright.
mkdir -p node_modules/@web-bench && rm -rf node_modules/@web-bench/test-util && cp -r "$WB/libraries/test-util" node_modules/@web-bench/test-util
# shop-test-util mixes require() with export, so Playwright has to transpile it, and Playwright
# skips anything whose real path is under node_modules. Link it in, as Web-Bench's pnpm workspace does.
if [ -d "$WB/libraries/shop-test-util" ]; then
  rm -rf .wb-libs node_modules/@web-bench/shop-test-util
  mkdir -p .wb-libs && cp -r "$WB/libraries/shop-test-util" .wb-libs/shop-test-util
  ln -s ../../.wb-libs/shop-test-util node_modules/@web-bench/shop-test-util
fi
npx playwright install chromium > "$G/playwright_install.log" 2>&1 || true
PORT=${EVAL_PROJECT_PORT:-$(sed -n 's/.*EVAL_PROJECT_PORT *|| *\([0-9]\+\).*/\1/p' playwright.config.js | head -1)}
if [ -n "$PORT" ] && (exec 3<>"/dev/tcp/127.0.0.1/$PORT") 2>/dev/null; then
  echo "WARNING: port $PORT is already in use (a dev server left running?). The tests will fail to start the app. Stop it and grade again."
fi
set +e
IS_EVAL_PRODUCTION=1 EVAL_PROJECT_ROOT=src MAX_TEST_WORKERS=${MAX_TEST_WORKERS:-2} \
  npx playwright test ${GRADE_TESTS:-test/} --reporter=json > "$G/results.json" 2> "$G/playwright_stderr.log"
set -e
python3 -I "$HERE/score.py" "$G/results.json" "$P/test" | tee "$G/score.json"
