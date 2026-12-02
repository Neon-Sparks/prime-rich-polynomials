"""Round 38: a primality proof for the step-changing spiral (processor only).

    N(z, m) = |z (z+1) (z+2) ... (z+m-1) - i|^2,   m >= 8.

Call the product P. P is a multiple of 4, so if N is prime the curve y^2 = x^3 - x has exactly Norm(P) points, and
Norm(P) = Norm(z) Norm(z+1) ... Norm(z+m-1) is a product of small numbers. A point G with [e]G = O and [e/q]G a true
point modulo every factor of N, for prime factors q of e whose prime powers multiply to more than (N^(1/4) + 1)^2,
proves N prime. e = Norm(P) / (the largest whole number dividing P) is the largest order a point can have.
The many primes q are checked together by halving (a product tree), so the cost is a few curve multiplications.

Pass/fail criteria are fixed in TESTS.md (round 38, tests 48A to 48C).

  python formulas/step_proof.py small              48A
  python formulas/step_proof.py hunt M DIGITS      48B / 48C: search with M steps, then prove the first prime found
"""
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool

import gmpy2
from gmpy2 import mpz

import _paths
import spiral_proof as sp

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "step_proof.json")
sys.set_int_max_str_digits(0)


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def product(z, m):
    """z (z+1) ... (z+m-1) as a pair (u, v) of whole numbers, by halving so the big multiplications are balanced."""
    def run(lo, hi):
        if hi - lo == 1:
            return mpz(z[0] + lo), mpz(z[1])
        mid = (lo + hi) // 2
        a, b = run(lo, mid)
        c, d = run(mid, hi)
        return a * c - b * d, a * d + b * c
    return run(0, m)


def number(z, m):
    u, v = product(z, m)
    return u * u + (v - 1) ** 2


SMALL_PRIMES = [p for p in range(2, 20000) if gmpy2.is_prime(p)]


def factor_small(n):
    """Prime factors of a whole number below about 10^16, by trial division and then PARI for what is left."""
    out = {}
    for p in SMALL_PRIMES:
        if p * p > n:
            break
        while n % p == 0:
            out[p] = out.get(p, 0) + 1
            n //= p
    if n > 1:
        if gmpy2.is_prime(n):
            out[int(n)] = out.get(int(n), 0) + 1
        else:
            from cypari import pari
            f = pari(int(n)).factor()
            for p, e in zip([int(x) for x in f[0]], [int(x) for x in f[1]]):
                out[p] = out.get(p, 0) + e
    return out


def tree(N, A, x, y, items):
    """(x, y) is [e / product of the items' prime powers] G in ordinary coordinates. Returns (verdict or None, the prime
    powers q^k of the items for which [e/q]G is a true point modulo every factor of N and [e]G = O)."""
    good, state = [], {"verdict": None}

    def node(x, y, items):
        if state["verdict"]:
            return
        if len(items) == 1:
            q, qe = items[0]
            X, Y, Z = (x, y, mpz(1)) if qe == q else sp.jac_mul(qe // q, x, y, A, N)
            g = gmpy2.gcd(Z, N)
            if g == N:
                return                                         # this prime's part is missing from the point's order
            if g != 1:
                state["verdict"] = "COMPOSITE"
                return
            r = sp.careful_mul(q, X, Y, Z, A, N)
            if r == "composite":
                state["verdict"] = "COMPOSITE"
            elif r == "O":
                good.append(qe)
            else:
                state["verdict"] = "wrong order"               # [e]G is not O: impossible for a prime N on this curve
            return
        half, bits, want = 0, 0, sum(qe.bit_length() for _, qe in items) / 2
        while half < len(items) - 1 and bits < want:
            bits += items[half][1].bit_length()
            half += 1
        left, right = items[:half], items[half:]
        for mine, others in ((left, right), (right, left)):
            mult = mpz(1)
            for _, qe in others:
                mult *= qe
            X, Y, Z = sp.jac_mul(mult, x, y, A, N)
            g = gmpy2.gcd(Z, N)
            if g == N:
                continue                                       # every prime in `mine` is missing
            if g != 1:
                state["verdict"] = "COMPOSITE"
                return
            zi = gmpy2.invert(Z, N)
            node(X * zi * zi % N, Y * zi * zi % N * zi % N, mine)
            if state["verdict"]:
                return

    node(x, y, items)
    return state["verdict"], good


def _branch(args):
    """One slice of the prime powers, for a separate process: first multiply the point by all the others."""
    N, A, x, y, powers, lo, hi = args
    mult = mpz(1)
    for k, (_, qe) in enumerate(powers):
        if not lo <= k < hi:
            mult *= qe
    X, Y, Z = sp.jac_mul(mult, x, y, A, N)
    g = gmpy2.gcd(Z, N)
    if g == N:
        return None, []
    if g != 1:
        return "COMPOSITE", []
    zi = gmpy2.invert(Z, N)
    return tree(N, A, X * zi * zi % N, Y * zi * zi % N * zi % N, powers[lo:hi])


def prove(z, m, N=None, tries=6, rng=None, log=None, workers=1):
    """Returns (verdict, attempts, seconds, share of the order shown). Verdicts: PROVEN, COMPOSITE, not proven, too small."""
    t0 = time.perf_counter()
    done = lambda verdict, t, share=0.0: (verdict, t, time.perf_counter() - t0, share)
    rng = rng or random.Random(z[0] * 100003 + z[1] * 1009 + m)
    u, v = product(z, m)
    N = mpz(u * u + (v - 1) ** 2 if N is None else N)
    e = (u * u + v * v) // gmpy2.gcd(u, v)
    bound = (gmpy2.iroot(N, 4)[0] + 2) ** 2
    if e <= bound:
        return done("too small", 0)
    primes = {}
    for k in range(m):
        for q in factor_small((z[0] + k) ** 2 + z[1] ** 2):
            primes[q] = 0
    powers, rest = [], e
    for q in sorted(primes):
        qe = mpz(1)
        while rest % q == 0:
            rest //= q
            qe *= q
        if qe > 1:
            powers.append((q, qe))
    if rest != 1:
        return done("not proven", 0)                           # cannot happen: every prime factor of e was collected
    A_of = lambda w: (-w * w) % N
    t = draws = 0
    while t < tries and draws < 200 * tries:
        draws += 1
        x1 = mpz(rng.randrange(2, int(N) - 1))
        w = (x1 * x1 * x1 - x1) % N
        g = gmpy2.gcd(w, N)
        if g != 1:
            if g != N:
                return done("COMPOSITE", t)
            continue
        if gmpy2.jacobi(w, N) != 1:
            continue
        t += 1
        A = A_of(w)
        x0, y0 = w * x1 % N, w * w % N
        if workers > 1 and len(powers) >= 4 * workers:
            cuts, total, acc = [0], sum(qe.bit_length() for _, qe in powers), 0
            for k, (_, qe) in enumerate(powers):
                acc += qe.bit_length()
                if acc >= total * len(cuts) / workers and len(cuts) < workers:
                    cuts.append(k + 1)
            cuts.append(len(powers))
            cuts = sorted(set(cuts))
            with Pool(len(cuts) - 1) as pool:
                parts = pool.map(_branch, [(N, A, x0, y0, powers, lo, hi) for lo, hi in zip(cuts, cuts[1:])])
        else:
            parts = [tree(N, A, x0, y0, powers)]
        verdicts = {v for v, _ in parts if v}
        good = [qe for _, g in parts for qe in g]
        if "COMPOSITE" in verdicts:
            return done("COMPOSITE", t)
        if "wrong order" in verdicts:
            if log:
                log(f"attempt {t}: the order did not kill the point")
            continue
        shown = mpz(1)
        for qe in good:
            shown *= qe
        share = shown.bit_length() / N.bit_length() if shown > 1 else 0.0
        if log:
            log(f"attempt {t}: {len(good)} of {len(powers)} prime powers shown, N^{share:.3f} (need N^0.5)")
        if shown > bound:
            return done("PROVEN", t, share)
    return done("not proven", t)


# ---------- 48A ----------
def small():
    from cypari import pari
    pari.allocatemem(2 * 10 ** 9)                              # PARI's general proof needs room at 300 digits
    rng = random.Random(4801)
    primes, composites = [], []
    while len(primes) < 300 or len(composites) < 300:
        m = rng.choice((8, 16, 24))
        top = int(10 ** (rng.uniform(100, 300) / (2 * m))) + 2
        z = (rng.randrange(-top, top + 1), rng.randrange(1, top + 1))
        N = number(z, m)
        if not 100 <= len(str(N)) <= 300:
            continue
        if gmpy2.is_prime(N, 25):
            if len(primes) < 300:
                primes.append((z, m, N))
        elif len(composites) < 300:
            composites.append((z, m, N))
    t0 = time.perf_counter()
    out = [prove(z, m, N) for z, m, N in primes]
    proven = sum(o[0] == "PROVEN" for o in out)
    false_proofs = sum(prove(z, m, N, tries=2)[0] == "PROVEN" for z, m, N in composites)
    sample = rng.sample(primes, 30)
    agree = sum(bool(pari(int(N)).isprime()) for _, _, N in sample)
    ok = proven == 300 and false_proofs == 0 and agree == 30
    record("small", {"primes": 300, "proven": proven, "other_verdicts": sorted({o[0] for o in out if o[0] != "PROVEN"}), "most_attempts": max(o[1] for o in out),
                     "composites": 300, "composites_proven": false_proofs, "pari_isprime_agrees": agree, "of": 30,
                     "digits": [min(len(str(p[2])) for p in primes), max(len(str(p[2])) for p in primes)], "seconds": time.perf_counter() - t0, "48A": bool(ok)})
    print(f"48A  {proven} of 300 primes PROVEN (at most {max(o[1] for o in out)} attempts); composites PROVEN: {false_proofs} of 300; "
          f"PARI isprime agrees on {agree} of 30 ({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 48B, 48C ----------
def _try(args):
    z, m = args
    N = number(z, m)
    for p in SMALL_PRIMES:
        if N % p == 0:
            return z, False
    return z, gmpy2.powmod(3, N - 1, N) == 1


def hunt(m, want_digits, key, limit_seconds=3600):
    from cypari import pari
    t0 = time.perf_counter()
    a0 = 0
    while len(str(number((a0, 1), m))) < want_digits:          # the smallest starting column that gives numbers of the size asked for
        a0 += 1
    cands = [(a, b) for a in range(a0, a0 + 400) for b in range(1, 41)]
    digits0 = len(str(number(cands[0], m)))
    print(f"{key}  {m} steps: numbers of about {digits0:,} digits; searching...", flush=True)
    found, tested = None, 0
    with Pool(10) as pool:
        for z, ok in pool.imap(_try, ((z, m) for z in cands), chunksize=4):
            tested += 1
            if ok:
                found = z
                pool.terminate()
                break
            if time.perf_counter() - t0 > limit_seconds:
                pool.terminate()
                break
    search = time.perf_counter() - t0
    if not found:
        record(key, {"m": m, "tested": tested, "search_seconds": search, "found": None, key: False})
        print(f"{key}  nothing found in {tested:,} candidates ({search:.0f}s) -> FAIL", flush=True)
        return False
    N = number(found, m)
    digits = len(str(N))
    print(f"{key}  z = {found[0]} + {found[1]}i passes GMP's Fermat test: {digits:,} digits, after {tested:,} candidates ({search:.0f}s)", flush=True)
    bpsw = bool(pari(int(N)).ispseudoprime())
    verdict, attempts, secs, share = prove(found, m, N, log=lambda s: print("     " + s, flush=True))
    total = time.perf_counter() - t0
    ok = digits >= want_digits and bpsw and verdict == "PROVEN" and total <= limit_seconds
    record(key, {"m": m, "z": list(found), "form": f"|z(z+1)...(z+{m - 1}) - i|^2 with z = {found[0]} + {found[1]}i", "digits": digits, "tested": tested,
                 "search_seconds": search, "gmp_fermat_base_3": True, "pari_bpsw": bpsw, "proof": verdict, "attempts": attempts, "proof_seconds": secs,
                 "share_of_order_shown": share, "total_seconds": total, key: bool(ok)})
    print(f"{key}  PARI BPSW: {bpsw}; proof: {verdict} ({attempts} attempt(s), {secs:.0f}s); total {total:.0f}s -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "small"
    if cmd == "small":
        small()
    elif cmd == "hunt":
        m, want = int(sys.argv[2]), int(sys.argv[3])
        hunt(m, want, sys.argv[4] if len(sys.argv) > 4 else f"hunt_{m}")
