# Project Roadmap — Bitcoin Puzzle Kangaroo Hunt

Pollard Kangaroo hunt for the five remaining pubkey-exposed Bitcoin Puzzle
targets: **#140, #145, #150, #155, #160** (75 BTC total). #135 is already
solved (28 July 2026, 13.5 BTC) and is used only as a test vector.

## Status

- Five checkpointed Python Kangaroo solvers run on a 4-core CPU VM (no GPU),
  ~8–10k ops/s each (~45k combined), equal split across all five (owner
  decision, 2026-12-04).
- A watchdog restarts any dead solver from its checkpoint every 5 minutes;
  a restart check compares ops before/after each restart and flags any ops
  lost (zero lost so far across ~290 restarts per puzzle).
- Total ops searched: ~88 billion and climbing (see the public progress
  site for live numbers).
- Honest expectation: at CPU rates this is a checkpointed background
  lottery. Expected ops ≈ 2.13 × √range width — #140 ≈ 2^70.59 ops
  (~6.5×10^9 years at current rates); #160 ≈ 2^80.59.

## Why this engine

Benchmarked against JeanLucPons Kangaroo, Iceland BSGS/Kangaroo,
RCKangaroo, and BitCrack (see `BENCHMARK.md` / `MACHINES.md`):

- The Python Kangaroo is the only engine that is correct on 139–159-bit
  ranges **and** checkpoints. The fastest C++ engine silently truncates
  distances at 126 bits and was disqualified.
- GPU engines (RCKangaroo, BitCrack) are ready in `tools_inputs/` for when
  GPU hardware is available.

## Milestones done

- [x] Solver built + planted-key test passed (key 18011783 found, verified)
- [x] All 5 pubkeys verified locally against their puzzle addresses
- [x] Checkpointing (every 500k ops, herd positions included) + watchdog
      with kill-test passed (restart from checkpoint verified)
- [x] Restart verification: per-puzzle restart count + ops-lost tracking
- [x] Public progress website with daily updates
- [x] Private Claim Playbook (private relay claim path, owner-only key rule)
- [x] Cost model: per-puzzle expected ops/time; equal split kept

## Next steps

- [ ] **GPU run:** if GPU access appears, run RCKangaroo for all 5 puzzles
  via `tools_inputs/rckangaroo_all5.sh` (orders of magnitude faster)
- [ ] **DP table growth:** shard distinguished points to disk before
  `checkpoint.json` files grow unbounded on long runs
- [ ] **Rate work:** profile the Python inner loop; any safe speedup
  multiplies all five hunts
- [ ] **Claim readiness:** re-verify private relay options (MARA Slipstream /
  Rebar Shield) at claim time; destination wallet re-confirmed by owner
  before any submission

## Owner's rule

A found private key is **never published** — not here, not on the website,
not anywhere. It goes only to the owner privately. A solve may be announced
as puzzle number, date, and ops searched only.
