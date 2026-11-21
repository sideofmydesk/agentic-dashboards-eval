# Measures that show real differences between the tools

The pilot's first measures (hidden tests, minutes per task, code quality) mostly measure
overhead. Its one app is 20 tasks that each depend on the last, so there is almost nothing
to run in parallel: plain Claude Code finished it in 4.5 minutes for $0.60. These measures,
and the fan-out round below, put the things the tools claim to do better under load.
The plan Doc has the research behind them ("Measures that show real differences").

All of these are free: they read the transcripts, git history and grader a run already leaves.

## 1. Concurrency and speedup (`scripts/run_metrics.py`)

How many agents really work at once. From every transcript active during the run: each
session's busy and idle minutes, agents working at each second (`concurrency.csv`, one row a
minute), peak and mean active agents, and parallel efficiency (busy agent-minutes divided by
wall minutes times the peak). With `--baseline <control run>` it adds speedup and cost ratio
against plain Claude Code. Time waiting on the agent's own tool call (a test run) counts as
busy; a gap over `--idle-gap` seconds (default 90) after a finished reply counts as idle.

## 2. Coordination cost (`scripts/run_metrics.py`)

Spend split between orchestrating sessions (Agent Teams lead, Gas Town Mayor and its other
roles, Orchestrator.inc's orchestrator) and workers, and dollars per hidden test passed. The
printed table shows how each session was classed; if one is wrong, pass `--roles` (see the
script's header). It also lists the model and effort each session used, which the notes ask
to record after every run.

## 3. Integration health (`scripts/history_grade.py`)

Grades main at every task commit and merge commit, running only the tests of tasks committed
by then, and reports:

- regressions: a task's tests passing at one point and failing later, how many happened at
  merges, and which tasks are still worse at the end;
- merges: merge commits, how many git would have stopped on with conflicts (re-checked with
  `git merge-tree`), and the files involved;
- reverts and conflict markers left in the final code.

Each point takes about 1 to 3 minutes (npm install plus tests), so a 20-task run takes about
30 to 60 minutes and a fan-out run two to three hours. `--every 2` halves that;
`--only-merges` skips grading and takes seconds. Tools that rebase or squash leave no merge
commits, so their conflicts don't show in the merge count; regressions still do.

## The fan-out round (f01 to f04)

Three Web-Bench projects in one repository, `apps/fastify-react` (full stack, 91 tests),
`apps/zustand` (React, 72 tests) and `apps/table` (plain DOM, 82 tests): 61 tasks, 245 tests.
Tasks depend on each other inside an app but not across apps, so a tool that runs agents in
parallel has real parallel work and plain Claude Code has to do it in order. Each app runs on
its own port while agents work (3005, 3006, 3007).

One file is shared on purpose: every task commit adds a line to the root `CHANGELOG.md`.
Parallel branches all edit it, so it is where merge conflicts happen; `grade_fanout.sh`
counts the committed tasks whose line went missing.

Same four tools, same prompts apart from the task counts (`prompts/f0*.md`, `prompts/fanout-core.md`).
Suggested cap: `--cap 5` per run (about $17 at most for all four with the control well under
it; inferred from the pilot costs), `--minutes 90`.

```bash
bash scripts/prepare_fanout.sh f01-control                 # free
python3 -I scripts/cost_watch.py --run-dir runs/f01-control --cap 5
bash scripts/start_run.sh f01-control                      # f02-agent-teams the same way;
                                                           # Gas Town and Orchestrator.inc as in README 7 and 8
# After the run, all free:
bash scripts/grade_fanout.sh f01-control [repo|origin]     # per-app tests + changelog check
python3 -I scripts/task_times.py f01-control [repo|origin] # tasks done by minute, per app
python3 -I scripts/run_metrics.py f01-control              # measures 1 and 2
python3 -I scripts/history_grade.py f01-control [repo|origin] --every 2   # measure 3
# For each tool run: python3 -I scripts/run_metrics.py f02-agent-teams --baseline f01-control
```

Gas Town needs the rig pointed at the f03 repo and Orchestrator.inc the f04 repo, exactly as
in README steps 7 and 8.

## Not scripted yet

- 4: coding each transcript for coordination failures (MAST categories plus CooperBench's
  three issues) with the blind judge. About $1 a run.
- 5: one scripted spec change partway through a run, timing how long until every agent
  follows it, plus operator minutes.
- 6: repeat runs (pass^3), only once the setup is settled.
- 7: killing one worker partway through to see whether the orchestrator recovers.
