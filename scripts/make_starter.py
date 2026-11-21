"""Write the starter package.json (no test tooling) and TASKS.md for a Web-Bench project.
Usage: python3 -I make_starter.py <project-dir> <out-dir>"""
import json, sys, pathlib
proj, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
pkg = json.loads((proj / "package.json").read_text())
pkg.pop("eval", None)
pkg["name"] = "web-app"
pkg["scripts"] = {k: v for k, v in pkg.get("scripts", {}).items() if k in ("start", "build", "dev")}
dev = pkg.get("devDependencies", {})
for k in ("@web-bench/test-util", "@playwright/test"):
    dev.pop(k, None)
(out / "package.json").write_text(json.dumps(pkg, indent=2) + "\n")
lines = ["# Specification", "",
         "Build this app by completing all 20 tasks below. Later tasks build on earlier ones.",
         "The app's source root is `src/` (entry `src/index.html`). `npm install`, then `npm start` serves it.", ""]
for raw in (proj / "tasks.jsonl").read_text().splitlines():
    if not raw.strip():
        continue
    t = json.loads(raw)
    lines += [f"## {t['id']} ({t.get('level', '')})", "", t["description"].strip(), ""]
(out / "TASKS.md").write_text("\n".join(lines))
print(f"wrote package.json and TASKS.md ({sum(1 for l in lines if l.startswith('## '))} tasks)")
