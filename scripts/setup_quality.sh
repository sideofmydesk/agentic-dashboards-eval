#!/usr/bin/env bash
# One-time install of the pinned, free code-quality tools into quality/node_modules
# (ESLint + SonarSource's sonarjs rules, typescript-eslint, jscpd, dependency-cruiser, c8).
# About 1-2 minutes and ~150 MB. No accounts, no Docker, nothing global.
set -euo pipefail
cd "$(dirname "$0")/../quality"
npm ci --no-audit --no-fund --loglevel=error
./node_modules/.bin/eslint --version && ./node_modules/.bin/jscpd --version && ./node_modules/.bin/depcruise --version
