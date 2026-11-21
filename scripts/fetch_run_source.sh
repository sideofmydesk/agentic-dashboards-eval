#!/usr/bin/env bash
# Copy a run's finished code (no node_modules, no .git) into a fresh folder.
# Shared by grade.sh and quality.sh so both judge exactly the same snapshot.
# Usage: scripts/fetch_run_source.sh <run-dir> <source> <dest-dir>
#   source = "repo"   the run's working folder (after its final commit)
#          | "origin" main branch of the run's bare origin.git (e.g. Gas Town after merges)
#          | a git URL (e.g. the private GitHub repo used by Orchestrator.inc; its main branch)
set -euo pipefail
RUN="$1"; SRC="$2"; DEST="$3"
rm -rf "$DEST"
case "$SRC" in
  repo)
    mkdir -p "$DEST"
    if [ -e "$RUN/repo/.git" ]; then
      # Tracked files plus untracked ones that are not git-ignored: build output (e.g. src/public),
      # databases and node_modules stay out, so quality.sh does not measure a minified bundle.
      (cd "$RUN/repo" && git ls-files -z -co --exclude-standard \
        | xargs -0 -r sh -c 'for f; do { [ -e "$f" ] || [ -L "$f" ]; } && printf "%s\0" "$f"; done' _ \
        | tar --null -T - -cf -) | tar -C "$DEST" -xf -
    else
      tar -C "$RUN/repo" --exclude=node_modules --exclude=.git -cf - . | tar -C "$DEST" -xf -
    fi ;;
  origin) git clone -q -b main "$RUN/origin.git" "$DEST" && rm -rf "$DEST/.git" ;;
  *)      git clone -q -b main "$SRC" "$DEST" && rm -rf "$DEST/.git" ;;
esac
