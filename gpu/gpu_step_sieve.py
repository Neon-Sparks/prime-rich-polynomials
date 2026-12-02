"""Round 39: a sieve for the step-changing spiral, on the graphics card (plain CuPy array arithmetic, no custom kernel).

    N(z, m) = |z (z+1) ... (z+m-1) - i|^2,  z = a + bi.

For a prime p = 1 (mod 4) and J with J^2 = -1 (mod p): p divides N exactly when
    (a + bJ)(a + 1 + bJ) ... (a + m - 1 + bJ) = J   (mod p).
For a block of W starting columns a0 .. a0+W-1 (W <= m) every window contains the same core of factors, columns
a0+W .. a0+m-1, so with C = the core's product, the window starting at a0+s is
    (product of columns a0+s .. a0+W-1) * C * (product of columns a0+m .. a0+m+s-1).
One pass along the row gives all W of them. Both square roots J and p - J are used (the two primes above p).

Pass/fail criteria are fixed in TESTS.md (round 39, tests 49A and 49B).

  python gpu/gpu_step_sieve.py test        49A and 49B
"""
import json
import math
import os
import sys
import time

import gmpy2
import numpy as np

import _paths
import gpu_under as gu
from gpu_under import cp

sys.path.insert(0, os.path.join(_paths.ROOT, "formulas"))
import step_proof as stp  # noqa: E402

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "gpu_step_sieve.json")


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def primes_1_mod_4(limit):
    """The primes = 1 (mod 4) below limit and, for each, both square roots of -1."""
    sieve = np.ones(limit // 2, dtype=bool)                    # odd numbers 1, 3, 5, ...
    sieve[0] = False
    for i in range(1, int(limit ** 0.5) // 2 + 1):
        if sieve[i]:
            sieve[2 * i * (i + 1)::2 * i + 1] = False
    ps = 2 * np.nonzero(sieve)[0] + 1
    ps = ps[ps % 4 == 1].astype(np.int64)
    roots = np.zeros(len(ps), dtype=np.int64)
    todo = np.arange(len(ps))
    for base in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97):
        if not len(todo):
            break
        p = ps[todo]
        r = powmod(np.full(len(p), base, dtype=np.int64), (p - 1) // 4, p)
        ok = (r * r) % p == p - 1                              # base was not a square, so r is a square root of -1
        roots[todo[ok]] = r[ok]
        todo = todo[~ok]
    assert not len(todo)
    return ps, roots


def powmod(base, exp, mod):
    """Elementwise base^exp mod `mod` for int64 arrays with mod below 2^31."""
    result = np.ones_like(base)
    base = base % mod
    exp = exp.copy()
    while exp.any():
        odd = (exp & 1).astype(bool)
        result[odd] = result[odd] * base[odd] % mod[odd]
        base = base * base % mod
        exp >>= 1
    return result


def sieve(m, a0, width, rows, limit, chunk=1 << 20):
    """Strikes for the candidates z = a + bi, a0 <= a < a0 + width, b in rows. Returns {(a, b): prime}."""
    assert width <= m and limit < 2 ** 31
    ps, roots = primes_1_mod_4(limit)
    p_all = np.concatenate([ps, ps])
    j_all = np.concatenate([roots, ps - roots])                # both square roots
    hits = {}
    for start in range(0, len(p_all), chunk):
        p = cp.asarray(p_all[start:start + chunk])
        J = cp.asarray(j_all[start:start + chunk])
        for b in rows:
            bJ = b * J % p
            col = lambda t: (a0 + t + bJ) % p                  # the factor in column a0 + t
            core = cp.ones_like(p)
            for t in range(width, m):
                core = core * col(t) % p
            suffix = [None] * (width + 1)                      # suffix[s] = product of columns a0+s .. a0+width-1
            suffix[width] = cp.ones_like(p)
            for s in range(width - 1, -1, -1):
                suffix[s] = suffix[s + 1] * col(s) % p
            prefix = cp.ones_like(p)                           # product of columns a0+m .. a0+m+s-1
            for s in range(width):
                value = suffix[s] * core % p * prefix % p
                idx = cp.nonzero(value == J)[0]
                if idx.size:
                    hits.setdefault((a0 + s, b), int(p[idx[0]]))
                prefix = prefix * col(m + s) % p
            del suffix
    return hits, len(ps)


def test():
    m, a0, width, rows = 600, 60, 400, list(range(1, 41))
    cands = [(a, b) for a in range(a0, a0 + width) for b in rows]
    res = {}
    t0 = time.perf_counter()
    hits, nprimes = sieve(m, a0, width, rows, 10 ** 7)
    secs = time.perf_counter() - t0
    numbers = {z: stp.number(z, m) for z in cands}
    wrong = sum(numbers[z] % p != 0 for z, p in hits.items())
    left = [z for z in cands if z not in hits]
    ps, _ = primes_1_mod_4(10 ** 7)
    chunks, prod = [], gmpy2.mpz(1)
    for k, p in enumerate(ps.tolist()):
        prod *= p
        if k % 2000 == 1999:
            chunks.append(prod)
            prod = gmpy2.mpz(1)
    chunks.append(prod)
    missed = sum(any(gmpy2.gcd(numbers[z], c) != 1 for c in chunks) for z in left)
    known = (87, 21) in left
    ok_a = wrong == 0 and missed == 0 and known
    trial = [z for z in cands if all(numbers[z] % q for q in stp.SMALL_PRIMES)]
    both = [z for z in left if z in set(trial)]
    ratio = len(both) / len(trial)
    ok_b = ratio <= 0.7
    res.update({"m": m, "candidates": len(cands), "primes_used": nprimes, "sieve_seconds": secs, "struck": len(hits), "strikes_with_a_wrong_factor": int(wrong),
                "left": len(left), "left_with_a_missed_factor": int(missed), "known_prime_left_standing": bool(known),
                "left_by_trial_division_to_20000": len(trial), "left_by_both": len(both), "ratio": ratio, "49A": bool(ok_a), "49B": bool(ok_b)})
    print(f"49A  {len(cands):,} candidates, {nprimes:,} primes = 1 (mod 4) below 10^7, {secs:.0f}s on the card: {len(hits):,} struck ({wrong} with a wrong factor), "
          f"{len(left):,} left ({missed} with a missed factor); the known prime is {'left standing' if known else 'STRUCK'} -> {'PASS' if ok_a else 'FAIL'}", flush=True)
    print(f"49B  trial division to 20,000 leaves {len(trial):,}; with the sieve to 10^7 as well, {len(both):,}: ratio {ratio:.2f} -> {'PASS' if ok_b else 'FAIL'}", flush=True)
    t0 = time.perf_counter()
    hits8, n8 = sieve(m, a0, width, rows, 10 ** 8)
    both8 = [z for z in trial if z not in hits8]
    res.update({"left_after_1e8": len(both8), "ratio_1e8": len(both8) / len(trial), "sieve_seconds_1e8": time.perf_counter() - t0, "primes_used_1e8": n8})
    print(f"     to 10^8 ({n8:,} primes, {time.perf_counter() - t0:.0f}s): {len(both8):,} left, ratio {len(both8) / len(trial):.2f}", flush=True)
    record("test", res)


if __name__ == "__main__":
    test()
