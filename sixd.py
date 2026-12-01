"""Round 6, test 8: a 6D shape made by intersecting a 2D and a 3D shape.

f(n) = g(n - b1) * g(n - b2), where g is the Shanks cubic with parameter a and b1, b2 are the
roots of y^2 + y + A. Its roots are (cubic root) + (quadratic root), so a prime divides a
value only if it hits both patterns. Pass/fail criteria are fixed in TESTS.md.
Run:  python sixd.py
"""
import json
import math
import os
import random
import time
from multiprocessing import Pool

import numpy as np

from families import FAMILIES, is_prime, root_counts
from quadratics import small_primes

A_RANGE = 3162            # a = 1..3162 and the first 3162 odd A: 10^7 pairs
FIRST_P, FULL_P = 300, 2000
REFINE_TOP, TOP = 2000, 10
N_CHECK = 30_000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
CUBIC = FAMILIES["3D Shanks cubic"][1]
QUAD = FAMILIES["2D quadratic"][1]


def six(a, A, n):
    """Value of the 6D formula at n: norm of g(n - b), b^2 = -b - A, computed in Z[b]."""
    def mul(x, y):
        return (x[0] * y[0] - A * x[1] * y[1], x[0] * y[1] + x[1] * y[0] - x[1] * y[1])
    x = (n, -1)
    x2 = mul(x, x)
    x3 = mul(x2, x)
    u = x3[0] - a * x2[0] - (a + 3) * x[0] - 1
    v = x3[1] - a * x2[1] - (a + 3) * x[1]
    return u * u - u * v + A * v * v


def count(job):
    a, A = job
    hits, expected = 0, 0.0
    for n in range(1, N_CHECK + 1):
        v = abs(six(a, A, n))
        if v > 2:
            expected += 1 / math.log(v)
            if is_prime(v):
                hits += 1
    return a, A, hits, hits / expected, len(str(abs(six(a, A, N_CHECK))))


def lut(p):
    k = np.arange(7)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(k < p, np.log(np.maximum(1 - k / p, 1e-300) / (1 - 1 / p)), -np.inf).astype(np.float32)


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.perf_counter()
    primes = small_primes(FULL_P)
    w3 = {p: root_counts(CUBIC, p) for p in primes}
    w2 = {p: root_counts(QUAD, p) for p in primes}

    rng = random.Random(8)
    bad = total = 0
    for _ in range(5):
        a, A = rng.randrange(1, 10 ** 6), rng.randrange(1, 10 ** 6, 2)
        for p in primes:
            brute = sum(1 for n in range(p) if six(a % p, A % p, n) % p == 0)
            total += 1
            bad += brute != int(w3[p][a % p]) * int(w2[p][A % p])
    a_pass = bad == 0
    print(f"8A  roots of the 6D formula = quadratic roots x cubic roots: {total - bad:,} of {total:,} "
          f"cases agree -> {'PASS' if a_pass else 'FAIL'}", flush=True)

    a = np.arange(1, A_RANGE + 1, dtype=np.int64)
    A = np.arange(1, 2 * A_RANGE, 2, dtype=np.int64)
    s = np.zeros((len(a), len(A)), np.float32)
    for p in primes:
        if p < FIRST_P:
            s += lut(p)[np.multiply.outer(w3[p][a % p], w2[p][A % p])]
    flat = np.argsort(s, axis=None)[::-1][:REFINE_TOP]
    ia, iA = np.unravel_index(flat, s.shape)
    ca, cA = a[ia], A[iA]
    s2 = np.zeros(len(ca))
    for p in primes:
        s2 += lut(p).astype(np.float64)[w3[p][ca % p] * w2[p][cA % p]]
    order = np.argsort(s2)[::-1][:TOP]
    print(f"scored {s.size:,} pairs in {time.perf_counter() - t0:.0f}s; best score "
          f"{math.exp(s2[order[0]]):.3f}", flush=True)

    with Pool() as pool:
        got = {(x, y): (h, r, d) for x, y, h, r, d in
               pool.imap_unordered(count, [(int(ca[i]), int(cA[i])) for i in order])}
    rows = []
    for i in order:
        h, r, d = got[(int(ca[i]), int(cA[i]))]
        rows.append({"a": int(ca[i]), "A": int(cA[i]), "score": float(np.exp(s2[i])),
                     "primes": h, "richness": r, "digits": d})
    best = max(rows, key=lambda x: x["richness"])
    b_pass = best["richness"] > 11.48
    with open(os.path.join(OUT, "sixd_summary.json"), "w") as f:
        json.dump({"8A": {"cases": total, "mismatches": bad, "pass": a_pass},
                   "8B": {"best": best, "pass": bool(b_pass)}, "top": rows}, f, indent=2)
    print(f"\n   cubic a  quadratic A   score  richness  primes in {N_CHECK:,}  digits at n={N_CHECK:,}")
    for r in sorted(rows, key=lambda x: -x["richness"]):
        print(f"  {r['a']:>8,}  {r['A']:>11,}  {r['score']:6.3f}   {r['richness']:6.3f}     {r['primes']:>6,}"
              f"          {r['digits']}")
    print(f"8B  best 6D richness {best['richness']:.2f} vs 5D 11.48  -> {'PASS' if b_pass else 'FAIL'}")


if __name__ == "__main__":
    main()
