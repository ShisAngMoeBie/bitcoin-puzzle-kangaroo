#!/usr/bin/env python3
"""Brute-force scanner for Bitcoin Puzzle instances WITHOUT a known pubkey
(e.g. #71). Scans a private-key interval, derives compressed AND
uncompressed P2PKH addresses for every key, checks them against a target
address set.

Modes:
  sequential -- start, start+1, ... (fast path: incremental point addition
                pub += G each step, ~tens of thousands of keys/s in C via
                coincurve; pure-Python fallback derives each key from
                scratch and is only suitable for small correctness tests)
  random     -- deterministic keyed pseudo-random order:
                key_i = start + SHA256(seed:i) mod width. Reproducible and
                resumable from the counter alone, never repeats a checkpoint
                position the way a saved RNG state would risk doing.

Checkpointing: JSON file with the next sequential key / random counter,
updated every --checkpoint-interval keys and on Ctrl-C. Resume by simply
re-running with the same --checkpoint (use --no-resume to start over).
"""
import argparse, hashlib, json, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btc import (parse_int, HAVE_COINCURVE, address_from_pubkey_bytes,
                 addresses_pure)

if HAVE_COINCURVE:
    import coincurve

def load_targets(args):
    targets = set(args.target or [])
    if args.targets_file:
        with open(args.targets_file) as f:
            targets |= {ln.strip() for ln in f if ln.strip() and not ln.startswith("#")}
    if not targets:
        raise SystemExit("no targets: pass --target ADDR (repeatable) or --targets-file")
    return targets

def save_ckpt(path, state):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, path)

def main():
    ap = argparse.ArgumentParser(description="Brute-force Bitcoin Puzzle scanner (no pubkey)")
    ap.add_argument("--start", required=True, help="range start (dec or 0x)")
    ap.add_argument("--end", required=True, help="range end, inclusive (dec or 0x)")
    ap.add_argument("--target", action="append", help="target P2PKH address (repeatable)")
    ap.add_argument("--targets-file")
    ap.add_argument("--mode", choices=["sequential", "random"], default="sequential")
    ap.add_argument("--seed", default="bitcoin-puzzle", help="seed for random mode")
    ap.add_argument("--checkpoint", default="scanner_checkpoint.json")
    ap.add_argument("--checkpoint-interval", type=int, default=20000)
    ap.add_argument("--report-interval", type=int, default=20000)
    ap.add_argument("--limit", type=int, default=None, help="max keys to check this run (testing)")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--found-file", default="FOUND.txt")
    ap.add_argument("--pure-python", action="store_true", help="force slow fallback (testing)")
    a = ap.parse_args()

    start, end = parse_int(a.start), parse_int(a.end)
    if not (1 <= start <= end):
        ap.error("need 1 <= start <= end")
    width = end - start + 1
    targets = load_targets(a)
    fast = HAVE_COINCURVE and not a.pure_python
    print(f"backend={'coincurve' if fast else 'pure-python (SLOW)'} mode={a.mode} "
          f"width={width:,} targets={len(targets)}", flush=True)

    # ---- resume state ----
    checked = 0
    next_key = start          # sequential cursor
    counter = 0               # random cursor
    if a.checkpoint and os.path.exists(a.checkpoint) and not a.no_resume:
        try:
            with open(a.checkpoint) as f:
                ck = json.load(f)
            if int(ck["start"]) == start and int(ck["end"]) == end and ck["mode"] == a.mode:
                next_key, counter, checked = int(ck["next_key"]), int(ck["counter"]), int(ck["checked"])
                print(f"[checkpoint] resumed at next_key={next_key} counter={counter} checked={checked:,}", flush=True)
        except Exception as e:
            print(f"[checkpoint] ignoring unreadable checkpoint: {e}", flush=True)

    def persist():
        if a.checkpoint:
            save_ckpt(a.checkpoint, {"start": str(start), "end": str(end), "mode": a.mode,
                                     "next_key": str(next_key), "counter": counter, "checked": checked})

    def report_hit(priv, addr):
        print(f"FOUND private key {priv} (0x{priv:x}) address={addr}", flush=True)
        with open(a.found_file, "w") as f:
            f.write(f"private_key_dec={priv}\nprivate_key_hex={priv:x}\naddress={addr}\n")

    def key_at_random(i):
        h = hashlib.sha256(f"{a.seed}:{i}".encode()).digest()
        return start + int.from_bytes(h, "big") % width

    t0 = time.time()
    run_checked = 0
    found = None
    try:
        if fast and a.mode == "sequential":
            # Incremental: one C point-addition per key.
            pub = coincurve.PrivateKey(next_key.to_bytes(32, "big")).public_key
            while next_key <= end:
                if a.limit and run_checked >= a.limit: break
                for fmt in (True, False):
                    addr = address_from_pubkey_bytes(pub.format(fmt))
                    if addr in targets:
                        found = (next_key, addr); break
                if found: break
                next_key += 1; checked += 1; run_checked += 1
                if next_key <= end:
                    pub = pub.add((1).to_bytes(32, "big"))
                if run_checked % a.report_interval == 0:
                    print(f"checked={checked:,} run_rate={run_checked/(time.time()-t0):,.0f} keys/s key={next_key}", flush=True)
                if run_checked % a.checkpoint_interval == 0:
                    persist()
        else:
            while True:
                if a.limit and run_checked >= a.limit: break
                if a.mode == "sequential":
                    if next_key > end: break
                    priv = next_key; next_key += 1
                else:
                    if counter >= width and a.limit is None: break
                    priv = key_at_random(counter); counter += 1
                if HAVE_COINCURVE and not a.pure_python:
                    pub = coincurve.PrivateKey(priv.to_bytes(32, "big")).public_key
                    cand = (address_from_pubkey_bytes(pub.format(True)),
                            address_from_pubkey_bytes(pub.format(False)))
                else:
                    cand = addresses_pure(priv)
                checked += 1; run_checked += 1
                for addr in cand:
                    if addr in targets:
                        found = (priv, addr); break
                if found: break
                if run_checked % a.report_interval == 0:
                    print(f"checked={checked:,} run_rate={run_checked/(time.time()-t0):,.0f} keys/s", flush=True)
                if run_checked % a.checkpoint_interval == 0:
                    persist()
    except KeyboardInterrupt:
        print("\n[interrupted] saving checkpoint...", flush=True)
    persist()
    dt = time.time() - t0
    print(f"done: run_checked={run_checked:,} total_checked={checked:,} time={dt:.2f}s "
          f"rate={run_checked/dt if dt else 0:,.0f} keys/s", flush=True)
    if found:
        report_hit(*found)
        return 0
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
