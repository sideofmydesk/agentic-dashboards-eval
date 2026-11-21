# Source this in the terminal you use for a pilot run:   source scripts/bench-shell.sh
# It only changes this terminal: `claude` becomes the bench wrapper (separate config
# folder, your bench API key, Sonnet 5.5). Close the terminal to go back to normal.
_R=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export PATH="$_R/bench-bin:$PATH"
export DASHBOARDS_EVAL_REPO="$_R"
export DASHBOARDS_EVAL_HOME=${DASHBOARDS_EVAL_HOME:-$HOME/.config/dashboards-eval}
export BENCH_RUNS=${BENCH_RUNS:-$_R/runs}
export WEB_BENCH=${WEB_BENCH:-$_R/vendor/web-bench}
export CLAUDE_CONFIG_DIR="$DASHBOARDS_EVAL_HOME/claude"
mkdir -p "$CLAUDE_CONFIG_DIR" "$BENCH_RUNS"
# Every bench session starts in auto mode with the pilot's auto-mode rules. A project's
# .claude/settings.json cannot set these (Claude Code only reads them from user settings), so
# scripts/bench-user-settings.json is merged into the bench config folder's settings.json.
python3 -I - "$_R/scripts/bench-user-settings.json" "$CLAUDE_CONFIG_DIR/settings.json" <<'PY'
import json, os, sys
want, p = json.load(open(sys.argv[1])), sys.argv[2]
d = json.load(open(p)) if os.path.exists(p) else {}
new = dict(d)
new.setdefault("permissions", {}).update(want["permissions"])
new["autoMode"] = want["autoMode"]
if new != d:
    json.dump(new, open(p, "w"), indent=2)
PY
PS1="(bench) ${PS1:-\$ }"
echo "Bench shell ready. claude -> $(command -v claude)"
