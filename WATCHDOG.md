# Watchdog — Bitcoin Puzzle Kangaroo solvers (#140, #145, #150, #155, #160)

Added 2026-11-10 per user instruction: *"just build it then run it on your
machines. Also add watchdog."* All 5 solvers were launched and **left
running**; the watchdog keeps them running.

## How it works

`watchdog.py` (wrapper: `watchdog.sh`) does one check pass:

1. For each puzzle, reads `runs/<n>/pid` **and verifies** via
   `/proc/<pid>/cmdline` that the pid really is that puzzle's `kangaroo.py`
   (checkpoint path matches) — a recycled pid is not mistaken for a solver.
2. If running → logs `OK running pid=…`, does nothing (idempotent — never
   starts a duplicate).
3. If dead → restarts it **from its checkpoint** with
   `nice -n 10 .venv/bin/python runner.py start <n>`; runner/kangaroo resume
   automatically from `runs/<n>/checkpoint.json` (niceness is inherited by
   the solver process, verified: all solvers run at nice 10). Since
   2026-11-10 the checkpoint also saves every 500,000 ops
   (`--checkpoint-ops`) including each herd's live point+distance, so a
   hard reboot resumes the walks mid-flight instead of replaying them —
   see TESTS.md §8 for the overnight reboot that proved the old
   DP-only checkpointing insufficient.
4. If `runs/<n>/FOUND.txt` exists → that puzzle is **never restarted**, and
   `found_alert.txt` is written/kept at the project root summarising every
   found puzzle (key location + "claim via a private mempool, don't
   broadcast publicly first" warning).
5. Overlapping watchdog passes are serialised with an flock on
   `watchdog.lock`, so cron + a manual run can't double-start anything.
6. Every check/restart is logged with a timestamp to `watchdog.log`.

## Persistence mechanism — VERIFIED

- **systemd (user): TRIED, NOT AVAILABLE on this VM.** Unit files were
  installed at `~/.config/systemd/user/bitcoin-puzzle-watchdog.service` +
  `.timer` (`OnBootSec=2min`, `OnUnitActiveSec=5min`), but every
  `systemctl --user` call fails with `Failed to connect to bus: No medium
  found` — there is no user bus, no `/run/user/<uid>`, no
  `DBUS_SESSION_BUS_ADDRESS`/`XDG_RUNTIME_DIR`, and `loginctl enable-linger`
  fails the same way. The files are left in place so the timer can be
  enabled (`systemctl --user enable --now bitcoin-puzzle-watchdog.timer`)
  if this folder ever moves to a host with a user systemd — but systemd is
  **not** what is running the watchdog here.
- **System crontab: not available either** (`crontab` binary not installed).
- **✅ ACTIVE: Muse cron job `bitcoin-puzzle-watchdog`**, interval
  **every 5 minutes** (Asia/Jakarta), verified with `cron.status`:
  enabled, next run Tue 2026-11-10 01:46:28 WIB at creation, timeout 300 s.
  Each run executes one `watchdog.py` pass, stays silent on routine OK
  passes, and reports prominently if `found_alert.txt` appears.
  Manage it with the cron tools (`cron.list` / `cron.view` /
  `cron.remove` with id `bitcoin-puzzle-watchdog`); its definition copy
  lives at `workspace/cron.d/minutely/bitcoin-puzzle-watchdog__interval@5m.md`.
- **Boot recovery:** the Muse cron interval is the boot mechanism here —
  after a VM reboot the scheduler resumes and the next watchdog pass
  (≤ ~5 min later) restarts any solver that isn't running, from its
  checkpoint. (The systemd timer's `OnBootSec` covers the systemd case if
  that ever becomes available.)

## Kill-test — PASSED (2026-11-10 ~01:42 WIB / 18:42 UTC)

```
$ runner.py stop 160
#160: SIGINT sent to pid 4511 (checkpoint saved by solver)
checkpoint.json after stop: {"ops": 79570, "dp_bits": 40, "dp": {}}
old pid 4511 confirmed dead, status: not running

$ ./watchdog.sh
#160: NOT running — restarting from checkpoint via runner.py start 160
#160: restarted OK pid=4562
(other 4 puzzles: OK running, untouched)  failures=0

runs/160/log.txt after restart:
[checkpoint] resumed: 0 DPs, 79570 ops      <-- resumed exactly from checkpoint
```
Idempotency was also proven just before: a watchdog pass with all 5 alive
restarted **nothing** (`failures=0 found=none`, all `OK running`).

## Stale-pid incident — FIXED (2026-11-10 ~14:01 WIB / 07:01 UTC)

The VM rebooted (fifth ~2-hourly reboot that day). The watchdog restarted
#140–#155 fine, but #160's restart failed:
`#160: RESTART FAILED (#160: already running (pid 2031))`.
Root cause: `watchdog.py` verified a pid via `/proc/<pid>/cmdline`, but
`runner.py`'s `pid_of()` only did `os.kill(pid, 0)` — it mistook the stale
pid 2031 for a live solver and refused to start a real one, while the
watchdog correctly knew #160 was dead. #160 was manually restarted
(pid 2349, resumed 259,053,268 ops, 2 herds, no ops lost).

**Fix (same day):** `runner.py`'s `pid_of()` now uses the identical cmdline
check as `watchdog.py`'s `solver_pid()` — the pid must be a live process
whose cmdline contains `kangaroo.py` and `runs/<n>/checkpoint.json`,
otherwise it is treated as not running (and `stop` will no longer SIGINT
a recycled pid). Verified with a stale-pid test: a live `sleep` pid and
pid 1 both return `None`, live solvers still return their true pids, and
`runner.py start 160 --dry-run` with a stale pidfile proceeds to DRY-RUN
instead of printing "already running". All 5 solvers were untouched by
the fix and kept running throughout.

## Check status / stop / restart

```bash
cd ~/workspace/bitcoin-puzzle
./run_all5.sh                 # status for all 5 (ops, DPs, pid, FOUND?)
.venv/bin/python runner.py status
tail -f watchdog.log          # watchdog history
tail -f runs/140/log.txt      # one solver's live log

./run_all5.sh stop            # stop ALL solvers (SIGINT -> checkpoint saved)
.venv/bin/python runner.py stop 160   # stop just one
.venv/bin/python watchdog.py  # one manual watchdog pass (restarts dead ones)
./run_all5.sh start           # start all 5 manually
```
To pause the watchdog itself (solvers keep running):
remove/disable cron job `bitcoin-puzzle-watchdog` via the cron tools.

**Found alert:** if any solver ever finds a key, check `found_alert.txt`
at the project root and `runs/<n>/FOUND.txt` — and claim via a private
mempool (e.g. MARA Slipstream), never a public broadcast first (the #66/#69
prizes were stolen that way).

## Known limitation (inherited from the toolkit design)

`kangaroo.py` writes `checkpoint.json` every 5,000 distinguished points
(`--checkpoint-interval`), every 500,000 group ops (`--checkpoint-ops`),
and on SIGINT/exit. With DP bits 32–40 on the real targets, DPs are rare,
so the 500k-ops save (≈55 s at the live ~9k ops/s per solver) is what
bounds loss on a hard kill (`kill -9` / power-loss): a rebooted solver
resumes from its *last saved* checkpoint, not its very latest ops —
progress counters in `runs/<n>/log.txt` run slightly ahead of the
checkpoint file. Graceful stops (runner `stop`, SIGINT) always save a
fresh checkpoint, as the kill-test showed. Watch checkpoint file sizes
on long runs (DP table grows).

## Rate-display fix — 2026-11-26

`kangaroo.py` computed its log `rate=` as cumulative ops ÷ time since
process start, so after a checkpoint resume (11B+ ops) logs showed a
fictitious ~11–50M ops/s. Fixed to (ops − ops-at-start) ÷ elapsed, in
both the periodic log line and the final `done:` line. Verified on the
planted case (key 18011783 found, sane rates). Search logic, DP table
and checkpoint format are unchanged; live solvers pick the fix up on
their next watchdog restart. True live speed is ~8–10k ops/s per solver
(~45k total) — a rate *drop* in logs after the next reboot is this
correction, not a slowdown.

## Launch record (2026-11-10 ~01:40 WIB)

All 5 started staggered (~3 s apart) via `nice -n 10 runner.py start <n>`:
#140 pid 4478, #145 pid 4483, #150 pid 4495, #155 pid 4500, #160 pid 4511
(→ 4562 after the kill-test restart). Log ops were advancing for all 5 at
final verification (e.g. #140 tame ops=786,573; #160 cumulative ops=180,156
including its resumed 79,570). See README for realistic expectations —
on this shared CPU these are set-and-forget lottery runs, not a solo solve.
