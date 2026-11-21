"""Write the starter package.json (no test tooling) and TASKS.md for a Web-Bench project.
Usage: python3 -I make_starter.py <project-dir> <out-dir>"""
import json, re, sys, pathlib
proj, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
pkg = json.loads((proj / "package.json").read_text())
pkg.pop("eval", None)
pkg["name"] = "web-app"
pkg["scripts"] = {k: v for k, v in pkg.get("scripts", {}).items() if k in ("start", "build", "dev", "db")}
for section in ("dependencies", "devDependencies"):
    for k in ("@web-bench/test-util", "@web-bench/shop-test-util", "@playwright/test"):
        pkg.get(section, {}).pop(k, None)
(out / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")


def load_tasks(proj):
    """Tasks as [{id, level, description}], from tasks.jsonl or tasks.yml (Web-Bench uses both)."""
    jl = proj / "tasks.jsonl"
    if jl.exists():
        return [json.loads(raw) for raw in jl.read_text().splitlines() if raw.strip()]
    # tasks.yml is a flat list: "- id: x", "  level: y", "  description: |" + an indented block.
    tasks, cur, block = [], None, None
    for line in (proj / "tasks.yml").read_text().splitlines():
        m = re.match(r"^- id:\s*(.+?)\s*$", line)
        if m:
            cur, block = {"id": m.group(1), "level": "", "description": ""}, None
            tasks.append(cur)
            continue
        if cur is None:
            continue
        if block is not None and (not line.strip() or line.startswith("    ")):
            block.append(line[4:] if line.startswith("    ") else "")
            cur["description"] = "\n".join(block)
            continue
        block = None
        m = re.match(r"^  (\w+):\s*(.*?)\s*$", line)
        if m and m.group(1) == "description":
            block = [] if m.group(2) in ("|", "|-", ">", "") else None
            if block is None:
                cur["description"] = m.group(2)
        elif m and m.group(1) == "level":
            cur["level"] = m.group(2)
    return tasks


tasks = load_tasks(proj)
lines = ["# Specification", "",
         f"Build this app by completing all {len(tasks)} tasks below. Later tasks build on earlier ones.",
         "The app's source root is `src/`. File paths in the tasks are relative to `src/`."]
if (proj / "scripts" / "init-db.js").exists():
    lines += ["`src/readme.md` describes the project structure.", "",
              "How to run it (`scripts/`, `vite.config.ts` and the npm scripts in `package.json` are fixed;",
              "the tests start the app with them, so do not change them):", "",
              "- `npm install`",
              "- `DB_HOST=src/test.sqlite npm run db` creates the SQLite database from `src/libs/setup.sql`.",
              "- `npm start` builds the client into `src/public` and serves the app on port 3005, reading",
              "  the database file named in the `DB_HOST` environment variable (`src/test.sqlite`)."]
elif "start" in pkg["scripts"]:
    lines += ["The entry is `src/index.html`. `npm install`, then `npm start` serves it."]
else:
    lines += ["The entry is `src/index.html`, a static page. `npm install`, then `npx serve src` serves it."]
lines += [""]
for t in tasks:
    lines += [f"## {t['id']} ({t.get('level', '')})", "", t["description"].strip(), ""]
(out / "TASKS.md").write_text("\n".join(lines))
print(f"wrote package.json and TASKS.md ({sum(1 for l in lines if l.startswith('## '))} tasks)")
