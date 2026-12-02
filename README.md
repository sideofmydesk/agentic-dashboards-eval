# agentic-dashboards-eval

Test harness, prompts, scoring programs and per-run results for **Side Of My Desk™ Research, Edition 2:
"Do Multi-Agent Dashboards Make Claude Code Faster? Three Tools and One Plain Session on Three Web-Bench Apps"**
(Ian J Michel, Side Of My Desk™ LLC, 2 December 2026).

- Paper and summary: https://research.sideofmydesk.com/edition-2/
- DOI: 10.5281/zenodo.24632326

## What was tested

Three multi-agent tools for Claude Code, and plain Claude Code as the control, each built the same three
[Web-Bench](https://github.com/bytedance/web-bench) apps side by side in one repository (Web-Bench pinned at
commit `7b31ca2`, Apache-2.0):

| App | Stack | Hidden tests |
|---|---|---|
| `fastify-react` | Fastify + SQLite + React shop | 91 (ceiling 89, a spec flaw in one task) |
| `zustand` | React + Zustand blog | 72 |
| `table` | Plain DOM table | 82 |

That is 61 tasks and 245 Playwright browser tests the agents never see. Tasks build on each other inside an app
but not across apps, so the work splits cleanly three ways. Every task commit also adds a line to one shared
`CHANGELOG.md`, which is where parallel merges collide.

| Arm | Version | Effort |
|---|---|---|
| Plain Claude Code (control, no subagents) | Claude Code 2.1.330 | medium |
| Agent Teams (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) | Claude Code 2.1.330 | medium |
| Gas Town | gt 1.2.1, bd 1.0.0, Dolt 2.7.6 | high, every session |
| Orchestrator.inc | 0.15.3 (round 2 on Claude Code 2.1.332) | orchestrator high, workers medium |

In Claude Code 2.1.330 the Agent Teams switch started named background helpers, one per app, rather than a team
with a shared task list or messages between agents. We keep the name because that is the switch we turned on.

Every session used Claude Sonnet 5.5 in auto mode, with no person approving anything. Caps: $5 or 90 minutes
(Gas Town $10 in round 2). Two rounds: f01 to f04 (21 to 23 Nov 2026) and f05 to f08 (25 to 26 Nov 2026), on one
Windows computer under WSL Ubuntu.

## Results

| Round | Run | Tests (of 245) | Tasks (of 60 scored) | Minutes, prompt to done | Cost | Cost per passing test |
|---|---|---|---|---|---|---|
| 1 | `f01-control` | 233 | 50 | 20.4 | $2.72 | $0.0117 |
| 1 | `f02-agent-teams` | 230 | 48 | 10.2 | $3.81 | $0.0166 |
| 1 | `f03-gastown` | 77 | 18 | 34.0 (cap) | $5.16 | $0.0671 |
| 1 | `f04-orchestrator` | 236 | 52 | 16.9 | $3.23 | $0.0137 |
| 2 | `f05-control` | 234 | 51 | 15.8 | $2.13 | $0.0091 |
| 2 | `f06-agent-teams` | 236 | 52 | 11.0 | $3.44 | $0.0146 |
| 2 | `f07-gastown` | 57 | 15 | 91.1 (timer) | $6.28 | $0.1101 |
| 2 | `f08-orchestrator` | 234 | 52 | 8.1 | $2.60 | $0.0111 |

Minutes run from the prompt to the agent saying it was done, as in the paper; `wall_min` in `results/results.csv` also counts the time until the watcher was stopped. Costs price every model call at list rates; they match the Anthropic Console to within about 2%. Human
interventions: 0 in every run. Full data in `results/results.csv`; per-run notes in `results/notes.md`;
code-quality and coordination measures in `results/quality/`.

Read the paper's limits section before drawing conclusions: two runs per tool, one machine, effort not pinned
across tools, and one run on a newer Claude Code.

## Layout

```
README.md               this file
docs/runbook.md         step-by-step setup and run guide (the "README step N" in scripts and notes)
docs/measures.md        the coordination measures and the fan-out round
docs/code-quality.md    what each quality number means
prompts/                every run's prompt (fanout-core.md + f0N-*.md), and the judge rubric
scripts/                setup, run, watcher, grading and measurement programs
bench-bin/claude        wrapper: bench config folder, your own key file, Sonnet 5.5
quality/                pinned static-analysis tools and their configs
results/                results.csv, scorecard.md, interventions.md, notes.md, quality/
```

## Reproduce

`docs/runbook.md` walks through every step. In short:

1. Create your own Anthropic Console workspace and API key, with a spend limit. The key lives only in
   `~/.config/dashboards-eval/api-key` on your machine; only `bench-bin/claude` reads it.
2. In WSL Ubuntu (or Linux), install Node 22, Claude Code 2.1.330, Playwright 1.57.0 and, for those arms,
   Gas Town and Orchestrator.inc at the versions above.
3. `bash scripts/setup.sh` downloads Web-Bench at the pinned commit and checks the tools.
4. `bash scripts/check_grader.sh` grades the reference solution (free).
5. `bash scripts/prepare_fanout.sh <run>` makes a fresh starter repo; start the run as the runbook says for
   that tool, in a bench terminal (`source scripts/bench-shell.sh`) so `scripts/cost_watch.py` enforces the caps.
6. `bash scripts/after_run.sh <run>` does all the scoring, free: hidden tests per app, task times, code quality,
   coordination measures and grading along main's history.

Each run costs about $2 to $6 at Sonnet 5.5 list prices. `scripts/judge.sh` (a blind design review) also costs
money and was not run for the paper.

## Licence

The paper, figures, and results are licensed under CC BY 4.0. The code is licensed under the MIT License
(see [LICENSE](LICENSE)), so you are free to use and change it.

## How AI was used

Claude Code, Anthropic's AI coding tool, wrote most of this harness and the analysis under the author's
direction. The author made the design choices, did the steps in each tool's interface that needed a person, and
is responsible for the results. One of the tools tested, the control, the model every tool ran on, and the
assistant that helped all come from one company.

## Funding and competing interests

The runs cost about $45 by the Anthropic Console, paid partly from promotional API credit that Anthropic granted
to the author's account and partly from credit the author bought. Apart from that credit and the author's own
Anthropic subscription, the author has no financial tie to Anthropic, and none to the makers of Gas Town or
Orchestrator.inc. None of them had any part in this work.

Independent work by Side Of My Desk™ LLC; views are my own, not my employer's.

## Cite

```bibtex
@techreport{michel2026multiagentdashboards,
  author      = {Michel, Ian J},
  title       = {Do Multi-Agent Dashboards Make Claude Code Faster?
                 Three Tools and One Plain Session on Three Web-Bench Apps},
  institution = {Side Of My Desk™ LLC},
  number      = {Research Edition 2},
  year        = {2026},
  doi         = {10.5281/zenodo.24632326},
  url         = {https://research.sideofmydesk.com/edition-2/}
}
```

Questions and corrections: research@sideofmydesk.com
