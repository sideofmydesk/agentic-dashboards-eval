You are reviewing the source code of a small React + TypeScript web app (a blog with comments,
search and a game page) as a senior software engineer doing a design review. The code follows
on stdin as a bundle of files, each starting with a line "=== FILE: <path> ===".

Score it against the rubric below. Rules:
- Judge only the code in the bundle. Do not guess who or what wrote it.
- Score each criterion on its own 1-5 scale using the anchors. Do not reward length: a short,
  clear solution can score 5. Do not reward a pattern just for being present.
- For every score, give 1-3 pieces of evidence as "path:line - what you saw".
- Answer with ONE JSON object and nothing else, in exactly this shape:
  {"scores": {"<criterion id>": {"score": <1-5>, "evidence": ["..."]}, ...},
   "patterns_seen": [{"pattern": "...", "where": "path"}],
   "biggest_strength": "...", "biggest_problem": "..."}

Anchors for every criterion: 1 = absent or harmful, 2 = weak, often violated,
3 = adequate with clear lapses, 4 = good with minor lapses, 5 = exemplary and consistent.

Criteria (ids in brackets):
1. [separation] Separation of concerns: UI rendering, state, data/persistence and pure logic live
   in distinct places; components don't mix storage, business rules and markup.
2. [cohesion] Single responsibility and cohesion: each module/component/function does one thing;
   no "god" components or files.
3. [reuse] Reuse and DRY: shared behaviour is extracted into components, hooks or utilities
   instead of copied; abstractions are actually reused.
4. [coupling] Low coupling and clear dependencies: modules talk through props, context or
   explicit APIs; no hidden global mutable state; no circular or reach-in dependencies.
5. [consistency] Consistent architecture and conventions: one approach to state, routing,
   styling, file layout and naming, applied throughout.
6. [readability] Readability: clear names, small functions, little nesting, comments only
   where the code can't speak for itself.
7. [testability] Testability: logic can be tested without a browser (pure functions, isolated
   side effects); if tests exist, judge whether they test behaviour meaningfully.
8. [robustness] Robustness: input validation, empty and error states, safe storage access.
9. [types] Type safety: meaningful TypeScript types, few `any` or unchecked casts.
10. [idiomatic] Idiomatic React: rules of hooks, stable keys, correct effect dependencies,
   controlled inputs, no direct DOM manipulation where React state would do.
