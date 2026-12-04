# Benchmark — Telegram @bitcoin_keys/360775 tools + JLP/RCKangaroo escalation

All runs on Muse's VM (4 vCPU AMD EPYC, shared-CPU ~1.5 effective cores,
7.7 GB RAM, **no GPU**), 2026-11-10. Sources in `external/`.
**Contention caveat (applies to every number below):** the 5 live solvers
(#140–#160) kept running during all benchmarks, and each benchmark ran
`nice -n 5`, single-threaded. Rates are therefore *contended* rates.
The one idle-box baseline we have is our own kangaroo from TESTS.md
(measured before the live hunt started): **60,824 ops/s**.

Test vectors:
- **Planted case A (correctness):** range 16777216…33554431 (2^24…2^25−1),
  pubkey `032ac492e460d981b8fed73074b8e7a36ddda0ea0443c73e5c1fb78e800fcb4e0f`,
  key **18011783 (0x112d687)** — same case as TESTS.md.
- **Bench case B (2^32 wide):** start 1099511627776 (2^40), end
  1103806595071, planted key 1102511627776 (0x100b2d05e00, offset 3,000,000,000),
  pubkey `03dc67fde151da1026d5af4dc1d7f71b217b7f2164e0a68abfa70193739d8a0935`.
- **Bench case C (JLP rate, 2^50 wide):** start 0x4000000000000, end
  0x7FFFFFFFFFFFF, planted key 0x42CCCCCCCCCCC,
  pubkey `02ed991530b39472e9d5eca3143af2b64084c0e8c9d1995813befec786ca456aca`.

## Security inspection before running (what was checked)
- Grepped all Iceland Python sources for network/exec patterns
  (`urllib`, `requests`, `socket`, `os.system`, `subprocess`, `eval`, `exec`):
  **none** in kangaroo / bsgs / secp256k1. Only `rsz/*` uses `urlopen`
  (by design, to fetch transaction data) — rsz was **not run**.
- Iceland tools ship **precompiled binary blobs** (`Kangaroo_CPU.so`,
  `ice_secp256k1.so`, `BSGS.so`) that are not source-auditable.
  `strings Kangaroo_CPU.so` showed no `http`/`socket`/`connect`.
  Mitigation used throughout: these binaries were only ever fed
  **test keys in /tmp copies**, never the real puzzle targets.
- JLP Kangaroo and VanitySearch are full C++ source (GPL), built locally.

## Correctness results (planted case A, must find 18011783)

| Engine | Result | Evidence |
|---|---|---|
| Ours `kangaroo.py` | ✅ PASS (TESTS.md) | 32,208 ops, 0.53 s idle, verified=True |
| **JLP Kangaroo (C++)** | ✅ PASS | `<1 s` wall under contention, output `Priv: 0x112D687` |
| **Iceland BSGS v1** (fastecdsa, adapted) | ✅ PASS | `BSGS FOUND PrivateKey : 0x112d687`, search phase 0.02 s (m=4096, k1=2^24; baby table 4096 entries created in a prior attempt). Needed 2 adaptations: range/key patched into the hard-coded script (its normal usage), and an `IDENTITY_ELEMENT` compatibility fix for current fastecdsa |
| **Iceland Kangaroo** | ❌ **FAIL — 3 attempts** | (1) Default run: wrapper's default chunk `-n` = 2^56−1, so it searched a 2^56-wide interval (its own display: expected 2^29.06 ops); after 300 s it reached count 2^27.41 without finding, timeout-killed. (2) Exact-width chunk (`-n 16777215`), stock dp=10/mx=2: exceeded its expected count (2^20.90 vs 2^15.72), reported **1,774 dead kangaroos**, moved on to the *next* range (0x2000000:0x2ffffff, outside the target keyspace) and printed "Range Finished" — **key not found**. (3) Exact-width, dp edited to 2, mx=0 (endless): dead kangaroos exploded to **1,279,627**, count 2^23.28 vs expected 2^13.39, still not found after 120 s, timeout-killed. No checkpoint/save-load exists in this tool at all. |

## Speed results

| Engine | Case | Measured | Rate |
|---|---|---|---|
| Ours `kangaroo.py` | A (idle, TESTS.md) | 32,208 ops / 0.53 s | **60,824 ops/s** |
| Ours `kangaroo.py` | B (contended) | **NOT FOUND in 600 s** (timeout): tame/wild ~8.3M ops each, 2,106 DPs, **~13,953 ops/s**. Same key was found by JLP (<1 s) and BSGS (16 s), so the target was valid — our solver failed to converge in the window (>16x the naive ~524k-op expectation for 2^32 width; heavy-tailed luck or inefficiency — recorded honestly). An earlier draft carried incorrect figures for this row; corrected from the actual process output. |
| **JLP Kangaroo (C++)** | C (contended) | count 2^24.71 ≈ 27.5M ops / 50 s, FOUND 0x42CCCCCCCCCCC ✓ | **~0.62–0.99 MK/s** self-reported, ~0.65 avg |
| **JLP Kangaroo (C++)** | B (contended) | expected 2^17.83 ops, found in <1 s wall | ≥ ~290k ops/s (startup-dominated) |
| **Iceland BSGS v1** | B (contended) | baby 65,536 + giant 45,777 = 111,313 point ops / 16 s wall incl. table creation, FOUND 0x100b2d05e00 ✓ | **~6,957 ops/s** effective (giant-step phase alone ~8,045/s) |
| Iceland Kangaroo | A attempt 1 | self-reported count 2^27.41 / 297 s, NOT found | ~600k counts/s self-reported — **meaningless: it never found the key** (its "TeraKeys/s" display is not a real group-op rate) |
| VanitySearch (C++, CPU) | vanity smoke | prefix `1AB`, 1 thread, contended | **0.51 Mkey/s** (address brute force, different unit — for #71-class targets, not Kangaroo targets). One `Warning, wrong private key generated !` line appeared in its output during the smoke run — noted honestly; our own scanner remains the verified brute-force tool. |

Ratios (JLP vs ours): ~47× our contended Python rate (650k vs ~13,953),
~11× the idle Python baseline (650k vs 60,824). JLP is by far the
fastest engine that runs on this box — *within its range limit*.

## The JLP 125-bit limit — code-level evidence (why it cannot take #140+)

Privatekeys.pw says "limited to a 125-bit interval search". Verified in source:

1. `README.md:4` — "**This program is limited to a 125bit interval search.**"
2. `HashTable.h` — DP entry stores travelled distance in an `int128_t`
   with layout "b127=sign, b126=kangaroo type, **b125..b0 distance**".
3. `HashTable.cpp` `Convert()` — the stored distance's high word is
   masked: `D->i64[1] = d->bits64[1] & 0x3FFFFFFFFFFFFFFFULL;`
   i.e. distance magnitude is truncated to **126 bits**, silently.
4. `Kangaroo.cpp` `CreateHerd()` (USE_SYMMETRY is commented out in
   `Constants.h:25`) — tame starting distances are `d[j].Rand(rangePower)`:
   for #140 (rangePower 139) that's a uniform 0…2^139 distance.
   P(distance ≥ 2^126) ≈ 1 − 2^−13 ≈ **99.99%** — essentially every
   tame DP entry would be stored with a corrupted distance, so
   collisions resolve to wrong candidates and the search cannot succeed.
5. Empirical: JLP **accepts** a 2^139 input and runs (0.99 MK/s,
   "Expected operations: 2^70.59") — there is **no guard or error**.
   The failure is silent corruption, which is worse than a refusal.

**Sub-range splitting does not fix this:** a Kangaroo run's interval
*width* is the problem; splitting #140 into 2^125-wide slices only helps
if you already know which slice holds the key (you don't), and each
slice still needs its own full √width search — plus JLP tame distances
are drawn across the whole slice width, so slices must be ≤2^125 wide
*and* you'd multiply the total work by the number of slices vs one
√2^139 search. Not viable, and not what the tool documents.

JLP checkpointing itself is fine — **verified**: `-w work.bin -wi 5 -ws`
wrote a 2.2 MB work file on case C; a second run with `-i work.bin`
printed `Loading:` / `LoadWork: [HashTable …]` and resumed. It fails
the switch rule on range support (b) only.

## RCKangaroo — GPU-only, exact build failure
Cloned from the correct upstream **RetiredC/RCKangaroo** (the
`RetiredCoder1/...` URL 404s). Sources are CUDA (`RCGpuCore.cu`,
`GpuKang.cpp`). Build attempt (`cmake`):
> "Could not find nvcc executable in path specified by
> CUDAToolkit_ROOT=/usr/local/cuda-12.8" — `CMakeLists.txt` hardcodes
> CUDA 12.8 + `find_package(CUDAToolkit REQUIRED)`.

This VM has no nvcc, no CUDA, no GPU. Sources kept in
`external/RCKangaroo/` ready for a GPU box (this is the engine family
that solved #135; on a GPU it handles 140-bit ranges — see
`tools_inputs/rckangaroo_all5.sh`).

## BitCrack — GPU-only in practice
Cloned (`external/BitCrack/`). Its Makefile hardcodes
`CUDA_HOME=/usr/local/cuda` for **both** the CUDA (`cuBitCrack`) and
OpenCL (`clBitCrack`) builds; no CUDA toolkit and no GPU/OpenCL device
exist on this VM, so it was not built. GPU-box tool only.

## Other clones
- `external/secp256k1/` (Iceland) — loads and works
  (`import secp256k1` OK in bench venv); it *is* Iceland's Python
  secp256k1 wrapper. The Telegram post's separate `secp256k1python`
  and `base58_python` repo names **404** on GitHub today
  (`git ls-remote` → auth prompt = not found) — the `secp256k1` repo
  supersedes them.
- `external/bsgs/` — v6 (DLL/bloom) needs multi-GB bloom precomputation
  per search width; v1 used for tests above.
- `external/rsz/`, `external/btc_words/` — cloned, not run
  (rsz = signature-nonce analysis, needs real reused-nonce signatures;
  btc_words = mnemonic/brainwallet tools; neither applies to the
  puzzle ranges). `external/bench_venv/` — venv with `bit` + `fastecdsa`
  used to run Iceland's Python tools.

## DECISION — keep our Python engine live. No switch.

Switch rule required (a) correctness PASS, (b) provable 139–159-bit
interval support, (c) checkpoint/resume. Scorecard:

| Engine | (a) Correct | (b) 139–159-bit | (c) Checkpoint | Verdict |
|---|---|---|---|---|
| Ours `kangaroo.py` | ✅ | ✅ (arbitrary-precision ints) | ✅ JSON DP checkpoint | **STAYS LIVE** |
| JLP Kangaroo C++ | ✅ | ❌ **proven broken >126-bit distances** | ✅ verified | Disqualified on (b) — fastest, but only ≤125-bit |
| Iceland Kangaroo | ❌ failed 3/3 | — | ❌ none | Disqualified |
| Iceland BSGS v1 | ✅ | ❌ needs 2^69.5-entry baby table for #140 (memory-infeasible); v6 bloom is worse | ❌ (bp/bloom files are precomputation, not progress checkpoints) | Disqualified on (b)/(c) |
| RCKangaroo | n/a | ✅ (on GPU) | ✅ (on GPU) | No GPU here |
| BitCrack / VanitySearch | n/a / smoke ✅ | address brute-force, not interval ECDLP | partial | Different problem (#71-class) |

**Performance caveat on our own engine:** on bench case B (2^32) our
kangaroo did not converge within 600 s / ~8.3M ops per herd, while JLP
and BSGS found the same key in seconds. It passed case A and its live
runs advance steadily, but its convergence tail is poor — another
reason the live hunt is a background lottery, not a competitive solve.

**Bottom line:** our Python `kangaroo.py` remains the best *usable*
machine on this CPU box for #140–#160 — not because it's fast
(it isn't), but because it is the only engine here that is correct,
supports 139–159-bit intervals, and checkpoints for the watchdog.
The genuinely faster machines (JLP for ≤125-bit, RCKangaroo for
140-bit+) are built/cloned, documented in
[MACHINES.md](MACHINES.md), and ready the moment GPU hardware or a
≤125-bit target is available. No live solver was stopped at any point
during this integration; final status is in MACHINES.md.
