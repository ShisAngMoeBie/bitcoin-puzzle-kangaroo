#!/usr/bin/env python3
"""Multi-target Kangaroo runner for the 5 remaining pubkey-exposed puzzles
(#140, #145, #150, #155, #160), configured in puzzles.json.

Usage:
  .venv/bin/python runner.py status          # progress for all 5
  .venv/bin/python runner.py start           # launch all 5 in background
  .venv/bin/python runner.py start 140       # launch just #140
  .venv/bin/python runner.py stop            # stop all launched runs
  .venv/bin/python runner.py stop 140
  .venv/bin/python runner.py start --dry-run # print commands, launch nothing

Each puzzle gets runs/<n>/ with: checkpoint.json, log.txt, FOUND.txt, pid.
Restarting `start` resumes from that puzzle's checkpoint automatically.
NOTE: 5 processes on a 4-core box split the speed ~5 ways (and each process
internally runs a tame + a wild herd thread). See README 'Honest trade-off'.
"""
import json, os, signal, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, ".venv", "bin", "python")
KANG = os.path.join(HERE, "kangaroo.py")
RUNS = os.path.join(HERE, "runs")

with open(os.path.join(HERE, "puzzles.json")) as f:
    TARGETS = {t["puzzle"]: t for t in json.load(f)["kangaroo_targets"]}

def rundir(n):
    d = os.path.join(RUNS, str(n))
    os.makedirs(d, exist_ok=True)
    return d

def cmd_for(t):
    d = rundir(t["puzzle"])
    return [PY, KANG,
            "--pubkey", t["pubkey_compressed"],
            "--start", t["start_dec"], "--end", t["end_dec"],
            "--dp", str(t["dp_bits_suggested"]),
            "--threads", "1",
            "--checkpoint", os.path.join(d, "checkpoint.json"),
            "--checkpoint-interval", "5000",
            "--found-file", os.path.join(d, "FOUND.txt")]

def pid_of(n):
    """Return pid only if pidfile points at a live process whose cmdline is
    this puzzle's kangaroo.py solver (checkpoint path matches).

    Same check as watchdog.py's solver_pid(). A pid-only check is NOT
    enough: on 2026-11-10 ~14:01 WIB a reboot left #160's pidfile pointing
    at stale pid 2031, runner.py wrongly reported "#160: already running
    (pid 2031)" and refused to restart it, while the watchdog's cmdline
    check correctly knew #160 was dead. #160 sat down until manually
    restarted (pid 2349, resumed 259,053,268 ops, no ops lost).
    """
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

def do_start(nums, dry_run=False):
    for n in nums:
        existing = pid_of(n)
        if existing:
            print(f"#{n}: already running (pid {existing})")
            continue
        cmd = cmd_for(TARGETS[n])
        if dry_run:
            print(f"#{n} DRY-RUN:", " ".join(cmd))
            continue
        d = rundir(n)
        log = open(os.path.join(d, "log.txt"), "ab")
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True, cwd=HERE)
        with open(os.path.join(d, "pid"), "w") as f:
            f.write(str(p.pid))
        print(f"#{n}: started pid {p.pid}  log=runs/{n}/log.txt")

def do_stop(nums):
    for n in nums:
        pid = pid_of(n)
        if not pid:
            print(f"#{n}: not running")
            continue
        try:
            os.killpg(os.getpgid(pid), signal.SIGINT)  # lets kangaroo save checkpoint
            print(f"#{n}: SIGINT sent to pid {pid} (checkpoint saved by solver)")
        except Exception as e:
            print(f"#{n}: stop failed: {e}")

def do_status(nums):
    for n in nums:
        t = TARGETS[n]
        d = os.path.join(RUNS, str(n))
        pid = pid_of(n)
        found = os.path.exists(os.path.join(d, "FOUND.txt"))
        ops = dps = None
        ck = os.path.join(d, "checkpoint.json")
        if os.path.exists(ck):
            try:
                if os.path.getsize(ck) < 200_000_000:  # guard: DP files grow huge on real runs
                    data = json.load(open(ck))
                    ops, dps = data.get("ops"), len(data.get("dp", {}))
            except Exception:
                pass
        logtail = ""
        lf = os.path.join(d, "log.txt")
        if os.path.exists(lf):
            try:
                logtail = open(lf, "rb").read()[-300:].decode(errors="replace").strip().splitlines()[-1][:110]
            except Exception:
                pass
        print(f"#{n} ({t['btc']} BTC, exp {t['expected_kangaroo_ops']} ops): "
              f"{'RUNNING pid ' + str(pid) if pid else 'not running'}"
              f"{'  *** FOUND - see runs/%d/FOUND.txt ***' % n if found else ''}"
              f"  ops={ops} dps={dps}\n     last log: {logtail}")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    dry = "--dry-run" in sys.argv
    action = args[0] if args else "status"
    nums = [int(args[1])] if len(args) > 1 else sorted(TARGETS)
    if action == "start":
        do_start(nums, dry_run=dry)
    elif action == "stop":
        do_stop(nums)
    elif action == "status":
        do_status(nums)
    else:
        print(__doc__)
        raise SystemExit(2)
