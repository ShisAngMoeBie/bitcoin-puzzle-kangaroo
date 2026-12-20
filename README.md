# Bitcoin Puzzle Hunter Toolkit

For ShisAngMoeBie — built and **tested** on Muse's VM
(4-core AMD EPYC, AVX-512, 7.7 GB RAM, **no GPU**, Python 3.12, coincurve 21 / libsecp256k1).
Setup once: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
(already done in this folder).

## Which tool for which puzzle

| Situation | Tool | Why |
|---|---|---|
| Pubkey **known** (#140, #145, #150, #155, #160) | `kangaroo.py` | Pollard's Kangaroo solves the interval discrete log in ~√range operations instead of ~range |
| Pubkey **not known** (e.g. #71) | `scanner.py` | Only brute force exists: derive the address of every key in the interval and compare |

> ⚠️ **Puzzle #135 is already SOLVED** (swept 28 July 2026, 13.5 BTC, RetiredCoder).
> Do not hunt it. It is used here only as a known test vector — see
> `verify_pubkeys.py` / TESTS.md.
> ⚠️ Address correction found while verifying: the #135 address in the original
> handoff ended `...VPJyw2Z`, which has an **invalid base58 checksum**. The
> published solved key `0000…6d9392a16883f90903d5f78da57af07eb2` derives pubkey
> `02145d2611…b6d08d1e16` and compressed address
> `16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v` (ending **2v**, as listed on privatekeys.pw).
> Pubkey ↔ private key verify exactly; only that one address character was wrong.

## The 5 live Kangaroo targets — `puzzles.json` + runner

All five pubkeys below were fetched from btcpuzzlesearch.com's per-puzzle pages
(2026-11-10) and **verified locally**: each pubkey derives exactly its puzzle
address (`verify_pubkeys.py`, all MATCH — see TESTS.md). Keys were exposed in
2019 when the creator spent 1,000 sats from each address.

| # | Address | BTC | Range | Pubkey (compressed) | Expected Kangaroo ops |
|---|---|---|---|---|---|
| 140 | 1QKBaU6WAeycb3DbKbLBkX7vJiaS8r42Xo | 14.0 | 2^139 … 2^140−1 | `031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640` | ~2^70 |
| 145 | 19GpszRNUej5yYqxXoLnbZWKew3KdVLkXg | 14.5 | 2^144 … 2^145−1 | `03afdda497369e219a2c1c369954a930e4d3740968e5e4352475bcffce3140dae5` | ~2^72.5 |
| 150 | 1MUJSJYtGPVGkBCTqGspnxyHahpt5Te8jy | 15.0 | 2^149 … 2^150−1 | `03137807790ea7dc6e97901c2bc87411f45ed74a5629315c4e4b03a0a102250c49` | ~2^75 |
| 155 | 1AoeP37TmHdFh8uN72fu9AqgtLrUwcv2wJ | 15.5 | 2^154 … 2^155−1 | `035cd1854cae45391ca4ec428cc7e6c7d9984424b954209a8eea197b9e364c05f6` | ~2^77.5 |
| 160 | 1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv | 16.0 | 2^159 … 2^160−1 | `02e0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673` | ~2^80 |

### Run all 5 (user's instruction: "run on all the 5 left")

```bash
cd ~/workspace/bitcoin-puzzle
./run_all5.sh start     # launches all 5, each resumes from its own checkpoint
./run_all5.sh           # status for all 5 (ops, DPs, running?, FOUND?)
./run_all5.sh stop      # stop all (SIGINT -> each solver saves its checkpoint)
.venv/bin/python runner.py start 140    # just one
.venv/bin/python runner.py start --dry-run
```

Per-puzzle files live in `runs/<n>/`: `checkpoint.json`, `log.txt`, `FOUND.txt`, `pid`.

**Honest trade-off of running all 5 at once:** this box has 4 cores. Five
solver processes (each with a tame + wild herd thread) split the CPU ~5 ways,
so each puzzle progresses ~5× slower than if it had the machine to itself —
and #140 is already ~2^70 expected operations (≈ 10^21). At the ~60,000 ops/s
**total** this CPU measured on the test range, a single puzzle would take
billions of years; splitting 5 ways doesn't change the conclusion, it just
shares the lottery ticket. Competitive #140 hunts run GPU Kangaroo pools at
~10^9–10^11 ops/s and are still expected to take years. Running all 5 here is
configured as instructed — as a set-and-forget background lottery with
checkpoints, not as a realistic solo solve. If you ever get GPU / pool access,
point the same `puzzles.json` parameters at JeanLucPons' Kangaroo / a pool
(e.g. the public tnt/Kangaroo pools) instead.

### #140 by hand (primary single-target example)

```bash
.venv/bin/python kangaroo.py \
  --pubkey 031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640 \
  --start 696898287454081973172991196020261297061888 \
  --end   1393796574908163946345982392040522594123775 \
  --dp 32 --checkpoint runs/140/checkpoint.json --found-file runs/140/FOUND.txt
```

## Reference — privatekeys.pw integration (2026-11-10)

The user-designated legit reference — https://privatekeys.pw/puzzles/bitcoin-puzzle-tx
— has been fully integrated:

- **[REFERENCE.md](REFERENCE.md)** — distilled reference: history timeline
  (2015 creation, 2017 consolidation, **2019 pubkey exposure**, 2023 10×
  reward bump, #66/#69 solves), solved/unsolved status, why exposed pubkeys
  enable Kangaroo/BSGS, the page's strategy advice (focus #71 or #140),
  **all** of its tool examples (KeyHunt BSGS + rmd160, RCKangaroo,
  BitCrack, JeanLucPons Kangaroo, collective pools), top solvers, and the
  **mempool-theft claiming lesson** (#66/#69 stolen after public broadcast;
  #67/#68 kept theirs by mining privately — claim via a private relay
  like MARA Slipstream, never the public mempool).
- **[CROSSCHECK.md](CROSSCHECK.md)** — `puzzles.json` vs privatekeys.pw
  (main page + directory CSV export + address pages), field-by-field:
  address, pubkey, BTC, hex/decimal range, and locally re-derived
  pubkey→address and hash160 for #140/#145/#150/#155/#160, plus #71 and
  the #135 test vector. **Result: ALL MATCH — no mismatch, no config
  change, and no solver was restarted.**
- **`tools_inputs/`** — ready-to-use external-tool inputs generated from
  the cross-checked config: KeyHunt BSGS files (`140.txt`…`160.txt`,
  pubkey hex alone) + `keyhunt_commands.sh`, RCKangaroo commands for all
  5 (`rckangaroo_all5.sh`, `-range n−1`, `-start` = `2^(n−1)` hex,
  generated & double-checked), `71.rmd` + `bitcrack_71.sh` for #71, and
  the legacy JeanLucPons #125 example (125-bit limit — not for #140+).

## Machines — Telegram tools index + "best machine" escalation (2026-11-10)

Per user instruction, the tools from the Telegram **@bitcoin_keys
post #360775** (#Tools index, Aug 5 2022) were integrated, and every
candidate engine was built and benchmarked to find the best machine
this CPU box can run. Full evidence in **[BENCHMARK.md](BENCHMARK.md)**,
ranking in **[MACHINES.md](MACHINES.md)**, tools in `external/`:

- **JLP Kangaroo (C++) built — ~0.65 MK/s, the fastest engine here**
  (~11× our idle Python rate) with verified work-file checkpointing —
  **but disqualified for #140+**: its DP distances are truncated to
  126 bits in code (`HashTable.cpp`), matching its documented
  125-bit interval limit, and it silently accepts wider ranges.
- **Iceland Kangaroo failed correctness 3/3** on the planted key
  (dead-kangaroo explosion, no checkpointing) — do not use.
- **Iceland BSGS v1 passed** both test intervals (~7k ops/s) but
  needs a √width baby-step table — memory-infeasible at 139-bit widths.
- **RCKangaroo** (RetiredC — the #135 engine) is CUDA-only: build
  fails here (no nvcc/GPU); sources ready for a GPU box.
  **BitCrack** likewise GPU-only; **VanitySearch** CPU build works
  (0.51 Mkey/s smoke) for #71-class brute force.
- **Decision: no switch.** Our `kangaroo.py` stays live on all 5 — it
  is the only engine here that is correct, supports 139–159-bit
  intervals, and checkpoints for the watchdog.

## Watchdog — all 5 are RUNNING, kept alive automatically

Per user instruction (2026-11-10), all 5 Kangaroo solvers were launched on
this machine and a watchdog (`watchdog.py`, wrapper `watchdog.sh`) checks
them **every 5 minutes** via the Muse cron job `bitcoin-puzzle-watchdog`:
it restarts any dead solver from its checkpoint (idempotently — never a
duplicate), never restarts a solved puzzle, and writes `found_alert.txt`
at the project root if any `runs/<n>/FOUND.txt` appears. systemd (user)
was tried first and is not available on this VM — details, the verified
cron setup, status/stop/restart commands, and the passed kill-test
(#160 stopped → watchdog restarted it, resumed at exactly 79,570 ops) are
in **[WATCHDOG.md](WATCHDOG.md)**. Watchdog history: `watchdog.log`.

## `scanner.py` — brute force (no pubkey), e.g. Puzzle #71

```bash
.venv/bin/python scanner.py \
  --start 1180591620717411303424 \
  --end   2361183241434822606847 \
  --target 1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU \
  --mode sequential --checkpoint scanner71_checkpoint.json
```
(2^70 = 1180591620717411303424, 2^71−1 = 2361183241434822606847.)
`--mode random --seed <anything>` searches in a deterministic pseudo-random
order that resumes exactly from the checkpoint counter. Both compressed and
uncompressed addresses are checked for every key.

## Realistic expectations (measured here, see TESTS.md)

- Scanner, sequential + coincurve: **~23,800 keys/s** sustained on this VM
  (both address forms per key). Random mode: ~9,100 keys/s. Pure-Python
  fallback: ~100 keys/s — for correctness tests only.
- Kangaroo: **~60,800 group ops/s** single-process on the test range
  (multithreading was *slower* on the small test — GIL/lock contention).
- #71 brute force is a 2^70 space: at 23,800 keys/s that's ~1.6 billion years
  for the full range. Kangaroo cannot help #71 — its pubkey is not exposed.
- Brute force costs ~range operations; Kangaroo costs ~√range (plus a
  constant factor of ~2–3, hence ~2^70 expected ops for #140's 2^139-wide
  range, not 2^69.5). That square-root gap is the whole game — and √ of a
  huge number is still huge: no single CPU solves #140–#160. These tools are
  correct, checkpointed, and ready to contribute CPU time or to be pointed
  at a bigger machine/pool unchanged.

## Checkpoint files

- `scanner.py`: JSON `{start, end, mode, next_key, counter, checked}` —
  rerun the same command to resume; `--no-resume` starts over.
- `kangaroo.py`: JSON `{start, end, ops, dp_bits, dp:{point_hex:[kind,dist]}}` —
  rerun / `runner.py start` to resume. Warning: on the real 5 targets the DP
  table grows without bound (that's inherent to this simple design; pro
  solvers shard DPs to disk/servers). Watch `runs/*/checkpoint.json` size.
- A hit is written to `FOUND.txt` (and printed) only **after re-verifying**
  the candidate derives the target pubkey/address.

## Files

`btc.py` shared EC/address code · `kangaroo.py` · `scanner.py` ·
`puzzles.json` verified target config · `verify_pubkeys.py` ·
`runner.py` / `run_all5.sh` multi-target runner · `watchdog.py` /
`watchdog.sh` + `WATCHDOG.md` watchdog · `TESTS.md` test evidence ·
`REFERENCE.md` privatekeys.pw distilled reference · `CROSSCHECK.md`
config cross-check vs privatekeys.pw · `tools_inputs/` external-tool
inputs (KeyHunt / RCKangaroo / BitCrack) · `BENCHMARK.md` engine
benchmarks + switch decision · `MACHINES.md` machine ranking ·
`external/` cloned external tools (JLP Kangaroo built, VanitySearch
built, Iceland tools, RCKangaroo/BitCrack sources) ·
`.venv/` with coincurve · `requirements.txt`

## Owner's rule — found keys are never published

**A found private key is never shared publicly — not in this repo, not on the
progress website, not anywhere, ever.** If a solver finds a key, it goes only
to the owner privately. The public site may announce a solve (puzzle number,
date, ops searched) but never the key. Claiming uses a private relay (e.g.
MARA Slipstream), never the public mempool.

## Project roadmap

See `PROJECT.md` for hunt status, milestones, and next steps.

## Join me — referrals & channels
- 🩵 Muse.ai — invite code 4FYQ09: https://muse.ai
- Orbinum ORB-LX55UZ: https://app.orbinum.network/community?ref=ORB-LX55UZ
- Ammora ref 2li1au: https://ammora.org/waitlist?ref=2li1au
- Website: https://shisangmoebie.github.io · Linktree: https://linktr.ee/ShisAngMoeBie · GitHub: https://github.com/ShisAngMoeBie · X: https://x.com/ShisAngMoeBie · Telegram: https://t.me/aicryptoagents

<!-- referral: muse.ai:4FYQ09; unicity-spherequests:SG2O70GM -->
<sub>muse.ai invite [4FYQ09](https://muse.ai) · Unicity SphereQuests invite [SG2O70GM](https://sphere.unicity.network) (@sol)</sub>
