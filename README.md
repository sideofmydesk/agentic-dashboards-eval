# dashboards-eval

Pilot for Side of My Desk Research, Edition 3: do Claude Code multi-agent dashboards build
a real app better than plain Claude Code, and at what cost?

Four runs build the same app from the same starting point and prompt:

| Run | Tool | Agents |
|---|---|---|
| `r01-control` | Plain Claude Code, subagents off | 1 |
| `r02-agent-teams` | Agent Teams (Anthropic, experimental) | lead + 3 teammates |
| `r03-gastown` | Gas Town (gastownhall/gastown) | Mayor + up to 3 polecats (+ its own supervisors) |
| `r04-orchestrator` | Orchestrator.inc (OrchestratorInc/agent-orchestrator) | main agent + 3 workers |

The app is Web-Bench's `react` project (bytedance/web-bench, Apache-2.0, pinned commit
`7b31ca2`): a blog app specified as 20 tasks and graded afterwards by 59 Playwright browser
tests that the agents never see. Every agent runs Sonnet 5.5 on your API key.

Each run stops at **$10 or 90 minutes**, whichever comes first.

Every run is scored three ways:

1. **Does it work:** the 59 hidden tests (`scripts/grade.sh`).
2. **How fast:** minutes to each task, from one `task-N:` commit per task (`scripts/task_times.py`).
3. **How good is the code:** free, local static analysis grouped by the ISO/IEC 25010
   maintainability pillars, plus an optional blind design review (`scripts/quality.sh`,
   `scripts/judge.sh`). `docs/code-quality.md` explains every number.

## What it costs

| Step | Cost |
|---|---|
| Steps 0 to 4: Console workspace, WSL, installs, setup, grader check | $0 (about 1 to 1.5 hours) |
| Step 5: smoke test | under $0.10 |
| `r01-control` | about $2 to $4 |
| `r02-agent-teams` | about $4 to $10 |
| `r03-gastown` | about $4 to $10 |
| `r04-orchestrator` | about $4 to $10 |
| Grading each run: tests, speed, code quality | $0 |
| Optional blind design review, all 4 runs (`scripts/judge.sh`) | about $1 to $2 |
| **Pilot total** | **about $15 to $35**, hard stop at the $40 workspace limit |

Estimates are at Sonnet 5.5 list prices ($2 in / $10 out per million tokens, read Nov 20,
2026). The Console bill is the real number; the watcher's figure is an estimate.

## How the safety rails work

- **Your key stays yours.** You put it in `~/.config/dashboards-eval/api-key` yourself
  (step 3). It is never in this repo, and `.gitignore` blocks key files. Only
  `bench-bin/claude` reads it.
- **Bench terminals only.** `source scripts/bench-shell.sh` makes `claude` in that one
  terminal a wrapper (`bench-bin/claude`) that uses a separate config folder
  (`~/.config/dashboards-eval/claude`), the bench key and Sonnet 5.5. Your normal Claude
  Code, its login and its history are untouched.
- **Three spend stops:** the per-run watcher (`scripts/cost_watch.py`, $10 / 90 min), the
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

This grades Web-Bench's own reference solution. Expect `"tests_passed": 59`. If it isn't 59,
stop and send me `runs/ref-react/grade/playwright_stderr.log`. It then measures the
reference's code quality as a human-written baseline; expect a last line starting
`loc=905  functions=99  cc_mean=1.72`.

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
  bash scripts/prepare_run.sh <run-id>
  python3 -I scripts/cost_watch.py --run-dir runs/<run-id>
  ```
- **Terminal B:** start the tool (steps 6 to 8). Don't help the agents. If you have to
  type, click or approve anything, do it and log it in `results/interventions.md`.
- **When the tool says it's done:** press Ctrl-C in terminal A. It writes
  `runs/<run-id>/cost_summary.json`. Then grade (all free, about 5 minutes):
  ```bash
  bash scripts/grade.sh <run-id> [repo|origin]          # does it work
  python3 -I scripts/task_times.py <run-id> [repo|origin]  # how fast, per task
  bash scripts/quality.sh <run-id> [repo|origin]        # how good the code is
  python3 -I scripts/fill_results.py <run-id>           # copies all of it into results.csv
  ```
  Use the same `repo` or `origin` for all three. Then fill the hand columns in
  `results/results.csv` (versions, interventions, notes) and score the interface in
  `results/scorecard.md` (10 criteria, 1 to 5).

If the watcher hits $10 or 90 minutes, it stops the bench agents itself. Grade what's there.

If the watcher still shows **0 model calls** two minutes after agents start working, the
tool isn't going through the bench wrapper: stop the tool, note it in `results/notes.md`,
and tell me before going on.

Run them in this order, one at a time.

## 6. Runs 1 and 2: plain Claude Code and Agent Teams

```bash
# Terminal A
bash scripts/prepare_run.sh r01-control
python3 -I scripts/cost_watch.py --run-dir runs/r01-control
# Terminal B
bash scripts/start_run.sh r01-control
```

When it says DONE: `/exit` in B, Ctrl-C in A, then `bash scripts/grade.sh r01-control`.

Same again with `r02-agent-teams` (the script turns Agent Teams on). The lead creates the
3 teammates itself; its screen shows how to switch to a teammate if you want to watch one.

## 7. Run 3: Gas Town

Install (once):

```bash
# Go 1.26.2+ (https://go.dev/dl/), then:
sudo bash -c 'curl -L https://github.com/dolthub/dolt/releases/latest/download/install.sh | bash'
go install github.com/steveyegge/gastown/cmd/gt@latest
go install github.com/steveyegge/beads/cmd/bd@latest
export PATH="$HOME/go/bin:$PATH"
git config --global user.name "<your name>"       # skip if already set
git config --global user.email "<your git email>"
gt install ~/gt --git
```

Run (both terminals are bench terminals; close any other tmux first with `tmux kill-server`):

```bash
# Terminal B
gt config agent set claude-bench "$DASHBOARDS_EVAL_REPO/bench-bin/claude"
gt config default-agent claude-bench
gt config set scheduler.max_polecats 3
# Terminal A
bash scripts/prepare_run.sh r03-gastown
python3 -I scripts/cost_watch.py --run-dir runs/r03-gastown --on-cap "gt down || true"
# Terminal B
gt up && gt doctor --fix
gt rig add webapp "$BENCH_RUNS/r03-gastown/origin.git"
bash scripts/prompt.sh r03-gastown     # copy this text
gt mayor attach                        # paste it to the Mayor
```

`gt feed` in a third terminal shows all agents. When the Mayor says everything is merged:
Ctrl-C in A, `gt down`, then `bash scripts/grade.sh r03-gastown origin` (Gas Town merges to
the run's own origin, not your GitHub).

## 8. Run 4: Orchestrator.inc

Install (once): download `agent-orchestrator-linux-x64.deb` from the project's GitHub
Releases page, then:

```bash
sudo apt install ./agent-orchestrator-linux-x64.deb
```

Run:

```bash
# Terminal A
bash scripts/prepare_run.sh r04-orchestrator
# Terminal B: open the app from the bench terminal so its agents use the wrapper
agent-orchestrator &
```

In the app:
1. Settings > General > Privacy: turn **off** Share usage analytics.
2. Settings > Harness > Claude Code > Account: add the folder `~/.config/dashboards-eval/claude`
   and make it the default.
3. Add project: the folder `runs/r04-orchestrator/repo` (local, no GitHub).
4. Start the watcher in A: `python3 -I scripts/cost_watch.py --run-dir runs/r04-orchestrator`
5. Open the project's main agent, pick Claude Code, and paste the output of
   `bash scripts/prompt.sh r04-orchestrator`.

When it says all tasks are merged on main: Ctrl-C in A, quit the app, then
`bash scripts/grade.sh r04-orchestrator`.

If the app insists on a GitHub repository, stop and tell me; the fallback is a throwaway
private repo, which changes the setup and goes in `results/notes.md`.

## 9. After the pilot

Optional, about $1 to $2: a blind design review of all four runs' code. It labels each run
with a random letter, removes tool names from the code, and asks Sonnet 5.5 to score it 3
times against the 10-point rubric in `prompts/judge.md`:

```bash
source scripts/bench-shell.sh
bash scripts/judge.sh r01-control r02-agent-teams r03-gastown r04-orchestrator
for r in r01-control r02-agent-teams r03-gastown r04-orchestrator; do python3 -I scripts/fill_results.py $r; done
```

If you'd like to score the same rubric yourself, read `runs/judge/bundle-*.txt` before you
open `runs/judge/key.json`.

```bash
mkdir -p results/quality && for r in runs/r0*; do cp "$r/quality/quality.json" "results/quality/$(basename $r).json"; cp "$r/task_times.json" "results/quality/$(basename $r)-times.json"; done
cp runs/judge/judge_scores.json results/quality/ 2>/dev/null
git add results && git commit -m "Pilot results" && git push
```

Add each run's real cost from the Console (Usage, filter workspace `dashboards-eval`, by
day) to the `console_usd` column. The pilot's per-run cost sizes the full study.

## Known unknowns (inferred, checked during the pilot)

- Gas Town: adding a rig from a local `origin.git` isn't tried yet (`gt down` and
  `gt config set scheduler.max_polecats` are in its README and source).
- Orchestrator.inc: the binary name `agent-orchestrator`, using the bench config folder as
  its Claude account with an API key, and local merges without pull requests are not tried yet.
- Gas Town and Orchestrator.inc may start Claude Code with permissions skipped. Record what
  each one did in the scorecard.
- Small background calls Claude Code makes may not show in transcripts, so the watcher can
  read a little under the Console.
- Gas Town and Orchestrator.inc may not pass the `task-N:` commit rule on to their workers,
  or may squash commits when merging. `task_times.py` then reports missing tasks; note it.
- Tests the agents write are run once with coverage (Vitest, Jest, or c8 around `npm test`).
  End-to-end tests they write are counted but not run.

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
scripts/fill_results.py copies a run's measured numbers into results.csv
quality/                pinned tool versions and their configs
docs/code-quality.md    what each quality number means and where its limits come from
results/                results.csv, scorecard.md, interventions.md, notes.md
```
