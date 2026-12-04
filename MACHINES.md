# MACHINES.md — every solver machine we have, ranked

Built/tested 2026-11-10 on Muse's VM (4 vCPU EPYC, ~1.5 effective
shared cores, 7.7 GB RAM, no GPU). Full evidence: [BENCHMARK.md](BENCHMARK.md).
All speeds single-threaded, measured **under live-hunt contention**
unless marked idle.

## Ranking for the live targets (#140–#160, 139–159-bit intervals)

| # | Machine | Speed (measured) | Range support | Checkpoint | Hardware | Status |
|---|---|---|---|---|---|---|
| 1 | **Ours — `kangaroo.py`** (Python/coincurve) | 60,824 ops/s idle; ~6–8k ops/s each when 5 targets share the box | **Unlimited** (bignum) | ✅ JSON DP ckpt, watchdog-managed | CPU | 🟢 **LIVE on all 5** |
| 2 | **JLP Kangaroo v2.2** (C++, `external/JLP-Kangaroo/kangaroo`) | **~0.65 MK/s** contended (~11× idle Python, ~47× contended Python) | ❌ **≤125-bit only** (126-bit distance truncation — see BENCHMARK.md) | ✅ work files verified (`-w/-i/-wi/-ws`) | CPU or GPU | 🟡 Built & fastest — ready for any ≤125-bit interval target; **cannot** take #140+ |
| 3 | **Iceland BSGS v1** (Python/fastecdsa, `external/bsgs/v1_fastecdsa/`) | ~6,957 ops/s effective on 2^32 | Any width in theory; memory = √width entries → infeasible ≥ ~2^40 wide on this RAM | ❌ | CPU | 🟡 Correct on tests; useful for small intervals / verification |
| 4 | **RCKangaroo** (RetiredC, `external/RCKangaroo/`) | — (the #135-solving engine class; ~GH/s–TH/s on GPU rigs) | ✅ 140-bit+ (GPU) | ✅ (GPU) | **CUDA GPU required** — build fails here: no nvcc / `/usr/local/cuda-12.8` | 🔴 Sources ready for a GPU box; commands in `tools_inputs/rckangaroo_all5.sh` |
| 5 | Iceland Kangaroo (`.so` blob, `external/kangaroo/`) | ~600k self-reported counts/s (unreliable display) | Chunked wrapper | ❌ none | CPU | 🔴 **Failed correctness 3/3** on the planted key — do not use |
| — | VanitySearch (C++, `external/VanitySearch/VanitySearch`) | 0.51 Mkey/s (1 thread, contended) | Address brute force (not ECDLP) — #71-class | partial | CPU/GPU | 🟡 Built; smoke-tested; our `scanner.py` (23.8k keys/s idle, checkpointed) stays primary |
| — | BitCrack (`external/BitCrack/`) | — | Address brute force | partial | CUDA/OpenCL GPU (Makefile hardcodes `/usr/local/cuda`) | 🔴 Not built — no GPU |
| — | Iceland secp256k1 (`external/secp256k1/`) | library, loads OK | — | — | CPU | 🟡 Engine library under Iceland tools |
| — | Iceland rsz / btc_words (`external/rsz/`, `external/btc_words/`) | — | Signature-nonce / mnemonic tools — don't apply to puzzle ranges | — | CPU | ⚪ Cloned, not run |

## Build recipes (for reproducing on this box)
- JLP Kangaroo: `make CXXFLAGS="-m64 -mssse3 -Wno-unused-result -Wno-write-strings -O2 -I. -include cstdint -include cstring -include cstdlib"`
  (stock Makefile fails on g++ 13 — missing `<cstdint>` includes).
- VanitySearch: same `-include cstdint -include cstring` CXXFLAGS fix.
- Iceland Python tools: `external/bench_venv/` (`pip install bit fastecdsa`).

## Final live status (end of integration, 2026-11-10)
```
#140 RUNNING pid 4478  ops=15,998,691 rate ~6,437 ops/s
#145 RUNNING pid 4483  ops=15,910,537 rate ~6,406 ops/s
#150 RUNNING pid 4495  ops=15,474,644 rate ~6,231 ops/s
#155 RUNNING pid 4500  ops=15,627,949 rate ~6,300 ops/s
#160 RUNNING pid 4562  ops=14,983,313 rate ~6,103 ops/s
```
(Rates dipped from ~7–8k to ~6.1–6.4k during benchmarking because the
benchmarks shared the CPU; no solver was stopped or restarted.)
Watchdog (5-min cron) untouched and healthy. Nothing found yet.
