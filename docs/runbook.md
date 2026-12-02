# dashboards-eval

Pilot for Side Of My Desk™ Research, Edition 2 (first planned as Edition 3): do Claude Code multi-agent dashboards build
a real app better than plain Claude Code, and at what cost?

Four runs build the same three apps from the same starting point and prompt (the fan-out round):

| Run | Tool | Agents |
|---|---|---|
| `f01-control` | Plain Claude Code, subagents off | 1 |
| `f02-agent-teams` | Agent Teams (Anthropic, experimental) | lead + 3 teammates |
| `f03-gastown` | Gas Town (gastownhall/gastown) | Mayor + up to 3 polecats (+ its own supervisors) |
| `f04-orchestrator` | Orchestrator.inc (OrchestratorInc/agent-orchestrator) | main agent + 3 workers |

The apps are three Web-Bench projects (bytedance/web-bench, Apache-2.0, pinned commit `7b31ca2`)
side by side in one repository: `fastify-react` (full-stack shop, Fastify + SQLite + React, 91
tests), `zustand` (React blog, 72 tests) and `table` (plain DOM table, 82 tests). That is 61 tasks
and 245 Playwright browser tests that the agents never see. Tasks build on each other inside an
app but not across apps, so tools that run agents in parallel have parallel work. Every task
commit also adds a line to one shared `CHANGELOG.md`, which is where parallel merges collide.
Every agent runs Sonnet 5.5 on your API key.

Why three apps: with `fastify-react` alone, plain Claude Code finished all 20 tasks in 4.5
minutes for $0.60 and passed 89 of 91 tests (the ceiling, because of a spec flaw), and the
tools' test runs mostly measured their own overhead. The single-app runs r02 to r04 were
dropped for this round on Nov 21; `results/notes.md` has the history and `docs/measures.md`
the reasoning.

Each run stops at **$5 or 90 minutes**, whichever comes first.

Every run is scored on:

1. **Does it work:** the 245 hidden tests, per app, plus lost changelog lines (`scripts/grade_fanout.sh`).
2. **How fast:** tasks done by each minute, from one `<app> task-N:` commit per task (`scripts/task_times.py`).
3. **How good is the code:** free, local static analysis grouped by the ISO/IEC 25010
   maintainability pillars, per app, plus an optional blind design review (`scripts/quality.sh`,
   `scripts/judge.sh`). `docs/code-quality.md` explains every number.
4. **How the agents worked together:** agents active at once, speedup and cost against plain
   Claude Code, the orchestrator's share of the cost, cost per passing test (`scripts/run_metrics.py`),
   and regressions and merge conflicts along main's history (`scripts/history_grade.py`).
   `docs/measures.md` explains these.

`scripts/after_run.sh` runs all of the scoring for a run, free.

## What it costs

| Step | Cost |
|---|---|
| Steps 0 to 4: Console workspace, WSL, installs, setup, grader check | $0 (about 1 to 1.5 hours) |
| Step 5: smoke test | under $0.10 |
| `f01-control` | about $2 to $4 (three times r01-control's $0.60 plus overhead; may reach the cap) |
| `f02-agent-teams` | up to the $5 cap |
| `f03-gastown` | up to the $5 cap (expect it to stop at the cap) |
| `f04-orchestrator` | up to the $5 cap (expect it to stop at the cap) |
| Scoring each run (`scripts/after_run.sh`) | $0 (10 to 30 minutes, most of it grading along history) |
| **Four runs** | **about $17 to $20 at most**, on top of what the workspace has already spent |

These are estimates from short capped test runs and r01-control on Nov 21, 2026 (see `results/notes.md`), at
Sonnet 5.5 list prices ($2 in / $10 out per million tokens). Getting to this point cost about
$11 in calibration, probes and test runs, so check the workspace's remaining room under its
limit before starting. The Console bill is the real number; the watcher's figure is an estimate
that has matched it closely so far.

## How the safety rails work

- **Your key stays yours.** You put it in `~/.config/dashboards-eval/api-key` yourself
  (step 3). It is never in this repo, and `.gitignore` blocks key files. Only
  `bench-bin/claude` reads it.
- **Bench terminals only.** `source scripts/bench-shell.sh` makes `claude` in that one
  terminal a wrapper (`bench-bin/claude`) that uses a separate config folder
  (`~/.config/dashboards-eval/claude`), the bench key and Sonnet 5.5. Your normal Claude
  Code, its login and its history are untouched.
- **Auto mode.** Bench sessions start in Claude Code's auto permission mode with a few extra
  plain-sentence rules (`scripts/bench-user-settings.json`, merged into the bench config folder by
  `bench-shell.sh`), so agents are not stopped for approval on routine commands. If auto mode blocks
  3 actions in a row or 20 in a run it asks a person: answer it and log it in
  `results/interventions.md`.
- **Three spend stops:** the per-run watcher (`scripts/cost_watch.py`, run with `--cap 5`, 90 min), the
  Console workspace limit ($40), and you.
- **No answer key leaks.** Each run starts from Web-Bench's starter files plus a
  `TASKS.md` spec. The reference solution and tests stay in `vendor/` and are only used by
  `scripts/grade.sh` after the run.
- Runs live in `runs/` inside WSL's Linux disk, not your Windows drive.

## 0. Console (once, in your browser)

1. platform.claude.com → Workspaces → create a workspace named `dashboards-eval`.
2. In that workspace's Limits, set the monthly spend limit to **$40**.
3. Create an API key in that workspace. Keep the page open for step 3.

## 1. WSL Ubuntu (once, Windows PowerShell)

```powershell
wsl --install -d Ubuntu-24.04
```

Restart if asked, open **Ubuntu** from the Start menu, and do everything below in that
Ubuntu terminal, in your Linux home folder (not under `/mnt/c`).

## 2. Tools (once, Ubuntu)

```bash
sudo apt update && sudo apt install -y git gh python3 tmux sqlite3 curl build-essential
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc && nvm install 22
npm install -g @anthropic-ai/claude-code
npx -y playwright@1.57.0 install-deps chromium
```

## 3. This repo, Web-Bench and your key (once)

The repo is private, so sign in to GitHub once first (`gh auth login`, pick GitHub.com,
HTTPS, and log in with a browser).

```bash
gh auth login
gh auth setup-git
git clone https://github.com/sideofmydesk/agentic-dashboards-eval.git ~/dashboards-eval
cd ~/dashboards-eval
mkdir -p ~/.config/dashboards-eval && chmod 700 ~/.config/dashboards-eval
read -rsp "Paste the dashboards-eval API key, then Enter: " K && printf %s "$K" > ~/.config/dashboards-eval/api-key && unset K && chmod 600 ~/.config/dashboards-eval/api-key && echo " saved"
bash scripts/setup.sh
bash scripts/setup_quality.sh
```

`setup.sh` downloads Web-Bench at the pinned commit and lists what is installed. Gas Town and
Orchestrator.inc show as missing until steps 7 and 8. `setup_quality.sh` installs the pinned
code-quality tools into `quality/node_modules` (about 2 minutes, 135 MB, nothing global, no
accounts).

## 4. Check the grader (free)

```bash
bash scripts/check_grader.sh
```

This grades Web-Bench's own reference solution. Expect `"tests_passed": 91`. If it isn't 91,
stop and send me `runs/ref-fastify-react/grade/playwright_stderr.log`. It then measures the
reference's code quality as a human-written baseline; expect a last line starting
`loc=3389  functions=264  cc_mean=2.22`.

## 5. Smoke test (under $0.10)

```bash
source scripts/bench-shell.sh
claude
```

Pick a theme, say **Yes** to using the API key, type `Reply with OK`, then `/exit`. In the
Console, the `dashboards-eval` workspace should show a few cents of usage within minutes.

## How every run goes

Two Ubuntu terminals, both in `~/dashboards-eval`, both after `source scripts/bench-shell.sh`.
Don't run anything else through a bench terminal during a run.

- **Terminal A (watcher):**
  ```bash
  bash scripts/prepare_fanout.sh <run-id>
  python3 -I scripts/cost_watch.py --run-dir runs/<run-id> --cap 5
  ```
- **Terminal B:** start the tool (steps 6 to 8). Don't help the agents. If you have to
  type, click or approve anything, do it and log it in `results/interventions.md`.
- **When the tool says it's done:** press Ctrl-C in terminal A. It writes
  `runs/<run-id>/cost_summary.json`. Then score it (all free, 10 to 30 minutes):
  ```bash
  bash scripts/after_run.sh <run-id> [repo|origin]
  ```
  It grades each app, times the tasks, measures code quality per app, computes the
  concurrency and cost measures, grades along main's history and copies it all into
  `results/results.csv`. Then fill the hand columns in
  `results/results.csv` (versions, interventions, notes) and score the interface in
  `results/scorecard.md` (10 criteria, 1 to 5).

If the watcher hits $5 or 90 minutes, it stops the bench agents itself. Score what's there.

Before scoring, make sure no dev server from the run is still listening
(`ss -ltnp | grep -E ':(3005|3006|3007|3211)'`); `after_run.sh` refuses to start while one is.
Grading an app takes about 30 seconds when it works and up to about 15 minutes when most tests
fail, because each failing test waits out its timeout.

If the watcher still shows **0 model calls** two minutes after agents start working, the
tool isn't going through the bench wrapper: stop the tool, note it in `results/notes.md`,
and tell me before going on.

Run them in this order, one at a time.

## 6. Runs 1 and 2: plain Claude Code and Agent Teams

```bash
# Terminal A
bash scripts/prepare_fanout.sh f01-control
python3 -I scripts/cost_watch.py --run-dir runs/f01-control --cap 5
# Terminal B
bash scripts/start_run.sh f01-control
```

When it says DONE: `/exit` in B, Ctrl-C in A, then `bash scripts/after_run.sh f01-control`.
Run f01 first: the other runs' speedup and cost ratio are measured against it.

Same again with `f02-agent-teams` (the script turns Agent Teams on). The lead creates the
3 teammates itself; its screen shows how to switch to a teammate if you want to watch one.

## 7. Run 3: Gas Town

Install (once). `bd` must be the version `gt` was built against: `gt` 1.2.1 uses beads 1.0.0,
and a newer `bd` leaves the agents repairing database errors instead of working. Check with
`go version -m ~/go/bin/gt | grep beads`.

```bash
# Go 1.26.2+ (https://go.dev/dl/) and Dolt (https://github.com/dolthub/dolt/releases), then:
go install github.com/steveyegge/gastown/cmd/gt@latest
# bd 1.0.0 from its release page (building it needs sudo apt install libicu-dev):
curl -fsSL -o /tmp/bd.tgz https://github.com/gastownhall/beads/releases/download/v1.0.0/beads_1.0.0_linux_amd64.tar.gz
tar -C /tmp -xzf /tmp/bd.tgz && install -m 755 "$(find /tmp -maxdepth 2 -type f -name bd | head -1)" ~/go/bin/bd
export PATH="$HOME/go/bin:$PATH"
dolt config --global --add user.name "bench" && dolt config --global --add user.email "bench@localhost"
```

Build a fresh town before every Gas Town run (an old one still points at the last run's repo):

```bash
cd ~ && rm -rf ~/gt ~/.gt && gt install ~/gt --git
```

Gas Town needs a git identity for `~/gt`; if you have no global one, set one for that folder only:
`git config --global 'includeIf.gitdir:~/gt/.path' ~/.config/dashboards-eval/gitconfig-bench`
(a file holding `[user] name = bench, email = bench@localhost`).

Run. Three bench terminals; Gas Town runs its own tmux server, so other tmux sessions can stay.

```bash
# Terminal B, in ~/gt
gt config agent set claude-bench "$DASHBOARDS_EVAL_REPO/bench-bin/claude"
gt config default-agent claude-bench
gt config set scheduler.max_polecats 3
# Terminal A, in ~/dashboards-eval
bash scripts/prepare_fanout.sh f03-gastown
python3 -I scripts/cost_watch.py --run-dir runs/f03-gastown --cap 5 --on-cap "cd ~/gt && gt down --all"
# Terminal C, in ~/dashboards-eval: answers Claude Code's folder-trust prompt for Gas Town's own worktrees
bash scripts/gt_trust_watch.sh ~/gt runs/f03-gastown/trust_log.txt
# Terminal B, in ~/gt
gt up && gt doctor --fix
gt rig add webapp "file://$BENCH_RUNS/f03-gastown/origin.git"
bash ~/dashboards-eval/scripts/prompt.sh f03-gastown     # copy this text
gt mayor attach                                          # paste it to the Mayor
```

Three things here differ from Gas Town's defaults, and all three matter:

- The on-cap command must `cd ~/gt` first. `gt down` does nothing outside the town folder, and Gas
  Town's daemon restarts any agent the watcher stops, so without it the agents keep spending.
- `gt rig add` needs a `file://` URL for a local repository; a plain path is rejected.
- Gas Town asks Claude Code to skip all permissions. The bench wrapper overrides that with auto
  mode, the same rules as the other tools. `gt_trust_watch.sh` answers the folder-trust prompt, for
  folders under `~/gt` only; copy each line of `trust_log.txt` into `results/interventions.md`.

`gt feed` in another terminal shows all agents. When the Mayor says everything is merged, or the
watcher stops the run: Ctrl-C in A and C, then

```bash
cd ~/gt && gt down --all
tmux -L "$(basename /tmp/tmux-$(id -u)/gt-*)" kill-server    # Gas Town's empty tmux server
cd ~/dashboards-eval && bash scripts/after_run.sh f03-gastown origin
```

Score from `origin` (Gas Town merges to the run's own origin, not your GitHub). In the
single-app test run the Mayor dispatched tasks one at a time and merged one task in 20
minutes, so expect this run to stop at the cap with part of the work done.

## 8. Run 4: Orchestrator.inc

Install (once): download `agent-orchestrator-linux-x64.deb` from the project's GitHub Releases
page (tested with 0.15.3), then:

```bash
sudo apt install ./agent-orchestrator-linux-x64.deb
```

Run:

```bash
# Terminal A
bash scripts/prepare_fanout.sh f04-orchestrator
# Terminal B: open the app from the bench terminal so its agents use the wrapper
agent-orchestrator &
```

The app finds the `claude` on its launch PATH, which in a bench terminal is `bench-bin/claude`, so
its agents bill the bench key and the watcher sees them. There is nothing to set under Settings >
Harness > Claude Code > Account: the row "Claude Code CLI login, Logged in without a subscription"
is the bench key. Do not use the "+" next to Subscriptions, do not sign in, and do not accept any
offer to update or reinstall Claude Code inside the app.

In the app:
1. If a project from an earlier run is listed, remove it first.
2. Settings > General > Privacy: turn **off** Share usage analytics.
3. Add project: the folder `runs/f04-orchestrator/repo` (local, no GitHub). A "Set up project"
   dialog opens with Worker agent and Orchestrator agent; leave both on Claude Code. Do not click
   "Create and start" yet.
4. Start the watcher in A: `python3 -I scripts/cost_watch.py --run-dir runs/f04-orchestrator --cap 5`
5. Click **Create and start**. The orchestrator agent opens and waits; nothing is spent yet.
6. Leave its pickers as they are, model **Sonnet** and mode **Auto**, and record what they show
   (the test run showed "Sonnet" with "High" beside it). Paste the output of
   `bash scripts/prompt.sh f04-orchestrator` and send it.

Workers run in their own worktrees under `~/.ao/data/worktrees/` and are merged into main in the
run folder locally; no GitHub repository or pull request is needed.

When it says all tasks are merged on main, or the watcher stops the run: Ctrl-C in A, then **quit
the app** (its sidebar keeps showing stopped agents as active, and an open session could be
resumed with no watcher running). Stop any dev servers the workers left behind
(`ss -ltnp | grep node`), then `bash scripts/after_run.sh f04-orchestrator`.

## 9. After the pilot

Optional, about $1 to $2 per app: a blind design review of the four runs' code. It labels
each run with a random letter, removes tool names from the code, and asks Sonnet 5.5 to score
it 3 times against the 10-point rubric in `prompts/judge.md`. It reviews one app's folder per
run, after `after_run.sh` has measured its quality (untested on fan-out runs so far):

```bash
source scripts/bench-shell.sh
bash scripts/judge.sh f01-control/app-fastify-react f02-agent-teams/app-fastify-react f03-gastown/app-fastify-react f04-orchestrator/app-fastify-react
```

If you'd like to score the same rubric yourself, read `runs/judge/bundle-*.txt` before you
open `runs/judge/key.json`.

```bash
mkdir -p results/quality results/measures
for r in runs/f0*; do n=$(basename $r)
  for a in $r/app-*; do cp "$a/quality/quality.json" "results/quality/$n-$(basename $a).json"; done
  for f in task_times fanout_score run_metrics history; do cp "$r/$f.json" "results/measures/$n-$f.json"; done
done
cp runs/judge/judge_scores.json results/quality/ 2>/dev/null
git add results && git commit -m "Pilot results" && git push
```

Add each run's real cost from the Console (Usage, filter workspace `dashboards-eval`, by
day) to the `console_usd` column. The pilot's per-run cost sizes the full study.

## 10. The single-app pilot (done)

`r01-control` ran on `fastify-react` alone (89/91 tests, 4.5 minutes, $0.60) and stays in
`results/`. The scripts still take single-app runs: `scripts/prepare_run.sh <run-id>`, then
`grade.sh`, `task_times.py`, `quality.sh`, `run_metrics.py` and `history_grade.py` one by one.

## Known unknowns (inferred, checked during the pilot)

Settled by the Nov 21 test runs (details in `results/notes.md`):

- Gas Town accepts a local `origin.git` as a rig, as a `file://` URL. It starts Claude Code with
  permissions skipped; the bench wrapper replaces that with auto mode.
- Orchestrator.inc's binary is `agent-orchestrator`, it uses the bench wrapper from its launch
  PATH with the API key, and it merges locally without pull requests. It ran in auto mode.
- The watcher's estimate matched the Console closely; auto mode's safety checks did not show up
  as extra cost.

Still open:

- Gas Town and Orchestrator.inc may not pass the `task-N:` commit rule on to their workers,
  or may squash commits when merging. `task_times.py` then reports missing tasks; note it.
- Tests the agents write are run once with coverage (Vitest, Jest, or c8 around `npm test`).
  End-to-end tests they write are counted but not run.
- Task 6 of the spec names the class `.product_quantity`, but the hidden tests look for
  `.product-quantity`. An agent that follows the spec exactly can pass 89 of 91 at most.
- Orchestrator.inc's model picker showed "Sonnet" with "High" beside it. Whether "High" changes
  the model's effort compared with the other tools' default is not checked.

## Layout

```
bench-bin/claude        wrapper: bench config folder, your key file, Sonnet 5.5
scripts/bench-shell.sh  turns one terminal into a bench terminal
scripts/setup.sh        Web-Bench download + tool check
scripts/prepare_run.sh  fresh starter repo for a run (src-init + TASKS.md, no answers)
scripts/start_run.sh    starts runs 1 and 2
scripts/prompt.sh       prints a run's full prompt (prompts/<run>.md + prompts/core.md)
scripts/cost_watch.py   $10 / 90-minute stop and cost log
scripts/grade.sh        hidden-test grading (score.py turns the report into scores)
scripts/check_grader.sh free check: grades the reference solution, then its code quality
scripts/task_times.py   minutes to each task, from the task-N: commits
scripts/quality.sh      code quality (ESLint + sonarjs, jscpd, dependency-cruiser, own tests)
scripts/judge.sh        optional paid blind design review (prompts/judge.md)
scripts/gt_trust_watch.sh  Gas Town run: answers the folder-trust prompt for its own worktrees
scripts/bench-user-settings.json  auto mode and its rules for every bench session
scripts/fill_results.py copies a run's measured numbers into results.csv
scripts/prepare_fanout.sh  fan-out round: three apps in one starter repo (f01 to f04)
scripts/grade_fanout.sh    grades each app of a fan-out run, plus the shared changelog
scripts/run_metrics.py     concurrency, speedup and cost split, from the transcripts
scripts/history_grade.py   regressions and merge conflicts along main's history
quality/                pinned tool versions and their configs
docs/code-quality.md    what each quality number means and where its limits come from
docs/measures.md        the extra measures and the fan-out round
results/                results.csv, scorecard.md, interventions.md, notes.md
```
