# dashboards-eval

Pilot for Side Of My Desk™ Research Edition 2: three Claude Code multi-agent tools
(Agent Teams, Gas Town, Orchestrator.inc) and plain Claude Code each build the same three
Web-Bench apps side by side (the fan-out round, runs f01 to f04: `fastify-react`, `zustand`
and `table`, 61 tasks, 245 hidden Playwright tests). docs/runbook.md has the steps.

Rules for any Claude Code session helping in this repo:
- Never read, print, copy or ask for the bench API key (`~/.config/dashboards-eval/api-key`).
  Ian creates it himself. Only `bench-bin/claude` reads it.
- Do not start a pilot run yourself. Runs spend money and are started by Ian in a bench
  terminal (`source scripts/bench-shell.sh`). You may help with setup, `scripts/setup.sh`,
  `scripts/prepare_run.sh`, `scripts/grade.sh`, `scripts/setup_quality.sh`, `scripts/quality.sh`,
  `scripts/task_times.py`, `scripts/fill_results.py`, `scripts/prepare_fanout.sh`, `scripts/after_run.sh`,
  `scripts/grade_fanout.sh`, `scripts/run_metrics.py`, `scripts/history_grade.py`, and filling `results/`.
  `scripts/judge.sh` also spends money: only Ian starts it.
- Never open, read or copy `vendor/web-bench/projects/fastify-react/src` or `.../test` (or any
  other project's `src` or `test`) into a run
  folder: that is the answer key. Only `scripts/grade.sh` uses the tests, after a run.
- Do not change a prompt, cap or script between runs of the pilot; if something has to
  change, write it in results/notes.md first.
- Commit `results/` and `docs/`, never `runs/` or `vendor/`.
