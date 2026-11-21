"""Integration health for one finished run: grade the hidden tests at points along main's
history and look at how the work was merged. Free: no model calls. Measure 3 in docs/measures.md.

It answers three questions the final grade can't:
  - Regressions: did a task's tests pass at one point and fail later? (Work that one agent
    broke for another shows up here, even if it was fixed again before the end.)
  - Merges: how many merge commits, how many of them had conflicts git had to stop on
    (re-checked with git merge-tree), and did any merge leave main passing fewer tests
    than before it?
  - Leftovers: revert commits, and conflict markers left in the final code.

Graded points are every commit on main (first parent) whose message starts with a task tag,
every merge commit on main, and the final commit. Each point only runs the tests for tasks
committed by then, so a point takes about 1 to 3 minutes (npm install plus tests). Use
--every 2 to grade every second task point (merges are always graded), or --max to cap them.

Usage:
  python3 -I scripts/history_grade.py <run-id> [repo|origin|git-url] [--every N] [--max N]
          [--only-merges] [--keep]

Writes runs/<run-id>/history.json; per-point grades stay in runs/<run-id>/history/.
Works for single-app runs (r01 to r04) and fan-out runs (f01 to f04, apps from meta.json).
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile


def git(gitdir, *args, check=True):
    return subprocess.run(["git", "--git-dir", str(gitdir), *args], check=check,
                          capture_output=True, text=True)


def task_regex(apps):
    if apps:
        return re.compile(r"^\s*(%s)\s+task[-_ ]?(\d+)\b" % "|".join(map(re.escape, apps)), re.I)
    return re.compile(r"^\s*()task[-_ ]?(\d+)\b", re.I)


def main_history(gitdir):
    """Commits on main's first-parent line, oldest first: (sha, parents, subject)."""
    out = git(gitdir, "log", "main", "--first-parent", "--reverse", "--format=%H%x09%P%x09%s").stdout
    rows = []
    for line in out.splitlines():
        sha, parents, subject = (line.split("\t", 2) + [""])[:3]
        rows.append((sha, parents.split(), subject))
    return rows


def merge_conflicts(gitdir):
    """Every merge commit reachable from main, re-merged with git merge-tree to see whether
    git would have stopped on conflicts (needs git 2.38+)."""
    merges = git(gitdir, "rev-list", "--merges", "main").stdout.split()
    out = []
    for m in merges:
        parents = git(gitdir, "rev-list", "--parents", "-n", "1", m).stdout.split()[1:]
        if len(parents) != 2:
            out.append({"commit": m[:10], "parents": len(parents), "conflict": None})
            continue
        r = git(gitdir, "merge-tree", "--write-tree", "--name-only", "--no-messages", *parents, check=False)
        files = r.stdout.splitlines()[1:] if r.returncode == 1 else []
        out.append({"commit": m[:10], "conflict": r.returncode == 1 if r.returncode in (0, 1) else None,
                    "files": [f for f in files if f.strip()]})
    return out


def materialize(gitdir, sha, dest):
    dest.mkdir(parents=True, exist_ok=True)
    arch = subprocess.run(["git", "--git-dir", str(gitdir), "archive", sha], check=True, capture_output=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=arch, check=True)


def grade_point(grader, runs, point_rel, app, project, tasks_done):
    """Grade one app at one point with only the tests of tasks committed by then."""
    run_rel = f"{point_rel}/app-{app}" if app else point_rel
    tasks_done = {n for n in tasks_done if n >= 1}  # table's "init" (task-0) has no test file of its own
    tests = " ".join(f"test/task-{n}.spec.js" for n in sorted(tasks_done))
    if not tests:
        return None
    env = dict(os.environ, BENCH_RUNS=str(runs), GRADE_TESTS=tests)
    r = subprocess.run(["bash", grader, run_rel, "repo", project], env=env, capture_output=True, text=True)
    score = runs / run_rel / "grade" / "score.json"
    if not score.exists():
        return {"error": (r.stderr or r.stdout)[-400:]}
    s = json.loads(score.read_text())
    return {k: v for k, v in s.get("per_task", {}).items() if int(k.split("-")[1]) in tasks_done}


def passed_count(v):
    p, t = v.split("/")
    return int(p), int(t)


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("source", nargs="?", default="repo")
    ap.add_argument("--every", type=int, default=1, help="grade every Nth task point (merges and the final commit are always graded)")
    ap.add_argument("--max", type=int, default=0, help="grade at most this many points")
    ap.add_argument("--only-merges", action="store_true", help="skip grading; just the merge and revert checks")
    ap.add_argument("--keep", action="store_true", help="keep each point's files and node_modules")
    ap.add_argument("--grader", default=os.environ.get("GRADER") or str(root / "scripts" / "grade.sh"))
    a = ap.parse_args()
    runs = pathlib.Path(os.environ.get("BENCH_RUNS", root / "runs")).resolve()
    run = runs / a.run_id
    meta = json.loads((run / "meta.json").read_text())
    apps = meta.get("apps") if meta.get("kind") == "fanout" else None
    project = meta.get("project", "fastify-react")

    tmp = None
    if a.source == "repo":
        gitdir = run / "repo" / ".git"
    elif a.source == "origin":
        gitdir = run / "origin.git"
    else:
        tmp = tempfile.mkdtemp()
        subprocess.run(["git", "clone", "-q", "--bare", "-b", "main", a.source, tmp], check=True)
        gitdir = pathlib.Path(tmp)

    tag = task_regex(apps)
    history = main_history(gitdir)
    # Which tasks were committed by each point (per app); a fix to an earlier task adds nothing.
    done, points = {}, []
    for i, (sha, parents, subject) in enumerate(history):
        m = tag.match(subject)
        if m:
            done.setdefault(m.group(1).lower(), set()).add(int(m.group(2)))
        is_merge = len(parents) > 1
        if m or is_merge or i == len(history) - 1:
            points.append({"commit": sha, "subject": subject[:80], "merge": is_merge,
                           "done": {k: set(v) for k, v in done.items()}})
    # Merges, and the point just before each one, are always graded: that is where one agent's
    # work most often breaks another's, and the point before is what the merge is compared with.
    keep = {i for i, p in enumerate(points) if p["merge"]}
    keep |= {i - 1 for i in keep if i > 0}
    graded = [p for i, p in enumerate(points) if i in keep or i % a.every == 0]
    if points and graded[-1] is not points[-1]:
        graded.append(points[-1])
    if a.max and len(graded) > a.max:
        step = len(graded) / a.max
        graded = [graded[int(i * step)] for i in range(a.max - 1)] + [points[-1]]

    hist_dir = run / "history"
    if not a.only_merges:
        print(f"{a.run_id}: grading {len(graded)} of {len(points)} points (about 1 to 3 minutes each)", flush=True)
        for n, p in enumerate(graded, 1):
            rel = f"{a.run_id}/history/{n:03d}-{p['commit'][:7]}"
            pdir = runs / rel
            shutil.rmtree(pdir, ignore_errors=True)
            materialize(gitdir, p["commit"], pdir / "repo")
            p["scores"] = {}
            for app in (apps or [""]):
                if apps:
                    (pdir / f"app-{app}").mkdir(parents=True, exist_ok=True)
                    os.symlink(f"../repo/apps/{app}", pdir / f"app-{app}" / "repo")
                tasks_done = p["done"].get(app.lower(), set())
                p["scores"][app or "app"] = grade_point(a.grader, runs, rel, app, app or project, tasks_done)
            if not a.keep:
                for sub in pdir.rglob("node_modules"):
                    shutil.rmtree(sub, ignore_errors=True)
                shutil.rmtree(pdir / "repo", ignore_errors=True)
            total = sum(passed_count(v)[0] for s in p["scores"].values() if s and "error" not in s for v in s.values())
            print(f"  {n}/{len(graded)} {p['commit'][:7]} {p['subject'][:50]!r}: {total} tests passing", flush=True)

    # Regressions: a task whose passing-test count dropped between two graded points.
    regressions, lost_by_end, best = [], {}, {}
    prev = {}
    for p in graded if not a.only_merges else []:
        for app, s in (p.get("scores") or {}).items():
            if not s or "error" in s:
                continue
            for task, v in s.items():
                key = f"{app} {task}".strip()
                ok, _ = passed_count(v)
                if key in prev and ok < prev[key]:
                    regressions.append({"commit": p["commit"][:10], "subject": p["subject"], "task": key,
                                        "from": prev[key], "to": ok, "merge": p["merge"]})
                prev[key] = ok
                best[key] = max(best.get(key, 0), ok)
    for key, b in best.items():
        if prev.get(key, 0) < b:
            lost_by_end[key] = {"best": b, "final": prev.get(key, 0)}

    merges = merge_conflicts(gitdir)
    subjects = [s for _, _, s in history]
    all_subjects = git(gitdir, "log", "main", "--format=%s").stdout.splitlines()
    final_dir = pathlib.Path(tempfile.mkdtemp())
    materialize(gitdir, history[-1][0], final_dir)
    markers = subprocess.run(["grep", "-rlE", "--exclude-dir=node_modules", r"^(<<<<<<< |>>>>>>> )", str(final_dir)],
                             capture_output=True, text=True).stdout.split()
    shutil.rmtree(final_dir, ignore_errors=True)
    out = {
        "run_id": a.run_id, "source": a.source, "points_total": len(points),
        "points_graded": 0 if a.only_merges else len(graded),
        "regressions": {"events": len(regressions), "tests_lost": sum(r["from"] - r["to"] for r in regressions),
                        "during_merges": sum(1 for r in regressions if r["merge"]),
                        "still_lost_at_end": lost_by_end, "detail": regressions},
        "merges": {"merge_commits": len(merges), "with_conflicts": sum(1 for m in merges if m["conflict"]),
                   "conflicted_files": sorted({f for m in merges for f in m.get("files", [])}), "detail": merges},
        "commits_on_main": len(history), "commits_total": len(all_subjects),
        "reverts": sum(1 for s in all_subjects if s.lower().startswith("revert")),
        "untagged_commits_on_main": sum(1 for s in subjects if not tag.match(s)) - 1,
        "conflict_markers_left": [str(pathlib.Path(f).relative_to(final_dir)) for f in markers],
        "points": [{**{k: v for k, v in p.items() if k != "done"},
                    "tasks_done": {k: len(v) for k, v in p["done"].items()}} for p in graded],
    }
    (run / "history.json").write_text(json.dumps(out, indent=1))
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    r, mg = out["regressions"], out["merges"]
    print(f"{a.run_id}: {r['events']} regressions ({r['tests_lost']} tests lost, {r['during_merges']} at merges, "
          f"{len(r['still_lost_at_end'])} tasks still worse at the end); {mg['merge_commits']} merges, "
          f"{mg['with_conflicts']} with conflicts; {out['reverts']} reverts; "
          f"{len(out['conflict_markers_left'])} files with conflict markers")


if __name__ == "__main__":
    main()
