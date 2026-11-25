<!-- Orchestrator.inc, fan-out round 2. Paste into the project's main agent (orchestrator) chat. -->
Plan this as work for exactly 3 workers at a time, each in its own worktree. Don't open pull requests: when a worker's piece is done, merge its branch into main in this local repository, then start the next piece. Tell me when every task in all three apps is merged on main.
