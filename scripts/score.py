"""Turn a Playwright JSON report into Web-Bench pilot scores.
Usage: python3 -I score.py <results.json> <project-test-dir>"""
import json, re, sys, pathlib
res_path, test_dir = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
# Count expected tests per task file from the source, so a crash still scores as failures.
expected = {}
for f in test_dir.glob("task-*.spec.js"):
    n = int(re.search(r"task-(\d+)", f.name).group(1))
    expected[n] = len(re.findall(r"^\s*test\(", f.read_text(), flags=re.M))
passed = {k: 0 for k in expected}
try:
    rep = json.loads(res_path.read_text() or "{}")
except json.JSONDecodeError:
    rep = {}
def walk(suite, file=None):
    file = suite.get("file") or file
    for s in suite.get("specs", []):
        m = re.search(r"task-(\d+)", s.get("file") or file or "")
        if m and s.get("ok") and all(t.get("status") in ("expected", "flaky") for t in s.get("tests", [])):
            passed[int(m.group(1))] = passed.get(int(m.group(1)), 0) + 1
    for child in suite.get("suites", []):
        walk(child, file)
for s in rep.get("suites", []):
    walk(s)
tasks = sorted(expected)
full = [t for t in tasks if expected[t] and passed.get(t, 0) >= expected[t]]
streak = 0
for t in tasks:
    if t in full:
        streak += 1
    else:
        break
out = {
    "tests_passed": sum(passed.values()), "tests_total": sum(expected.values()),
    "tasks_fully_passing": len(full), "tasks_total": len(tasks),
    "tasks_passing_in_order_from_task_1": streak,  # closest to the Web-Bench paper's metric
    "per_task": {f"task-{t}": f"{passed.get(t, 0)}/{expected[t]}" for t in tasks},
}
print(json.dumps(out, indent=2))
