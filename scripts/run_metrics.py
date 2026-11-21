"""Concurrency and coordination cost for one finished run, from the agents' transcripts.
Free: no model calls. Measures 1 and 2 in docs/measures.md.

Every Claude Code session a tool starts (lead, teammates, subagents, Gas Town roles,
Orchestrator.inc workers) writes a transcript under the bench config folder. This reads the
ones active during the run and reports:

  1. Concurrency: how many agents were working at each moment, peak and mean, busy versus
     idle agent-minutes, and speedup against a baseline run (normally the control).
  2. Coordination cost: spend split between orchestrating sessions and workers, and the cost
     of each hidden test that passes.

It also records the model and reasoning effort each session actually used.

Usage:
  python3 -I scripts/run_metrics.py <run-id> [--baseline r01-control] [--claude-dir DIR ...]
          [--roles roles.json] [--idle-gap 90] [--end ISO-TIME]

Writes runs/<run-id>/run_metrics.json and runs/<run-id>/concurrency.csv (one row a minute).

Roles. A session counts as an orchestrator when its working folder looks like one
(Gas Town's mayor, deacon, witness or refinery; a folder named orchestrator), or, failing that,
when it is the session that started first. Subagents and everything else count as workers.
Check the printed table; if a role is wrong, write {"<transcript file stem>": "orchestrator"
or "worker"} to a JSON file and pass it with --roles.
"""
import argparse
import bisect
import json
import os
import pathlib
import re
import sys
from datetime import datetime, timedelta, timezone

# Run with python3 -I, so this folder is not on the path by default: add it to reuse the
# watcher's prices, so this report and the cap agree.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cost_watch import rate_for  # noqa: E402

ORCH_CWD = re.compile(r"/(mayor|deacon|witness|refinery|orchestrator)(/|$)", re.I)
WORKER_CWD = re.compile(r"/(polecats?|worktrees?|crew)(/|$)", re.I)


def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def read_run_window(run_dir, end_arg):
    """Start from the watcher's started_at.txt (or tool_started_at.txt); end from --end,
    else start + the watcher's elapsed minutes, else open-ended."""
    start = None
    for name in ("started_at.txt", "tool_started_at.txt"):
        p = run_dir / name
        if p.exists():
            start = parse_ts(p.read_text().strip())
            break
    if start is None:
        sys.exit(f"{run_dir}: no started_at.txt; was the cost watcher run for it?")
    if end_arg:
        return start, parse_ts(end_arg)
    summary = run_dir / "cost_summary.json"
    if summary.exists():
        mins = json.loads(summary.read_text()).get("elapsed_min")
        if mins is not None:
            return start, start + timedelta(minutes=float(mins) + 1)
    return start, None


def load_sessions(dirs, start, end):
    """One entry per transcript file with events inside [start, end]."""
    sessions = {}
    for d in dirs:
        root = pathlib.Path(d).expanduser() / "projects"
        if not root.exists():
            continue
        for f in root.rglob("*.jsonl"):
            if f.stat().st_mtime < start.timestamp():
                continue
            events = []
            info = {"cwd": None, "models": set(), "efforts": set(), "sidechain": "/subagents/" in str(f)}
            with f.open(errors="ignore") as fh:
                for line in fh:
                    try:
                        d_ = json.loads(line)
                    except ValueError:
                        continue
                    ts = d_.get("timestamp")
                    if not ts or d_.get("type") not in ("assistant", "user"):
                        continue
                    t = parse_ts(ts)
                    if t < start or (end and t > end):
                        continue
                    info["cwd"] = info["cwd"] or d_.get("cwd")
                    info["sidechain"] = info["sidechain"] or bool(d_.get("isSidechain"))
                    msg = d_.get("message") or {}
                    content = msg.get("content") if isinstance(msg.get("content"), list) else []
                    calls_tool = any(isinstance(c, dict) and c.get("type") == "tool_use" for c in content)
                    if d_["type"] == "assistant":
                        if msg.get("model"):
                            info["models"].add(msg["model"])
                        if d_.get("effort"):
                            info["efforts"].add(str(d_["effort"]))
                    usage = msg.get("usage") if d_["type"] == "assistant" else None
                    key = (msg.get("id"), d_.get("requestId")) if usage else None
                    events.append((t, d_["type"], calls_tool, msg.get("model"), usage, key))
            if events:
                events.sort(key=lambda e: e[0])
                sessions[str(f)] = {"file": f, "events": events, **info}
    return sessions


def busy_intervals(events, idle_gap):
    """Time between two events counts as working when it is short, or when the agent is
    waiting on its own tool call (a long test run is work, not idle)."""
    spans = []
    for (t0, kind, calls_tool, *_), (t1, *_) in zip(events, events[1:]):
        gap = (t1 - t0).total_seconds()
        if gap <= idle_gap or (kind == "assistant" and calls_tool):
            if spans and spans[-1][1] >= t0:
                spans[-1][1] = max(spans[-1][1], t1)
            else:
                spans.append([t0, t1])
    return spans


def session_cost(events, seen):
    """List-price cost of a session's model calls; a streamed reply repeats its usage on several
    lines, so each (message id, request id) counts once, across all sessions."""
    cost = 0.0
    for _, _, _, model, u, key in events:
        if not u or key in seen:
            continue
        seen.add(key)
        _, r = rate_for(model)
        cc = u.get("cache_creation") or {}
        w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
        w5m = cc.get("ephemeral_5m_input_tokens")
        if w5m is None:
            w5m = max((u.get("cache_creation_input_tokens") or 0) - w1h, 0)
        cost += ((u.get("input_tokens") or 0) * r["inp"] + (u.get("output_tokens") or 0) * r["out"]
                 + (u.get("cache_read_input_tokens") or 0) * r["read"] + w5m * r["w5m"] + w1h * r["w1h"]) / 1e6
    return cost


def assign_roles(sessions, overrides):
    first = min(sessions, key=lambda k: sessions[k]["events"][0][0]) if sessions else None
    for k, s in sessions.items():
        stem, cwd = s["file"].stem, s["cwd"] or ""
        if stem in overrides:
            s["role"], s["role_from"] = overrides[stem], "--roles"
        elif s["sidechain"]:
            s["role"], s["role_from"] = "worker", "subagent"
        elif ORCH_CWD.search(cwd):
            s["role"], s["role_from"] = "orchestrator", "folder"
        elif WORKER_CWD.search(cwd):
            s["role"], s["role_from"] = "worker", "folder"
        elif k == first:
            s["role"], s["role_from"] = "orchestrator", "started first"
        else:
            s["role"], s["role_from"] = "worker", "default"


def tests_passed(run_dir):
    for name, path in (("fanout", "fanout_score.json"), ("single", "grade/score.json")):
        p = run_dir / path
        if p.exists():
            d = json.loads(p.read_text())
            return d.get("tests_passed"), d.get("tests_total")
    return None, None


def main():
    root = pathlib.Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser()
    ap.add_argument("run_id")
    ap.add_argument("--baseline", help="run id to compute speedup against, e.g. r01-control")
    ap.add_argument("--claude-dir", action="append")
    ap.add_argument("--roles", help="JSON file: {transcript stem: orchestrator|worker}")
    ap.add_argument("--idle-gap", type=float, default=90.0, help="seconds without activity that count as idle")
    ap.add_argument("--end", help="run end time (ISO), if cost_summary.json is missing")
    a = ap.parse_args()
    runs = pathlib.Path(os.environ.get("BENCH_RUNS", root / "runs"))
    run_dir = (runs / a.run_id).resolve()
    dirs = a.claude_dir or [os.environ.get("CLAUDE_CONFIG_DIR") or "~/.config/dashboards-eval/claude"]
    start, end = read_run_window(run_dir, a.end)
    sessions = load_sessions(dirs, start, end)
    if not sessions:
        sys.exit("No transcripts with activity in the run's time window. Check --claude-dir and the start time.")
    assign_roles(sessions, json.loads(pathlib.Path(a.roles).read_text()) if a.roles else {})

    seen, rows = set(), []
    for k, s in sorted(sessions.items(), key=lambda kv: kv[1]["events"][0][0]):
        s["spans"] = busy_intervals(s["events"], a.idle_gap)
        s["cost"] = session_cost(s["events"], seen)
        first, last = s["events"][0][0], s["events"][-1][0]
        busy = sum((e - b).total_seconds() for b, e in s["spans"]) / 60
        rows.append({"session": s["file"].stem, "role": s["role"], "role_from": s["role_from"],
                     "cwd": s["cwd"], "start_min": round((first - start).total_seconds() / 60, 1),
                     "end_min": round((last - start).total_seconds() / 60, 1), "busy_min": round(busy, 1),
                     "idle_min": round((last - first).total_seconds() / 60 - busy, 1),
                     "model_calls": sum(1 for e in s["events"] if e[4]), "cost_usd": round(s["cost"], 4),
                     "models": sorted(s["models"]), "efforts": sorted(s["efforts"])})

    # Concurrency: sweep over every busy span, one count per second, summarised by minute.
    last_event = max(s["events"][-1][0] for s in sessions.values())
    wall_s = max(int((last_event - start).total_seconds()), 1)
    delta = [0] * (wall_s + 2)
    for s in sessions.values():
        for b, e in s["spans"]:
            i, j = max(int((b - start).total_seconds()), 0), min(int((e - start).total_seconds()), wall_s)
            if j > i:
                delta[i] += 1
                delta[j] -= 1
    active, cur = [], 0
    for x in delta[:wall_s]:
        cur += x
        active.append(cur)
    minutes = [active[m:m + 60] for m in range(0, wall_s, 60)]
    with (run_dir / "concurrency.csv").open("w") as f:
        f.write("minute,mean_active_agents,max_active_agents\n")
        for m, sec in enumerate(minutes):
            f.write(f"{m},{sum(sec) / len(sec):.2f},{max(sec)}\n")
    busy_agent_min = sum(active) / 60
    wall_min = wall_s / 60
    peak = max(active) if active else 0
    working = [x for x in active if x > 0]

    by_role = {}
    for r in rows:
        b = by_role.setdefault(r["role"], {"sessions": 0, "cost_usd": 0.0, "busy_min": 0.0, "model_calls": 0})
        b["sessions"] += 1
        b["cost_usd"] = round(b["cost_usd"] + r["cost_usd"], 4)
        b["busy_min"] = round(b["busy_min"] + r["busy_min"], 1)
        b["model_calls"] += r["model_calls"]
    total_cost = sum(r["cost_usd"] for r in rows)
    passed, total = tests_passed(run_dir)
    out = {
        "run_id": a.run_id, "start": start.isoformat(), "idle_gap_s": a.idle_gap,
        "wall_min": round(wall_min, 1), "sessions": len(rows),
        "concurrency": {
            "peak_active_agents": peak,
            "mean_active_agents": round(busy_agent_min / wall_min, 2),
            "mean_active_while_any_working": round(sum(working) / len(working), 2) if working else 0,
            "minutes_with_2plus_active": round(sum(1 for x in active if x >= 2) / 60, 1),
            "busy_agent_min": round(busy_agent_min, 1),
            "idle_agent_min": round(sum(r["idle_min"] for r in rows), 1),
            # 1.0 = every agent that was ever active at once stayed busy for the whole run.
            "parallel_efficiency": round(busy_agent_min / (wall_min * peak), 2) if peak else None,
        },
        "cost": {
            "total_usd": round(total_cost, 4), "by_role": by_role,
            "orchestrator_share": round(by_role.get("orchestrator", {}).get("cost_usd", 0) / total_cost, 3) if total_cost else None,
            "tests_passed": passed, "tests_total": total,
            "usd_per_passing_test": round(total_cost / passed, 4) if passed else None,
        },
        "sessions_detail": rows,
    }
    if a.baseline:
        bp = runs / a.baseline / "run_metrics.json"
        if bp.exists():
            base = json.loads(bp.read_text())
            out["vs_baseline"] = {
                "baseline": a.baseline,
                "speedup_wall": round(base["wall_min"] / wall_min, 2),
                "cost_ratio": round(total_cost / base["cost"]["total_usd"], 2) if base["cost"]["total_usd"] else None,
            }
        else:
            out["vs_baseline"] = {"baseline": a.baseline, "error": f"run python3 -I scripts/run_metrics.py {a.baseline} first"}
    (run_dir / "run_metrics.json").write_text(json.dumps(out, indent=1, default=str))

    print(f"{'session':<38} {'role':<12} {'from':<13} {'start':>6} {'busy':>6} {'idle':>6} {'calls':>6} {'cost':>7}  effort")
    for r in rows:
        print(f"{r['session'][:38]:<38} {r['role']:<12} {r['role_from']:<13} {r['start_min']:>6} {r['busy_min']:>6} "
              f"{r['idle_min']:>6} {r['model_calls']:>6} {r['cost_usd']:>7.2f}  {','.join(r['efforts']) or '-'}")
    c, k = out["concurrency"], out["cost"]
    print(f"\n{a.run_id}: {out['wall_min']} min wall, {out['sessions']} sessions, peak {c['peak_active_agents']} at once, "
          f"mean {c['mean_active_agents']} ({c['mean_active_while_any_working']} while any worked), "
          f"efficiency {c['parallel_efficiency']}; ${k['total_usd']:.2f}, orchestrator share {k['orchestrator_share']}, "
          f"${k['usd_per_passing_test']} per passing test" + (
              f"; {out['vs_baseline'].get('speedup_wall')}x speed, {out['vs_baseline'].get('cost_ratio')}x cost vs {a.baseline}"
              if a.baseline else ""))


if __name__ == "__main__":
    main()
