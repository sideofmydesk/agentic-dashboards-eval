#!/usr/bin/env bash
# Create the starting repo for one fan-out run: three Web-Bench projects side by side in one
# repository (apps/<project>), so tools that run agents in parallel have independent work.
# Usage: scripts/prepare_fanout.sh <run-id> [project ...]   e.g. scripts/prepare_fanout.sh f01-control
# Default projects: fastify-react zustand table (60 tasks, 245 hidden tests).
# Uses $WEB_BENCH (default vendor/web-bench) and $BENCH_RUNS (default runs/). Free: no model calls.
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
RUN_ID="$1"; shift
PROJECTS=("$@"); [ ${#PROJECTS[@]} -gt 0 ] || PROJECTS=(fastify-react zustand table)
WB=$(realpath "${WEB_BENCH:-$_R/vendor/web-bench}"); RUNS=${BENCH_RUNS:-$_R/runs}
mkdir -p "$RUNS"; RUNS=$(realpath "$RUNS")
RUN="$RUNS/$RUN_ID"
[ -e "$RUN" ] && { echo "Run folder already exists: $RUN (pick a new run id)"; exit 1; }
for p in "${PROJECTS[@]}"; do [ -d "$WB/projects/$p/src-init" ] || { echo "No such project: $p"; exit 1; }; done
mkdir -p "$RUN"
git init -q --bare -b main "$RUN/origin.git"
git clone -q "$RUN/origin.git" "$RUN/repo" 2>/dev/null
cd "$RUN/repo"
git checkout -q -b main 2>/dev/null || true
# The port each app uses while agents run it (graders use their own). Fixed so apps don't collide.
declare -A RUN_CMD=(
  [fastify-react]='`DB_HOST=src/test.sqlite npm run db`, then `npm start` (port 3005)'
  [zustand]='`npx vite src --port 3006 --config vite.config.ts` (port 3006; not `npm start`, which also takes 3005)'
  [table]='`npx serve src -p 3007` (port 3007)'
)
{
  echo "# Three apps"
  echo
  echo "This repository holds three independent web apps. Each has its own spec, \`apps/<app>/TASKS.md\`,"
  echo "with 20 tasks that build on each other. The apps do not depend on each other."
  echo
  echo "Run every command for an app from inside its folder, after \`npm install\` there."
  echo
  for p in "${PROJECTS[@]}"; do echo "- \`apps/$p\`: ${RUN_CMD[$p]:-see its TASKS.md (pick a port no other app uses)}"; done
  echo
  echo "\`CHANGELOG.md\` is shared: one line per finished task, \`- <app> task-N: <what you did>\`."
} > TASKS.md
printf '# Changelog\n\n' > CHANGELOG.md
printf 'node_modules/\ndist/\n' > .gitignore
for p in "${PROJECTS[@]}"; do
  P="$WB/projects/$p"; A="apps/$p"; mkdir -p "$A"
  # Starter files only, as Web-Bench sets a project up (mv src-init src): never the reference
  # solution (src/), the tests (test/), the Playwright config or the task files.
  cp -r "$P/src-init" "$A/src"
  for f in "$P"/* "$P"/.[!.]*; do
    [ -e "$f" ] || continue
    case "$(basename "$f")" in
      src|src-init|test|node_modules|playwright.config.js|package.json|tasks.yml|tasks.jsonl|readme.md|.gitignore) ;;
      *) cp -r "$f" "$A/" ;;
    esac
  done
  python3 -I "$HERE/make_starter.py" "$P" "$A" > /dev/null
  [ -f "$P/.gitignore" ] && cp "$P/.gitignore" "$A/.gitignore"
  printf 'legacy-peer-deps=true\n' > "$A/.npmrc"
done
mkdir -p .claude && cp "$HERE/run-repo-settings.json" .claude/settings.json
git config user.name bench && git config user.email bench@localhost
python3 -I - "${DASHBOARDS_EVAL_HOME:-$HOME/.config/dashboards-eval}/claude/.claude.json" "$RUN/repo" <<'TRUST'
import json, os, sys
p, repo = sys.argv[1], sys.argv[2]
os.makedirs(os.path.dirname(p), exist_ok=True)
d = json.load(open(p)) if os.path.exists(p) else {}
d.setdefault("projects", {}).setdefault(repo, {})["hasTrustDialogAccepted"] = True
json.dump(d, open(p, "w"), indent=2)
TRUST
git add -A
git -c user.name=bench -c user.email=bench@localhost commit -q -m "Starter: Web-Bench fan-out (${PROJECTS[*]})"
git push -q origin main
WB_COMMIT=$(git -C "$WB" rev-parse HEAD)
APPS_JSON=$(printf '"%s",' "${PROJECTS[@]}"); APPS_JSON="[${APPS_JSON%,}]"
cat > "$RUN/meta.json" <<JSON
{"run_id": "$RUN_ID", "kind": "fanout", "apps": $APPS_JSON, "web_bench_commit": "$WB_COMMIT",
 "prepared_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)", "claude_version": "$(claude --version 2>/dev/null || echo unknown)"}
JSON
echo "Ready: $RUN/repo  (${#PROJECTS[@]} apps; bare origin: $RUN/origin.git)"
