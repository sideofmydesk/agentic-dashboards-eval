#!/usr/bin/env bash
# Run the tests an agent wrote (never the hidden grading tests) once, with coverage.
# Prints one status word last: passed | failed | timeout | no-test-script | install-failed
# Coverage: Vitest -> its built-in V8 coverage; Jest -> --coverage; anything else -> c8 around npm test.
set -uo pipefail
APP="$1"; RAW="$2"; Q="$3"; cd "$APP"
export CI=1   # one pass, no watch mode
LIMIT=${QUALITY_TEST_TIMEOUT:-600}
SCRIPT=$(node -e 'const p=require("./package.json");const s=(p.scripts||{}).test||"";process.stdout.write(/no test specified|@web-bench\/test-util/.test(s)?"":s)' 2>/dev/null)
[ -n "$SCRIPT" ] || { echo no-test-script; exit 0; }
# Retry with --legacy-peer-deps: agent-written package.json files often have peer conflicts.
npm install --no-audit --no-fund --loglevel=error > "$RAW/own_tests_install.log" 2>&1 \
  || npm install --legacy-peer-deps --no-audit --no-fund --loglevel=error >> "$RAW/own_tests_install.log" 2>&1 \
  || { echo install-failed; exit 0; }
has() { node -e "const p=require('./package.json');process.exit(({...p.dependencies,...p.devDependencies})['$1']?0:1)"; }
mkdir -p "$RAW/coverage"
if has vitest; then
  V=$(node -p 'require("vitest/package.json").version')
  npm install --no-save --legacy-peer-deps --no-audit --no-fund --loglevel=error "@vitest/coverage-v8@$V" >> "$RAW/own_tests_install.log" 2>&1
  echo vitest > "$RAW/coverage_method.txt"
  timeout "$LIMIT" npx vitest run --coverage.enabled --coverage.reportOnFailure --coverage.provider=v8 --coverage.reporter=json-summary \
    --coverage.reportsDirectory="$RAW/coverage" --coverage.include='src/**' > "$RAW/own_tests.log" 2>&1; RC=$?
elif has jest; then
  echo jest > "$RAW/coverage_method.txt"
  timeout "$LIMIT" npx jest --coverage --coverageReporters=json-summary --coverageDirectory="$RAW/coverage" \
    --collectCoverageFrom='src/**/*.{js,jsx,ts,tsx}' > "$RAW/own_tests.log" 2>&1; RC=$?
else
  echo c8 > "$RAW/coverage_method.txt"
  timeout "$LIMIT" "$Q/node_modules/.bin/c8" --reporter=json-summary --report-dir="$RAW/coverage" \
    --include='src/**' npm test > "$RAW/own_tests.log" 2>&1; RC=$?
fi
[ $RC -eq 124 ] && echo timeout || { [ $RC -eq 0 ] && echo passed || echo failed; }
