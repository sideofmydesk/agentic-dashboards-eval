# Code quality: what we measure and why

The hidden tests say whether each app works. This page covers the rest: how fast each tool
built it, and how good the code underneath is. Everything here is free and runs locally,
except the optional design review (about $1 to $2 for all four runs).

## The framework: ISO/IEC 25010 maintainability

ISO/IEC 25010:2023 is the standard software-quality model. Its **maintainability**
characteristic has five sub-characteristics, and every number below is filed under one:

| Pillar | What it asks | What we measure | Tool |
|---|---|---|---|
| Analysability | How easy is it to understand? | cyclomatic and cognitive complexity per function, function length, statements, nesting, parameters, Sonar code smells per 1,000 lines | ESLint + `eslint-plugin-sonarjs` |
| Modularity | Is it split into independent parts? | modules, functions per module, exports per module, classes and methods per class, fan-in / fan-out, circular imports | dependency-cruiser, TypeScript parser |
| Reusability | Are parts reused rather than copied? | duplicated lines (%), modules used by 2+ others, custom hooks | jscpd, dependency-cruiser |
| Modifiability | Can it be changed safely? | duplication, coupling (mean fan-out), modules in import cycles | jscpd, dependency-cruiser |
| Testability | Can it be tested, and was it? | test files the agents wrote (unit / component / end-to-end), test cases, the coverage those tests reach | file scan, Vitest / Jest / c8 |

Speed sits outside the standard: `task_times.py` gives minutes to each task and a "tasks done
by minute 15 / 30 / 45 / 60 / 75 / 90" curve, which is fair to tools that work in parallel.

## Why these tools

**SonarQube is the tool most teams use** for exactly this. We use its rules without its
server: `eslint-plugin-sonarjs` is SonarSource's own package of the SonarJS rules that
SonarQube runs for JS/TS (cognitive complexity, duplicated strings, identical functions and
many more). That
gives the same rule set with no Docker, account or upload. The rest are the standard
open-source tools for their job: ESLint's built-in size and complexity rules, jscpd for
copy-paste, dependency-cruiser for the module graph.

All versions are pinned in `quality/package.json` and `quality/package-lock.json`, so every
run is measured by identical tools. Inline `eslint-disable` comments are ignored, so an agent
can't switch a rule off.

### Not used, and why

- **SonarQube Community Build** (free, self-hosted): gives the familiar A to E
  maintainability rating, but needs Docker and about 4 GB of memory on your laptop. Optional
  later; see "Decisions".
- **SonarQube Cloud** (free for private projects up to 50k lines, 5 members, main branch
  only): would mean uploading each run's code to Sonar's servers. Paid plans start at $34 a
  month.
- **Maintainability Index**: an old formula from lines, Halstead volume and complexity; widely
  criticised and not more informative than its inputs, which we report directly.

## Thresholds

We keep every raw value, so any cutoff can be applied later. The "over the limit" counts use:

| Measure | Limit | Source |
|---|---|---|
| Cyclomatic complexity | 10 | McCabe's original limit, NIST SP 500-235 |
| Cognitive complexity | 15 | SonarSource default (rule S3776) |
| Function length | 50 lines | common style-guide limit (our choice) |
| File length | 300 lines | common style-guide limit (our choice) |
| Parameters | 4 | common style-guide limit (our choice) |
| Nesting depth | 3 | SonarSource default for nested control flow (rule S134) |

Baseline: Web-Bench's own human-written reference solution scores `loc=905`, 99 functions,
mean cyclomatic 1.72 (max 15), mean cognitive 0.62 (max 13), 3% of functions over 50 lines,
8.8 Sonar smells per 1,000 lines, 0% duplication, no import cycles, no tests.
That is the `react` project, used for the calibration run. For `fastify-react`, the pilot's
project, the reference scores `loc=3389`, 264 functions, mean cyclomatic 2.22 (max 13), mean
cognitive 1.27 (max 19), 11.7% of functions over 50 lines, 11.8 Sonar smells per 1,000 lines,
13.4% duplication, no import cycles, no tests.
`check_grader.sh` measures it on your machine too.

## What tools can't measure: design and architecture

No tool reliably detects "good design", design patterns or architecture principles
(separation of concerns, SOLID, cohesion). The numbers above are symptoms of those, not the
thing itself. So the design gets a **blind review against a fixed rubric**
(`prompts/judge.md`): separation of concerns, cohesion, reuse, coupling, consistency,
readability, testability, robustness, type safety and idiomatic React, each 1 to 5 with
written anchors, and every score must cite file and line evidence. The reviewer also lists
the design patterns it sees (Context provider, custom hooks, reducer and so on), but patterns
are described, not scored, because more patterns isn't better.

How it's kept honest (`scripts/judge.sh`):

- **Blind:** each run's code is relabelled with a random letter and tool names are removed;
  the key is joined only at the end.
- **No side-by-side comparison:** each run is scored alone against the anchors, which avoids
  the position bias of pairwise judging.
- **Repeated:** 3 reviews per run; we report the median and the spread. A spread of 2 or
  more on a criterion means the reviewer was unsure.
- **Known limits:** in Zheng et al. (2023), a strong LLM judge agreed with human experts over
  80% of the time, about as often as experts agree with each other, but showed position,
  verbosity and self-preference biases. Every run was written
  by Sonnet 5.5 and the judge is Sonnet 5.5, so self-preference applies to all runs alike, but
  the absolute scores may be generous. Optionally, Ian scores the same rubric on the same
  blinded bundles before opening the key, and the article reports where the two differ.

## Caveats

- Lines of code are not quality. More code is neither better nor worse; per-function and
  per-1,000-line figures are what compare fairly.
- Run-to-run variation is real. One run per tool (the pilot) shows direction, not proof.
- The agents' own tests are run once with coverage. A failing run still reports coverage.
  End-to-end tests they write are counted but not run (they need a browser and server).
- Task times are when the agent committed the task, not when the hidden tests agreed;
  `grade.sh` says which tasks really pass.

## Sources

- ISO/IEC 25010:2023 maintainability sub-characteristics, as summarised by SonarSource:
  https://www.sonarsource.com/resources/library/iso-iec-25010-explained/
- SonarQube JS/TS analysis (Community Build):
  https://docs.sonarsource.com/sonarqube-community-build/analyzing-source-code/languages/javascript-typescript-css
- SonarQube Cloud plans: https://docs.sonarsource.com/sonarqube-cloud/administering-sonarcloud/managing-subscription/subscription-plans
  and https://www.sonarsource.com/products/sonarqube/cloud/pricing/
- eslint-plugin-sonarjs: https://npmjs.com/package/eslint-plugin-sonarjs
- jscpd: https://npmjs.com/package/jscpd
- McCabe, T. and Watson, A., Structured Testing (NIST SP 500-235, 1996)
- Zheng et al., Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena (2023):
  https://arxiv.org/abs/2306.05685
