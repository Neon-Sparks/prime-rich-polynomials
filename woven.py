"""Round 10: the woven formula.

Several copies of the simplest shape, y^2 + y + A, woven into one formula whose roots are
    (root for A1) + m2*(root for A2) + m3*(root for A3) + ...
A prime can divide a value only if it hits every woven shape at once. The constants are chosen
one at a time, each to cover the primes the earlier ones miss, scored with exact root counts.
Pass/fail criteria are fixed in TESTS.md. CPU only (numpy, plus PARI to multiply the shapes out).

  python woven.py            run the staged search (2, then 3, then 4 woven shapes)
"""
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

from families import is_prime
from quadratics import small_primes

A_MAX = 10 ** 7
FIRST_P, FULL_P, EXACT_P = 300, 2000, 20000
REFINE_TOP = 500
N_CHECK = 30_000
MULTIPLIERS = (1, 2, 6)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PRIMES = small_primes(EXACT_P)


def weave(prev, a, m):
    """Integer coefficients (highest first) of the formula whose roots are root(prev) + m*root(y^2+y+a)."""
    from cypari import pari
    px = "+".join(f"({c})*x^{len(prev) - 1 - i}" for i, c in enumerate(prev))
    return [int(c) for c in pari(f"Vec(polresultant(y^2+y+({a}), subst({px}, x, x-({m})*y), y))")]


def irreducible(poly):
    from cypari import pari
    px = "+".join(f"({c})*x^{len(poly) - 1 - i}" for i, c in enumerate(poly))
    return bool(pari(f"polisirreducible({px})"))


def root_table(prev, m, p, rows=None):
    """w[r] = exact number of n mod p at which the woven formula vanishes when the new constant is r mod p.

    Works in Z[b] with b^2 = -b - r: evaluate prev at x = n - m*b, then take the norm u^2 - u*v + r*v^2.
    """
    r = (np.arange(p, dtype=np.int64) if rows is None else np.asarray(rows, np.int64))[:, None]
    xu = np.arange(p, dtype=np.int64)[None, :]
    xv = (-m) % p
    au = np.full((len(r), p), prev[0] % p, np.int64)
    av = np.zeros((len(r), p), np.int64)
    for c in prev[1:]:
        t = av * xv % p
        u = (au * xu - r * t) % p
        av = (au * xv + av * xu - t) % p
        au = (u + c % p) % p
    return ((au * au - au * av + r * (av * av % p)) % p == 0).sum(axis=1)


def log_local(w, p):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(w < p, np.log(np.maximum(1 - w / p, 1e-300) / (1 - 1 / p)), -np.inf)


def sweep(prev, m, a_max=A_MAX):
    """Score every new constant 1..a_max; return the best REFINE_TOP as (constant, score) by exact tables."""
    a = np.arange(1, a_max + 1, dtype=np.int64)
    s = np.zeros(len(a), np.float32)
    small = [p for p in PRIMES if p < FIRST_P]
    for p in small:
        s += log_local(root_table(prev, m, p), p).astype(np.float32)[a % p]
    cand = a[np.argpartition(s, -REFINE_TOP)[-REFINE_TOP:]]
    s2 = np.zeros(len(cand))
    for p in PRIMES:
        if p >= FULL_P:
            break
        res = cand % p
        rows, inv = np.unique(res, return_inverse=True)
        s2 += log_local(root_table(prev, m, p, rows), p)[inv]
    order = np.argsort(s2)[::-1]
    return [(int(cand[i]), float(np.exp(s2[i]))) for i in order]


def exact(poly):
    """Richness from exact root counts for every prime below EXACT_P, and the first primes not dodged."""
    total, missed = 0.0, []
    for p in PRIMES:
        n = np.arange(p, dtype=np.int64)
        acc = np.zeros(p, np.int64)
        for c in poly:
            acc = (acc * n + c % p) % p
        w = int((acc == 0).sum())
        if w and len(missed) < 6:
            missed.append(p)
        total += float(log_local(np.array([w]), p)[0])
    return math.exp(total), missed


def value(poly, n):
    acc = 0
    for c in poly:
        acc = acc * n + c
    return abs(acc)


def count_chunk(job):
    poly, lo, hi = job
    hits, expected = 0, 0.0
    for n in range(lo, hi):
        v = value(poly, n)
        if v > 3:
            expected += 1 / math.log(v)
            hits += is_prime(v)
    return hits, expected


def measure(poly, pool):
    step = 500
    parts = pool.map(count_chunk, [(poly, lo, min(lo + step, N_CHECK + 1)) for lo in range(1, N_CHECK + 1, step)])
    hits, expected = sum(p[0] for p in parts), sum(p[1] for p in parts)
    return hits, hits / expected


def describe(consts, mults, poly, score_sweep, pool, searched):
    ex, missed = exact(poly)
    hits, rich = measure(poly, pool)
    row = {"shapes": len(consts), "dimension": len(poly) - 1, "constants": consts, "multipliers": mults,
           "candidates_searched": searched, "score": ex, "sweep_score": score_sweep, "richness": rich,
           "primes_in_30000": hits, "digits_at_1": len(str(value(poly, 1))),
           "digits_at_30000": len(str(value(poly, N_CHECK))), "first_primes_not_dodged": missed,
           "coefficients": [str(c) for c in poly]}
    print(f"  {len(consts)} shapes ({row['dimension']}D)  A = {consts}, m = {mults}: score {ex:.3f}, measured "
          f"{rich:.3f} ({hits:,} primes in {N_CHECK:,}); numbers of {row['digits_at_1']} to "
          f"{row['digits_at_30000']} digits; first primes not dodged {missed}", flush=True)
    return row


def best_extension(prev, searched, label):
    """Try each multiplier, return the best irreducible extension as (constant, multiplier, poly, score)."""
    found = []
    for m in MULTIPLIERS:
        t0 = time.perf_counter()
        top = sweep(prev, m)
        for a, sc in top[:8]:
            poly = weave(prev, a, m)
            if irreducible(poly):
                # the sweep's tables must agree with root counts of the multiplied-out formula
                for p in PRIMES[:95]:
                    n = np.arange(p, dtype=np.int64)
                    acc = np.zeros(p, np.int64)
                    for c in poly:
                        acc = (acc * n + c % p) % p
                    assert int((acc == 0).sum()) == int(root_table(prev, m, p, [a % p])[0]), (a, m, p)
                found.append((sc, a, m, poly))
                print(f"    {label}, multiplier {m}: best constant {a:,} score {sc:.3f} "
                      f"({time.perf_counter() - t0:.0f}s)", flush=True)
                break
    found.sort(reverse=True)
    return found


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    with Pool() as pool:
        print("Stage 1: single shapes (for reference)")
        seeds = {}
        for a1 in (41, 27941, 247757):
            seeds[a1] = [1, 1, a1]
            rows.append(describe([a1], [1], seeds[a1], None, pool, 0))

        print("Stage 2: two woven shapes (4D)")
        two = []
        for a1, p1 in seeds.items():
            for sc, a2, m, poly in best_extension(p1, A_MAX, f"A1 = {a1}"):
                two.append((sc, [a1, a2], [1, m], poly))
        two.sort(reverse=True)
        searched2 = len(seeds) * len(MULTIPLIERS) * A_MAX
        best2 = []
        for sc, consts, mults, poly in two[:3]:
            r = describe(consts, mults, poly, sc, pool, searched2)
            rows.append(r)
            best2.append((r["richness"], consts, mults, poly))
        best2.sort(reverse=True)
        b_pass = best2[0][0] > 10.34
        print(f"15B  best two-shape richness {best2[0][0]:.2f} vs 10.34  -> {'PASS' if b_pass else 'FAIL'}", flush=True)

        if b_pass:
            print("Stage 3: three woven shapes (8D)")
            three = []
            for _, consts, mults, poly in best2[:2]:
                for sc, a3, m, p3 in best_extension(poly, A_MAX, f"A = {consts}"):
                    three.append((sc, consts + [a3], mults + [m], p3))
            three.sort(reverse=True)
            searched3 = searched2 + 2 * len(MULTIPLIERS) * A_MAX
            best3 = []
            for sc, consts, mults, poly in three[:3]:
                r = describe(consts, mults, poly, sc, pool, searched3)
                rows.append(r)
                best3.append((r["richness"], consts, mults, poly))
            best3.sort(reverse=True)

            print("Stage 4: four woven shapes (16D)")
            four = []
            _, consts, mults, poly = best3[0]
            for sc, a4, m, p4 in best_extension(poly, A_MAX, f"A = {consts}"):
                four.append((sc, consts + [a4], mults + [m], p4))
            four.sort(reverse=True)
            searched4 = searched3 + len(MULTIPLIERS) * A_MAX
            for sc, consts, mults, poly in four[:2]:
                rows.append(describe(consts, mults, poly, sc, pool, searched4))

    with open(os.path.join(OUT, "woven_summary.json"), "w") as f:
        json.dump({"rows": rows}, f, indent=2)
    print("\n  shapes  dim  richness  score   digits      searched   constants")
    for r in rows:
        print(f"  {r['shapes']:>4}   {r['dimension']:>3}   {r['richness']:7.3f}  {r['score']:6.3f}  "
              f"{r['digits_at_1']:>3}-{r['digits_at_30000']:<3}  {r['candidates_searched']:>12,}   {r['constants']} m={r['multipliers']}")


if __name__ == "__main__":
    main()
