#!/usr/bin/env python3
"""Verify every pubkey in puzzles.json actually derives its puzzle address,
and verify the SOLVED #135 test vector (privkey -> pubkey -> address).
Run:  .venv/bin/python verify_pubkeys.py
Exit code 0 only if everything matches."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btc import address_from_pubkey_bytes, pubkey_object, addresses_fast

here = os.path.dirname(os.path.abspath(__file__))
ok = True

# --- solved #135 test vector (NOT a live target) ---
priv135 = int("0000000000000000000000000000006d9392a16883f90903d5f78da57af07eb2", 16)
exp_pub135 = "02145d2611c823a396ef6712ce0f712f09b9b4f3135e3e0aa3230fb9b6d08d1e16"
# NOTE: the address circulated in the task handoff ended "...VPJyw2Z", which
# has an INVALID base58 checksum. privatekeys.pw lists the compressed address
# for this exact key as "...VPJyw2v" -- that is what correct derivation gives.
exp_addr135 = "16RGFo6hjq9ym6Pj7N5H7L1NR1rVPJyw2v"
pub135 = pubkey_object(priv135).format(True).hex()
addr135 = addresses_fast(priv135)[0]
print(f"#135 test vector: pubkey {'MATCH' if pub135 == exp_pub135 else 'MISMATCH ' + pub135}")
print(f"#135 test vector: address {'MATCH' if addr135 == exp_addr135 else 'MISMATCH ' + addr135} ({addr135})")
ok &= (pub135 == exp_pub135 and addr135 == exp_addr135)

# --- the 5 live kangaroo targets ---
with open(os.path.join(here, "puzzles.json")) as f:
    targets = json.load(f)["kangaroo_targets"]
for t in targets:
    got = address_from_pubkey_bytes(bytes.fromhex(t["pubkey_compressed"]))
    match = got == t["address"]
    ok &= match
    print(f"#{t['puzzle']}: pubkey -> {got} {'MATCH' if match else 'MISMATCH exp ' + t['address']}")

print("ALL VERIFIED" if ok else "SOME FAILED")
raise SystemExit(0 if ok else 1)
