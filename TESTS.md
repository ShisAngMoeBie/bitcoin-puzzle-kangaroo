# Test Evidence — all run on Muse's VM, 2026-11-10

Backend: coincurve 21.0.0 in `.venv`. Nothing below is claimed without a run.

## 0. Address-code sanity (known vectors)

```
$ .venv/bin/python -c "addresses_fast(1) / addresses_pure(1)"
fast == pure == ('1BgGZ9tcN4rm9KBzDn7KprQz87SZ26SAMH',   # privkey 1, compressed (canonical)
                 '1EHNa6Q4Jz2uvNExL497mE43ikXhwF6kZm')   # privkey 1, uncompressed (canonical)
```

## 1. Kangaroo — PRIMARY deliverable ✅

Self-made interval puzzle in a 2^25-wide frame (range 16777216 … 33554431),
planted key 18011783 (0x112d687), pubkey
`032ac492e460d981b8fed73074b8e7a36ddda0ea0443c73e5c1fb78e800fcb4e0f`:

```
$ .venv/bin/python kangaroo.py --pubkey 032ac492e460d981b8fed73074b8e7a36ddda0ea0443c73e5c1fb78e800fcb4e0f \
    --start 16777216 --end 33554431 --dp 8 --checkpoint /tmp/kang_test_ckpt.json
backend=coincurve range_width=2^23.. dp_bits=8 expected_ops~8,190 (sqrt scale)
done: ops=32208 dps=129 time=0.53s rate=60,824 ops/s
FOUND private key: 18011783 (0x112d687) verified=True
```
Multithread variant (`--threads 4`): also FOUND 18011783 verified=True,
ops=49473, 2.65s, 18,697 ops/s (slower on this small case — lock/GIL).

## 2. Scanner sequential (fast path) ✅

Same planted key, target = its compressed address
`1LMmyyZNJZvbk2QMC4WQsTVXtFNUs2ewVE`, scanned from the range start:

```
$ .venv/bin/python scanner.py --start 16777216 --end 33554431 \
    --target 1LMmyyZNJZvbk2QMC4WQsTVXtFNUs2ewVE --mode sequential
done: run_checked=1,234,567 total_checked=1,234,567 time=51.82s rate=23,823 keys/s
FOUND private key 18011783 (0x112d687) address=1LMmyyZNJZvbk2QMC4WQsTVXtFNUs2ewVE
```
(Checked count = 18011783 − 16777216 = 1,234,567 exactly, as expected.)

## 3. Scanner random mode ✅
Range 1000…20999, planted key 12345, `--seed testseed --limit 60000`:
found 12345 (0x3039), address `12vieiAHxBe4qCUrwvfb2kRkDuc8kQ2VZ2`,
37,014 checked, 4.08s, 9,069 keys/s.

## 4. Scanner pure-Python fallback ✅
Range 54000…55000, `--pure-python`, planted key 54321:
found 54321 (0xd431), address `1LyU4sEBhtK4Qw3LxVErNSnWDNUebk4iRk`,
322 checked, 3.20s, 101 keys/s.

## 5. Checkpoint / resume ✅
Sequential scan with `--limit 5000` wrote checkpoint
`{"next_key": "16782216", "checked": 5000}`; re-running printed
`[checkpoint] resumed at next_key=16782216 counter=0 checked=5,000`.

## 6. Pubkey verification for the 5 live targets + #135 test vector ✅

```
$ .venv/bin/python verify_pubkeys.py
#135 test vector: pubkey MATCH
#135 test vector: address MATCH (16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v)
#140: pubkey -> 1QKBaU6WAeycb3DbKbLBkX7vJiaS8r42Xo MATCH
#145: pubkey -> 19GpszRNUej5yYqxXoLnbZWKew3KdVLkXg MATCH
#150: pubkey -> 1MUJSJYtGPVGkBCTqGspnxyHahpt5Te8jy MATCH
#155: pubkey -> 1AoeP37TmHdFh8uN72fu9AqgtLrUwcv2wJ MATCH
#160: pubkey -> 1NBC8uXJy1GiJ6drkiZa1WuKn51ps7EPTv MATCH
ALL VERIFIED
```
Pubkey source: btcpuzzlesearch.com/puzzle/<n> pages, fetched 2026-11-10;
verification itself is local cryptography (pubkey → hash160 → base58check),
so it does not depend on trusting that site.
#135 note: the handoff's address ending `…VPJyw2Z` fails base58 checksum;
the solved key derives `…VPJyw2v` (matches privatekeys.pw). See README.

## 7. Multi-target runner ✅
- `runner.py start --dry-run` prints correct per-puzzle kangaroo commands
  (pubkeys, decimal ranges, per-puzzle checkpoint/FOUND paths) for all 5.
- `./run_all5.sh status` lists all 5 with btc / expected ops / run state.
- Live smoke test, `runner.py start 140`, ~8 s, then `runner.py stop 140`:
  solver ran the real #140 target at 35,011 ops/s, 286,477 ops total
  (0 DPs yet — correct: DP bits = 32, so a DP is expected only every ~2^32
  ops), responded to SIGINT by saving `runs/140/checkpoint.json`
  (`{"ops": 286477, "dp_bits": 32, "dp": {}}`), and status afterwards
  correctly reported `#140: not running ops=286477 dps=0`. Full log is in
  `runs/140/log.txt`. This was a smoke test only — no long run was left
  running, per instructions.

## 8. Checkpoint flaw found by an overnight VM reboot — fixed ✅ (2026-11-10)

Evidence: VM rebooted 2026-11-09 22:36 UTC (`uptime` boot time; watchdog
22:31 pass saw pids 1699–1725 alive, 22:36:46 pass found all 5 dead and
revived them as pids 1651–1681 by 22:36:57 — watchdog worked). But the
restart was NOT a true resume: checkpoints only saved on 5000 DPs or
SIGINT, and DPs = 0 everywhere (DP expected only every ~2^32 ops for #140,
~2^40 for #160), so only #140/#160 even had a checkpoint file (ops 286,477
/ 79,570, from earlier SIGINT smoke tests); #145/#150/#155 had none.
Worse, each herd's walk is deterministic (fixed jump table + fixed start
points), so a hard reboot replays the same walk from the start — no DP
had been collected, so no stored progress was lost, but the pre-reboot
run's walk had to be replayed.

Fix (kangaroo.py): checkpoint now also saves every `--checkpoint-ops`
(default 500,000) group ops, and the checkpoint includes each herd's live
point+distance, so a resume continues the walks mid-flight. Old-format
checkpoints (no `herds`) still load.
- Planted-key test (2^24–2^25, key 18011783): still FOUND verified=True
  (33,709 ops with the patched file; 33,011 ops re-run from the live path).
- SIGKILL test (2^32 range): checkpoint after `kill -9` held ops=37,231
  with 2 herds; relaunch printed `[checkpoint] resumed: 0 DPs, 37231 ops,
  2 herds` and continued to ops=132,017.
- Old-format test (real #140 range + its 286,477-op checkpoint): resumed
  `0 DPs, 286477 ops, 0 herds`, then saved with 2 herds at ops=400,001.
- Live deploy 2026-11-10 ~00:10 UTC: graceful stop saved ~41.7–43.9M ops
  per puzzle; all 5 restarted on the patched code (pids 8020–8024);
  ~2 min later every checkpoint.json carried 2 herds with advancing ops,
  and a manual watchdog pass reported all 5 OK, found=none.
