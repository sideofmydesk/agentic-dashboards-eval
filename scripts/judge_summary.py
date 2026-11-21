"""Collect judge reviews: median score per criterion per run, then un-blind with key.json. Free.
Usage: python3 -I judge_summary.py <judge-dir>   -> <judge-dir>/judge_scores.json"""
import glob
import json
import os
import re
import statistics
import sys


def parse(path):
    try:
        outer = json.load(open(path))
        text = outer.get("result", "") if isinstance(outer, dict) else ""
        cost = outer.get("total_cost_usd") if isinstance(outer, dict) else None
        m = re.search(r"\{.*\}", text, re.S)
        return json.loads(m.group(0)), cost
    except (OSError, ValueError, AttributeError):
        return None, None


def main():
    jdir = sys.argv[1]
    key = json.load(open(os.path.join(jdir, "key.json")))
    out, total_cost = {}, 0.0
    for label, run_id in sorted(key.items()):
        per = {}
        reps = 0
        for path in sorted(glob.glob(os.path.join(jdir, f"review-{label}-*.json"))):
            review, cost = parse(path)
            total_cost += cost or 0
            if not review:
                continue
            reps += 1
            for crit, v in (review.get("scores") or {}).items():
                if isinstance(v, dict) and isinstance(v.get("score"), (int, float)):
                    per.setdefault(crit, []).append(v["score"])
        med = {c: statistics.median(s) for c, s in per.items()}
        spread = {c: max(s) - min(s) for c, s in per.items()}
        out[run_id] = {"label": label, "reviews": reps, "median": med, "spread": spread,
                       "mean_of_medians": round(statistics.mean(med.values()), 2) if med else None}
    result = {"runs": out, "judge_cost_usd": round(total_cost, 3),
              "note": "Same model family as the builders, so self-preference bias applies to all runs alike. "
                      "A spread of 2+ on a criterion means the judge was unsure: check it by hand."}
    json.dump(result, open(os.path.join(jdir, "judge_scores.json"), "w"), indent=1)
    for run_id, r in out.items():
        print(f"{run_id} ({r['label']}): {r['reviews']} reviews, mean {r['mean_of_medians']}, "
              + " ".join(f"{c}={v}" for c, v in sorted(r["median"].items())))
    print(f"judge cost: ${result['judge_cost_usd']}")


if __name__ == "__main__":
    main()
