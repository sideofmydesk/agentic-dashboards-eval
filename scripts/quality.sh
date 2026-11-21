#!/usr/bin/env bash
# Grade the code behind a finished run, not just whether the app works. Free: no model calls.
# Usage: scripts/quality.sh <run-id> [source] [project]   (source as in grade.sh: repo|origin|git-url)
# Needs the pinned tools from scripts/setup_quality.sh. Writes runs/<run-id>/quality/quality.json.
# What it measures (see docs/code-quality.md):
#   analysability  cyclomatic + cognitive complexity, function length, nesting, Sonar smells
#   modularity     files, functions per module, methods per class, coupling, circular imports
#   reusability    duplicated code (jscpd), modules shared by 2+ others, custom hooks
#   testability    tests the agents wrote (unit / component / end-to-end) and the coverage they reach
set -uo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd); HERE="$_R/scripts"; Q="$_R/quality"
RUN_ID="$1"; SRC=${2:-repo}
RUN=$(realpath "${BENCH_RUNS:-$_R/runs}/$RUN_ID")
[ -x "$Q/node_modules/.bin/eslint" ] || { echo "Quality tools missing: run  bash scripts/setup_quality.sh  first"; exit 1; }
OUT="$RUN/quality"; rm -rf "$OUT"; mkdir -p "$OUT/raw"
bash "$HERE/fetch_run_source.sh" "$RUN" "$SRC" "$OUT/app" || { echo "could not fetch source"; exit 1; }
APP="$OUT/app"; BIN="$Q/node_modules/.bin"
cd "$APP"

# File sets. Code = the app's source under src/ minus tests and type stubs.
TEST_RE='(\.(test|spec)\.[cm]?[jt]sx?$)|(/__tests__/)|(^|/)(e2e|tests?)/'
find . \( -name node_modules -o -name .git \) -prune -o -type f -print | grep -Ev '/(node_modules|dist|build|coverage|public)/' \
  | grep -E '\.[cm]?[jt]sx?$' | sed 's|^\./||' | sort > "$OUT/raw/all_js.txt"
grep -E "$TEST_RE" "$OUT/raw/all_js.txt" | grep -v '\.d\.ts$' > "$OUT/raw/test_files.txt" || true
grep -E '^src/' "$OUT/raw/all_js.txt" | grep -Ev "$TEST_RE" | grep -v '\.d\.ts$' > "$OUT/raw/code_files.txt" || true
echo "code files: $(wc -l < "$OUT/raw/code_files.txt")  test files: $(wc -l < "$OUT/raw/test_files.txt")"

if [ -s "$OUT/raw/code_files.txt" ]; then
  # 1. Per-function and per-file measurements (limits at 0 so every value is reported).
  xargs -a "$OUT/raw/code_files.txt" -d '\n' "$BIN/eslint" --no-config-lookup -c "$Q/eslint.metrics.config.mjs" \
    -f json -o "$OUT/raw/eslint_metrics.json" >/dev/null 2>"$OUT/raw/eslint_metrics.err"
  # 2. SonarSource's recommended rule set: code smells and likely bugs.
  xargs -a "$OUT/raw/code_files.txt" -d '\n' "$BIN/eslint" --no-config-lookup -c "$Q/eslint.smells.config.mjs" \
    -f json -o "$OUT/raw/eslint_smells.json" >/dev/null 2>"$OUT/raw/eslint_smells.err"
  # 3. Copy-paste duplication in the source (tests excluded).
  "$BIN/jscpd" src --silent --reporters json --output "$OUT/raw/jscpd" \
    --format "javascript,typescript,jsx,tsx,css" --ignore "**/*.test.*,**/*.spec.*,**/__tests__/**,**/*.d.ts" \
    > "$OUT/raw/jscpd.log" 2>&1
  # 4. Module graph: coupling, circular imports, orphans.
  "$BIN/depcruise" src --config "$Q/dependency-cruiser.cjs" --output-type json \
    > "$OUT/raw/depcruise.json" 2>"$OUT/raw/depcruise.err"
  # 5. Classes, methods per class, functions per module, components, hooks.
  xargs -a "$OUT/raw/code_files.txt" -d '\n' node "$Q/ast_metrics.mjs" > "$OUT/raw/ast.json" 2>"$OUT/raw/ast.err"
fi

# 6. The agents' own tests: run them once with coverage, if there are any and a test script.
TEST_STATUS=none
if [ -s "$OUT/raw/test_files.txt" ] && [ "${QUALITY_RUN_TESTS:-1}" = 1 ]; then
  TEST_STATUS=$(bash "$HERE/run_own_tests.sh" "$APP" "$OUT/raw" "$Q" 2>"$OUT/raw/own_tests.err" | tail -1)
fi
echo "own tests: $TEST_STATUS"

cd "$_R"
python3 -I "$HERE/quality_summary.py" "$OUT" "$TEST_STATUS" | tee "$OUT/quality.json" | python3 -I -c '
import json,sys; q=json.load(sys.stdin); h=q["headline"]
print("  ".join(f"{k}={v}" for k,v in h.items()))'
