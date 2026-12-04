#!/usr/bin/env python3
"""Pollard's Kangaroo solver for interval discrete logs (Bitcoin Puzzle
instances WITH a known public key, e.g. #135, #140, #145, #150, #155, #160).

Problem:  Q = d * G  with d known to lie in [start, end].
Method :  classic tame/wild kangaroo with distinguished points (DP).
          Expected work ~ O(sqrt(end-start)) group operations, instead of
          O(end-start) for brute force.
Backends: coincurve (libsecp256k1, fast) if installed, else a pure-Python
          EC fallback (slow, for correctness tests on small ranges only).

Checkpointing: the DP table, step counters and herd states are written as
JSON to --checkpoint every --checkpoint-interval distinguished points, every
--checkpoint-ops group ops (default 500,000), and on Ctrl-C / exit.
Re-running with the same --checkpoint resumes automatically, continuing each
herd from its saved point+distance instead of replaying its walk from the
start (a plain restart replays the same deterministic walk, so without herd
state a hard reboot before the first distinguished point loses all work).

Multithreading: --threads T runs T kangaroos (half tame, half wild,
deterministically spread start offsets) sharing one DP table under a lock.
coincurve point additions are done in C, so threads help on this backend.
"""
import argparse, hashlib, json, math, os, sys, threading, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btc import parse_int, HAVE_COINCURVE, N, G, point_mul, point_add

if HAVE_COINCURVE:
    import coincurve

# ---------------------------------------------------------------- backend
class FastPoint:
    """Wraps a coincurve PublicKey; points are kept in compressed form."""
    __slots__ = ("pub",)
    def __init__(self, pub): self.pub = pub
    @staticmethod
    def from_priv(k):
        return FastPoint(coincurve.PrivateKey((k % N).to_bytes(32, "big")).public_key)
    @staticmethod
    def from_bytes(b):
        return FastPoint(coincurve.PublicKey(b))
    def add_scalar(self, s):            # self + s*G
        return FastPoint(self.pub.add((s % N).to_bytes(32, "big")))
    def to_bytes(self):
        return self.pub.format(True)
    def x(self):
        return int.from_bytes(self.pub.format(True)[1:], "big")

class PurePoint:
    __slots__ = ("pt",)
    def __init__(self, pt): self.pt = pt
    @staticmethod
    def from_priv(k):
        return PurePoint(point_mul(k))
    @staticmethod
    def from_bytes(b):
        x = int.from_bytes(b[1:], "big")
        y = pow((pow(x, 3, 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F) + 7),
                (0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F + 1) // 4,
                0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F)
        if (y & 1) != (b[0] & 1):
            y = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F - y
        return PurePoint((x, y))
    def add_scalar(self, s):
        return PurePoint(point_add(self.pt, point_mul(s)))
    def to_bytes(self):
        x, y = self.pt
        return bytes([0x02 | (y & 1)]) + x.to_bytes(32, "big")
    def x(self):
        return self.pt[0]

Point = FastPoint if HAVE_COINCURVE else PurePoint

def parse_pubkey(s):
    s = s.strip().lower().removeprefix("0x")
    b = bytes.fromhex(s)
    if len(b) == 65 and b[0] == 0x04:
        # uncompressed -> compress
        x, y = b[1:33], int.from_bytes(b[33:], "big")
        b = bytes([0x02 | (y & 1)]) + x
    if len(b) != 33:
        raise ValueError("pubkey must be 33-byte compressed or 65-byte uncompressed hex")
    return Point.from_bytes(b)

# ---------------------------------------------------------------- solver
class Kangaroo:
    def __init__(self, start, end, target, dp_bits, checkpoint=None,
                 checkpoint_interval=200, max_ops=None, verbose=True,
                 checkpoint_ops=500000):
        self.start, self.end, self.target = start, end, target
        self.width = end - start
        self.dp_bits = dp_bits
        self.dp_mask = (1 << dp_bits) - 1 if dp_bits > 0 else 0
        self.checkpoint = checkpoint
        self.checkpoint_interval = checkpoint_interval
        self.checkpoint_ops = checkpoint_ops
        self.herds = []          # [{"kind","pt","dist"}] live herd states
        self._saved_herds = []   # restored from checkpoint, if any
        self._save_lock = threading.Lock()
        self._last_save_ops = 0
        self._last_save_time = time.time()
        self.max_ops = max_ops
        self.verbose = verbose
        # Jump table: deterministic sizes with mean ~= sqrt(width)/2.
        mean = max(1, int(math.isqrt(self.width) // 2) or 1)
        self.num_jumps = 32
        rng = int.from_bytes(hashlib.sha256(b"kangaroo-jumps:" + str(self.width).encode()).digest(), "big")
        self.jumps = []
        for i in range(self.num_jumps):
            rng = int.from_bytes(hashlib.sha256(rng.to_bytes(32, "big")).digest(), "big")
            # sizes spread over [1, 2*mean)
            self.jumps.append(1 + (rng % max(1, 2 * mean - 1)))
        self.mean_jump = sum(self.jumps) / len(self.jumps)
        # DP table: point_hex -> [kind, dist_str]   kind in {"tame","wild"}
        # For wild herds dist is measured from Q' = Q - start*G (i.e. d-start frame);
        # for tame herds dist is the absolute private key of the herd point.
        self.dp = {}
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.found = None          # candidate d
        self.ops = 0
        self.dps_since_save = 0
        self.t0 = time.time()
        self._load_checkpoint()
        # Rate must be measured from ops done in THIS process, not the
        # cumulative resumed total (which inflated logs to ~50M ops/s).
        self._ops_start = self.ops
        self.t0 = time.time()

    # ----- checkpoint -----
    def _save_checkpoint(self):
        if not self.checkpoint:
            return
        with self._save_lock:
            try:
                herds = []
                for h in self.herds:
                    try:
                        herds.append([h["kind"], h["pt"].to_bytes().hex(), str(h["dist"])])
                    except Exception:
                        pass
                data = {"start": str(self.start), "end": str(self.end), "ops": self.ops,
                        "dp_bits": self.dp_bits, "dp": self.dp, "herds": herds}
                tmp = self.checkpoint + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(data, f)
                os.replace(tmp, self.checkpoint)
                self._last_save_ops = self.ops
                self._last_save_time = time.time()
            except Exception as e:
                print(f"[checkpoint] save failed: {e}", flush=True)

    def _maybe_save(self):
        """Periodic save so a hard kill/reboot loses at most checkpoint_ops work."""
        if self.checkpoint and self.ops - self._last_save_ops >= self.checkpoint_ops:
            self._save_checkpoint()

    def _load_checkpoint(self):
        if self.checkpoint and os.path.exists(self.checkpoint):
            try:
                with open(self.checkpoint) as f:
                    d = json.load(f)
                if int(d["start"]) == self.start and int(d["end"]) == self.end:
                    self.dp, self.ops = d.get("dp", {}), int(d.get("ops", 0))
                    self._last_save_ops = self.ops
                    saved = d.get("herds", [])
                    if isinstance(saved, list):
                        self._saved_herds = [h for h in saved
                                             if isinstance(h, list) and len(h) == 3
                                             and h[0] in ("tame", "wild")]
                    if self.verbose:
                        print(f"[checkpoint] resumed: {len(self.dp)} DPs, {self.ops} ops, "
                              f"{len(self._saved_herds)} herds", flush=True)
            except Exception as e:
                print(f"[checkpoint] ignoring unreadable checkpoint: {e}", flush=True)

    # ----- distinguished point handling -----
    def _offer_dp(self, kind, point_bytes_hex, dist):
        """Returns candidate d if this DP collides across herds, else None."""
        with self.lock:
            prev = self.dp.get(point_bytes_hex)
            if prev is not None and prev[0] != kind:
                tame_dist, wild_dist = (dist, int(prev[1])) if kind == "tame" else (int(prev[1]), dist)
                # tame point = tame_dist*G (absolute frame)
                # wild point = Q' + wild_dist*G = (d - start + wild_dist)*G
                # equality -> d = tame_dist - wild_dist + start
                cand = tame_dist - wild_dist + self.start
                if self.start <= cand <= self.end:
                    return cand
                return None  # false collision (shouldn't happen on-curve) / out of range
            if prev is None:
                self.dp[point_bytes_hex] = [kind, str(dist)]
                self.dps_since_save += 1
                if self.dps_since_save >= self.checkpoint_interval:
                    self.dps_since_save = 0
                    self._save_checkpoint()
            return None

    def _herd(self, herd, max_local_ops=None):
        """One kangaroo. herd = {"kind","pt","dist"}; pt corresponds to dist:
        tame frame: point = dist * G (absolute)
        wild frame: point = Q' + dist * G, Q' = Q - start*G.
        The herd dict is kept live so periodic checkpoints can resume it."""
        kind = herd["kind"]
        pt, dist = herd["pt"], herd["dist"]
        local = 0
        while not self.stop.is_set():
            if self.max_ops and self.ops >= self.max_ops:
                self.stop.set(); return
            xb = pt.to_bytes()
            idx = xb[-1] % self.num_jumps       # jump chosen from x-coordinate
            step = self.jumps[idx]
            pt = pt.add_scalar(step)
            dist += step
            herd["pt"], herd["dist"] = pt, dist
            local += 1
            with self.lock:
                self.ops += 1
            if local % 20000 == 0:
                self._maybe_save()
            # distinguished?
            if self.dp_bits == 0 or (pt.x() & self.dp_mask) == 0:
                cand = self._offer_dp(kind, pt.to_bytes().hex(), dist)
                if cand is not None:
                    self.found = cand
                    self.stop.set(); return
            if self.verbose and local % 50000 == 0:
                rate = (self.ops - self._ops_start) / max(1e-9, time.time() - self.t0)
                print(f"[{kind}] ops={self.ops} dps={len(self.dp)} rate={rate:,.0f} ops/s", flush=True)

    def run(self, threads=1):
        # Wild base point Q' = Q - start*G
        qprime = self.target.add_scalar(-self.start)
        specs = []
        for kind, hexpt, dist in self._saved_herds:
            try:
                specs.append((kind, int(dist), Point.from_bytes(bytes.fromhex(hexpt))))
            except Exception as e:
                print(f"[checkpoint] ignoring bad saved herd {kind}: {e}", flush=True)
        if not specs:
            if threads <= 1:
                # Sequential: alternate tame (from end) and wild (from Q') in
                # two threads anyway so neither starves; GIL is partly released
                # by coincurve's C calls, and the pure fallback stays correct.
                specs = [("tame", self.end, Point.from_priv(self.end)),
                         ("wild", 0, qprime)]
            else:
                half = threads // 2 or 1
                for i in range(half):
                    off = (self.width * i // half)  # spread tame starts over range
                    specs.append(("tame", self.start + off, Point.from_priv(self.start + off)))
                for i in range(threads - half):
                    off = (i * 1234567) % max(2, int(self.mean_jump * 64))
                    specs.append(("wild", off, qprime.add_scalar(off) if off else qprime))
        self.herds = [{"kind": k, "pt": p, "dist": d} for (k, d, p) in specs]
        ts = [threading.Thread(target=self._herd, args=(h,), daemon=True)
              for h in self.herds]
        try:
            for t in ts: t.start()
            for t in ts: t.join()
        except KeyboardInterrupt:
            self.stop.set()
            print("\n[interrupted] saving checkpoint...", flush=True)
        self._save_checkpoint()
        return self.found

# ---------------------------------------------------------------- cli
def main():
    ap = argparse.ArgumentParser(description="Pollard's Kangaroo interval DLP solver")
    ap.add_argument("--pubkey", required=True, help="target public key hex (compressed or uncompressed)")
    ap.add_argument("--start", required=True, help="range start (dec or 0x)")
    ap.add_argument("--end", required=True, help="range end, inclusive (dec or 0x)")
    ap.add_argument("--dp", type=int, default=None, help="distinguished-point bits (default: auto)")
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--checkpoint", default="kangaroo_checkpoint.json")
    ap.add_argument("--checkpoint-interval", type=int, default=200)
    ap.add_argument("--checkpoint-ops", type=int, default=500000,
                    help="also save a checkpoint every N group ops (default 500000)")
    ap.add_argument("--max-ops", type=int, default=None, help="stop after N group ops (testing)")
    ap.add_argument("--found-file", default="FOUND.txt")
    a = ap.parse_args()

    start, end = parse_int(a.start), parse_int(a.end)
    if not (0 <= start <= end):
        ap.error("need 0 <= start <= end")
    width = end - start
    dp = a.dp if a.dp is not None else max(4, min(24, (width.bit_length() // 3)))
    target = parse_pubkey(a.pubkey)
    backend = "coincurve" if HAVE_COINCURVE else "pure-python (SLOW)"
    print(f"backend={backend} range_width=2^{width.bit_length()-1}.. dp_bits={dp} "
          f"expected_ops~{2*math.isqrt(width) if width else 1:,} (sqrt scale)", flush=True)

    solver = Kangaroo(start, end, target, dp, checkpoint=a.checkpoint,
                      checkpoint_interval=a.checkpoint_interval, max_ops=a.max_ops,
                      checkpoint_ops=a.checkpoint_ops)
    ops0 = solver.ops
    t0 = time.time()
    cand = solver.run(threads=a.threads)
    dt = time.time() - t0
    rate = (solver.ops - ops0) / dt if dt else 0
    print(f"done: ops={solver.ops} dps={len(solver.dp)} time={dt:.2f}s rate={rate:,.0f} ops/s", flush=True)
    if cand is not None:
        # verify before declaring victory
        ok = Point.from_priv(cand).to_bytes() == target.to_bytes()
        print(f"FOUND private key: {cand} (0x{cand:x}) verified={ok}", flush=True)
        if ok:
            with open(a.found_file, "w") as f:
                f.write(f"private_key_dec={cand}\nprivate_key_hex={cand:x}\n")
            return 0
    print("not found (out of ops / interrupted / range exhausted by DPs)", flush=True)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
