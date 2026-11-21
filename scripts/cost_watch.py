"""Per-run spend and time cap for the pilot.

Reads the usage that every Claude Code session (lead, teammates, subagents, Gas Town
roles, Orchestrator.inc workers) writes to its transcript files, prices it at Sonnet 5.5
list rates, and stops the run at the cap.

Usage:
  python3 -I scripts/cost_watch.py --run-dir runs/r01-control [--cap 10] [--minutes 90]
          [--on-cap "command run at the cap"] [--no-kill]

Start it right BEFORE you start the tool, in its own bench terminal
(source scripts/bench-shell.sh first). It counts only sessions that use the bench config
folder (~/.config/dashboards-eval/claude), so your normal Claude Code is not counted or
stopped. At the cap it sends Ctrl-C to bench claude processes and runs --on-cap.
"""
import argparse, json, os, pathlib, signal, subprocess, sys, time
from datetime import datetime, timezone

# $ per million tokens. Sonnet 5.5 and Haiku 5.5 rates read from the Claude pricing page
# on 2026-11-20 (Edition 2 notes). 1-hour cache write assumed 2x input (standard multiplier).
PRICES = {
    "sonnet": dict(inp=2.00, out=10.00, read=0.10, w5m=2.50, w1h=4.00),
    "haiku":  dict(inp=0.10, out=0.50, read=0.01, w5m=0.125, w1h=0.20),
    "opus":   dict(inp=4.00, out=20.00, read=0.20, w5m=5.00, w1h=8.00),
}

def rate_for(model):
    m = (model or "").lower()
    for k in PRICES:
        if k in m:
            return k, PRICES[k]
    return "unknown(sonnet rates)", PRICES["sonnet"]

def scan(dirs, since_ts):
    seen = {}  # (message id, request id) -> (model, usage); last line wins (streaming repeats)
    for d in dirs:
        root = pathlib.Path(d).expanduser() / "projects"
        if not root.exists():
            continue
        for f in root.rglob("*.jsonl"):
            try:
                if f.stat().st_mtime < since_ts:
                    continue
                with f.open(errors="ignore") as fh:
                    for line in fh:
                        if '"usage"' not in line:
                            continue
                        try:
                            d_ = json.loads(line)
                        except Exception:
                            continue
                        ts = d_.get("timestamp")
                        if ts:
                            try:
                                if datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp() < since_ts:
                                    continue
                            except Exception:
                                pass
                        msg = d_.get("message") or {}
                        u = msg.get("usage")
                        if not isinstance(u, dict):
                            continue
                        key = (msg.get("id"), d_.get("requestId"))
                        seen[key] = (msg.get("model"), u)
            except OSError:
                continue
    tot = {"input": 0, "output": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}
    cost, models = 0.0, {}
    for model, u in seen.values():
        name, r = rate_for(model)
        cc = u.get("cache_creation") or {}
        w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
        w5m = cc.get("ephemeral_5m_input_tokens")
        if w5m is None:
            w5m = max((u.get("cache_creation_input_tokens") or 0) - w1h, 0)
        i, o, rd = u.get("input_tokens") or 0, u.get("output_tokens") or 0, u.get("cache_read_input_tokens") or 0
        c = (i * r["inp"] + o * r["out"] + rd * r["read"] + w5m * r["w5m"] + w1h * r["w1h"]) / 1e6
        cost += c
        models[name] = models.get(name, 0) + c
        for k, v in (("input", i), ("output", o), ("cache_read", rd), ("cache_write_5m", w5m), ("cache_write_1h", w1h)):
            tot[k] += v
    return cost, tot, models, len(seen)

def bench_pids(config_dir):
    """Processes started through bench-bin/claude: their environment names the bench config folder."""
    want = f"CLAUDE_CONFIG_DIR={config_dir}".encode()
    pids, ancestors, p = [], set(), os.getpid()
    while p > 1:  # never signal this watcher's own parents (e.g. the shell that started it)
        ancestors.add(p)
        try:
            p = int((pathlib.Path("/proc") / str(p) / "stat").read_text().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            break
    for d in pathlib.Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) == os.getpid():
            continue
        try:
            env = (d / "environ").read_bytes().split(b"\0")
            cmd = (d / "cmdline").read_bytes()
        except OSError:
            continue
        args = [a for a in cmd.split(b"\0") if a][:2]
        is_claude = any(os.path.basename(a) == b"claude" or b"@anthropic-ai/claude-code" in a for a in args)
        if want in env and is_claude and int(d.name) not in ancestors:
            pids.append(int(d.name))
    return pids

def stop_everything(on_cap, kill, config_dir):
    if on_cap:
        subprocess.run(on_cap, shell=True)
    if kill:
        # Ctrl-C twice (stops the turn, then exits Claude Code), then SIGTERM anything left.
        for sig, wait in ((signal.SIGINT, 2), (signal.SIGINT, 10), (signal.SIGTERM, 0)):
            pids = bench_pids(config_dir)
            for pid in pids:
                try:
                    os.kill(pid, sig)
                except OSError:
                    pass
            if pids:
                print(f"sent {signal.Signals(sig).name} to {len(pids)} bench claude processes")
            time.sleep(wait)
        left = bench_pids(config_dir)
        print("all bench claude processes stopped" if not left else f"{len(left)} still running: stop them by hand")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--cap", type=float, default=10.0)
    ap.add_argument("--minutes", type=float, default=90.0)
    ap.add_argument("--claude-dir", action="append", default=None)
    ap.add_argument("--on-cap", default="")
    ap.add_argument("--no-kill", action="store_true")
    ap.add_argument("--interval", type=float, default=20.0)
    a = ap.parse_args()
    run = pathlib.Path(a.run_dir).expanduser()
    run.mkdir(parents=True, exist_ok=True)
    default_dir = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.config/dashboards-eval/claude")
    dirs = a.claude_dir or [default_dir]
    start = time.time()
    (run / "started_at.txt").write_text(datetime.now(timezone.utc).isoformat())
    log = (run / "cost_log.csv").open("a")
    log.write("utc,elapsed_min,cost_usd,messages\n")
    reason = None
    try:
        while True:
            cost, tot, models, n = scan(dirs, start)
            el = (time.time() - start) / 60
            log.write(f"{datetime.now(timezone.utc).isoformat()},{el:.1f},{cost:.4f},{n}\n"); log.flush()
            print(f"\r{el:5.1f} min  ${cost:6.2f} of ${a.cap:.2f}  ({n} model calls)   ", end="", flush=True)
            if cost >= a.cap:
                reason = "spend cap"
            elif el >= a.minutes:
                reason = "time cap"
            if reason:
                print(f"\n*** {reason.upper()} REACHED: stopping the run ***")
                stop_everything(a.on_cap, not a.no_kill, str(pathlib.Path(dirs[0]).expanduser()))
                break
            time.sleep(a.interval)
    except KeyboardInterrupt:
        reason = "stopped by operator (run finished)"
    cost, tot, models, n = scan(dirs, start)
    summary = {"stop_reason": reason, "elapsed_min": round((time.time() - start) / 60, 1),
               "cost_usd_estimate": round(cost, 4), "model_calls": n, "tokens": tot,
               "cost_by_model": {k: round(v, 4) for k, v in models.items()},
               "note": "List-price estimate from transcripts. Check against the Console workspace cost page."}
    (run / "cost_summary.json").write_text(json.dumps(summary, indent=2))
    print("\n" + json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
