"""Shared Bitcoin / secp256k1 helpers.

Fast path uses coincurve (libsecp256k1). A pure-Python fallback
(double-and-add, affine) is included so correctness tests still run
without the compiled library -- it is slow and only meant for that.
"""
import hashlib

# secp256k1 domain parameters
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
GX = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
GY = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
G = (GX, GY)

try:
    import coincurve
    HAVE_COINCURVE = True
except Exception:  # pragma: no cover
    coincurve = None
    HAVE_COINCURVE = False


def parse_int(s):
    """Parse decimal or 0x-hex integer strings (also allows underscores)."""
    s = str(s).strip().replace("_", "")
    return int(s, 16) if s.lower().startswith("0x") else int(s, 10)


def sha256(b):
    return hashlib.sha256(b).digest()


def hash160(b):
    return hashlib.new("ripemd160", sha256(b)).digest()


_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def base58check(payload: bytes) -> str:
    data = payload + sha256(sha256(payload))[:4]
    num = int.from_bytes(data, "big")
    out = ""
    while num:
        num, rem = divmod(num, 58)
        out = _B58[rem] + out
    pad = 0
    for c in data:
        if c == 0:
            pad += 1
        else:
            break
    return "1" * pad + (out or "")


def address_from_pubkey_bytes(pub_bytes: bytes) -> str:
    """P2PKH address from a serialised (compressed or uncompressed) pubkey."""
    return base58check(b"\x00" + hash160(pub_bytes))


# ---------- pure-Python EC (fallback / reference) ----------

def _inv(a, m=P):
    return pow(a % m, m - 2, m)


def point_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if p1 == p2:
        lam = (3 * x1 * x1) * _inv(2 * y1) % P
    else:
        lam = (y2 - y1) * _inv(x2 - x1) % P
    x3 = (lam * lam - x1 - x2) % P
    y3 = (lam * (x1 - x3) - y1) % P
    return (x3, y3)


def point_mul(k, point=G):
    k %= N
    result = None
    addend = point
    while k:
        if k & 1:
            result = point_add(result, addend)
        addend = point_add(addend, addend)
        k >>= 1
    return result


def pubkey_bytes_pure(priv: int, compressed: bool = True) -> bytes:
    x, y = point_mul(priv)
    if compressed:
        return bytes([0x02 | (y & 1)]) + x.to_bytes(32, "big")
    return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def addresses_pure(priv: int):
    return (address_from_pubkey_bytes(pubkey_bytes_pure(priv, True)),
            address_from_pubkey_bytes(pubkey_bytes_pure(priv, False)))


# ---------- fast path ----------

def pubkey_object(priv: int):
    """coincurve PublicKey for priv (priv must be in [1, N-1])."""
    return coincurve.PrivateKey(priv.to_bytes(32, "big")).public_key


def addresses_fast(priv: int):
    pub = pubkey_object(priv)
    return (address_from_pubkey_bytes(pub.format(True)),
            address_from_pubkey_bytes(pub.format(False)))
