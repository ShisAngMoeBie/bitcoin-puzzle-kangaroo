#!/usr/bin/env python3
"""Restart checkpoint verification for the Bitcoin Puzzle Kangaroo hunt.

Compares each solver's checkpoint ops count against the last recorded count.
Detects restarts via pid change (runs/<n>/pid). Flags any ops lost across a
restart (current ops < last recorded ops). State persists in
restart_state.json next to this script.

Usage:
  restart_check.py           # watchdog cadence: detect + accumulate
  restart_check.py --daily   # print per-puzzle restart/ops-lost lines for the
                             # daily report, then reset the since-daily counters
  restart_check.py --status  # print current state without mutating counters
                             # (still updates last_ops/last_pid baseline)

Ops numbers only — never touches key material.
"""
import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
PUZZLES = [140, 145, 150, 155, 160]
STATE_PATH = os.path.join(BASE, "restart_state.json")
WATCHDOG_LOG = os.path.join(BASE, "watchdog.log")


def read_checkpoint_ops(n):
    try:
        with open(os.path.join(BASE, "runs", str(n), "checkpoint.json")) as f:
            return int(json.load(f)["ops"])
    except Exception:
        return None


def read_pid(n):
    try:
        with open(os.path.join(BASE, "runs", str(n), "pid")) as f:
            return int(f.read().strip())
    except Exception:
        return None


def seed_restart_counts():
    """Count historical 'restarted OK' events per puzzle from watchdog.log."""
    counts = {n: 0 for n in PUZZLES}
    try:
        with open(WATCHDOG_LOG) as f:
            for line in f:
                m = re.search(r"#(140|145|150|155|160): restarted OK", line)
                if m:
                    counts[int(m.group(1))] += 1
    except Exception:
        pass
    return counts


def load_state():
    if os.path.exists(STATE_PATH):
        try:
            with open(STATE_PATH) as f:
                return json.load(f)
        except Exception:
            pass
    seeded = seed_restart_counts()
    state = {}
    for n in PUZZLES:
        state[str(n)] = {
            "last_ops": None,
            "last_pid": None,
            "restarts_total": seeded[n],
            "ops_lost_total": 0,
            "restarts_since_daily": 0,
            "ops_lost_since_daily": 0,
            "last_restart_ts": None,
            "last_check_ts": None,
        }
    return state


def save_state(state):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, STATE_PATH)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "--watch"
    state = load_state()
    now = int(time.time())
    alerts = []
    lines = []

    for n in PUZZLES:
        s = state[str(n)]
        ops = read_checkpoint_ops(n)
        pid = read_pid(n)
        restarted = False
        lost = 0

        if s["last_pid"] is not None and pid is not None and pid != s["last_pid"]:
            restarted = True
            s["restarts_total"] += 1
            s["restarts_since_daily"] += 1
            s["last_restart_ts"] = now
            if ops is not None and s["last_ops"] is not None and ops < s["last_ops"]:
                lost = s["last_ops"] - ops
                s["ops_lost_total"] += lost
                s["ops_lost_since_daily"] += lost
                alerts.append(f"#{n}: OPS LOST across restart: {lost:,} "
                              f"(was {s['last_ops']:,}, now {ops:,})")
        elif ops is not None and s["last_ops"] is not None and ops < s["last_ops"]:
            # Ops went backwards without a pid change — flag it too.
            lost = s["last_ops"] - ops
            s["ops_lost_total"] += lost
            s["ops_lost_since_daily"] += lost
            alerts.append(f"#{n}: OPS DROPPED without restart: {lost:,} "
                          f"(was {s['last_ops']:,}, now {ops:,})")

        if ops is not None:
            s["last_ops"] = ops
        if pid is not None:
            s["last_pid"] = pid
        s["last_check_ts"] = now

        lines.append(
            f"#{n}: ops={ops if ops is not None else 'unreadable'} "
            f"restarts_total={s['restarts_total']} "
            f"restarts_since_daily={s['restarts_since_daily']} "
            f"ops_lost_since_daily={s['ops_lost_since_daily']} "
            f"ops_lost_total={s['ops_lost_total']}"
            + (" [restart detected this check]" if restarted else "")
        )

    if mode == "--daily":
        for line in lines:
            print(line)
        for n in PUZZLES:
            state[str(n)]["restarts_since_daily"] = 0
            state[str(n)]["ops_lost_since_daily"] = 0
    elif mode == "--status":
        for line in lines:
            print(line)
    # --watch mode: silent unless alert

    save_state(state)

    for a in alerts:
        print("ALERT: " + a)
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.exit(main())
