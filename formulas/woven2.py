"""Round 10, pursuit: tighten the woven-formula numbers and improve the search cheaply.

1. Coordinate descent: after the one-at-a-time search, re-tune each constant in turn with the
   others held fixed. Each step is one more 10-million sweep on the CPU.
2. Sharper scores: exact root counts for every prime below 10^6 (PARI), and real primes counted
   among the first 300,000 values instead of 30,000.

  python formulas/woven2.py
"""
import json
import math
import os
import time
from multiprocessing import Pool

import _paths
import woven as w

N_BIG = 300_000
START = {2: ([247757, 9928954], [1, 1]),
         3: ([247757, 9928954, 1350], [1, 1, 2]),
         4: ([247757, 9928954, 1350, 669], [1, 1, 2, 6])}


def build(consts, mults, skip=None):
    """Multiply out the woven formula, optionally leaving one shape out."""
    idx = [i for i in range(len(consts)) if i != skip]
    first = idx[0]
    poly = [1, mults[first], mults[first] ** 2 * consts[first]]      # roots m*root(y^2+y+A)
    for i in idx[1:]:
        poly = w.weave(poly, consts[i], mults[i])
    return poly


def pari_score(poly, limit=10 ** 6):
    from cypari import pari
    px = "+".join(f"({c})*x^{len(poly) - 1 - i}" for i, c in enumerate(poly))
    s = pari(f"my(f={px}, s=0.); forprime(p=2, {limit}, my(k=#polrootsmod(f,p)); "
             f"s += log((1-k/p)/(1-1/p))); s")
    return math.exp(float(s))


def measure_big(poly, pool):
    step = 1000
    parts = pool.map(w.count_chunk, [(poly, lo, min(lo + step, N_BIG + 1)) for lo in range(1, N_BIG + 1, step)])
    hits, expected = sum(p[0] for p in parts), sum(p[1] for p in parts)
    return hits, hits / expected


def descend(consts, mults, rounds=2):
    consts = list(consts)
    best = None
    for rnd in range(rounds):
        changed = False
        for i in range(len(consts)):
            prev = build(consts, mults, skip=i)
            top = w.sweep(prev, mults[i])
            current = next((sc for a, sc in top if a == consts[i]), None)
            for a, sc in top[:8]:
                if w.irreducible(w.weave(prev, a, mults[i])):
                    if a != consts[i] and (current is None or sc > current * 1.0005):
                        print(f"    round {rnd + 1}, constant {i + 1}: {consts[i]:,} -> {a:,} "
                              f"(score {current if current else float('nan'):.3f} -> {sc:.3f})", flush=True)
                        consts[i] = a
                        changed = True
                    best = sc
                    break
        if not changed:
            break
    return consts, best


def report(label, consts, mults, pool, searched):
    poly = build(consts, mults)
    t0 = time.perf_counter()
    score = pari_score(poly)
    hits, rich = measure_big(poly, pool)
    _, missed = w.exact(poly)
    row = {"label": label, "shapes": len(consts), "dimension": len(poly) - 1, "constants": consts,
           "multipliers": mults, "score_to_1e6": score, "richness_300000": rich, "primes_in_300000": hits,
           "digits_at_1": len(str(w.value(poly, 1))), "digits_at_30000": len(str(w.value(poly, 30000))),
           "digits_at_300000": len(str(w.value(poly, N_BIG))), "first_primes_not_dodged": missed,
           "candidates_searched": searched, "coefficients": [str(c) for c in poly]}
    print(f"  {label}: A = {consts}, m = {mults}\n      score (primes to 1e6) {score:.3f}; measured {rich:.3f} "
          f"({hits:,} primes in {N_BIG:,}); numbers of {row['digits_at_1']} to {row['digits_at_30000']} digits "
          f"in the first 30,000; first primes not dodged {missed}  ({time.perf_counter() - t0:.0f}s)", flush=True)
    return row


def main():
    rows = []
    searched = {2: 9 * w.A_MAX, 3: 15 * w.A_MAX, 4: 18 * w.A_MAX}
    with Pool() as pool:
        for k, (consts, mults) in START.items():
            print(f"{k} woven shapes ({2 ** k}D)")
            rows.append(report("one at a time", consts, mults, pool, searched[k]))
            if k <= 3:
                better, _ = descend(consts, mults)
                if better != consts:
                    n_sweeps = 2 * k
                    rows.append(report("after re-tuning", better, mults, pool, searched[k] + n_sweeps * w.A_MAX))
                else:
                    print("    re-tuning found nothing better")
    with open(os.path.join(w.OUT, "woven_pursuit.json"), "w") as f:
        json.dump({"rows": rows}, f, indent=2)


if __name__ == "__main__":
    main()
