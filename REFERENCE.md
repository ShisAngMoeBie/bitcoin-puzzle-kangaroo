# REFERENCE — Bitcoin Puzzle, distilled from privatekeys.pw

**Source:** https://privatekeys.pw/puzzles/bitcoin-puzzle-tx
**Fetched:** 2026-11-10 (main page, the Bitcoin Puzzle Directory
https://privatekeys.pw/bitcoin-puzzle, its CSV export
https://privatekeys.pw/bitcoin-puzzle/export, and the per-address pages for
#140/#145/#150). This is the user-designated legit reference for this toolkit.
Cross-check of our running config against it: see **CROSSCHECK.md** —
**all fields MATCH, no solver was restarted.**

## The puzzle at a glance

- **Creator:** `saatoshi_rising` · **Created:** 2015-01-15
- **Status (per source):** PARTIALLY SOLVED — total prize 988.498 BTC,
  85.498 BTC solved, **903 BTC remaining**
- Creator's own description (Bitcointalk, quoted on the page): *"There is no
  pattern. It is just consecutive keys from a deterministic wallet (masked
  with leading 000...0001 to set difficulty). It is simply a crude measuring
  instrument of the cracking strength of the community."*
- Design: one private key was picked from each range
  `2^(n-1) ≤ key < 2^n` for puzzle *n*, and the corresponding address was
  funded with a reward growing with *n*. Originally 256 addresses;
  see the 2017 consolidation below — the effective series is #1–#160.

## Solved / unsolved status (per source)

- **Solved:** #1–70, plus #75, #80, #85, #90, #95, #100, #105, #110, #115,
  #120, #125, #130, **#135** — i.e. every puzzle up to #70 and every
  5th puzzle up to #135.
- **Unsolved with exposed pubkey (Kangaroo/BSGS-attackable):**
  **#140, #145, #150, #155, #160** ← this toolkit's live targets.
- **Lowest unsolved without exposed pubkey:** **#71** (7.1 BTC) — brute
  force only.
- Full per-puzzle table (status, hex range, address, BTC, hash160, pubkey
  where exposed, private key where solved) is the site's CSV export:
  https://privatekeys.pw/bitcoin-puzzle/export and the directory:
  https://privatekeys.pw/bitcoin-puzzle

## History timeline (per source)

| Date | Event |
|---|---|
| 2015-01-15 | A transaction distributed funds across 256 Bitcoin addresses — the puzzle is created. |
| 2017-07-11 | Funds from addresses #161–#256 were moved to the same number of addresses in the lower range, increasing their rewards. Reason (per source): P2PKH uses a 160-bit HASH160, so above #160 a wider key range adds no corresponding security — different private keys can map to pubkeys with the same 160-bit hash. |
| 2019-06-01 | **The pubkey exposure:** the creator spent 1,000 satoshis from each of #65, #70, #75, #80, #85, #90, #95, #100, #105, #110, #115, #120, #125, #130, #135, #140, #145, #150, #155, #160. Spending reveals the public key on-chain, probably (per source) to compare cracking difficulty for exposed-pubkey vs hash-only addresses. |
| 2023-04-16 | Rewards for the unsolved puzzles were increased tenfold (probably by the owner): from 6.6 BTC (#66) / 6.7 BTC (#67) up to 16 BTC (#160). |
| 2024-09-12 | #66 solved (6.6 BTC) — **and partly stolen via mempool replacement** (see Claiming lesson). |
| 2025-02-21 | #67 solved (6.7 BTC) — claimed via a transaction mined directly, not broadcast to the public mempool. |
| 2025-04-06 | #68 solved (6.8 BTC) — same private-claim method as #67. |
| 2025-04-30 | #69 solved (6.9 BTC) — key sat at only 0.72% of its range — **but the prize was stolen** after a public broadcast (see Claiming lesson). |
| 2026-07-28 | **#135 solved (13.5 BTC) by RetiredCoder** — *"finally I solved #135, it took about 5 months on 200 GPUs. It was... long. I quit, officially. Happy solving #140 without me."* He also announced updating **RCKangaroo** with complete sources for the ASM turbo kernels, and publishing #135's private key later via another mini-puzzle. |

## Why exposed pubkeys change everything

For a normal (hash-only) address, all a solver sees is
`HASH160(pubkey)`; finding the key means trying private keys one by one —
work proportional to the **range size** (2^(n-1) expected tries for puzzle *n*).

Once a pubkey is exposed (the 2019 spend), the problem becomes an
**interval discrete logarithm**: find *k* in a known interval with
`pubkey = k·G`. Pollard's Kangaroo and Baby-Step Giant-Step solve that in
≈ **√range** operations — for #140 that's ~2^70 instead of ~2^139.
That square root is why every solved puzzle from #75 up fell to
Kangaroo-type attacks, and why #140 is the flagship remaining target.
It is still astronomically large for a CPU — #135 took ~200 GPUs ~5 months.

## The page's own strategy advice

> *"Currently, it is better to focus on solving puzzle #71 (due to its
> narrower keyspace) or #140 (utilizing the Baby-step giant-step or
> Pollard's kangaroo algorithm because of the exposed public key)."*

The page also lists, as automation routes: its own Bitcoin Puzzle Solver,
browsing the private-keys directory of #71 and generating random keys in
#71's keyspace (both flagged "not highly effective"), the tools below, and
joining a collective solving pool.

## All tools & methods from the reference (ready files in `tools_inputs/`)

### 1. KeyHunt — CPU (github.com/albertobsd/KeyHunt)
BSGS mode for an exposed-pubkey puzzle — input file contains **just the
pubkey hex**:
```bash
./keyhunt -m bsgs -f 140.txt -b 140 -R
# 140.txt contains:
031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640
```
rmd160 mode for #71 — input file contains the address's **hash160**:
```bash
./keyhunt -m rmd160 -f 71.rmd -b 71 -l compress -R
# 71.rmd contains:  f6f5431d25bbf7b12e8add9af5e3475c44a0a5b8
```
→ Generated for all 5 targets: `tools_inputs/{140,145,150,155,160}.txt`,
`tools_inputs/71.rmd`, and `tools_inputs/keyhunt_commands.sh` (BSGS for all
5 with `./keyhunt -m bsgs -f tools_inputs/<n>.txt -b <n> -R`).

### 2. RCKangaroo — GPU (by RetiredCoder, the #135 solver)
```bash
RCKangaroo.exe -dp 16 -range 139 -start 80000000000000000000000000000000000 \
  -pubkey 031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640
```
`-range` is *bits−1* (139 for #140) and `-start` is `2^(bits−1)` in hex
(2^139 — verified programmatically). RetiredCoder released the complete
ASM turbo kernel sources with the #135 solve announcement.
→ All 5 commands: `tools_inputs/rckangaroo_all5.sh` (dp 16, starts
generated as `2^(n-1)` hex and double-checked). **No GPU on this VM** —
these are copy-ready for a GPU box/pool.

### 3. BitCrack — GPU
```bash
xxBitCrack.exe --keyspace 400000000000000000:7fffffffffffffffff \
  -c 1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU
```
The keyspace is `2^70 : 2^71−1` in hex (verified programmatically).
→ `tools_inputs/bitcrack_71.sh`.

### 4. JeanLucPons Kangaroo — GPU (legacy)
```bash
./Kangaroo -gpu 125.txt
# 125.txt (start / end / pubkey, one per line):
10000000000000000000000000000000
1fffffffffffffffffffffffffffffff
0233709eb11e0d4439a729f21c2c443dedb727528229713f0065721ba8fa46f00e
```
⚠️ The original Kangaroo is **limited to a 125-bit interval** — fine for
#125-class targets, **not usable as-is for #140+**. Superseded in practice
by RCKangaroo. → Example file kept at
`tools_inputs/kangaroo_jlp_125_example.txt`.

### 5. Collective solving pools
The page's final method: join one of the collective solving pools, which
split a puzzle's range among many GPUs and share the search (and handle
the claiming problem below professionally). Our `puzzles.json` parameters
are pool-compatible — same pubkey/range a pool would ask for.

## ⚠️ Claiming lesson — mempool theft (from the same history)

**Finding a key is not the finish line. Claiming it wrong loses the prize.**

- **#66 (2024-09-12):** the solver broadcast the spending transaction to
  the public mempool. Bots saw the revealed pubkey, derived/replaced the
  transaction, and diverted **5.94 of the 6.6 BTC** to another address;
  a third address took the remaining 0.66 BTC.
- **#69 (2025-04-30):** same pattern — public broadcast, transaction
  replaced multiple times, and the **full prize was ultimately stolen**
  by `15g7XH…`.
- **#67 / #68 (2025):** solved *and kept* — the claiming transaction was
  **mined directly without first being broadcast to the public mempool**.

**Rule for any find from this toolkit:** never broadcast a claim to the
public mempool. Submit it through a **private relay / direct-to-miner
channel (e.g. MARA Slipstream)**, pre-signed and ready, ideally with the
destination prepared in advance. This guidance is also baked into this
toolkit's daily status report job, so a `FOUND.txt` alert comes with the
warning attached. Until the claim is confirmed on-chain via a private
route, treat the found key as a live secret: it lives only in
`runs/<n>/FOUND.txt`.

## Top solvers (per source)

| # | Solver | Puzzles solved | Total BTC |
|---|---|---|---|
| 1 | RetiredCoder | 4 | 40.2 |
| 2 | Kowala | 2 | 13.5 |
| 3 | bc1qlp0z45ctphhz0kywpmw3x2kjy7umhyfawxctah (#69's finder) | 1 | 6.9 |
| 4 | 1Jvv4yWkE9MhbuwGUoqFYzDjRVQHaLWuJd (#66's finder) | 1 | 6.6 |
| 5 | zielar | 6 | 4.68 |
| 6 | pikachunakapika | 5 | 4.0 |
| 7 | 1AqEgLuT4V2XL2yQ3cCzjMtu1mXtJLVvww | 3 | 1.68 |
| 8 | LBC | 4 | 1.173 |
| 9 | 57fe | 1 | 1.05 |
| 10 | 125CWto9maJWb8eg7HGFrSGQRxFH7rR7PD | 1 | 1.0 |

## Links from the reference

- Original puzzle post (Bitcointalk): "Bitcoin puzzle transaction ~32 BTC
  prize to who solves it" + the challenge discussion archives on
  Bitcointalk ("Overview of key cracking tools for 32BTC puzzle",
  "Solving ECDLP with Kangaroos: Part 1 + 2 + RCKangaroo")
- RetiredCoder's mini-puzzles for #120 / #125 / #130 keys and mini-puzzles
  #4–#7 — all SOLVED (Bitcointalk), plus an 80-bit private-key puzzle
- The page's extra data views: Private Key Positions, Solve Times,
  Solutions Over Time, and an Odds Calculator (search-time estimator)

## Second source — Telegram @bitcoin_keys post #360775 (#Tools index)

**Source:** https://t.me/bitcoin_keys/360775 — channel "Bitcoin
private keys & crypto puzzles" (@bitcoin_keys, the privatekeys.pw
community channel), post by "Seraphim…", **edited Aug 5, 2022**.
It is a pinned-style tools/reading index — **no keys, addresses, or
puzzle numbers in the post itself**. Tool list from the post:

- Iceland2k14 Python tools: **Kangaroo**
  (github.com/iceland2k14/kangaroo), **BSGS**
  (github.com/iceland2k14/bsgs), **rsz**, **btc_words** (mnemonic),
  **secp256k1** / secp256k1python, base58_python
- **BitCrack** (github.com/brichard19/BitCrack, incl. CUDA 10 release)
- **VanitySearch** (github.com/JeanLucPons/VanitySearch)
- Reading list: Satoshi Nakamoto Institute, Mastering Bitcoin,
  Hacking Bitcoin, Mastering Monero, brainwallets, coin control/
  privacy, quantum computing (channel posts), plus explorer/tool
  links (mempool.space, blockchain.com, BlockCypher, Ian Coleman BIP39)

**Integration outcome (2026-11-10):** all CPU-relevant repos were
cloned into `external/`, security-inspected, correctness-tested on
the planted key, and benchmarked — see **BENCHMARK.md** and the
ranking in **MACHINES.md**. Headlines: JLP Kangaroo (the C++ engine
family behind VanitySearch) is the fastest CPU engine built here
(~0.65 MK/s) but is code-proven limited to ≤125-bit intervals;
Iceland Kangaroo failed correctness; Iceland BSGS passed but is
memory-infeasible at 139-bit widths; no engine displaced our live
`kangaroo.py` for #140–#160.

## What this means for our running hunt

- Our 5 CPU Kangaroo solvers target exactly the page's exposed-pubkey
  remainder list; #140 is the page's recommended Kangaroo focus.
- On a GPU/pool upgrade path, use the RCKangaroo commands in
  `tools_inputs/` unchanged — they were cross-checked against this
  reference (CROSSCHECK.md).
- #71 remains the recommended brute-force target if CPU/GPU brute-force
  capacity appears; inputs for KeyHunt-rmd160 and BitCrack are ready.
