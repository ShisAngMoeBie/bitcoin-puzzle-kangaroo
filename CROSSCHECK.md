# CROSSCHECK — puzzles.json vs privatekeys.pw (2026-11-10)

**Reference:** https://privatekeys.pw/puzzles/bitcoin-puzzle-tx (main page),
https://privatekeys.pw/bitcoin-puzzle (directory),
https://privatekeys.pw/bitcoin-puzzle/export (CSV export — columns
`id,status,range_min,range_max,address,btc_value,hash160_compressed,public_key,private_key`),
plus per-address pages for #140/#145/#150.
**Method:** every field compared as strings/numbers, *and* re-derived
locally with this toolkit's `btc.py` (secp256k1 via coincurve):
pubkey → address, pubkey → hash160, address (base58check-decoded) → hash160,
and range checked against the definitional `2^(n-1) … 2^n−1`. Local crypto
does not depend on trusting the site.
**Result: ALL MATCH — no mismatch found, no config change, no solver restarted.**

## The 5 running targets

| Puzzle | Status @pkpw | Address | Pubkey | BTC | Range min (hex = 2^(n−1)) | Range max (hex = 2^n−1) | pubkey→address (local) | pubkey→hash160 = pkpw | address→hash160 = pkpw |
|---|---|---|---|---|---|---|---|---|---|
| 140 | unsolved — MATCH | MATCH | MATCH | 14 — MATCH | `80000000000000000000000000000000000` — MATCH | `fffffffffffffffffffffffffffffffffff` — MATCH | MATCH | MATCH (`ffbb35a7…c8e3d1a`) | MATCH |
| 145 | unsolved — MATCH | MATCH | MATCH | 14.5 — MATCH | `1000000000000000000000000000000000000` — MATCH | `1ffffffffffffffffffffffffffffffffffff` — MATCH | MATCH | MATCH (`5abf3693…8a729`) | MATCH |
| 150 | unsolved — MATCH | MATCH | MATCH | 15 — MATCH | `20000000000000000000000000000000000000` — MATCH | `3fffffffffffffffffffffffffffffffffffff` — MATCH | MATCH | MATCH (`e08c4d3b…aa3f24`) | MATCH |
| 155 | unsolved — MATCH | MATCH | MATCH | 15.5 — MATCH | `400000000000000000000000000000000000000` — MATCH | `7ffffffffffffffffffffffffffffffffffffff` — MATCH | MATCH | MATCH (`6b8b7830…b992e4`) | MATCH |
| 160 | unsolved — MATCH | MATCH | MATCH | 16 — MATCH | `8000000000000000000000000000000000000000` — MATCH | `ffffffffffffffffffffffffffffffffffffffff` — MATCH | MATCH | MATCH (`e84818e1…099292`) | MATCH |

Full values behind the abbreviated hash160s / ranges are in the CSV export
row for each puzzle and in `puzzles.json`; the comparison script compared
complete strings, not the abbreviations shown here. Decimal ranges in
`puzzles.json` were also checked: `start_dec == int(range_min_hex) == 2^(n−1)`
and `end_dec == int(range_max_hex) == 2^n − 1` for all 5 — MATCH.

Verbatim reference values (from the export / main page):

| Puzzle | Address (pkpw) | Pubkey (pkpw) |
|---|---|---|
| 140 | 1QKBaU6WAeycb3DbKbLBkX7vJiaS8r42Xo | `031f6a332d3c5c4f2de2378c012f429cd109ba07d69690c6c701b6bb87860d6640` |
| 145 | 19GpszRNUej5yYqxXoLnbZWKew3KdVLkXg | `03afdda497369e219a2c1c369954a930e4d3740968e5e4352475bcffce3140dae5` |
| 150 | 1MUJSJYtGPVGkBCTqGspnxyHahpt5Te8jy | `03137807790ea7dc6e97901c2bc87411f45ed74a5629315c4e4b03a0a102250c49` |
| 155 | 1AoeP37TmHdFh8uN72fu9AqgtLrUwcv2wJ | `035cd1854cae45391ca4ec428cc7e6c7d9984424b954209a8eea197b9e364c05f6` |
| 160 | 1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv | `02e0a8b039282faf6fe0fd769cfbc4b6b4cf8758ba68220eac420e32b91ddfa673` |

The #140 pubkey is confirmed a second time in the main page's own
KeyHunt-BSGS and RCKangaroo examples — identical string in all three places.

## #71 (brute-force reference target, not currently running)

| Field | privatekeys.pw | Local / definitional check | Result |
|---|---|---|---|
| Status | unsolved | — | MATCH |
| Address | 1PWo3JeB9jrGwfHDNpdGK54CRas7fsVzXU | base58check checksum valid | MATCH |
| BTC | 7.1 | — | MATCH |
| Range min | `400000000000000000` (hex) | == 2^70 | MATCH |
| Range max | `7fffffffffffffffff` (hex) | == 2^71 − 1 | MATCH |
| hash160 (compressed) | `f6f5431d25bbf7b12e8add9af5e3475c44a0a5b8` (also the main page's `71.rmd` content) | address decoded locally → same hash160 | MATCH |
| Pubkey | *(none — not exposed)* | — | consistent with brute-force-only status |

## #135 (solved — test vector only, NOT a target)

| Field | privatekeys.pw | Local check | Result |
|---|---|---|---|
| Status | solved — listed among found keys on the main page; **absent from the unsolved CSV export** | — | MATCH |
| Solved | 2026-07-28 by RetiredCoder, ~5 months on 200 GPUs | — | consistent with prior verification |
| Private key (published) | `0000000000000000000000000000006d9392a16883f90903d5f78da57af07eb2` | → pubkey `02145d2611c823a396ef6712ce0f712f09b9b4f3135e3e0aa3230fb9b6d08d1e16` | MATCH (`verify_pubkeys.py`) |
| Address | 16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v | derived locally from the key | MATCH |

## Conclusion

**Zero mismatches.** `puzzles.json` (originally sourced from
btcpuzzlesearch.com) agrees field-for-field with privatekeys.pw and with
local cryptographic derivation. The 5 running Kangaroo solvers are hunting
the correct pubkeys, in the correct ranges, for the correct addresses —
**no restart was needed or performed.**
