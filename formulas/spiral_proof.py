"""Round 30, an addition (test 39F): the curve proof for the spiral formula with no search for the curve.

    z = a + b*i,  a = b (mod 2),  L a power of two >= 4,  N = |z^L - i|^2.

The claim under test: the plain curve y^2 = x^3 - x has exactly (a^2 + b^2)^L points modulo N whenever N is prime.
(Reason: the classical count of y^2 = x^3 - Dx is Norm(pi' - u) with pi' the primary multiple of pi = z^L - i and u the
fourth-power character of D; here z^L is a multiple of 4, so pi' = i*pi, and u = 1 gives Norm(i*pi - 1) = Norm(z^L).)

The routine: pick x until w = x^3 - x has Jacobi symbol +1; the point (w*x, w^2) lies on Y^2 = X^3 - w^2 X, which is the
plain curve in disguise when N is prime. Multiply it by e / q for each prime q of a^2 + b^2 (e the exponent of the
group); the q for which that gives a true point, and q times it the point at infinity, are "good". N is PROVEN prime
when the full powers of the good q in e multiply to more than (N^(1/4) + 1)^2. The argument does not depend on how the
curve was chosen: modulo a prime factor p of N the point's order is a multiple of that product, which cannot exceed
(sqrt(p) + 1)^2, so p > sqrt(N).

Processor only; nothing here touches the graphics card. Pass/fail criteria are fixed in TESTS.md (39F).

  python formulas/spiral_proof.py count      39F (i): point counts of y^2 = x^3 - x against (a^2 + b^2)^L
  python formulas/spiral_proof.py small      39F (ii): the 300 primes and 300 composites of 39E
  python formulas/spiral_proof.py six        39F (iii): the six proven primes of 39D, about 24,000 digits, side by side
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

HERE = _paths.ROOT
OUT = os.path.join(HERE, "results", "spiral_proof.json")
sys.set_int_max_str_digits(0)


def record(key, value):
    d = json.load(open(OUT)) if os.path.exists(OUT) else {}
    d[key] = value
    with open(OUT, "w") as fh:
        json.dump(d, fh, indent=2)


# ---------- curve arithmetic without divisions (as in gpu_spiral.py, round 30) ----------
def jac_double(X, Y, Z, A, N):
    if Z == 0:
        return X, Y, Z
    YY = Y * Y % N
    S = 4 * X * YY % N
    ZZ = Z * Z % N
    M = (3 * X * X + A * ZZ % N * ZZ) % N
    X3 = (M * M - 2 * S) % N
    return X3, (M * (S - X3) - 8 * YY * YY) % N, 2 * Y * Z % N


def jac_add(X, Y, Z, x2, y2, A, N):
    """(X, Y, Z) + the affine point (x2, y2), no checks. If something exceptional happens modulo a factor of N the
    result has Z = 0 modulo that factor from then on, which the caller's tests reject."""
    ZZ = Z * Z % N
    H = (x2 * ZZ - X) % N
    R = (y2 * ZZ % N * Z - Y) % N
    HH = H * H % N
    HHH = HH * H % N
    V = X * HH % N
    X3 = (R * R - HHH - 2 * V) % N
    return X3, (R * (V - X3) - Y * HHH) % N, Z * H % N


def jac_mul(m, x, y, A, N):
    """[m](x, y) from an affine point, fast and unchecked."""
    X, Y, Z = x, y, mpz(1)
    for bit in bin(int(m))[3:]:
        X, Y, Z = jac_double(X, Y, Z, A, N)
        if bit == "1":
            X, Y, Z = jac_add(X, Y, Z, x, y, A, N)
    return X, Y, Z


def careful_mul(q, X, Y, Z, A, N):
    """[q] of a projective point with gcd(Z, N) = 1, for a small q, with every exceptional case detected:
    returns "O", "point" or "composite". Done in affine coordinates with a gcd at every step."""
    zi = gmpy2.invert(Z, N)
    x, y = X * zi * zi % N, Y * zi * zi % N * zi % N
    k = (-A) % N
    try:
        return "O" if sl.ec_mul(q, (x, y), k, N) is None else "point"
    except sl.Composite:
        return "composite"


def prove_fixed(a, b, L, N=None, tries=40, rng=None):
    """Returns (verdict, curves tried, seconds). Verdicts: PROVEN, COMPOSITE, not proven, too small."""
    t0 = time.perf_counter()
    done = lambda verdict, t: (verdict, t, time.perf_counter() - t0)
    rng = rng or random.Random(a * 100003 + b)
    N = mpz(sl.spiral(a, b, L) if N is None else N)
    u, v = sl.zpow(a, b, L)
    n2 = a * a + b * b
    if v == 0:                                                 # on the axis or the diagonal: N - 1 = u^2 is completely factored
        return done(sl.prove3(a, b, L, N, 400, rng)[0], 0)
    e = (u * u + v * v) // gmpy2.gcd(u, v)
    bound = (gmpy2.iroot(N, 4)[0] + 2) ** 2
    if e <= bound:
        return done("too small", 0)
    qs = [q for q in sl.prime_factors(n2) if e % q == 0]
    rad, power = 1, {}
    for q in qs:
        rad *= q
        power[q], rest = mpz(1), e
        while rest % q == 0:
            rest //= q
            power[q] *= q
    bulk = e // rad
    t, draws = 0, 0
    while t < tries and draws < 100 * tries:
        draws += 1
        x1 = mpz(rng.randrange(2, int(N) - 1))
        w = (x1 * x1 * x1 - x1) % N
        g = gmpy2.gcd(w, N)
        if g != 1:
            if g != N:
                return done("COMPOSITE", t)
            continue
        if gmpy2.jacobi(w, N) != 1:
            continue                                           # the other twist; costs nothing to skip
        t += 1
        A = (-w * w) % N                                       # the curve Y^2 = X^3 - w^2 X
        x0, y0 = w * x1 % N, w * w % N                         # and a point on it
        X, Y, Z = jac_mul(bulk, x0, y0, A, N)                  # R0 = [e / (q1 q2 ...)] P
        g = gmpy2.gcd(Z, N)
        if g == N:
            continue                                           # this point's order is too small; another one
        if g != 1:
            return done("COMPOSITE", t)
        zi = gmpy2.invert(Z, N)
        rx, ry = X * zi * zi % N, Y * zi * zi % N * zi % N     # R0 in affine form
        proven_part, wrong = mpz(1), False
        for q in qs:
            Xq, Yq, Zq = jac_mul(rad // q, rx, ry, A, N) if rad // q > 1 else (rx, ry, mpz(1))
            gq = gmpy2.gcd(Zq, N)
            if gq == N:
                continue                                       # [e/q]P is the point at infinity: this q is not shown by this point
            if gq != 1:
                return done("COMPOSITE", t)
            verdict = careful_mul(q, Xq, Yq, Zq, A, N)         # [e]P = [q][e/q]P must be the point at infinity
            if verdict == "composite":
                return done("COMPOSITE", t)
            if verdict != "O":
                wrong = True                                   # cannot happen for a prime N if the claim is right
                break
            proven_part *= power[q]
        if not wrong and proven_part > bound:
            return done("PROVEN", t)
    return done("not proven", t)


def _job(args):
    a, b, L = args
    v, t, secs = prove_fixed(a, b, L)
    return a, b, v, t, secs


# ---------- the tests ----------
def test_count():
    from cypari import pari
    rng = random.Random(39)
    ok, res = True, {}
    for L in (4, 8, 16):
        seen, primes, equal = 0, 0, 0
        other = {}
        while seen < 3000:
            a, b = rng.randrange(1, 2000), rng.randrange(0, 2000)
            if not sl.admissible(a, b):
                continue
            seen += 1
            N = sl.spiral(a, b, L)
            if not gmpy2.is_prime(N, 25):
                continue
            primes += 1
            want = mpz(a * a + b * b) ** L
            got = int(pari(f"ellcard(ellinit([-1, 0], {N}))"))
            if got == want:
                equal += 1
            else:
                key = str(got - (N + 1)) == str(-(want - (N + 1))) and "the opposite twist" or "something else"
                other[key] = other.get(key, 0) + 1
        ok = ok and primes > 0 and equal == primes
        res[str(L)] = {"sampled": seen, "primes": primes, "count_equals_norm_power": equal, "others": other}
        print(f"39F (i)  L = {L}: {primes} primes among {seen} sampled; y^2 = x^3 - x has (a^2 + b^2)^L points for {equal} of them {other or ''}", flush=True)
    res["39F_i"] = bool(ok)
    record("count", res)
    print("39F (i)", "PASS" if ok else "FAIL")
    return ok


def test_small():
    rng = random.Random(36)                                   # the same sample as 36D and 39E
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
    t0 = time.perf_counter()
    r2 = random.Random(7)
    out = [prove_fixed(a, b, L, N, 40, r2) for a, b, L, N in primes]
    proven = sum(v == "PROVEN" for v, _, _ in out)
    average = sum(t for _, t, _ in out) / 300
    false_proofs = sum(prove_fixed(a, b, L, N, 10, r2)[0] == "PROVEN" for a, b, L, N in composites)
    ok = proven == 300 and false_proofs == 0 and average <= 1.5
    record("small", {"primes": 300, "proven": proven, "average_curves": average, "most_curves": max(t for _, t, _ in out),
                     "composites": 300, "composites_proven": false_proofs, "seconds": time.perf_counter() - t0, "39F_ii": bool(ok)})
    print(f"39F (ii)  {proven} of 300 probable primes PROVEN ({average:.2f} curves on average, at most {max(t for _, t, _ in out)}); "
          f"composites PROVEN: {false_proofs} ({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


SIX = [(793, 9), (949, 59), (866, 76), (747, 77), (755, 91), (750, 106)]


def test_six(L=4096):
    t0 = time.perf_counter()
    with Pool(6) as pool:
        out = pool.map(_job, [(a, b, L) for a, b in SIX])
    rows = [{"a": a, "b": b, "verdict": v, "curves": t, "seconds": secs} for a, b, v, t, secs in out]
    for r in rows:
        print(f"39F (iii)  z = {r['a']} + {r['b']}i: {r['verdict']} ({r['curves']} curves, {r['seconds']:.0f}s)", flush=True)
    total = sum(r["curves"] for r in rows)
    ok = all(r["verdict"] == "PROVEN" for r in rows) and total <= 9
    record("six", {"L": L, "rows": rows, "curves_in_total": total, "wall_seconds": time.perf_counter() - t0, "39F_iii": bool(ok)})
    print(f"39F (iii)  {total} curves in total, {(time.perf_counter() - t0) / 60:.1f} minutes side by side -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "count"
    if cmd == "count":
        test_count()
    elif cmd == "small":
        test_small()
    elif cmd == "six":
        test_six()
