#!/usr/bin/env python3
"""Watchdog for the 5 Bitcoin Puzzle Kangaroo solvers (#140, #145, #150,
#155, #160).

- Checks each puzzle's pidfile AND verifies the pid is really that puzzle's
  kangaroo.py process (via /proc/<pid>/cmdline, so a recycled pid is not
  mistaken for a live solver).
- Restarts any dead solver FROM its checkpoint by calling
  `runner.py start <n>` (runner/kangaroo resume automatically from
  runs/<n>/checkpoint.json). The restart is launched through `nice -n 10`
  so solver children inherit a lowered priority; the niceness is inherited
  across fork/exec on Linux.
- Idempotent: a puzzle that is already running is never started again, and
  concurrent watchdog invocations are serialised with an flock on
  watchdog.lock, so overlapping cron runs cannot double-start a solver.
- If runs/<n>/FOUND.txt exists, that puzzle is NEVER restarted, and a
  prominent found_alert.txt is written/kept at the project root summarising
  every found puzzle.
- Every check / restart is logged with a timestamp to watchdog.log
  (and echoed to stdout).

Usage:
  .venv/bin/python watchdog.py            # one check pass (what cron runs)
  .venv/bin/python watchdog.py --status   # just print runner status, still logs
Exit code: 0 if all non-found puzzles are running (or were restarted OK),
1 if any restart failed.
"""
import fcntl, json, os, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, ".venv", "bin", "python")
RUNNER = os.path.join(HERE, "runner.py")
RUNS = os.path.join(HERE, "runs")
LOG = os.path.join(HERE, "watchdog.log")
ALERT = os.path.join(HERE, "found_alert.txt")
LOCK = os.path.join(HERE, "watchdog.lock")
PUZZLES = [140, 145, 150, 155, 160]
NICE_LEVEL = "10"


def ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def log(msg):
    line = f"[{ts()}] {msg}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def found_file(n):
    return os.path.join(RUNS, str(n), "FOUND.txt")


def solver_pid(n):
    """Return pid only if pidfile points at a live process whose cmdline is
    this puzzle's kangaroo solver; else None."""
    pf = os.path.join(RUNS, str(n), "pid")
    if not os.path.exists(pf):
        return None
    try:
        pid = int(open(pf).read().strip())
        os.kill(pid, 0)
    except Exception:
        return None
    # guard against pid reuse: cmdline must reference this puzzle's checkpoint
    try:
        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode(errors="replace")
    except Exception:
        return None
    expect = os.path.join("runs", str(n), "checkpoint.json")
    if "kangaroo.py" in cmd and expect in cmd:
        return pid
    return None


def write_found_alert(found_nums):
    lines = [
        "=" * 70,
        "!!! BITCOIN PUZZLE SOLVED — FOUND KEY !!!",
        f"Detected: {ts()}",
        "=" * 70,
        "",
    ]
    for n in found_nums:
        lines.append(f"--- Puzzle #{n} ---")
        try:
            lines.append(open(found_file(n)).read().strip())
        except Exception as e:
            lines.append(f"(FOUND.txt unreadable: {e})")
        lines.append(f"Full details: runs/{n}/FOUND.txt")
        lines.append("")
    lines.append("Action: verify the key, then claim via a PRIVATE mempool")
    lines.append("(e.g. MARA Slipstream) — do NOT broadcast publicly first.")
    with open(ALERT, "w") as f:
        f.write("\n".join(lines) + "\n")


def start_one(n):
    """Restart puzzle n from checkpoint via runner.py, niced. Returns (ok, output)."""
    cmd = [PY, RUNNER, "start", str(n)]
    nice = "/usr/bin/nice"
    if os.path.exists(nice):
        cmd = [nice, "-n", NICE_LEVEL] + cmd
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, timeout=120)
    out = (r.stdout + r.stderr).strip()
    time.sleep(2)
    pid = solver_pid(n)
    return (r.returncode == 0 and pid is not None), out, pid


def main():
    status_only = "--status" in sys.argv
    # serialise: never let two watchdog passes overlap
    lock_fd = open(LOCK, "w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log("watchdog: another watchdog pass is already running — skipping")
        return 0

    log(f"watchdog: check pass start (status_only={status_only})")
    failures = 0
    found_nums = [n for n in PUZZLES if os.path.exists(found_file(n))]

    if found_nums:
        write_found_alert(found_nums)
        for n in found_nums:
            log(f"#{n}: FOUND present (runs/{n}/FOUND.txt) — not restarting, "
                f"alert at found_alert.txt")
    elif os.path.exists(ALERT):
        # alert exists but no FOUND files (stale/manual removal) — keep it, note it
        log("watchdog: found_alert.txt exists but no FOUND.txt found — leaving alert in place")

    for n in PUZZLES:
        if n in found_nums:
            continue
        pid = solver_pid(n)
        if pid:
            log(f"#{n}: OK running pid={pid}")
            continue
        if status_only:
            log(f"#{n}: NOT running (status-only, no restart)")
            failures += 1
            continue
        log(f"#{n}: NOT running — restarting from checkpoint via runner.py start {n}")
        ok, out, newpid = start_one(n)
        if ok:
            log(f"#{n}: restarted OK pid={newpid} ({out})")
        else:
            failures += 1
            log(f"#{n}: RESTART FAILED ({out})")

    log(f"watchdog: check pass done failures={failures} found={found_nums or 'none'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
