"""Make blinded review bundles for scripts/judge.sh. Free.
Usage: python3 -I judge_bundle.py <runs-dir> <judge-dir> <run-id>..."""
import json
import os
import random
import re
import string
import sys

# Words that could reveal which tool built the code. Replaced before the judge sees anything.
REDACT = re.compile(r"gas\s*town|gastown|polecat|mayor|refinery|witness|deacon|beads|orchestrator(\.inc)?|"
                    r"agent[\s-]*teams?|teammate|team lead|subagent|worktree|claude", re.I)
EXT = re.compile(r"\.(tsx?|jsx?|mjs|cjs|css|html)$")


def main():
    runs, jdir, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
    key_path = os.path.join(jdir, "key.json")
    key = json.load(open(key_path)) if os.path.exists(key_path) else {}
    have = set(key.values())
    free = [c for c in string.ascii_uppercase if c not in key]
    random.SystemRandom().shuffle(free)
    for run_id in ids:
        if run_id in have:
            continue
        app = os.path.join(runs, run_id, "quality", "app")
        if not os.path.isdir(os.path.join(app, "src")):
            sys.exit(f"{run_id}: run scripts/quality.sh {run_id} first")
        label = free.pop()
        parts = []
        for dirpath, dirs, files in os.walk(app):
            dirs[:] = sorted(d for d in dirs if d not in ("node_modules", "dist", "build", "coverage", ".git", ".claude"))
            for name in sorted(files):
                rel = os.path.relpath(os.path.join(dirpath, name), app)
                if EXT.search(name) and (rel.startswith("src/") or re.search(r"(test|spec)", rel)):
                    text = open(os.path.join(dirpath, name), errors="replace").read()
                    parts.append(f"=== FILE: {rel} ===\n{REDACT.sub('[redacted]', text)}")
        with open(os.path.join(jdir, f"bundle-{label}.txt"), "w") as f:
            f.write("\n\n".join(parts))
        key[label] = run_id
        print(f"bundle {label}: {len(parts)} files")
    json.dump(key, open(key_path, "w"), indent=1)


if __name__ == "__main__":
    main()
