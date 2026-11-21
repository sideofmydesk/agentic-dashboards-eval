#!/usr/bin/env bash
# Grade a finished fan-out run: each app with its own hidden tests (grade.sh), then the shared
# CHANGELOG.md, whose lines get lost when parallel merges go wrong. Free: no model calls.
# Usage: scripts/grade_fanout.sh <run-id> [repo|origin|git-url]
# Writes runs/<run-id>/fanout_score.json; each app's details stay in runs/<run-id>/app-<app>/grade/.
set -euo pipefail
_R=$(cd "$(dirname "$0")/.." && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
RUN_ID="$1"; SRC=${2:-repo}
RUNS=$(realpath "${BENCH_RUNS:-$_R/runs}"); RUN="$RUNS/$RUN_ID"
GRADER=${GRADER:-$HERE/grade.sh}
# One snapshot of the finished code, shared by every app's grading.
bash "$HERE/fetch_run_source.sh" "$RUN" "$SRC" "$RUN/final-src"
mapfile -t APPS < <(python3 -I -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["apps"]))' "$RUN/meta.json")
for a in "${APPS[@]}"; do
  # A run folder per app whose "repo" is that app's folder, so grade.sh works unchanged.
  rm -rf "$RUN/app-$a"; mkdir -p "$RUN/app-$a"
  ln -s "../final-src/apps/$a" "$RUN/app-$a/repo"
  echo "== $a"
  bash "$GRADER" "$RUN_ID/app-$a" repo "$a" > "$RUN/app-$a/grade.log" 2>&1 || true
  tail -n 3 "$RUN/app-$a/grade.log" | grep -v '^\s*}' || true
done
# The git log says which tasks were committed; the changelog should have one line for each.
case "$SRC" in
  repo)   GITDIR="$RUN/repo" ;;
  origin) GITDIR="$RUN/origin.git" ;;
  *)      GITDIR="$RUN/final-git"; rm -rf "$GITDIR"; git clone -q --bare -b main "$SRC" "$GITDIR" ;;
esac
git -C "$GITDIR" log main --format=%s > "$RUN/final-src/.commit_subjects"
python3 -I - "$RUN" "${APPS[@]}" <<'PY'
import json, pathlib, re, sys
run, apps = pathlib.Path(sys.argv[1]), sys.argv[2:]
tag = re.compile(r"^\s*-?\s*(%s)\s+task[-_ ]?(\d+)\b" % "|".join(map(re.escape, apps)), re.I)
committed = {m.group(1).lower() + " " + m.group(2) for s in (run / "final-src/.commit_subjects").read_text().splitlines() if (m := tag.match(s))}
log_path = run / "final-src/CHANGELOG.md"
lines = [m.group(1).lower() + " " + m.group(2) for l in (log_path.read_text().splitlines() if log_path.exists() else []) if (m := tag.match(l))]
out = {"run_id": run.name, "apps": {}, "tests_passed": 0, "tests_total": 0, "tasks_fully_passing": 0, "tasks_total": 0}
for a in apps:
    p = run / f"app-{a}/grade/score.json"
    s = json.loads(p.read_text()) if p.exists() else {"tests_passed": 0, "tests_total": 0, "tasks_fully_passing": 0, "tasks_total": 0, "error": "no score"}
    out["apps"][a] = s
    for k in ("tests_passed", "tests_total", "tasks_fully_passing", "tasks_total"):
        out[k] += s.get(k, 0)
out["changelog"] = {
    "task_commits": len(committed), "lines": len(lines),
    # Committed tasks with no changelog line: lost in a merge, or never written.
    "missing": sorted(committed - set(lines)),
    "duplicates": sorted({l for l in lines if lines.count(l) > 1}),
    "conflict_markers": bool(log_path.exists() and re.search(r"^(<<<<<<<|>>>>>>>|=======$)", log_path.read_text(), re.M)),
}
(run / "fanout_score.json").write_text(json.dumps(out, indent=2))
c = out["changelog"]
print(f"{run.name}: {out['tests_passed']}/{out['tests_total']} tests, {out['tasks_fully_passing']}/{out['tasks_total']} tasks; "
      + ", ".join(f"{a} {s.get('tests_passed', 0)}/{s.get('tests_total', 0)}" for a, s in out["apps"].items())
      + f"; changelog {c['lines']} lines for {c['task_commits']} task commits, {len(c['missing'])} missing"
      + (", CONFLICT MARKERS" if c["conflict_markers"] else ""))
PY
