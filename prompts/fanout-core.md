Build the three web apps described in TASKS.md in this repository: apps/fastify-react, apps/zustand and apps/table.

- Each app is its own project with its own package.json and its own spec in apps/<app>/TASKS.md, with about 20 tasks. Complete every task in all three specs.
- Inside one app, do the tasks in order: later tasks build on earlier ones, so keep everything earlier tasks required working. The three apps do not depend on each other and can be built at the same time.
- Follow the class names, ids, texts, sizes and file names in each spec exactly. Each app is graded afterwards by browser tests that you cannot see, checking those details.
- File paths in an app's spec are relative to that app's src/ folder. Do not change any app's scripts/, vite.config.ts or the npm scripts in its package.json: the tests start each app with them. Use only the dependencies you need from npm.
- When you run an app yourself, use the port TASKS.md gives that app, so the three apps never fight over a port. Stop any server you start when you are done with it.
- Stay inside this repository folder. Do not browse the web.
- Commit each task to the main branch as soon as it works, as its own commit whose message starts with the app and task number, for example `zustand task-3: add the search box` (a task named init is `table task-0:`). Fixes to an earlier task start the same way.
- CHANGELOG.md at the repository root is shared by all three apps. With every task commit, add one line at the end of it: `- <app> task-N: <what you did>`. Never remove or rewrite another line.
- When every task in all three apps is done and committed on main, say DONE and stop.
