"""Turn the raw tool outputs in runs/<id>/quality/raw into one quality.json.

Usage: python3 -I scripts/quality_summary.py <quality-dir> <own-test-status>
Grouped by the ISO/IEC 25010 maintainability sub-characteristics. Raw distributions are kept so
any cutoff can be applied later; THRESHOLDS below are the cutoffs used for the "over" counts.
"""
import json
import os
import re
import statistics
import sys
from collections import Counter

THRESHOLDS = {
    "cyclomatic": 10,     # McCabe's limit, NIST SP 500-235
    "cognitive": 15,      # SonarSource default (rule S3776)
    "function_lines": 50,
    "file_lines": 300,
    "params": 4,
    "nesting": 3,
}
METRIC_PATTERNS = {
    "complexity": ("cyclomatic", r"complexity of (\d+)"),
    "sonarjs/cognitive-complexity": ("cognitive", r"from (\d+) to"),
    "max-lines-per-function": ("function_lines", r"too many lines \((\d+)\)"),
    "max-statements": ("statements", r"too many statements \((\d+)\)"),
    "max-params": ("params", r"too many parameters \((\d+)\)"),
    "max-depth": ("nesting", r"nested too deeply \((\d+)\)"),
    "max-lines": ("file_lines", r"too many lines \((\d+)\)"),
}
E2E_RE = re.compile(r"""from\s+['"](@playwright/test|playwright|cypress|puppeteer)['"]|require\(['"](playwright|puppeteer|cypress)""")
COMPONENT_RE = re.compile(r"""['"]@testing-library/|['"]react-test-renderer['"]|['"]enzyme['"]""")
CASE_RE = re.compile(r"(?m)(?:^|[\s;(])(?:it|test)(?:\.(?:only|skip|concurrent|each\([^)]*\)))?\s*\(")


def load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def lines(path):
    try:
        with open(path) as f:
            return [x.strip() for x in f if x.strip()]
    except OSError:
        return []


def dist(values, limit=None, fill_zeros_to=None):
    v = list(values)
    if fill_zeros_to is not None and len(v) < fill_zeros_to:
        v += [0] * (fill_zeros_to - len(v))
    if not v:
        return {"n": 0}
    v.sort()
    d = {"n": len(v), "mean": round(statistics.mean(v), 2), "median": statistics.median(v),
         "p90": v[min(len(v) - 1, int(0.9 * len(v)))], "max": v[-1]}
    if limit is not None:
        over = sum(1 for x in v if x > limit)
        d.update({"limit": limit, "over": over, "pct_over": round(100 * over / len(v), 1)})
    return d


def eslint_metrics(raw):
    vals, nesting_by_file, fatal = {}, {}, 0
    for f in load(os.path.join(raw, "eslint_metrics.json"), []):
        for m in f.get("messages", []):
            if m.get("fatal"):
                fatal += 1
                continue
            spec = METRIC_PATTERNS.get(m.get("ruleId"))
            hit = spec and re.search(spec[1], m.get("message", ""))
            if not hit:
                continue
            n = int(hit.group(1))
            if spec[0] == "nesting":
                nesting_by_file[f["filePath"]] = max(nesting_by_file.get(f["filePath"], 0), n)
            else:
                vals.setdefault(spec[0], []).append(n)
    return vals, nesting_by_file, fatal


def smells(raw, kloc):
    rules = Counter()
    for f in load(os.path.join(raw, "eslint_smells.json"), []):
        for m in f.get("messages", []):
            if not m.get("fatal") and m.get("ruleId"):
                rules[m["ruleId"]] += 1
    total = sum(rules.values())
    return {"total": total, "per_kloc": round(total / kloc, 2) if kloc else None,
            "top_rules": dict(rules.most_common(8))}


def duplication(raw):
    rep = load(os.path.join(raw, "jscpd", "jscpd-report.json"), {})
    total = (rep.get("statistics") or rep.get("statistic") or {}).get("total", {})
    pct = total.get("percentage")
    return {"pct_lines": round(pct, 2) if isinstance(pct, (int, float)) else None, "duplicated_lines": total.get("duplicatedLines"),
            "clones": total.get("clones"), "min_tokens": 50}


def modules(raw):
    dc = load(os.path.join(raw, "depcruise.json"), {})
    mods = [m for m in dc.get("modules", []) if m.get("source", "").startswith("src/")
            and re.search(r"\.[cm]?[jt]sx?$", m["source"])]
    names = {m["source"] for m in mods}
    fan_out = {m["source"]: len({d["resolved"] for d in m.get("dependencies", []) if d.get("resolved") in names})
               for m in mods}
    fan_in = Counter(d["resolved"] for m in mods for d in m.get("dependencies", []) if d.get("resolved") in names)
    in_cycle = {m["source"] for m in mods if any(d.get("circular") for d in m.get("dependencies", []))}
    viol = (dc.get("summary") or {}).get("violations", [])
    return {"modules": len(mods), "fan_out": dist(fan_out.values()), "fan_in": dist([fan_in.get(n, 0) for n in names]),
            "shared_modules": sum(1 for n in names if fan_in.get(n, 0) >= 2),
            "modules_in_cycles": len(in_cycle),
            "orphans": sum(1 for v in viol if (v.get("rule") or {}).get("name") == "no-orphans")}


def structure(raw):
    files = (load(os.path.join(raw, "ast.json"), {}) or {}).get("files", [])
    classes = [c for f in files for c in f["classes"]]
    return {"functions_per_module": dist(f["functions"] for f in files),
            "exports_per_module": dist(f["exports"] for f in files),
            "classes": len(classes), "methods_per_class": dist(c["methods"] for c in classes),
            "components": sum(len(f["components"]) for f in files),
            "custom_hooks": sum(len(f["hooks"]) for f in files)}


def own_tests(qdir, raw, status):
    kinds, cases = Counter(), 0
    for rel in lines(os.path.join(raw, "test_files.txt")):
        try:
            text = open(os.path.join(qdir, "app", rel), errors="replace").read()
        except OSError:
            continue
        kinds["end_to_end" if E2E_RE.search(text) else "component" if COMPONENT_RE.search(text) else "unit"] += 1
        cases += len(CASE_RE.findall(text))
    cov = (load(os.path.join(raw, "coverage", "coverage-summary.json"), {}) or {}).get("total", {})
    method = (lines(os.path.join(raw, "coverage_method.txt")) or [None])[0]
    pct = lambda k: (cov.get(k) or {}).get("pct")
    return {"files": dict(kinds), "test_files": sum(kinds.values()), "test_cases": cases, "run": status,
            "coverage_method": method, "coverage_pct": {k: pct(k) for k in ("lines", "statements", "branches", "functions")}}


def main():
    qdir, status = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "none")
    raw = os.path.join(qdir, "raw")
    code_files = lines(os.path.join(raw, "code_files.txt"))
    vals, nesting, fatal = eslint_metrics(raw)
    n_fn = len(vals.get("cyclomatic", []))
    loc = sum(vals.get("file_lines", []))
    kloc = loc / 1000
    analys = {"functions": n_fn,
              "cyclomatic": dist(vals.get("cyclomatic", []), THRESHOLDS["cyclomatic"]),
              "cognitive": dist(vals.get("cognitive", []), THRESHOLDS["cognitive"], fill_zeros_to=n_fn),
              "function_lines": dist(vals.get("function_lines", []), THRESHOLDS["function_lines"], fill_zeros_to=n_fn),
              "statements": dist(vals.get("statements", []), fill_zeros_to=n_fn),
              "params": dist(vals.get("params", []), THRESHOLDS["params"], fill_zeros_to=n_fn),
              "max_nesting_per_file": dist(nesting.values(), THRESHOLDS["nesting"], fill_zeros_to=len(code_files)),
              "smells": smells(raw, kloc), "unparsable_files": fatal}
    mods, struct = modules(raw), structure(raw)
    dup = duplication(raw)
    tests = own_tests(qdir, raw, status)
    q = {
        "thresholds": THRESHOLDS,
        "size": {"code_files": len(code_files), "loc": loc, "file_lines": dist(vals.get("file_lines", []), THRESHOLDS["file_lines"])},
        "analysability": analys,
        "modularity": {**mods, **struct},
        "reusability": {"duplication": dup, "shared_modules": mods["shared_modules"], "custom_hooks": struct["custom_hooks"]},
        "modifiability": {"duplication_pct": dup["pct_lines"], "mean_fan_out": mods["fan_out"].get("mean"),
                          "modules_in_cycles": mods["modules_in_cycles"]},
        "testability": tests,
    }
    g = lambda d, k: d.get(k)
    q["headline"] = {
        "loc": loc, "functions": n_fn,
        "cc_mean": g(analys["cyclomatic"], "mean"), "cc_max": g(analys["cyclomatic"], "max"),
        "cognitive_mean": g(analys["cognitive"], "mean"), "cognitive_max": g(analys["cognitive"], "max"),
        "pct_fn_over_cognitive_15": g(analys["cognitive"], "pct_over"),
        "fn_lines_mean": g(analys["function_lines"], "mean"), "fn_lines_max": g(analys["function_lines"], "max"),
        "pct_fn_over_50_lines": g(analys["function_lines"], "pct_over"),
        "smells_per_kloc": analys["smells"]["per_kloc"], "dup_pct": dup["pct_lines"],
        "modules_in_cycles": mods["modules_in_cycles"], "mean_fan_out": mods["fan_out"].get("mean"),
        "own_test_files": tests["test_files"], "own_test_cases": tests["test_cases"],
        "own_tests_run": status, "coverage_lines_pct": tests["coverage_pct"]["lines"],
    }
    json.dump(q, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
