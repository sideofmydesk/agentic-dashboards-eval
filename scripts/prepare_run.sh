#!/usr/bin/env bash
# Create a fresh, identical starting repo for one pilot run.
# Usage: scripts/prepare_run.sh <run-id> [project]     e.g. scripts/prepare_run.sh r01-control
# Uses $WEB_BENCH (default vendor/web-bench) and $BENCH_RUNS (default runs/). Free: no model calls.
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
RUN_ID="$1"; PROJECT=${2:-fastify-react}
WB=$(realpath "${WEB_BENCH:-$_R/vendor/web-bench}"); RUNS=${BENCH_RUNS:-$_R/runs}
mkdir -p "$RUNS"; RUNS=$(realpath "$RUNS")
HERE=$(cd "$(dirname "$0")" && pwd)
P="$WB/projects/$PROJECT"
[ -d "$P/src-init" ] || { echo "No such project: $P"; exit 1; }
RUN="$RUNS/$RUN_ID"
[ -e "$RUN" ] && { echo "Run folder already exists: $RUN (pick a new run id)"; exit 1; }
mkdir -p "$RUN"
git init -q --bare -b main "$RUN/origin.git"
git clone -q "$RUN/origin.git" "$RUN/repo" 2>/dev/null
cd "$RUN/repo"
git checkout -q -b main 2>/dev/null || true
# Starter files only: no reference solution (src/), no tests (test/), no Playwright config.
cp -r "$P/src-init" src
for f in vite.config.ts tsconfig.json typings.d.ts; do [ -f "$P/$f" ] && cp "$P/$f" .; done
# Launcher scripts some projects start the app with (dev server, database setup). Not answers.
[ -d "$P/scripts" ] && cp -r "$P/scripts" scripts
python3 -I "$HERE/make_starter.py" "$P" .
mkdir -p .claude && cp "$HERE/run-repo-settings.json" .claude/settings.json
printf 'node_modules/\ndist/\n' > .gitignore
[ -f "$P/.gitignore" ] && { cat "$P/.gitignore"; echo; } >> .gitignore
# Web-Bench installs with pnpm, which tolerates peer-version conflicts in its package.json files.
printf 'legacy-peer-deps=true\n' > .npmrc
# A repo-local identity, so agents can commit without inventing one.
git config user.name bench && git config user.email bench@localhost
# Mark this folder as trusted for bench sessions, so no one has to answer the trust prompt.
python3 -I - "${DASHBOARDS_EVAL_HOME:-$HOME/.config/dashboards-eval}/claude/.claude.json" "$RUN/repo" <<'TRUST'
import json, os, sys
p, repo = sys.argv[1], sys.argv[2]
os.makedirs(os.path.dirname(p), exist_ok=True)
d = json.load(open(p)) if os.path.exists(p) else {}
d.setdefault("projects", {}).setdefault(repo, {})["hasTrustDialogAccepted"] = True
json.dump(d, open(p, "w"), indent=2)
TRUST
git add -A
git -c user.name=bench -c user.email=bench@localhost commit -q -m "Starter: Web-Bench $PROJECT (src-init + 20-task spec)"
git push -q origin main
WB_COMMIT=$(git -C "$WB" rev-parse HEAD)
cat > "$RUN/meta.json" <<JSON
{"run_id": "$RUN_ID", "project": "$PROJECT", "web_bench_commit": "$WB_COMMIT",
 "prepared_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)", "claude_version": "$(claude --version 2>/dev/null || echo unknown)"}
JSON
echo "Ready: $RUN/repo  (bare origin: $RUN/origin.git)"
