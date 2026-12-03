"""Round 53 (tests 63A and 63B): the spiral formula's proof done with the curve's quarter-turn map, and certificates.

    z = a + b*i,  a = b (mod 2),  L a power of two >= 4,  N = |z^L - i|^2,  z^L = u + v*i.

The curve is Y^2 = X^3 - w^2 X modulo N with w = x^3 - x and the point P = (w x, w^2), x a small whole number (the
"witness"). Modulo N the number j = u / (v - 1) is a square root of -1, so phi(X, Y) = (-X, j Y) maps the curve to
itself and phi(phi(P)) = -P. "Multiply P by the Gaussian integer s + t*i" means [s]P + [t]phi(P); s and t are half as
long as the whole-number multiplier the old routine (spiral_proof.prove_fixed) uses.

The criterion (it stands for ANY N, whatever theory suggested the curve). Let Lambda = zz^L, zz being z or its mirror
image (MIRROR below, fixed by `sign` on small cases). If for Gaussian primes pw of zz whose full powers in Lambda have
norms multiplying to more than (N^(1/4) + 1)^2
    [Lambda / pw] P is a true point modulo every prime factor of N,   and   [Lambda] P is the zero point,
then N is prime. Reason: modulo a prime factor p of N the multipliers that kill P form an ideal (gamma) of Z[i]; the
multiples of P are Norm(gamma) different points, so Norm(gamma) <= (sqrt(p) + 1)^2; and the two checks force the full
power of each such pw into gamma. So (sqrt(p) + 1)^2 > (N^(1/4) + 1)^2 and p > sqrt(N) for every prime factor p.
This is the technique of Gallant, Lambert and Vanstone (2001) used as Denomme and Savin (2008) and Abatzoglou,
Silverberg, Sutherland and Wong (2016) use the curve's own multiplications; nothing here is new mathematics.

A certificate is the four numbers a, b, L, x. `checks/verify_spiral.gp` (written separately, sharing no code with
this file) checks one by the older whole-number criterion with PARI's own curve arithmetic.

Pass/fail criteria are fixed in TESTS.md (round 53).

  python formulas/spiral_cert.py sign                which of z^L and its mirror image kills the points (run first)
  python formulas/spiral_cert.py small               63B (i), (ii): the 300 primes and 300 composites of 39E
  python formulas/spiral_cert.py axes                for information: primes on the axes and diagonals
  python formulas/spiral_cert.py speed               63B (iii): old and new side by side at about 24,000 digits
  python formulas/spiral_cert.py prove A B L [X]     one number; prints the certificate
  python formulas/spiral_cert.py certify [KEY]       certificates for the proven spiral primes on record
"""
import json
import os
import random
import sys
import time
from multiprocessing import Pool

import gmpy2
from gmpy2 import mpz

import _paths
import spiral_lab as sl
import spiral_proof as sp

HERE = _paths.ROOT
OUT = os.path.join(HERE, "results", "spiral_cert.json")
CERTS = os.path.join(HERE, "results", "spiral_certificates.json")
sys.set_int_max_str_digits(0)
MIRROR = True                                                  # Lambda = (a - b i)^L; set from `sign` (see TESTS.md, 63B)


def record(key, value, path=OUT):
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[key] = value
    with open(path, "w") as fh:
        json.dump(d, fh, indent=2)


# ---------- Gaussian integers as pairs (real, imaginary) ----------
def g_mul(p, q):
    return p[0] * q[0] - p[1] * q[1], p[0] * q[1] + p[1] * q[0]


def g_div(p, q):
    """p / q when it is exact; None otherwise."""
    n = q[0] * q[0] + q[1] * q[1]
    s, t = p[0] * q[0] + p[1] * q[1], p[1] * q[0] - p[0] * q[1]
    return (s // n, t // n) if s % n == 0 and t % n == 0 else None


def two_squares(q):
    """q = c^2 + d^2 for a prime q = 1 (mod 4), c > d > 0."""
    x = 2
    while True:
        r = pow(x, (q - 1) // 4, q)
        if r * r % q == q - 1:
            break
        x += 1
    m, r = q, r
    while r * r > q:
        m, r = r, m % r
    d = int(gmpy2.isqrt(q - r * r))
    assert r * r + d * d == q
    return max(r, d), min(r, d)


def gauss_primes(a, b):
    """The Gaussian primes of a + bi with their multiplicities: [((c, d), m), ...]."""
    za, zb, out = int(a), int(b), []
    for q in sl.prime_factors(za * za + zb * zb):
        q = int(q)
        if q == 2:
            cands = [(1, 1)]
        elif q % 4 == 3:
            cands = [(q, 0)]
        else:
            c, d = two_squares(q)
            cands = [(c, d), (c, -d)]
        for pw in cands:
            m = 0
            while True:
                nxt = g_div((za, zb), pw)
                if nxt is None:
                    break
                za, zb = nxt
                m += 1
            if m:
                out.append((pw, m))
    assert za * za + zb * zb == 1
    return out


# ---------- curve arithmetic ----------
def naf(k):
    """Signed digits of k >= 0, most significant first, no two neighbours both non-zero."""
    if k == 0:
        return []
    hb = bin(3 * k)[2:]
    kb = bin(k)[2:].zfill(len(hb))
    return [int(h) - int(c) for h, c in zip(hb[:-1], kb[:-1])]


def g_point(s, t, x, y, j, A, N):
    """[s + t i](x, y) on Y^2 = X^3 + A X, without divisions: (X, Y, Z), or None if a table point degenerates or
    s = t = 0. Raises sl.Composite if a table denominator shares a proper factor with N. If something exceptional
    happens modulo a factor of N on the way, Z is 0 modulo that factor from then on, which the callers' gcd rejects."""
    k = (-A) % N
    p1 = (x, y if s >= 0 else (N - y) % N)
    jy = j * y % N
    q1 = ((N - x) % N, jy if t >= 0 else (N - jy) % N)
    s, t = abs(int(s)), abs(int(t))
    both = sl.ec_add(p1, q1, k, N)
    diff = sl.ec_add(p1, (q1[0], (N - q1[1]) % N), k, N)
    if both is None or diff is None:
        return None
    neg = lambda pt: (pt[0], (N - pt[1]) % N)
    table = {(1, 0): p1, (0, 1): q1, (1, 1): both, (1, -1): diff,
             (-1, 0): neg(p1), (0, -1): neg(q1), (-1, -1): neg(both), (-1, 1): neg(diff)}
    ds, dt = naf(s), naf(t)
    n = max(len(ds), len(dt))
    ds, dt = [0] * (n - len(ds)) + ds, [0] * (n - len(dt)) + dt
    R = None
    for d1, d2 in zip(ds, dt):
        if R is not None:
            R = sp.jac_double(R[0], R[1], R[2], A, N)
        if d1 or d2:
            px, py = table[(d1, d2)]
            R = (px, py, mpz(1)) if R is None else sp.jac_add(R[0], R[1], R[2], px, py, A, N)
    return R


def g_affine(s, t, pt, j, k, N):
    """[s + t i] of an affine point by affine steps, every exceptional case detected: a point, None (the zero point
    modulo N, hence modulo every prime factor) or sl.Composite raised. An affine answer is a true point modulo every
    prime factor of N, because every denominator on the way was invertible modulo N."""
    x, y = pt
    jy = j * y % N
    first = sl.ec_mul(abs(int(s)), (x, y if s >= 0 else (N - y) % N), k, N)
    second = sl.ec_mul(abs(int(t)), ((N - x) % N, jy if t >= 0 else (N - jy) % N), k, N)
    return sl.ec_add(first, second, k, N)


def prove_gauss(a, b, L, x=None, N=None, xmax=400, mirror=None):
    """Returns (verdict, witness x or None, seconds). Verdicts: PROVEN, COMPOSITE, not proven.
    With x given only that witness is tried (this is how a certificate is checked by our own routine)."""
    t0 = time.perf_counter()
    done = lambda verdict, wit=None: (verdict, wit, time.perf_counter() - t0)
    mirror = MIRROR if mirror is None else mirror
    N = mpz(sl.spiral(a, b, L) if N is None else N)
    u, v = sl.zpow(a, b, L)
    den = (v - 1) % N
    if gmpy2.gcd(den, N) != 1:
        return done("COMPOSITE")
    j = u * gmpy2.invert(den, N) % N                           # a square root of -1 modulo N
    assert (j * j + 1) % N == 0
    zz = (int(a), -int(b)) if mirror else (int(a), int(b))
    primes = gauss_primes(*zz)
    lam = sl.zpow(zz[0], zz[1], L)
    rad = (1, 0)
    for pw, _ in primes:
        rad = g_mul(rad, pw)
    bulk = g_div(lam, rad)
    bound = (gmpy2.iroot(N, 4)[0] + 2) ** 2
    for x1 in ([x] if x is not None else range(2, xmax)):
        x1 = mpz(x1)
        w = (x1 * x1 * x1 - x1) % N
        g = gmpy2.gcd(w, N)
        if g != 1:
            if g != N:
                return done("COMPOSITE")
            continue
        if gmpy2.jacobi(w, N) != 1:
            continue                                           # the other twist
        A, k = (-w * w) % N, w * w % N
        try:
            R = g_point(bulk[0], bulk[1], w * x1 % N, w * w % N, j, A, N)
            if R is None:
                continue
            g = gmpy2.gcd(R[2], N)
            if g == N:
                continue                                       # this point's order is too small; another one
            if g != 1:
                return done("COMPOSITE")
            zi = gmpy2.invert(R[2], N)
            r0 = (R[0] * zi * zi % N, R[1] * zi * zi % N * zi % N)
            shown, wrong = mpz(1), False
            for pw, m in primes:
                cof = g_div(rad, pw)
                T = g_affine(cof[0], cof[1], r0, j, k, N)
                if T is None:
                    continue                                   # [Lambda / pw]P is the zero point: not shown by this point
                if g_affine(pw[0], pw[1], T, j, k, N) is not None:
                    wrong = True                               # [Lambda]P is not the zero point: cannot happen for a prime N
                    break
                shown *= mpz(pw[0] * pw[0] + pw[1] * pw[1]) ** (m * L)
        except sl.Composite:
            return done("COMPOSITE")
        if not wrong and shown > bound:
            return done("PROVEN", int(x1))
    return done("not proven")


class Fixed:
    """Stands in for a random generator so that spiral_proof.prove_fixed uses one given witness."""

    def __init__(self, x):
        self.x = x

    def randrange(self, lo, hi):
        return self.x


def prove_old(a, b, L, x, N=None):
    """The whole-number criterion of 39F with the witness x: (verdict, seconds)."""
    v, t, secs = sp.prove_fixed(a, b, L, N, tries=1, rng=Fixed(x))
    return v, secs


def sample_39e():
    """The 300 probable primes and 300 composites of rounds 27, 30 (39E, 39F): (a, b, L, N)."""
    rng = random.Random(36)
    primes, composites = [], []
    while len(primes) < 300 or len(composites) < 300:
        L = rng.choice((16, 32))
        a, b = rng.randrange(1000, 20000), rng.randrange(0, 20000)
        if not sl.admissible(a, b):
            continue
        N = sl.spiral(a, b, L)
        if not 100 <= len(str(N)) <= 300:
            continue
        if gmpy2.is_prime(N, 25):
            if len(primes) < 300:
                primes.append((a, b, L, N))
        elif len(composites) < 300:
            composites.append((a, b, L, N))
    return primes, composites


# ---------- the tests ----------
def test_sign():
    primes, _ = sample_39e()
    tally = {False: 0, True: 0}
    for a, b, L, N in primes[:60]:
        for mirror in (False, True):
            tally[mirror] += prove_gauss(a, b, L, N=N, xmax=40, mirror=mirror)[0] == "PROVEN"
    print(f"sign: of 60 primes, PROVEN with Lambda = z^L: {tally[False]}; with its mirror image: {tally[True]}", flush=True)
    record("sign", {"primes": 60, "proven_with_z^L": tally[False], "proven_with_mirror": tally[True], "MIRROR_in_use": MIRROR})


def test_small():
    primes, composites = sample_39e()
    t0 = time.perf_counter()
    out = [prove_gauss(a, b, L, N=N) for a, b, L, N in primes]
    proven = sum(v == "PROVEN" for v, _, _ in out)
    xs = [x for v, x, _ in out if v == "PROVEN"]
    old_agrees = sum(prove_old(a, b, L, x, N)[0] == "PROVEN" for (a, b, L, N), (v, x, _) in zip(primes, out) if v == "PROVEN")
    false_proofs = 0
    for a, b, L, N in composites:
        false_proofs += any(prove_gauss(a, b, L, x=x, N=N)[0] == "PROVEN" for x in range(2, 12))
    ok = proven == 300 and false_proofs == 0 and old_agrees == proven
    record("small", {"primes": 300, "proven": proven, "largest_witness": max(xs) if xs else None, "witness_2": xs.count(2),
                     "old_criterion_accepts_same_witness": old_agrees, "composites": 300, "composites_proven_with_x_2_to_11": false_proofs,
                     "seconds": time.perf_counter() - t0, "63B_i_ii": bool(ok)})
    print(f"63B (i)   {proven} of 300 probable primes PROVEN (largest witness x = {max(xs) if xs else None}); composites PROVEN: {false_proofs}", flush=True)
    print(f"63B (ii)  the old criterion accepts the same witness for {old_agrees} of {proven} ({time.perf_counter() - t0:.0f}s) "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def test_axes():
    """For information: primes with Im(z^L) = 0, where the old routine switches to the N - 1 proof."""
    rows = []
    for L in (4, 8, 16):
        found = 0
        for a in range(2, 4000, 2):
            for z in ((a, 0), (a, a)):
                N = sl.spiral(z[0], z[1], L)
                if gmpy2.is_prime(N, 25):
                    v, x, _ = prove_gauss(z[0], z[1], L, N=N)
                    rows.append((L, z[0], z[1], v, x))
                    found += 1
            if found >= 20:
                break
    proven = sum(r[3] == "PROVEN" for r in rows)
    print(f"axes and diagonals: {proven} of {len(rows)} primes PROVEN by the new routine directly", flush=True)
    record("axes", {"primes": len(rows), "proven": proven, "not_proven_examples": [r[:3] for r in rows if r[3] != "PROVEN"][:5]})


def _old_job(args):
    a, b, L, x = args
    v, secs = prove_old(a, b, L, x)
    return "old", a, b, v, secs


def _new_job(args):
    a, b, L, x = args
    v, wit, secs = prove_gauss(a, b, L, x=x)
    return "new", a, b, v, secs


def _witness_job(args):
    a, b, L = args
    N = mpz(sl.spiral(a, b, L))
    x = 2
    while True:
        w = (mpz(x) ** 3 - x) % N
        if gmpy2.gcd(w, N) == 1 and gmpy2.jacobi(w, N) == 1:
            return x
        x += 1


def test_speed(L=4096, zs=((793, 9), (949, 59))):
    """Old and new with the same witness (the first x that gives the right twist), all four at once on separate cores."""
    jobs = [(a, b, L, _witness_job((a, b, L))) for a, b in zs]
    with Pool(4) as pool:
        res = [pool.apply_async(_old_job, (j,)) for j in jobs] + [pool.apply_async(_new_job, (j,)) for j in jobs]
        res = [r.get() for r in res]
    rows, ok = [], True
    for a, b, _, x in jobs:
        old = next(r for r in res if r[0] == "old" and (r[1], r[2]) == (a, b))
        new = next(r for r in res if r[0] == "new" and (r[1], r[2]) == (a, b))
        ratio = old[4] / new[4]
        rows.append({"a": a, "b": b, "L": L, "witness": x, "old_verdict": old[3], "old_seconds": old[4], "new_verdict": new[3],
                     "new_seconds": new[4], "times_faster": ratio})
        ok &= old[3] == "PROVEN" and new[3] == "PROVEN" and ratio >= 1.5
        print(f"63B (iii) z = {a} + {b}i, witness x = {x}: old {old[3]} in {old[4]:.0f}s, new {new[3]} in {new[4]:.0f}s: {ratio:.2f} times faster", flush=True)
    record("speed", {"rows": rows, "63B_iii": bool(ok)})
    print(f"63B (iii) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def _cert_job(args):
    a, b, L = args
    v, x, secs = prove_gauss(a, b, L)
    return a, b, L, v, x, secs


def certify(zs, workers=4):
    """Prove each (a, b, L) with the new routine and add its certificate to results/spiral_certificates.json."""
    with Pool(min(workers, len(zs))) as pool:
        for a, b, L, v, x, secs in pool.imap_unordered(_cert_job, zs):
            digits = gmpy2.num_digits(mpz(sl.spiral(a, b, L)))
            if abs(digits) > 0:
                digits = len(str(sl.spiral(a, b, L)))
            print(f"z = {a} + {b}i, L = {L} ({digits:,} digits): {v}, witness x = {x}, {secs:.0f}s", flush=True)
            d = json.load(open(CERTS)) if os.path.exists(CERTS) else {"what": "Certificates for primes N = |(a + b i)^L - i|^2: the four numbers a, b, L, x. "
                                                                                 "Check one with checks/verify_spiral.gp.", "certificates": []}
            d["certificates"] = [c for c in d["certificates"] if (c["a"], c["b"], c["L"]) != (a, b, L)]
            if v == "PROVEN":
                d["certificates"].append({"a": a, "b": b, "L": L, "x": x, "digits": digits, "form": f"|({a} + {b}i)^{L} - i|^2",
                                          "proved_by": "formulas/spiral_cert.py prove_gauss", "proof_seconds": round(secs, 1)})
                d["certificates"].sort(key=lambda c: -c["digits"])
            with open(CERTS, "w") as fh:
                json.dump(d, fh, indent=2)


RECORDED = [(526, 24, 8192), (19046, 22, 4096), (949, 59, 4096), (866, 76, 4096), (793, 9, 4096), (755, 91, 4096), (750, 106, 4096), (747, 77, 4096)]

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "small"
    if cmd == "sign":
        test_sign()
    elif cmd == "small":
        test_small()
    elif cmd == "axes":
        test_axes()
    elif cmd == "speed":
        test_speed()
    elif cmd == "prove":
        a, b, L = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
        v, x, secs = prove_gauss(a, b, L, x=int(sys.argv[5]) if len(sys.argv) > 5 else None)
        print(f"N = |({a} + {b}i)^{L} - i|^2: {v}; certificate a = {a}, b = {b}, L = {L}, x = {x} ({secs:.1f}s)")
    elif cmd == "certify":
        certify(RECORDED, workers=int(sys.argv[2]) if len(sys.argv) > 2 else 4)
