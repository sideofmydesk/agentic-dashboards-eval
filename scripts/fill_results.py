"""Copy a run's measured numbers into its row of results/results.csv. Free.
Reads runs/<id>/{cost_summary.json, grade/score.json, task_times.json, quality/quality.json} and
runs/judge/judge_scores.json, whichever exist. Fan-out runs also read fanout_score.json, each
app-<app>/quality/quality.json (code-size-weighted), run_metrics.json and history.json. Leaves hand-filled columns (versions, console_usd,
interventions, notes) alone. Usage: python3 -I scripts/fill_results.py <run-id>
"""
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.environ.get("BENCH_RUNS", os.path.join(ROOT, "runs"))
CSV = os.path.join(ROOT, "results", "results.csv")


def load(*parts):
    try:
        with open(os.path.join(RUNS, *parts)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def measured(run_id):
    cost = load(run_id, "cost_summary.json")
    score = load(run_id, "fanout_score.json") or load(run_id, "grade", "score.json")
    times, q = load(run_id, "task_times.json"), load(run_id, "quality", "quality.json").get("headline", {})
    if not q and score.get("apps"):
        q = combined_quality(run_id, score["apps"])
    metrics, hist = load(run_id, "run_metrics.json"), load(run_id, "history.json")
    judge = load("judge", "judge_scores.json").get("runs", {}).get(run_id, {})
    done = times.get("minutes_to_task", {})
    v = {
        "stop_reason": cost.get("stop_reason"), "wall_min": cost.get("elapsed_min"),
        "cost_watch_usd": cost.get("cost_usd_estimate"), "model_calls": cost.get("model_calls"),
        "tests_passed": score.get("tests_passed"), "tests_total": score.get("tests_total"),
        "tasks_fully_passing": score.get("tasks_fully_passing"),
        "tasks_in_order_from_1": score.get("tasks_passing_in_order_from_task_1"),
        "minutes_to_all_tasks_committed": max(done.values()) if done and not times.get("tasks_missing") else None,
        "tasks_done_by_60_min": (times.get("tasks_done_by_minute") or {}).get("60"),
        "judge_mean": judge.get("mean_of_medians"),
        "peak_agents": (metrics.get("concurrency") or {}).get("peak_active_agents"),
        "mean_active_agents": (metrics.get("concurrency") or {}).get("mean_active_agents"),
        "speedup_vs_control": (metrics.get("vs_baseline") or {}).get("speedup_wall"),
        "orchestrator_cost_share": (metrics.get("cost") or {}).get("orchestrator_share"),
        "usd_per_passing_test": (metrics.get("cost") or {}).get("usd_per_passing_test"),
        "regressions": (hist.get("regressions") or {}).get("events"),
        "merges_with_conflicts": (hist.get("merges") or {}).get("with_conflicts"),
        "changelog_missing": len((score.get("changelog") or {}).get("missing", [])) if score.get("changelog") else None,
    }
    for k in ("loc", "cc_mean", "cc_max", "cognitive_mean", "pct_fn_over_cognitive_15", "fn_lines_mean",
              "pct_fn_over_50_lines", "smells_per_kloc", "dup_pct", "modules_in_cycles", "mean_fan_out",
              "own_test_files", "own_test_cases", "coverage_lines_pct"):
        v[k] = q.get(k)
    return {k: x for k, x in v.items() if x is not None}


def combined_quality(run_id, apps):
    """One quality line for a fan-out run: lines of code summed, the rest weighted by each
    app's lines of code. Each app's own numbers stay in runs/<id>/app-<app>/quality/."""
    heads = [load(run_id, f"app-{a}", "quality", "quality.json").get("headline", {}) for a in apps]
    heads = [h for h in heads if h.get("loc")]
    if not heads:
        return {}
    loc = sum(h["loc"] for h in heads)
    out = {"loc": loc, "cc_max": max((h.get("cc_max") or 0) for h in heads)}
    for k in ("cc_mean", "cognitive_mean", "pct_fn_over_cognitive_15", "fn_lines_mean", "pct_fn_over_50_lines",
              "smells_per_kloc", "dup_pct", "mean_fan_out", "coverage_lines_pct"):
        vals = [(h[k], h["loc"]) for h in heads if h.get(k) is not None]
        if vals:
            out[k] = round(sum(v * w for v, w in vals) / sum(w for _, w in vals), 2)
    for k in ("modules_in_cycles", "own_test_files", "own_test_cases"):
        out[k] = sum((h.get(k) or 0) for h in heads)
    return out


def main():
    run_id = sys.argv[1]
    with open(CSV, newline="") as f:
        rows = list(csv.DictReader(f))
        fields = list(rows[0].keys()) if rows else []
    row = next((r for r in rows if r["run_id"] == run_id), None)
    if row is None:
        sys.exit(f"{run_id} is not a row in results/results.csv")
    new = measured(run_id)
    row.update({k: str(v) for k, v in new.items() if k in fields})
    with open(CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{run_id}: filled {', '.join(sorted(k for k in new if k in fields)) or 'nothing (no outputs yet)'}")


if __name__ == "__main__":
    main()
