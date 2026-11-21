"""Build speed per task, from the run's git history. Free: no model calls.

Every prompt asks for one commit per task with a message starting "task-N:". This reads the
main branch and reports, for each task, minutes from the start of the run to the FIRST commit
for that task (author time, which survives merges and rebases), plus how many later commits
reworked it. A task's time is when the agent called it done, not when the hidden tests agreed;
grade.sh says whether it really works.

Usage: python3 -I scripts/task_times.py <run-id> [repo|origin|git-url]
Fan-out runs (meta.json kind "fanout") count "<app> task-N:" commits, each app's tasks separately.
Writes runs/<run-id>/task_times.json and prints a one-line summary.
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

TASK_RE = re.compile(r"^\s*task[-_ ]?(\d+)\b", re.I)
N_TASKS = 20
CHECKPOINTS = (15, 30, 45, 60, 75, 90, 120, 150, 180)


def git_log(path):
    out = subprocess.run(["git", "-C", path, "log", "main", "--format=%aI%x09%s"],
                         check=True, capture_output=True, text=True).stdout
    rows = [line.split("\t", 1) for line in out.splitlines() if "\t" in line]
    return [(dt.datetime.fromisoformat(t), s) for t, s in reversed(rows)]  # oldest first


def run_start(run_dir, commits):
    for name in ("started_at.txt", "tool_started_at.txt"):
        p = os.path.join(run_dir, name)
        if os.path.exists(p):
            return dt.datetime.fromisoformat(open(p).read().strip().replace("Z", "+00:00")), name
    return commits[0][0], "first commit"


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    run_id, src = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "repo")
    run_dir = os.path.realpath(os.path.join(os.environ.get("BENCH_RUNS", os.path.join(root, "runs")), run_id))
    if src in ("repo", "origin"):
        commits = git_log(os.path.join(run_dir, "repo" if src == "repo" else "origin.git"))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "-q", "--bare", "-b", "main", src, tmp], check=True)
            commits = git_log(tmp)
    meta_p = os.path.join(run_dir, "meta.json")
    meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
    apps = meta.get("apps") if meta.get("kind") == "fanout" else None
    if apps:
        # "<app> task-N:" -> key "<app> N"; table's init task is task-0, so it has 21 tasks.
        tag = re.compile(r"^\s*(%s)\s+task[-_ ]?(\d+)\b" % "|".join(map(re.escape, apps)), re.I)
        key = lambda m: f"{m.group(1).lower()} {int(m.group(2))}"
        expected = [f"{a} {n}" for a in apps for n in range(0 if a == "table" else 1, N_TASKS + 1)]
    else:
        tag, key, expected = TASK_RE, (lambda m: int(m.group(1))), list(range(1, N_TASKS + 1))
    start, start_src = run_start(run_dir, commits)
    mins = lambda t: round((t - start).total_seconds() / 60, 1)
    first, rework = {}, {}
    for t, subject in commits:
        m = tag.match(subject)
        if not m:
            continue
        n = key(m)
        if n in first:
            rework[n] = rework.get(n, 0) + 1
        else:
            first[n] = mins(t)
    done = sorted(first)
    # Parallel tools finish tasks out of order, so compare speed as a curve: tasks done by minute M.
    curve = {str(m): sum(1 for v in first.values() if v <= m) for m in CHECKPOINTS}
    out = {"run_id": run_id, "start": start.isoformat(), "start_from": start_src,
           "last_commit_min": mins(commits[-1][0]) if commits else None,
           "tasks_committed": len(done), "tasks_missing": [n for n in expected if n not in first],
           "minutes_to_task": {str(n): first[n] for n in done},
           "tasks_done_by_minute": curve,
           "minutes_per_task": round(max(first.values()) / len(done), 1) if done else None,
           "rework_commits": {str(k): v for k, v in sorted(rework.items())},
           "untagged_commits": sum(1 for _, s in commits if not tag.match(s)) - 1}  # minus the starter
    with open(os.path.join(run_dir, "task_times.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(f"{run_id}: {out['tasks_committed']}/{len(expected)} tasks committed, last at {out['last_commit_min']} min, "
          f"{out['minutes_per_task']} min per task, missing "
          f"{(out['tasks_missing'] if len(out['tasks_missing']) <= 10 else str(len(out['tasks_missing'])) + ' tasks') or 'none'}")


if __name__ == "__main__":
    main()
