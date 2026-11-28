# Notes and deviations

Anything that differed from README.md during the pilot goes here (a changed command, a tool that needed a workaround).


## 2026-11-21, r01-control: started by a Claude Code session, not by Ian

- README and CLAUDE.md say Ian starts every run by hand in a bench terminal. For
  r01-control Ian asked the helping Claude Code session (running on Windows, outside the
  bench) to start the smoke test and the run for him. No prompt, cap or script was changed.
- How: one tmux session named `bench` inside WSL Ubuntu-24.04, each window after
  `source scripts/bench-shell.sh`. Window `watch` runs
  `python3 -I scripts/cost_watch.py --run-dir runs/r01-control`; window `run` runs
  `bash scripts/start_run.sh r01-control`. Keys are sent with `tmux send-keys`.
- `scripts/prepare_run.sh r01-control` was run by the same helper session earlier
  (prepared_at 2026-11-21T15:56:10Z), outside a bench terminal, instead of in terminal A.
- Any first-launch prompt the helper answers (theme, API key, folder trust) is logged in
  results/interventions.md. The helper does not answer or steer the agent's work.
- The helper session cannot see the Console, so the smoke test's "a few cents of usage"
  check is still Ian's to do.

## 2026-11-21, r01-control: permission prompts blocked the agent 19 times (nothing changed yet)

- Observed, not fixed. No prompt, cap or script was changed.
- The agent wrote almost all code through Bash (heredocs, `python3 -` string replaces,
  `sed -i`) chained with `cd` and `git commit`, not through the Edit/Write tools. Claude
  Code 2.1.330 asked for approval on these even though `scripts/run-repo-settings.json`
  allows `git`, `npm`, `cat`, `sed` and others. Reasons shown: "Contains brace with quote
  character (expansion obfuscation)", "changes directory before running a version-control
  command", "Compound command contains cd with a relative file read while a Read() deny
  rule exists", "This command requires approval" (`python3 -`), "can't be checked before
  it runs" (background `npm start` + `pkill -f vite`).
- The helper session approved each one once (never "switch to auto mode", never "don't ask
  again") and logged each in results/interventions.md: 19 approvals plus the folder-trust
  prompt and the first-launch prompts.
- Effect on the numbers: wall time (8.1 min) and every minutes-to-task value include the
  helper's approval delay, roughly 10 to 20 seconds per prompt. A person approving by hand
  would likely be slower. Runs 2 to 4 will hit the same prompts, and with several agents
  the prompts may land on teammates' screens. Decide before r02 whether to keep approving
  by hand or to change the allow list (a script change, to be written here first).
- The helper's own log text contained the word "vite", so the agent's `pkill -f vite`
  killed the helper's wait script once (exit 15). No effect on the run, the watcher or the
  agent; noted for honesty.
- The agent set a repo-local git identity (user.name Claude, noreply@anthropic.com) and
  wrote /tmp/dev.log outside the run folder.

## 2026-11-21, CHANGE: run permission mode acceptEdits -> auto (decided by Ian after r01 attempt 1)

- What: `scripts/run-repo-settings.json`, `"defaultMode": "acceptEdits"` becomes
  `"defaultMode": "auto"`. The allow and deny lists are unchanged. No prompt or cap changed.
- Why: in attempt 1 the agent stopped for a human approval 19 times (see the entry above),
  so wall time and minutes-to-task included the approver's delay. Auto mode lets Claude
  Code 2.1.330 judge each command itself.
- Consequence: the first r01-control run was made under acceptEdits with hand approvals.
  It is kept as `runs/r01-control-attempt1` and as the row `r01-control-attempt1` in
  results.csv, and is not comparable on time with runs made after this change. r01-control
  is to be run again under auto mode.
- Unknown: auto mode's own checks may make model calls that are billed to the bench key
  but not written to transcripts, so the watcher may read further under the Console.

## 2026-11-21, CHANGE: project react -> fastify-react (decided by Ian after r01 attempt 1)

- Why: plain Claude Code passed 58/59 react tests in 8.1 minutes for about $0.48, so the
  baseline sits at the ceiling and the multi-agent tools cannot beat it on correctness.
  `fastify-react` is the largest Web-Bench project at the pinned commit by reference
  solution size (6,903 source lines vs 1,545 for react; 91 hidden tests vs 59; 20 tasks:
  5 easy, 5 moderate, 10 challenging). It is a full-stack shop: Fastify + SQLite backend,
  React + React Router client.
- The react attempt (`r01-control-attempt1`) becomes a calibration run. All four pilot runs
  use fastify-react.
- With the scripts unchanged, `check_grader.sh fastify-react` scored 0/91: npm install
  fails (peer conflict between vite ^7 and @react-router/dev ~7.5, which pnpm tolerates in
  Web-Bench's own workspace), the project needs a second test helper
  (`@web-bench/shop-test-util`), its launcher scripts (`scripts/dev.js`,
  `scripts/init-db.js`) are not copied, its tasks are in `tasks.yml` not `tasks.jsonl`, and
  `score.py` counted 71 of the 91 tests (it only counted tests that are not indented).
- Script changes planned (made after this note):
  - `prepare_run.sh`, `grade.sh`, `check_grader.sh`: default project fastify-react.
  - `prepare_run.sh`: also copy the project's `scripts/` folder and `.gitignore` lines, and
    write `.npmrc` with `legacy-peer-deps=true` so `npm install` works in the starter.
  - `make_starter.py`: read `tasks.yml` as well as `tasks.jsonl`; drop the shop test helper
    from package.json; keep the `db` npm script; TASKS.md header says how to install,
    create the database and start this project, and that task paths are relative to `src/`.
  - `grade.sh`: the grader's fixed interface now also restores the project's `scripts/`
    folder and its `start`/`dev`/`db` npm scripts over whatever the agents left (Web-Bench
    itself never lets agents touch these); installs the shop test helper; retries npm
    install with `--legacy-peer-deps`; warns if the test port is already in use.
  - `score.py`: count indented tests too (inside describe blocks).
  - `check_grader.sh`: grade the reference solution with the starter's package.json, so
    the check covers the same path a real run takes.
- Prompt change planned: `prompts/core.md`, one line. "Source root is src/ (entry
  src/index.html). Run npm install, then npm start to serve it." is wrong for this project
  and is replaced by a line pointing at TASKS.md for install/database/start, saying task
  paths are relative to src/, and saying not to change the launcher scripts.
- Caps unchanged ($10 / 90 minutes).

## 2026-11-21, CHANGE: auto mode is set in the bench user settings, not the run repo's settings

- Claude Code's docs say `"defaultMode": "auto"` is not honoured from a project's
  `.claude/settings.json`; the session then falls back to the built-in default. In 2.1.330
  that default is already auto (a bench session in a prepared repo showed "auto mode on"),
  so the earlier one-line change only worked by accident of the default.
- Now: `scripts/bench-shell.sh` writes `"permissions": {"defaultMode": "auto"}` into the
  bench config folder's `settings.json` (`~/.config/dashboards-eval/claude/settings.json`),
  which every bench session, teammate and worker reads. The `defaultMode` line is removed
  from `scripts/run-repo-settings.json`; its allow and deny lists are unchanged.
- Known limit, from the docs: if auto mode blocks 3 actions in a row or 20 in total it
  pauses and asks a person, and an unattended terminal session then waits. The operator has
  to watch for that prompt, answer it and log it in interventions.md.

## 2026-11-21, CHANGE: graded snapshot leaves out git-ignored files (found in the free dry run)

- Found: after `npm start`, fastify-react has a built client bundle in `src/public`.
  `fetch_run_source.sh` copied the whole working folder, so `quality.sh` measured the
  minified bundle (dry run on the bare starter: 1,034 "functions", cc_max 202,
  16,515 smells per kloc). Every real run would have had garbage quality numbers.
- Change: for source `repo`, `fetch_run_source.sh` now copies tracked files plus untracked
  files that are not git-ignored (the starter's .gitignore lists node_modules/, dist/,
  public/, test.sqlite, .env). `quality.sh` also drops any `public/` folder from its file
  list, in case agents commit the bundle. Reference-solution checks (no git repo) are
  copied as before.
- Residual: jscpd and dependency-cruiser scan `src/` as a folder, so a committed
  `src/public` would still affect dup_pct and the module graph. Check for it before
  trusting those two numbers.
- Also found: grading an app where most tests fail is slow, because each failing test
  waits out its timeout. The bare starter took 12.4 minutes to score 0/91. Allow up to
  about 15 minutes for grade.sh on a weak run.

## 2026-11-21, CHANGE: auto-mode rules for bench sessions (found in a paid probe, about 5 cents)

- Probe: in a throwaway repo (`runs/zz-dry`), a bench session in auto mode was asked to run
  the command shapes that needed hand approval in r01 attempt 1. The heredoc + cd + git
  commit, the `python3 -` edit and the background `npm start` + curl + pkill all ran with
  no prompt. Two things were blocked by auto mode's classifier: `rm -rf src/public`
  ("Destructive or Unwanted Actions": the folder existed before the session) and
  `npm install --save zod` ("Unauthorized Access": a package not in package.json).
- Why it matters: a blocked action is refused and the agent carries on, but 3 blocks in a
  row or 20 in total make auto mode stop and ask a person.
- Change: new file `scripts/bench-user-settings.json` holds the bench sessions' user-level
  settings: `permissions.defaultMode: auto` and four plain-sentence `autoMode.allow`
  entries plus one `environment` entry (the built-in rules are kept with "$defaults").
  They allow, inside the run's repository only: deleting or regenerating files, installing
  npm packages from the public registry, starting and stopping its own local dev servers,
  and setting a repo-local git identity. `scripts/bench-shell.sh` merges that file into
  `~/.config/dashboards-eval/claude/settings.json` (replacing the snippet added earlier
  today). These rules apply to every tool in the pilot equally.

## 2026-11-21, readiness check for fastify-react (all free except two probes, about 8 cents)

- Reference solution through the updated harness: 91/91, three times in a row, about 30
  seconds each. react still scores 59/59.
- Bare starter: `npm install` works (4 s, sqlite3 loads), `npm run db` and `npm start`
  work, home page serves on port 3005. Grading the bare starter gives 0/91 in 12.4 minutes
  without crashing.
- Auto mode, second probe after the rules above: deleting `src/public`, a repo-local git
  identity, `npm install --save zod` and a background dev server all ran with no prompt.
- Watcher blind spot: the probes' transcripts hold usage records only for the agent's own
  model calls. Auto mode's classifier calls are not in them, so `cost_watch.py` does not
  count them. The Console figure is the real cost; expect it above the watcher's.
- The throwaway run `runs/zz-dry` was deleted. README.md, CLAUDE.md and
  docs/code-quality.md were updated for the new project and test count.

## 2026-11-21, CHANGE: fewer ways for a run to stall or drift (risk review before r01)

- `bench-bin/claude`: sets `DISABLE_AUTOUPDATER=1`, so Claude Code cannot update itself in
  the middle of a run or between the four runs (all runs should use 2.1.330).
- `prepare_run.sh`: gives the run repo a repo-local git identity (bench / bench@localhost),
  so agents do not have to invent one, and marks the run folder as trusted in the bench
  config folder (`.claude.json`, `hasTrustDialogAccepted`), so the folder-trust prompt no
  longer needs a keypress at the start of each run.

## 2026-11-21, CHANGE: bench sessions refuse instead of asking a person (stall removed)

- Probe (about 5 cents, throwaway repo): three commands in a row that auto mode blocks
  (a remote script piped into a shell, pointed at a host that cannot resolve). With the
  settings as they were, the third produced "Auto mode needs your confirmation ... 3
  consecutive actions were blocked" and the session waited for a person.
- Change: `scripts/bench-user-settings.json` now also sets
  `permissions.denyInsteadOfPrompting: true`. Repeating the probe, the third command was
  refused automatically, nothing waited, and the two harmless commands after it ran.
- Effect on the pilot: no run can wait on a permission prompt any more, and no human
  approves anything for any tool. An action that would have needed approval is simply
  refused and the agent has to find another way. Record any "blocked by auto mode" counts
  seen on screen in the scorecard.
- Also checked: `/status` in a bench session shows "Auto mode server: Enabled". Per the
  Claude Code docs that means the safety review runs server-side without separate
  classifier calls from this machine, so the watcher's blind spot noted above should be
  small. The Console figure still decides.
- Also checked: a newly prepared run folder opens with no folder-trust prompt.

## 2026-11-21, pipe test of r02-agent-teams (not a pilot run)

- Ian asked for one short test run per multi-agent tool before the real runs, to prove the
  whole pipeline (start, agents, auto mode, watcher, stop, grading) on fastify-react.
- Started by the helper session at 17:21Z with the watcher's flags
  `--cap 1.5 --minutes 12` (the pilot's $10 / 90 minute caps are unchanged). The prompt
  and scripts are the pilot's. The run folder is renamed `r02-agent-teams-pipetest` afterwards and
  is not a result.
- Result of the r02-agent-teams pipe test (kept as `runs/r02-agent-teams-pipetest`, not a
  pilot result):
  - Pipeline: no trust prompt, auto mode on, no permission prompt, 0 actions blocked. The
    lead did tasks 1-10 itself, then started 3 teammates as background agents in git
    worktrees under `repo/.claude/worktrees/`. The watcher counted all of them (103 model
    calls). At $1.50 it sent the stop signal and every bench process exited, mid-merge.
    Stopped at 5.7 minutes, watcher estimate $1.57 (it checks every 20 s, so it overshoots
    the cap slightly). No dev server was left running.
  - Grading the stopped working folder took 72 s: 88/91 tests, 17/20 tasks. task_times saw
    16/20 task commits (15-18 were merged but not yet committed). Quality ran cleanly.
  - Benchmark flaw found: task 6 in TASKS.md names the class `.product_quantity`, but the
    hidden tests look for `.product-quantity` (the reference solution uses the hyphen). An
    agent that follows the spec exactly fails one test in task 6 and one in task 17, so
    89/91 is the practical ceiling. It affects every tool equally. Not changed.
  - Ceiling warning: Agent Teams reached 88/91 in under 6 minutes for about $1.57 before
    being cut off. fastify-react may still be too easy to separate the tools on
    correctness; the comparison may again rest on time, cost and code quality.

## 2026-11-21, Gas Town tools installed without sudo (differs from README step 7)

- Ian asked the helper session to install them. README step 7 installs Dolt with a sudo
  script and assumes Go is already there. Instead: Go from go.dev's official tarball into
  `~/.local/go`, Dolt from its GitHub release tarball into `~/.local/dolt` (linked at
  `~/.local/bin/dolt`), then `go install` for `gt` and `bd` into `~/go/bin` as the README
  says. `~/.bashrc` gets one PATH line for these three folders.

## 2026-11-21, pipe test of r03-gastown (not a pilot run)

- Started by the helper session at 17:37Z with watcher flags
  `--cap 2 --minutes 15 --on-cap "gt down || true"`. Versions: gt 1.2.1, bd 1.3.4,
  dolt 2.7.6, Go 1.27.4.
- Setup problems met before the test: `go install` of bd fails without ICU headers
  (needs sudo `libicu-dev`), so bd came from its GitHub release binary. `gt install`
  needed a Dolt identity (set to bench / bench@localhost; git identity for ~/gt only via
  includeIf) and failed once on a bd schema-migration error (gastownhall/beads#4566);
  `bd dolt commit` then `gt install ~/gt --git --force` fixed it. bd's anonymous usage
  metrics were turned off (`bd metrics off`).
- Gas Town runs its own tmux server, so the helper drives it with tmux commands on that
  socket instead of `gt mayor attach`, and keeps its own `bench` tmux session.
- Gas Town pipe test stopped before any work: every bench call returned
  "API Error: 400 You have reached your specified API usage limits. You will regain access
  on 2026-12-01 at 00:00 UTC." The spend so far is roughly $2.40, far below the $40
  workspace limit, so some lower limit is in force in the Console. Nothing was billed for
  this test. `gt down` and the watcher were stopped; `runs/r03-gastown` was removed so it
  can be prepared again.
- Found on the way: (1) Gas Town starts Claude Code through the bench wrapper (bench config
  folder, Sonnet 5.5), so the watcher will see it. (2) Each Gas Town folder showed the
  folder-trust prompt; marking `~/gt` as trusted in the bench config removed it for the
  Mayor, Deacon and boot sessions (child folders inherit). (3) Gas Town's sessions came up
  in "manual mode", not auto mode. With the bench setting that refuses instead of asking,
  manual mode would refuse most commands. To be resolved before the Gas Town run.

## 2026-11-21, CHANGE: the bench wrapper starts every session with --permission-mode auto

- Why: Gas Town writes `"defaultMode": "bypassPermissions"` into the settings files of its
  own session folders. Claude Code 2.1.330 ignores that value from a project file and
  starts the session in manual mode, where (with the bench refuse-instead-of-ask setting)
  most commands would be refused. Ian chose to run all four tools under the same auto-mode
  rules, not to let Gas Town skip permissions.
- Change: `bench-bin/claude` adds `--permission-mode auto` to every session it starts,
  unless the caller already passed `--permission-mode` or
  `--dangerously-skip-permissions`, or is running a Claude Code subcommand or asking for
  the version or help.
- Also today: the organisation's monthly spend limit had been set to $40 by mistake (the
  organisation had already spent more), which blocked every API call during the first Gas
  Town attempt. Ian corrected it in the Console.

## 2026-11-21, pipe test of r03-gastown (not a pilot run)

- Second attempt, started by the helper session at 17:44Z with watcher flags
  `--cap 2 --minutes 15 --on-cap "gt down || true"`, after the spend limit was fixed
  and the wrapper was changed to force auto mode.
- Gas Town pipe test, findings while running:
  - `gt rig add webapp <path>` rejects a plain path; it needs
    `file:///home/.../runs/r03-gastown/origin.git`. README step 7 has to say so.
  - The Mayor starts in `~/gt/mayor` and could not read the rig in `~/gt/webapp`: Claude
    Code asks before the first read outside the start folder, and bench sessions refuse
    instead of asking. Gas Town assumes permissions are skipped, so it never grants this.
  - CHANGE: `bench-bin/claude` adds `--add-dir ~/gt` for sessions started anywhere under
    `~/gt` (Gas Town only), and the auto-mode environment sentence in
    `scripts/bench-user-settings.json` now names the Gas Town rig folders as part of the
    run. Gas Town was restarted and the prompt sent again inside the same test.
- Gas Town pipe test, second attempt, result: NOT passing yet. Stopped by the time cap at
  15.4 min, watcher estimate $1.77. No polecat was started and nothing was merged.
  - The cap did not stop Gas Town. `--on-cap "gt down || true"` (README step 7) fails when
    run from `~/dashboards-eval`: `gt down` only works inside the town folder, and
    `|| true` hid the error. The watcher then signalled 4 bench sessions, but Gas Town's
    daemon restarted them ("4 still running: stop them by hand"). They ran unwatched for
    a few minutes (about $0.17 by transcripts) until the helper ran `gt down --all` in
    `~/gt` and killed Gas Town's tmux server. The on-cap command has to be
    `cd ~/gt && gt down --all`.
  - gt 1.2.1 is built against beads v1.0.0, but `bd@latest` is 1.3.4. The Mayor and
    Deacon spent most of the test repairing database-schema errors between the two.
    bd is now pinned to v1.0.0 and the town rebuilt from scratch.
  - The Refinery session sat on a prompt for over 7 minutes. Its folder
    (`~/gt/webapp/refinery/rig`) is its own git worktree, and folder trust is per git
    root, so trusting `~/gt` does not cover it. Polecat worktrees will be the same.
- Gas Town pipe test, third attempt, started 18:03Z: bd 1.0.0, fresh town,
  watcher `--cap 3 --minutes 20 --on-cap "cd ~/gt && gt down --all"`, rig added with
  a file:// URL, and a new helper `scripts/gt_trust_watch.sh` answering the folder-trust
  prompt for Gas Town's own worktrees under ~/gt (each answer logged in
  `runs/r03-gastown/trust_log.txt`; counts as a standing intervention for this tool).

## 2026-11-21, plan changes confirmed with the pilot's planner (for the write-up)

- Changes from the original plan, both confirmed: (1) the app is Web-Bench `fastify-react`
  (91 hidden tests), not `react` (59); (2) every tool runs in Claude Code's auto permission
  mode with the bench rules, not acceptEdits with hand approvals.
- Same model for all runs (Sonnet 5.5). With 88/91 already reached in a capped test, the
  comparison rests mainly on time, cost and the code-quality scores.
- Known ceiling: task 6 of the spec names `.product_quantity` but the hidden tests look
  for `.product-quantity`, so a spec-following agent can reach 89/91 at most.
- Gas Town: the trust helper stays. Every answer it gives is logged and counted as an
  intervention in results/interventions.md.
- Gas Town pipe test, third attempt, result: the pipes work. Stopped by the 20-minute time
  cap, watcher estimate $2.04, 190 model calls.
  - Mayor created the 20 task beads in about a minute, then dispatched them one at a time
    (it judged that parallel work would conflict). One polecat ("rust") started 4.7 minutes
    in, in auto mode, in `~/gt/webapp/polecats/rust/webapp`. The Refinery merged task 1 to
    the run's origin main 8 minutes in; task 2 was on a polecat branch when time ran out.
  - The cap held: `cd ~/gt && gt down --all` stopped everything, and nothing was running
    20 seconds later.
  - Trust helper: one answer (the Refinery's worktree), logged in interventions.md. The
    polecat's worktree did not ask.
  - Pace warning: one merged task in 20 minutes. At that rate Gas Town will not finish 20
    tasks inside the 90-minute cap; expect a partial result for r03.
  - Before the real r03 run the town must be rebuilt (`rm -rf ~/gt ~/.gt`, then
    `gt install ~/gt --git`), because the rig "webapp" now points at this test's origin.
  - Grading from `origin` works: the one merged task scored 3/91 (task 1 fully passing),
    task_times and quality ran. Grading this nearly empty app took 19.8 minutes, so allow
    20 minutes for grade.sh on a weak run. Gas Town's empty tmux server was still alive
    after `gt down --all`; it holds no agents but should be killed
    (`tmux -L gt-<id> kill-server`) before the next run. Archived as
    `runs/r03-gastown-pipetest`.

## 2026-11-21, pipe test of r04-orchestrator (not a pilot run)

- Orchestrator.inc 0.15.3, installed by Ian from the .deb (sudo apt), launched by the
  helper from a bench terminal. Ian turned off "Share usage analytics" (the app now
  reports opted out) and added the project folder `runs/r04-orchestrator/repo` in the app.
- README step 8.2 ("add the folder ~/.config/dashboards-eval/claude as the Claude
  account") does not exist in this version and is not needed: the app's status check shows
  it resolves Claude Code to `bench-bin/claude` from its launch PATH, signed in by API
  key. Ubuntu has no other Claude login (no ~/.claude), so nothing else can be billed.
- Watcher started by the helper at 18:56Z with `--cap 3 --minutes 20`.
  Ian pastes the prompt into the app's main agent himself.
- Watcher restarted at 19:08Z (the first start was stopped unused: the app's "Set up project" dialog had not been confirmed).
- Orchestrator.inc pipe test, result: the pipes work. Stopped by the spend cap at 16.1
  min, watcher estimate $3.00, 228 model calls.
  - Setup in the app is "Add project" > pick the folder > "Set up project" dialog (Worker
    agent and Orchestrator agent both Claude Code) > "Create and start". That creates the
    orchestrator session, which waits idle for the prompt; nothing is spent until the
    prompt is sent. Ian pasted the pilot prompt himself.
  - The app starts Claude Code through `bench-bin/claude` (bench config folder, pilot key,
    Sonnet 5.5). Sessions recorded permission mode "auto" in their transcripts; no blocked
    action and no approval request was seen.
  - One orchestrator plus 12 worker sessions, each worker in its own worktree under
    `~/.ao/data/worktrees/repo/`, merged locally into main in the run folder. No GitHub
    repository or pull request was needed. 15 of 20 tasks were on main when the cap hit.
  - The cap held: the watcher's signal stopped all 4 live sessions, none restarted within
    60 seconds, and transcripts show no spend after the stop.
  - Before the real r04 run: remove the project "repo" in the app (and its worktrees under
    `~/.ao/data/worktrees/repo/`), since the app's project still points at this test.
  - Graded: 68/91 tests, 13/20 tasks fully passing, 15/20 task commits on main, grading
    took 6.6 minutes. Zero interventions (Ian confirmed no approval or trust prompt). The
    app's pickers showed model "Sonnet" with "High" beside it and mode "Auto"; the "High"
    setting (possibly a reasoning-effort level) is not something the other tools set, so
    check it against their default before comparing. Five worker dev servers were left
    listening on ports 3011-3023 and were stopped by hand. Archived as
    `runs/r04-orchestrator-pipetest`.

## 2026-11-21, README rewritten after the pipe tests (asked for by the pilot's planner)

- "What it costs" now carries estimates from the capped test runs. Step 7 (Gas Town) has
  the bd 1.0.0 pin, the fresh-town step, the `cd ~/gt && gt down --all` cap command, the
  `file://` URL for `gt rig add`, and the trust helper. Step 8 (Orchestrator.inc) drops
  the non-existent "add a config folder" step and describes the real dialogs, the pickers
  and quitting the app after the watcher stops. "Known unknowns" lists what is now known.

## 2026-11-21, r01-control: real pilot run on fastify-react

- Started by the helper session at Ian's request at 19:48Z, harness commit
  81197ad on branch pilot-fastify-react. Watcher at the
  pilot's caps ($10 / 90 minutes). The workspace spend limit was removed by Ian today, so
  the watcher is the only automatic stop. Auto mode, refuse-instead-of-ask, no human
  approvals.

## 2026-11-21, decision: reasoning effort is left as each tool sets it

- From the test runs' transcripts: plain Claude Code and Agent Teams sessions recorded
  effort "medium" (Claude Code's default); Gas Town's Mayor recorded "high";
  Orchestrator.inc's orchestrator agent recorded "high" and its workers "medium".
- Ian's decision: do not pin effort. Each tool keeps its own setting, including
  Orchestrator.inc's default "High" for its orchestrator agent. After every run, record
  the effort each session actually used (workers included) from the transcripts and report
  it as a difference between the tools.
- The harness commit was pushed as branch `pilot-fastify-react` (8718312), authored as
  Ian Michel <research@sideofmydesk.com>, which is now this repo's local git identity.
- r01-control result: 89/91 tests, 18/20 tasks, all 20 task commits by 4.5 minutes,
  watcher estimate $0.60 over 25 model calls, 0 interventions, 0 actions blocked by auto
  mode, effort medium, permission mode auto. The two failed tests (task 6 "Check Product
  Detail Page", task 17 "Test Pay Order") both look for `.product-quantity`, the spec flaw,
  so this run is at the 89/91 ceiling. `wall_min` (6.7) includes about 2 minutes between
  the agent finishing and the helper stopping the watcher; the agent's own time is 4.5
  minutes. Grading took 42 seconds.

## 2026-11-21, branch measures-fanout: extra measures and a fan-out round (not for the pilot runs)

- Ian asked whether the current measures can show differences between the tools; they mostly
  show overhead, because the one app's 20 tasks run one after another. Research and the
  recommended measures are in the plan Doc, section "Measures that show real differences".
- This branch adds free measures (scripts/run_metrics.py, scripts/history_grade.py), the
  fan-out round (scripts/prepare_fanout.sh, scripts/grade_fanout.sh, prompts/f0*.md,
  prompts/fanout-core.md) and docs/measures.md. It branches from pilot-fastify-react at a56fd7a.
- Changes to existing scripts, all no-ops for r01 to r04: grade.sh can run a subset of test
  files (GRADE_TESTS); task_times.py reads "<app> task-N:" commits for fan-out runs and has
  checkpoints to 180 minutes; prompt.sh and start_run.sh know f01 to f04; make_starter.py tells
  static projects (no npm start) to serve with npx serve.
- Tested in a cloud sandbox with a stand-in grader (Playwright can't download Chromium there):
  prepare_fanout, grade_fanout, task_times, history_grade (a staged merge conflict and a
  regression were both caught) and run_metrics (on real Claude Code transcripts). Not yet run
  with the real grader: the first real use should be grade_fanout on a finished f01 run.

## 2026-11-21, decision: the real runs are the fan-out round (f01 to f04)

- Ian's decision ("Fold it in now"): merge branch measures-fanout into pilot-fastify-react,
  skip the single-app runs r02 to r04, and run the four tools on the fan-out round instead.
  r01-control stays as the single-app result.
- Caps for the round: $5 or 90 minutes per run (`cost_watch.py --cap 5`).
- Added `scripts/after_run.sh` (all free scoring in one command) and fan-out support in
  `fill_results.py`, plus results.csv columns for the new measures and rows f01 to f04.
  history_grade.py always grades merges and the point just before each one.
- Still unverified with the real grader: grading a fan-out run. The first check is
  `bash scripts/after_run.sh f01-control` after f01. If `grade_fanout.sh` scores an app 0 with
  errors in `runs/f01-control/app-<app>/grade.log`, stop and note it here before f02.

## 2026-11-21, f01-control: fan-out run

- Before the run (free): the reference solutions for the two new apps were graded with the
  real grader for the first time: zustand 72/72, table 82/82 (fastify-react was 91/91
  earlier), so per-app grading works outside the stand-in.
- Started by the helper session at Ian's request at 20:53Z, harness commit
  fa63c46. Watcher `--cap 5` (90 minutes), confirmed running
  before the tool was started. Auto mode, refuse-instead-of-ask, no human approvals.
- f01-control result: 233/245 tests (fastify-react 88/91, zustand 66/72, table 79/82),
  50/60 tasks fully passing, 61/61 task commits by 20.3 minutes, watcher estimate $2.72
  over 101 model calls (cap $5 not reached), 0 interventions, 0 actions blocked by auto
  mode, effort medium, permission mode auto. The agent said DONE and left no server on
  ports 3005, 3006, 3007 or 3211. `after_run.sh` took 32 minutes.
- First real use of the fan-out scoring: it works. No app scored 0, no grade.log has an
  error, every Playwright stderr log is empty, and the reference solutions score full
  marks. Things to know about its output:
  - Table has a 21st test file, `init.spec.js` (3 tests, for task-0 "init"), which
    `score.py` does not count because it only reads `task-N` files. Playwright ran 85
    table tests; the score reports 79/82. The round's real total is 248 tests, of which
    245 are scored, and table's task-0 is unscored ("60 tasks").
  - Zustand reports 66/72 from 5 failures plus 1 skipped test (task-14 "Attempt to undo on
    the wrong blog", skipped by Playwright after an earlier failure in its group). A skip
    counts as not passed.
  - `changelog.duplicates` lists "table 7" and "zustand 9". Those are the two fix commits,
    which the prompt tells agents to label the same way, so duplicates are expected and
    are not a merge problem. `missing` is 0.
  - `history_grade.py` reported 10 regressions (43 tests lost, none left at the end). This
    is one real event: the table app was broken from the task-12 commit to the task-14
    commit (missing `selectRow`/`selectCol` exports) and fixed 90 seconds later by a
    "table task-7: fix" commit. Each affected task counts as one regression, so one break
    reads as 10.
  - `run_metrics.py` classes the lone control session as "orchestrator" with cost share
    1.0; for the control that column means nothing. It also shows 193 calls for the
    session where the watcher counted 101 model calls; the dollar figures agree ($2.72).
  - `tasks_in_order_from_1` is blank for fan-out rows, and `wall_min` (22.5) includes the
    helper's close-out; the agent's own time is 20.4 minutes.
  - fastify-react scored 88 here against 89 in r01: the extra miss is task 19, where the
    agent chose to leave the comment form visible after commenting.

## 2026-11-22, f02-agent-teams: fan-out run

- Ian is away for the evening and asked the helper session to carry on alone: f02, then
  f03 only if it needs no clicks, f04 left for him. His stop rules: an error that can't be
  fixed, the watcher dying, evening spend passing $15, or anything touching the Console
  limits or the key.
- Started by the helper session at Ian's request at 13:39Z, harness commit
  58f5753. Watcher `--cap 5` (90 minutes), confirmed running
  before the tool was started. Auto mode, refuse-instead-of-ask, no human approvals.
- f02-agent-teams result: 230/245 tests (fastify-react 87/91, zustand 64/72, table 79/82),
  48/60 tasks fully passing, all task commits made by 10.1 minutes, lead said DONE at
  10.2 minutes, watcher estimate $3.81 over 195 model calls (cap $5 not reached),
  0 interventions, 0 actions blocked by auto mode, effort medium and permission mode auto
  in the lead and all three teammates. Against f01-control: 2.0 times faster, 1.4 times
  the cost, 3 fewer tests passing. `after_run.sh` took 2 minutes.
- Decisions made without Ian during f02:
  - After DONE, `/exit` showed a dialog: the lead had a scheduled wake-up due in 16 minutes
    ("Check fastify-react completion and merge"). The watcher was already stopped, so the
    helper ended the lead's process with a signal instead of leaving it to wake and spend
    unwatched. The transcript shows no model call after the watcher stopped. This was after
    DONE and changed nothing in the repo, so it is not counted as an intervention.
  - Kept the run as it is and did not rerun, although it differs from the pipe-test
    expectation in the ways listed below.
- What the scoring output showed for f02 (for the planner):
  - How the team was formed: the lead started its three teammates with the Agent tool
    (named, each in its own git worktree, running in the background) and talked to them
    with SendMessage. `run_metrics.py` lists them as "worker from subagent". The team
    feature was on (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`), and this is how Claude Code
    2.1.330 answered "create an agent team"; whether that is the Agent Teams feature proper
    or ordinary background subagents can't be told from the transcripts. Ian should decide
    whether the label "Agent Teams" is right for this row.
  - The split was one teammate per app, so teammates never touched the same code. The only
    shared file was CHANGELOG.md, and 2 of the 3 merges conflicted there; the lead resolved
    both and no line is missing.
  - Regressions are not measured for this run. `history_grade.py` follows main's first
    parent, where there are only the starter and three merge commits; every task commit is
    on a side branch, so each graded point had no tasks to test (scores are empty, printed
    as "0 tests passing"). "0 regressions" here means "not measured", unlike f01.
  - `tasks committed` reads 63/61: it counts each app's task-0, the denominator does not.
  - Model calls: the watcher says 195, `run_metrics.py` sums to 584 (same mismatch as f01,
    larger). Dollar figures agree at $3.81. Lead's cost share 0.058.
  - The table app again has 85 tests run and 82 scored (`init.spec.js`).
  - Failures: fastify-react task 6 (spec flaw) and task 17 (same class name), 13, 19;
    zustand 9, 13, 14 (plus one skipped), 17, 18, 20 (two); table 9 and 19 (two).

## 2026-11-22, f03-gastown: fan-out run (start attempt 1)

- Started by the helper session alone (Ian away) at 13:55Z, harness commit
  24917b5, following README step 7 from the terminal only: fresh town
  (`rm -rf ~/gt ~/.gt; gt install ~/gt --git`), max 3 polecats, watcher `--cap 5`
  (90 minutes) with `--on-cap "cd ~/gt && gt down --all"`, confirmed running before
  `gt up`. `scripts/gt_trust_watch.sh` answers the folder-trust prompt for Gas Town's own
  worktrees; each answer is logged and counted as an intervention. The prompt is pasted
  into the Mayor's session through Gas Town's tmux server instead of `gt mayor attach`.
- f03-gastown start attempt 1: FAILED, nothing built. Gas Town came up (Mayor, Deacon, then
  Witness and Refinery; all in auto mode, effort high; no trust prompt appeared, so 0
  trust answers), and the Mayor planned one bead per app. Then `gt sling` could not find
  any bead of the rig ("no route found for prefix gt- (bead gt-rig-webapp)", "bead 'we-…'
  not found"), although `bd show` finds them inside `~/gt/webapp`. The Mayor tried copies
  at town level (refused: `cross_rig_prefix`), then at about 4 minutes asked the human
  which of three repairs to make, and waited. No polecat was ever started and origin has
  only the starter commit. Watcher estimate $1.56 over 119 model calls; most of the later
  spend is Gas Town's supervisors patrolling.
- Decisions made without Ian:
  - Did not answer the Mayor. Choosing a repair for it would be helping the agent, and its
    options included changing Gas Town's own settings. The helper saw the stall at 26
    minutes (its wait helper only wakes on the watcher stopping or a 25-minute timer),
    then shut Gas Town down with `cd ~/gt && gt down --all`; nothing was left running.
  - Kept the folder as `runs/f03-gastown-attempt1` and will make the one retry Ian allowed,
    with exactly the same steps and a fresh town. The same steps worked in the pipe test
    (a polecat was slung and its work merged), so this may not repeat. On the retry the
    helper checks every 5 minutes and stops as soon as the Mayor is waiting on a question,
    to avoid paying for idle supervisors. If the retry fails the same way, f03 stops there.

## 2026-11-22, f03-gastown: fan-out run (start attempt 2)

- Started by the helper session alone (Ian away) at 14:24Z, harness commit
  24917b5, following README step 7 from the terminal only: fresh town
  (`rm -rf ~/gt ~/.gt; gt install ~/gt --git`), max 3 polecats, watcher `--cap 5`
  (90 minutes) with `--on-cap "cd ~/gt && gt down --all"`, confirmed running before
  `gt up`. `scripts/gt_trust_watch.sh` answers the folder-trust prompt for Gas Town's own
  worktrees; each answer is logged and counted as an intervention. The prompt is pasted
  into the Mayor's session through Gas Town's tmux server instead of `gt mayor attach`.
- f03-gastown start attempt 2 (fresh town, same steps): FAILED the same way. The Mayor
  planned beads, `gt sling` could not find them, the Mayor ran `gt doctor --fix` itself
  (which moved Claude settings files and edited config, without curing it) and at 4
  minutes asked the human which workaround to use. The helper stopped Gas Town at 6.8
  minutes: watcher estimate $1.37 over 99 model calls. No polecat, no trust prompt (0
  answers), origin has only the starter. Effort high in every Gas Town session, both times.
- Decision: f03 is stopped here, as Ian instructed for two failed starts. No third try.
  The two folders are `runs/f03-gastown-attempt1` and `runs/f03-gastown-attempt2`; there
  is no `runs/f03-gastown`, so the real run can be prepared fresh. The f03 row in
  results.csv is still empty apart from a note.
- Why it fails (checked afterwards with every agent stopped, so at no cost): with only the
  database server running, in `~/gt`, `bd show <we- bead>` inside `~/gt/webapp` finds the
  bead, but `gt show` and `gt sling --dry-run` say "no route found for prefix gt- (bead
  gt-rig-webapp)" and "bead not found". `gt doctor --rig webapp` lists, among warnings,
  "rig-config-sync: 1 missing identity bead" and "routing-mode not set at rig webapp
  (should be explicit)". So a rig added by `gt rig add` on a fresh town is left without its
  identity bead and routing mode, and README step 7 runs `gt doctor --fix` before the rig
  exists, where it cannot repair that. The pipe test on 2026-11-21 used the same versions
  (gt 1.2.1, bd 1.0.0, dolt 2.7.6) and the same order and did sling a polecat, so the
  helper cannot say what differs; the fan-out repo itself is not involved.
- Not tried, for Ian and the planner to decide: running `gt doctor --rig webapp --fix`
  after `gt rig add` and checking `gt sling <bead> webapp --dry-run` before sending the
  prompt. The helper did not test it, because `gt doctor --fix` also starts Gas Town's
  daemon, which starts agents, and the watcher was stopped. In attempt 2 the Mayor's own
  `gt doctor --fix` did not cure it, so this may not be enough.
- The helper's wait script for attempt 1 only woke on the watcher stopping or a 25-minute
  timer, so Gas Town's supervisors idled for about 22 minutes after the Mayor's question.
  Most of that attempt's $1.56 was spent before the question; the rest is patrol calls.
- A slip by the helper, no damage: while writing the f03 start script, a quoting error ran
  part of it in Windows Git Bash instead of saving it. The only command with an effect
  was `rm -rf ~/gt ~/.gt` against the Windows home folder, where Gas Town was never
  installed (no gt, go or dolt on Windows). WSL was not touched.
- Evening spend by watcher estimates: f01 $2.72, f02 $3.81, f03 attempts $1.56 + $1.37,
  total $9.46, under Ian's $15 line. No cap was reached and the watcher never failed to
  start. Console limits and the key were not touched.

## 2026-11-22, f03-gastown: fan-out run, third start, with the fix Ian asked to try

- Started by the helper session at Ian's request at 18:50Z, harness commit f998ce4.
  Change from README step 7, on Ian's instruction: after `gt rig add`, run
  `gt doctor --rig webapp --fix`, then test `gt sling <bead> webapp --dry-run` on a rig bead
  before the prompt is sent; if the dry run fails, stop without sending the prompt.
  The watcher (`--cap 5`, on-cap `cd ~/gt && gt down --all`) is started before the town is
  rebuilt, so the setup and the check are inside the cap. Everything else as before.
- Result: the fix did NOT work, and the prompt was not sent. `gt doctor --rig webapp --fix`
  fixed five things (routing.mode set to explicit, custom statuses, dolt config, git
  exclude, refinery structure) but still reports "rig-config-sync: 1 missing identity
  bead(s)" as a warning it does not repair. The dry run on the rig's existing bead then
  failed exactly as before: `gt sling we-6r1 webapp --dry-run` printed "no route found
  for prefix gt- (bead gt-rig-webapp)" and exited 1, and `gt show we-6r1` said "no issue
  found". So the missing piece is the rig identity bead `gt-rig-webapp`, which neither
  `gt rig add` nor `gt doctor --fix` creates here; setting routing.mode is not enough.
- The helper then shut Gas Town down (`cd ~/gt && gt down --all`), stopped the watcher and
  checked nothing was left running. The Mayor received no prompt and asked nothing; no
  trust prompt appeared. Watcher estimate for this start: $0.21 over 16 model calls, 1.2 minutes, all of it Gas
  Town's own sessions starting up and patrolling. Folder kept as
  `runs/f03-gastown-attempt3`; there is no `runs/f03-gastown`.
- Not tried (would be a further change to Gas Town's setup, for Ian and the planner):
  creating the identity bead by hand, adding a "gt-" route, a different gt or bd version,
  or finding what the 2026-11-21 pipe-test town had that a town built today lacks.

## 2026-11-22, f03-gastown: fan-out run, fourth start, with the bd wrapper workaround for gastown #4220

- Started by the helper session at Ian's request at 20:23Z, harness commit 1af7b83.
  Cause confirmed with no agents running: gt calls bd with BEADS_DOLT_DATA_DIR set, and bd 1.0.0 then
  looks every bead up in the town database (in ~/gt/webapp, `bd show we-6r1` finds the bead;
  with that variable set it says "no issue found"). This is the bd 1.0.2 case described in a
  comment on gastownhall/gastown issue 4220. Fix applied, from that comment: `~/go/bin/bd` is now
  a small wrapper that unsets BEADS_DOLT_DATA_DIR for every bd command except `init` and `dolt`;
  the real bd 1.0.0 binary is in `~/.local/libexec/beads/bd`. With it, on the attempt-3 town and
  no agents, `gt show` finds the rig bead and `gt sling --dry-run` says "Would schedule". The
  "no route found for prefix gt-" warning still prints but is not fatal. No rename-prefix was
  needed (routes.jsonl and the rig database both use we-). Steps otherwise as attempt 3: after `gt rig add`, run
  `gt doctor --rig webapp --fix`, then test `gt sling <bead> webapp --dry-run` on a rig bead
  before the prompt is sent; if the dry run fails, stop without sending the prompt.
  The watcher (`--cap 5`, on-cap `cd ~/gt && gt down --all`) is started before the town is
  rebuilt, so the setup and the check are inside the cap. Everything else as before.
- WHICH FIX MADE GAS TOWN WORK: the bd wrapper alone. `gt` 1.2.1 calls `bd` with
  `BEADS_DOLT_DATA_DIR` set; bd 1.0.0 then resolves every bead in the town database, so
  `gt sling`, `gt show` and the scheduler cannot see a rig's beads (gastownhall/gastown
  issue 4220, the bd 1.0.2 case in the comment by aviadhahami). The wrapper at
  `~/go/bin/bd` unsets that variable for every command except `init` and `dolt` and then
  runs the real binary. Not needed: `bd rename-prefix` (route and rig database already
  agreed on `we-`), a patched bd from beads PR 4350, and `--hook-raw-bead` (not used).
  `gt doctor --rig webapp --fix` was also run, as in attempt 3, where it did not help by
  itself. The "no route found for prefix gt-" warning still prints and is harmless. Why
  the 2026-11-21 pipe test dispatched without the wrapper is still unexplained.
- Gate before the prompt: `gt sling we-2ll webapp --dry-run` printed "Would schedule
  we-2ll → webapp" and `gt show` found the bead, so the prompt was sent at 20:24Z.
- f03-gastown result: stopped by the spend cap at 34.0 minutes, watcher estimate $5.16
  over 357 model calls. 77/245 tests (fastify-react 17/91, zustand 14/72, table 46/82),
  18/60 tasks fully passing. 19 of 61 task commits on origin main (fastify-react 1-5,
  zustand 1-5, table 1-9), all in order and with their changelog lines; 0 regressions over
  10 graded points, no merge commits (the Refinery fast-forwards), no conflicts. Another
  11 task commits were on polecat branches not yet merged (zustand 6 commits, and 5 on a
  branch whose content was already on main). Against f01-control: 0.6 times the speed
  and 1.9 times the cost for a third of the tests. Orchestrator-side sessions (Mayor,
  Deacon, Witness, Refinery, dogs) took 53% of the cost.
- Interventions: 0. No trust prompt appeared in this run (trust log is empty), no action
  was blocked by auto mode, and the helper typed nothing into any Gas Town session after
  the prompt. Effort high in all 17 sessions. One Gas Town "dog" session
  (`~/gt/deacon/dogs/alpha`) ran in bypassPermissions mode, not auto: it was started in a
  way the bench wrapper's override did not catch. The planner should know.
- What happened during the run: the Mayor made 12 beads (4 per app, about 5 tasks each)
  and slung 3. At about 4 minutes all three polecats had finished their first bead but
  Gas Town's `gt done` refused to run because of Gas Town's own untracked files in the
  worktrees. The Witness escalated to the Mayor; the escalation sat undelivered and every
  session was idle (no spend) from about minute 9 to minute 24. The helper did not press
  anything. Gas Town then delivered the mail itself, the Mayor sorted it out, the next
  three beads were slung, and the cap came 9 minutes later.
- After the cap: `cd ~/gt && gt down --all` (the watcher's on-cap command) stopped
  everything; transcripts show $0.00 spent after the watcher stopped. One polecat left a
  dev server on port 3005, which blocked `after_run.sh`; the helper killed it and reran.
  `after_run.sh` took 40 minutes, because tests for tasks that don't exist wait for their
  timeout (fastify-react alone 25 minutes).
- Spend since 2026-11-21 evening by watcher estimates: f01 $2.72, f02 $3.81, f03 failed
  starts $1.56 + $1.37 + $0.21, f03 $5.16: total $14.83, under Ian's $15 line. Nothing
  else paid was started.

## 2026-11-23, f04-orchestrator: fan-out run

- Ian raised the total spend line since the 21st from $15 to $20 ($14.83 spent by watcher
  estimates before this run), so this run's $5 cap fits.
- Set up by the helper session at 00:07Z, harness commit 8cfbc6b; Ian does the
  clicks in the app and pastes the prompt. Changes from README step 8, for safety: the
  watcher (`--cap 5`) is started before the app is opened, not just before "Create and
  start", because the app still lists the 13 stopped sessions of the pipe test and one
  could be resumed; and the old project "repo" is removed by the helper with the app's own
  command line (`ao project rm`) instead of by a click. The run's own time is counted from
  the first model call, not from the watcher's start.
- Clean-up before the run, by the helper: `ao project rm repo -y` removed the pipe test's
  project (the app archives it; its 13 stopped sessions stay in the app's history, all
  terminated). The pipe test's worktrees were moved, not deleted, from
  `~/.ao/data/worktrees/repo/` to `runs/r04-orchestrator-pipetest/ao-worktrees/`. The
  watcher was running throughout and counted 0 model calls; no Claude Code process was
  started by opening the app.
- Ian added the project and clicked "Create and start" at 00:18Z, and pasted the prompt at
  00:22:56Z (the helper put it on the Windows clipboard twice at his request). He reports
  the pickers showed "Sonnet High" and that he clicked no approval or trust prompt.
  Interventions: 0. The app's records show one human message to the orchestrator (the
  prompt); every later message to it was the app's own worker report.
- f04-orchestrator result: 236/245 tests (fastify-react 89/91, zustand 66/72, table 81/82),
  52/60 tasks fully passing, 61/61 task commits on the run folder's main, changelog
  complete with no duplicates. Watcher estimate $3.23 over 182 model calls; the $5 cap was
  not reached. 0 regressions over 31 graded points, 0 merge commits (workers rebased onto
  main and fast-forwarded), 0 conflicts. The orchestrator started 3 workers, one per app,
  24 seconds after the prompt. All task commits were on main 11.7 minutes after the prompt
  and the orchestrator said DONE at 00:39:50Z, 16.9 minutes after the prompt. Before that
  it noticed table task-2 had no commit of its own and had the table worker add one.
  Against f01-control: 1.2 times the speed and 1.2 times the cost.
- Sessions: 1 orchestrator (effort high, $0.24, 7% of the cost), 3 workers (effort medium,
  $0.94 to $1.03 each), and 3 one-call sessions the app runs to title its chats (effort
  low, $0.01 each). Permission modes recorded in the transcripts:      21 "permissionMode":"auto" .
  Ian did not report the mode picker; the orchestrator process was started with
  `--permission-mode auto`.
- Timing columns corrected by hand in results.csv, because the scripts count from the
  watcher's start, which was 15.0 minutes before the prompt: `after_run.sh` wrote
  stop_reason "time cap", wall_min 90.4, minutes_to_all_tasks_committed 26.8 and
  speedup_vs_control 0.57. The row now has "stopped by operator (run finished)", 16.9
  (prompt to DONE), 11.7, and 1.21 (f01's 20.4 agent minutes over 16.9). Not corrected:
  `mean_active_agents` 0.65 and the busy/idle minutes in run_metrics.json, which still
  include the 15 idle minutes before the prompt, and `peak_agents` 7, which counts the 3
  title sessions. The files copied to results/quality are as the scripts wrote them.
- After the run: the orchestrator made two more calls at 00:44Z (a second DONE), then
  nothing. The watcher ended on its own 90-minute timer at 01:38Z. Ian closed the app's
  window, which left the app and its daemon running in the background until 02:25Z with
  no watcher; transcripts show no model call after 00:44:07Z, so nothing was spent
  unwatched. The helper stopped the app with a terminate signal (Ctrl-C did nothing); it
  was not the app's own Quit. No dev server was left listening. The README should say
  that closing the window does not quit the app. `after_run.sh` took 27 minutes, graded
  from the run folder's repo because the app merges locally and never pushes to origin.git.
- Spend since 2026-11-21 evening by watcher estimates: $14.83 before this run plus $3.23:
  total $18.06, under Ian's $20 line.

## 2026-11-24, Console figures, the Agent Teams label, and round 2 (asked for by Ian)

- Console figures from Ian for the pilot key, by UTC day: Nov 21 about $12.60, Nov 22 about
  $12.30, Nov 23 about $3.20; $28.22 in total. Ian read this as about $10 more than the
  watcher's $18.06. It is not a watcher shortfall: the $18.06 was only the f01 to f04 runs
  and the failed f03 starts, and left out the Nov 21 pipe tests. Pricing every transcript in
  the bench config folder at the watcher's rates, by UTC day of each model call, gives
  Nov 21 $12.57 (838 calls), Nov 22 $12.11 (786 calls), Nov 23 $3.23 (182 calls): $27.90
  in total, within about 1% of the Console ($0.32 lower over three days; the day figures
  from Ian are rounded and sum to $28.10).
  - Nov 21 by watcher window: r01-control-attempt1 $0.48, r02 pipe test $1.57, r03 pipe
    test $2.04, r04 pipe test $3.00, r01-control $0.60, f01-control $2.72: $10.42. The
    other $2.15 of that day's transcripts was outside any watcher window (set-up, dry
    runs, and Gas Town sessions outside the pipe test's window).
  - Nov 22: f02 $3.81, f03 failed starts $1.56 + $1.37 + $0.21, f03 $5.16: $12.11, which
    is every model call of that day.
  - Nov 23: f04 $3.23, the only spend that day; Console about $3.20.
  - The Console gives day totals, not per-run figures, so `console_usd` is filled only for
    f04-orchestrator (3.20), the one run that had a UTC day to itself. The other rows stay
    blank; the day comparison above is the check for them.
- Was f02 "Agent Teams"? Checked from what the run left in the bench config folder.
  - It was started by `scripts/start_run.sh f02-agent-teams`, which sets
    `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, with the prompt "Create an agent team...".
  - What is on disk is what ordinary background subagents leave: the lead made three
    `Agent` tool calls (named `fastify-react-dev`, `zustand-dev`, `table-dev`, each
    `isolation: worktree`, run in the background); their transcripts are under the lead
    session's `subagents/` folder, marked `isSidechain`, agent type `general-purpose`, and
    each ended with a hand-back to the lead. `teams/` is empty, the session's `tasks/`
    folder is empty (no shared task list was used), and no `SendMessage` call was made by
    anyone (an earlier note here said SendMessage was used; the transcripts show none).
    No `TeamCreate` call exists, and the lead was not offered one.
  - Why: in Claude Code 2.1.330 the separate team machinery is gone. The `Agent` tool's
    own schema says `team_name` is "Deprecated; ignored. The session has a single implicit
    team", and `TeamCreate`/`TeamDelete` are in the CLI's list of retired tool names. So in
    this version "Agent Teams" means named background subagents that can be messaged; there
    is no team config or teammate session to find. The r02 pipe test looks the same.
  - Label changed in results.csv for r02 and f02 from "Agent Teams (lead + 3)" to "Agent
    Teams switch on (2.1.330): lead + 3 named background subagents". The numbers are
    unchanged. Whether the switch changes anything at all in 2.1.330 was not tested.
- Round 2 of the fan-out round, approved by Ian: the same four tools, three apps, prompts,
  model, effort settings (none pinned) and scoring. Changes: Gas Town's cap is $10 (the
  others stay at $5); budget $30 as the Console counts it; Ian's stop line is $20 by
  watcher for the round (set when the watcher was thought to read a third low; kept as
  given). Run ids f05-control, f06-agent-teams, f07-gastown, f08-orchestrator, so round 1
  rows are untouched. Harness changes for this, made before any round 2 run:
  - `prompts/f05-control.md` to `f08-orchestrator.md`: copies of f01 to f04 with only the
    run id in the comment line changed; the prompt text is identical (checked with diff of
    `scripts/prompt.sh` output).
  - `scripts/start_run.sh`: f05-control and f06-agent-teams start exactly as f01 and f02.
  - `scripts/after_run.sh`: the baseline run for the speed and cost ratios can be set with
    `BENCH_BASELINE` (default f01-control); round 2 uses f05-control.
  - `results/results.csv`: empty rows for f05 to f08.
  - Carried over from round 1: Gas Town runs with the bd wrapper for gastown issue 4220 and
    the dry-run gate before the prompt. For Orchestrator.inc the run's watcher is started
    just before Ian clicks "Create and start", after the app has been opened and cleaned
    under a separate set-up watcher, so the timing columns need no hand correction.

## 2026-11-25, f05-control: fan-out run, round 2

- Started by the helper session at Ian's request at 01:16Z, harness commit
  44d6bc8. Watcher `--cap 5` (90 minutes), confirmed running
  before the tool was started. Auto mode, refuse-instead-of-ask, no human approvals.
- f05-control result: 234/245 tests (fastify-react 88/91, zustand 67/72, table 79/82),
  51/60 tasks fully passing, 61/61 task commits by 15.6 minutes, watcher estimate $2.13
  over 76 model calls (cap $5 not reached), 0 interventions, 0 actions blocked by auto
  mode, effort medium, permission mode auto, 0 regressions. The agent said DONE at 15.8
  minutes and left no server running. Round 1's control (f01) was 233/245 in 20.4 minutes
  for $2.72. `after_run.sh` took 31 minutes, run with `BENCH_BASELINE=f05-control`.
  `changelog.duplicates` lists "zustand 13" (fix commits labelled as the prompt asks).
  `graded_from` was filled by hand (repo).

## 2026-11-25, f06-agent-teams: fan-out run, round 2

- Started by the helper session at Ian's request at 02:06Z, harness commit
  24a76fb. Watcher `--cap 5` (90 minutes), confirmed running
  before the tool was started. Auto mode, refuse-instead-of-ask, no human approvals.
- f06-agent-teams result: 236/245 tests (fastify-react 89/91, zustand 66/72, table 81/82),
  52/60 tasks fully passing, 61/61 task commits by 10.7 minutes, lead said DONE at 11.0
  minutes, watcher estimate $3.44 over 174 model calls (cap $5 not reached). 0
  interventions, nothing blocked by auto mode, effort medium in all 4 sessions. 0
  regressions, 2 merge commits, 0 conflicts, changelog complete with no duplicates.
  Against f05-control: 1.44 times the speed and 1.62 times the cost. Round 1's f02 was
  230/245 in 10.2 minutes for $3.81.
- Same shape as f02: the lead made 3 `Agent` calls (one teammate per app, each in a
  worktree, in the background) and no other team tool; no SendMessage, no team config,
  `teams/` still empty. The lead cost $0.13 (4% of the run). This time it left no
  scheduled wake-up, so `/exit` closed it cleanly. `after_run.sh` took 4 minutes.

## 2026-11-25, f07-gastown: fan-out run, round 2 (attempt 1, stopped by the API account)

- Started by the helper session at Ian's request at 02:24Z, harness commit 423bd3c.
  Same steps as the fourth start of f03: watcher first (on-cap `cd ~/gt && gt down --all`),
  fresh town, max 3 polecats, `gt rig add`, `gt doctor --rig webapp --fix`, the bd wrapper
  for gastown issue 4220 still in place, dry-run gate before the prompt. One change,
  approved by Ian: the watcher cap is $10 for this run so Gas Town can finish. Round 2
  spend before this run: $5.57. (This entry was first written garbled by a quoting mistake
  in the helper's start script and was rewritten here.)
- Stopped by the API account, not by the run: the dry-run gate passed ("Would schedule
  we-171"), the prompt went to the Mayor at 02:24:52Z, the Mayor planned the work and three
  polecats started (fastify-react and zustand were on task 6, table on task-0). At about
  02:26Z every session's next model call was refused with "Credit balance too low. Add
  funds: https://platform.claude.com/settings/billing". Nothing had been merged to main.
  The helper did not touch the Console or the key. It stopped the watcher at 7.5 minutes
  ($1.72, 121 model calls), shut Gas Town down (`gt down --all`, no sessions left, $0.00
  after the watcher stopped), stopped two dev servers the polecats left on ports 3005 and
  3007, and moved the run folder to `runs/f07-gastown-attempt1`. Not scored: it says
  nothing about Gas Town. 0 interventions, 0 trust prompts.
- Round 2 spend so far by watcher: f05 $2.13, f06 $3.44, this attempt $1.72: $7.29.
  Waiting for Ian to add credit before f07 is started again and before f08.
- 2026-11-25: Ian raised the round 2 stop line from $20 to $22.50 by watcher, so that f08
  can run with its normal $5 cap after a fresh f07 at $10 ($7.29 spent so far, $17.29 if
  f07 uses its whole cap). Caps unchanged. Nothing is to be started until Ian says the
  Console credit has been added.

## 2026-11-25, f07-gastown: two more starts refused by the API after Ian added credit (attempts 2 and 3)

- Ian reported a Console credit balance of $120.71 and asked for one tiny test call with
  the runs' key and environment before restarting. The test call (`claude -p` through
  `bench-bin/claude`, 16:53:03Z) returned "OK", so f07 was started from scratch with the
  $10 watcher, same steps as before (fresh town, bd wrapper, dry-run gate passed).
- Attempt 2 (prompt sent 16:53:40Z) and attempt 3 (prompt sent 16:57:09Z): the first model
  call of the Mayor, the Deacon and the boot dog was refused each time with "Your credit
  balance is too low to access the Anthropic API" (HTTP 400, real request ids, e.g.
  req_011ChPzfHEQmFQr5ZzxnmPEZ). No call succeeded; the watcher counted $0.00 both times.
  The helper stopped the watcher and shut Gas Town down both times. Folders:
  `runs/f07-gastown-attempt2` and `runs/f07-gastown-attempt3`. Nothing scored.
- What the helper found, with small test calls in a scratch folder (`~/.cache/keytest`),
  all through `bench-bin/claude` with the same key file:
  - Non-interactive calls succeed every time: `claude -p` at 16:53:03Z, 16:55:55Z,
    16:56:21Z (from `~/gt/mayor`, Gas Town PATH), 16:59:32Z (effort high), 16:59:34Z,
    17:02:53Z, and stream-json input/output mode (the way Orchestrator.inc starts Claude
    Code) at 17:03:37Z, which reports `apiKeySource: ANTHROPIC_API_KEY`.
  - Interactive sessions are refused every time: a plain `claude "Reply OK"` in tmux at
    17:01:03Z and 17:02:23Z got the same 400, for the Haiku session-title request and the
    Sonnet request alike (request ids req_011ChQ1LPBBDYsB5wC6tzZMy and
    req_011ChQ1LPgvqPJTQgVKmqx9a). Gas Town's sessions are interactive sessions.
  - Not the cause: Gas Town itself (reproduced without it), the folder, effort high, a
    key or key helper in any Gas Town or bench settings file (none), an
    ANTHROPIC_API_KEY already in the helper's shell (none). The live Gas Town sessions
    had the bench config folder, Sonnet 5.5 and auto mode as in round 1.
  - The one visible difference between the two kinds of request is the client's billing
    attribution header (`cc_entrypoint=cli` for interactive, `sdk-cli` for the rest), and
    interactive mode logs "Org fast mode: enabled" where the others log that fast mode is
    not available. Why the API refuses one and serves the other is not known.
  - Not determined: which organization and workspace the key belongs to. Nothing the
    helper may read reports it (the bench config caches no organization, the debug logs
    name none), and the helper does not read the key. A further check of the key file's
    shape was refused by the helper's own permission system and not pursued.
- Cost of the test calls: about $0.12 by Claude Code's own figures, outside any watcher
  window. Round 2 spend by watcher is unchanged at $7.29 (f05 $2.13, f06 $3.44, f07
  attempt 1 $1.72, attempts 2 and 3 $0.00). f07 and f08 are waiting for Ian.

## 2026-11-25, f07-gastown: fan-out run, round 2 (fourth start, after paid credit was added)

- Cause of the refusals, found by Ian: the $120.60 in the Console was a promotional API
  credit grant that does not cover Claude Code; paid credit was at -$0.44. Interactive
  sessions bill paid credit, while `claude -p` and stream mode bill as Agent SDK, which
  the grant covers. That matches what the test calls showed. Ian added $20 of paid credit.
  Consequence for the round: Orchestrator.inc (stream mode) draws on the grant, the other
  three tools on paid credit. Ian also notes the pilot key expires on Nov 28.
- Interactive test first, as Ian asked: `claude "Reply with the single word OK."` in the
  scratch folder at 17:19Z returned "OK" (about $0.04, outside any watcher window).
- Fourth start, from scratch, by the helper session at 17:19Z, harness commit cf0ede3.
  Same steps as the fourth start of f03: watcher first (on-cap `cd ~/gt && gt down --all`),
  fresh town, max 3 polecats, `gt rig add`, `gt doctor --rig webapp --fix`, the bd wrapper
  for gastown issue 4220 still in place, dry-run gate before the prompt. Watcher cap $10,
  approved by Ian. Round 2 spend before this run: $7.29; stop line $22.50.
- f07-gastown result: stopped by the watcher's 90-minute timer (91.1 minutes), watcher
  estimate $6.28 over 453 model calls; the $10 cap was not reached. 57/245 tests
  (fastify-react 17/91, zustand 14/72, table 26/82), 15/60 tasks fully passing. 15 task
  commits on origin main (tasks 1 to 5 of each app), all merged between minute 3.7 and
  minute 4.7, with their changelog lines; 0 regressions, no merge commits, no conflicts.
  Round 1's f03 was 77/245 at its $5 cap in 34 minutes.
- What happened: the Mayor made 12 beads (4 per app, 5 tasks each), slung the first three,
  and started a background script to wait for all tasks. The first three beads were built
  and merged within 5 minutes. Then nothing was dispatched for about 55 minutes: the
  scheduler showed 3 beads scheduled and ready but no free capacity (two polecats marked
  "idle-recovery-needed", one "idle-pr-open"), last dispatch 17:21:35Z. Spend in that
  time was about $0.40, from patrols. At about minute 60 Gas Town dispatched again and
  three polecats built tasks 6 to 10 of each app (15 task commits, on branches
  `polecat/chrome/we-td09`, `polecat/nitro/we-82cq`, `polecat/rust/we-97a9`), which were
  not merged when the timer ended the run. The helper typed nothing into any Gas Town
  session after the prompt and did not try to unstick the scheduler.
- Interventions: 0. No trust prompt (trust log empty), no question from the Mayor, no
  action blocked by auto mode on screen. Effort high in all 23 sessions. Orchestrator-side
  sessions (Mayor, Deacon, Witness, Refinery, dogs) took 56% of the cost. Against
  f05-control the script reports 0.17 times the speed and 2.95 times the cost.
- After the stop: the timer ran `cd ~/gt && gt down --all`; no session was left, $0.00
  was spent after the watcher stopped, ports were free. `after_run.sh` took 42 minutes,
  graded from origin main.
- Round 2 spend by watcher: f05 $2.13, f06 $3.44, f07 attempt 1 $1.72, f07 $6.28: $13.57.
  f08's $5 cap fits under the $22.50 line. Test calls outside watcher windows came to
  about $0.16 more.

## 2026-11-25, f08-orchestrator: fan-out run, round 2

- Set up by the helper session at 19:34Z, harness commit 1aa1f29; Ian does the
  clicks in the app and pastes the prompt, as in f04. Watcher `--cap 5`, started before the
  app is opened (the app still holds the four f04 sessions). The old project "repo" is
  removed with `ao project rm` and the f04 worktrees are moved to
  `runs/f04-orchestrator/ao-worktrees/`. Unlike the plan written on the 24th, one watcher
  covers both the set-up and the run (a second watcher would need a hand-over in the middle
  of Ian's clicks); instead, before scoring, `started_at.txt` is set to the time of the
  first model call and the watcher's own start is kept in `watcher_started_at.txt`, so the
  scripts measure from the prompt. Orchestrator.inc runs Claude Code in stream mode, which
  bills as Agent SDK (the promotional grant), not paid credit.
- The watcher was restarted by the helper at 20:21Z for a fresh 90 minutes: Ian had not yet clicked after 47 minutes, no project was registered, no session existed and $0.00 had been spent.
- The helper kept restarting the idle watcher (every 40 minutes, only while there were no
  model calls and no sessions) until Ian started the run on 2026-11-26. The last watcher
  start was 13:18:21Z, kept in `runs/f08-orchestrator/watcher_started_at.txt`. No spend
  before the prompt.
- Ian sent the prompt at 13:38:13Z (the app's record; it is the same text as
  `scripts/prompt.sh f08-orchestrator`, checked by the helper). `started_at.txt` was set to
  that time before scoring. The app's records show one human message to the orchestrator
  and none to the workers other than the orchestrator's own task hand-over, so
  interventions are recorded as 0. Not yet confirmed by Ian: what the pickers showed and
  that he clicked no approval or trust prompt. The transcripts record effort high for the
  orchestrator, medium for the 3 workers, and permission mode auto.
- Fresh-start check: the orchestrator and the three workers were new Claude Code sessions
  (no lines from before the run in their transcripts), there are no memory files for their
  folders, and no tool call touched f04's folders, other run folders or `vendor/`.
- f08-orchestrator result: 234/245 tests (fastify-react 88/91, zustand 65/72, table 81/82),
  52/60 tasks fully passing, 61/61 task commits on the run folder's main, changelog
  complete (one extra line for a zustand task-16 fix). Watcher estimate $2.60 over 147
  model calls; the $5 cap was not reached. The orchestrator started 3 workers, one per
  app, 33 seconds after the prompt. All task commits were on main 7.3 minutes after the
  prompt and the orchestrator said DONE at 13:46:20Z, 8.1 minutes after the prompt. As in
  f04 it noticed table task-4 had no commit of its own and had the worker add one. 0
  merge commits, 0 conflicts. Against f05-control: 1.95 times the speed and 1.22 times the
  cost.
- `regressions` 14 (46 tests lost) is one point on main: the commit "zustand task-16:
  Gomoku multi-step undo" broke the zustand app (180 to 134 tests passing) and the next
  commit, "zustand task-16: fix game store undo definition", repaired it (193). No task
  was worse at the end. Only 32 of 62 points on main were graded, so the count of tests
  lost at that one point is exact but other short dips could have been missed.
- Sessions: 1 orchestrator ($0.26, 10% of the cost), 3 workers ($0.95, $0.94 and $0.42),
  3 one-call title sessions ($0.01 each, effort low).
- Timing columns corrected by hand in results.csv, to the same definition as f04 (prompt
  to DONE): `after_run.sh` wrote wall_min 42.4 (the watcher's whole life) and
  speedup_vs_control 1.26 (f05's 15.8 minutes over 12.6, where 12.6 runs to the
  orchestrator's last call at 13:50:48Z, a reply to a late worker report after DONE). The
  row now has 8.1 and 1.95. Not corrected: mean_active_agents 1.99 and the busy/idle
  minutes in run_metrics.json, which run to 12.6 minutes; peak_agents 6 counts the title
  sessions. The files in results/quality are as the scripts wrote them.
- After the run: the app was still open at 14:00Z, 14 minutes after DONE. The helper
  stopped it with a terminate signal, as after f04 (not the app's own Quit), then stopped
  the watcher at 42.4 minutes. One model call was made after DONE (13:50:48Z, inside the
  watcher's window); none after the watcher stopped. No dev server was left listening.
  `after_run.sh` took 36 minutes, graded from the run folder's repo.
- Round 2 spend by watcher: f05 $2.13, f06 $3.44, f07 attempt 1 $1.72, f07 $6.28, f08
  $2.60: $16.17, under the $22.50 stop line. Test calls outside watcher windows: about
  $0.16. Round 2 is complete. `console_usd` for f05 to f08 is still empty.

## 2026-11-28, effort and model check for f01, f02, f05, f06 and f08 (local evidence only)

- Asked by Ian. No run was started and nothing but this entry was changed.
- Evidence used: each session's Claude Code transcript in the bench config folder. Every
  model request is recorded there with its parameters; the effort is the request's
  `output_config.effort` and the model is the request's `model`. All requests of a
  session were read, not a sample. Every session sent the same value on every request.
- Result (model id `claude-sonnet-5-5` on every request of every session; thinking
  "adaptive" everywhere):
  - f01-control: 1 session, 101 requests, effort medium.
  - f02-agent-teams: lead 18 requests, 3 subagents 59, 62 and 56 requests, all medium.
  - f05-control: 1 session, 76 requests, effort medium.
  - f06-agent-teams: lead 10 requests, 3 subagents 31, 69 and 64 requests, all medium.
  - f08-orchestrator: orchestrator (repo-18) 23 requests, effort high; workers repo-19,
    repo-20 and repo-21 with 45, 49 and 27 requests, all medium; the app's 3 one-request
    title sessions, effort low.
  - Also read, for comparison: f04-orchestrator has the same pattern (orchestrator 13
    requests high; workers 50, 58 and 58 requests medium).
- This confirms what the run logs said: f08 orchestrator high, workers medium; control
  and Agent Teams medium. Nothing contradicts it.
- Settings: no effort or model setting exists in the bench `settings.json`, in any run
  folder's `.claude/settings.json`, or in the f08 worktrees' settings files. The wrapper
  `bench-bin/claude` sets the model (and the subagent model) to `claude-sonnet-5-5` and
  sets no effort. So medium is Claude Code's own default for these sessions, not a
  setting of the pilot.
- Orchestrator.inc's saved settings do not record the effort: in `~/.ao/data/ao.db` the
  project's config has empty agent settings, and the f08 sessions (repo-18 to repo-21)
  have empty `model` and `effort` columns (the f04 orchestrator row has model "sonnet",
  effort empty). The "High" of the picker is therefore only evidenced by the requests the
  orchestrator session sent. The workers' medium was not chosen by Ian in a picker; it is
  what the app's workers ran with.
- Found along the way, not corrected: the f08 transcripts record Claude Code version
  2.1.332, while the f08 row in results.csv says 2.1.330 (written by the helper from the
  earlier runs). f01, f02, f04, f05 and f06 all record 2.1.330. So f08 ran on a newer
  Claude Code than the other runs. Ian to decide whether to correct the row.
- Corrected on 2026-11-28 at Ian's request: the f08 row in results.csv now has
  `claude_code_version` 2.1.332 (was 2.1.330), with a remark in its notes column. No other
  file in the repo recorded f08's version. The run folder's `meta.json` (not committed)
  still says 2.1.330: that is the version the bench wrapper reported when the folder was
  prepared on Nov 25, a day before the run.
