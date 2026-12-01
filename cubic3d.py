"""Round 4: the "third dimension" - prime-rich cyclic cubics (Shanks family).

  f_a(n) = n^3 - a*n^2 - (a+3)*n - 1

Pass/fail criteria are fixed in TESTS.md. CPU only: Python + numpy.
Run:  python cubic3d.py
"""
import json
import math
import os
import random
import time
from multiprocessing import Pool

import numpy as np

from quadratics import ranks, small_primes

A_MAX = 10 ** 7
FIRST_P, FULL_P = 300, 2000
REFINE_TOP, TOP, CONTROLS = 2000, 20, 20
N_CHECK = 30_000
MR12 = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)   # exact below 3.3e24
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def is_prime(n):
    if n < 2:
        return False
    for p in MR12:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in MR12:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def root_table(p):
    """t[a mod p] = log of the local factor (1 - w/p)/(1 - 1/p), w = number of roots of f_a mod p."""
    a = np.arange(p, dtype=np.int64)[:, None]
    n = np.arange(p, dtype=np.int64)[None, :]
    w = ((n * n % p * n - a * (n * n % p) - (a + 3) * n - 1) % p == 0).sum(axis=1)
    with np.errstate(divide="ignore"):
        return np.log((1 - w / p) / (1 - 1 / p)).astype(np.float32)


def cubic(a, n):
    return n * n * n - a * n * n - (a + 3) * n - 1


def quad(a, n):
    return n * n + n + a


def count(job):
    kind, a = job
    f = cubic if kind == "cubic" else quad
    hits, expected = 0, 0.0
    for n in range(1, N_CHECK + 1):
        v = abs(f(a, n))
        if v > 2:
            expected += 1 / math.log(v)
            if is_prime(v):
                hits += 1
    return kind, a, hits, hits / expected


def main():
    os.makedirs(OUT, exist_ok=True)
    t0 = time.perf_counter()
    primes = small_primes(FULL_P)
    tables = {p: root_table(p) for p in primes}
    a = np.arange(A_MAX + 1, dtype=np.int64)
    s = np.zeros(len(a), np.float32)
    for p in primes:
        if p < FIRST_P:
            s += tables[p][a % p]
    best = np.argsort(s)[::-1][:REFINE_TOP]
    s2 = s[best].astype(np.float64)
    for p in primes:
        if p >= FIRST_P:
            s2 += tables[p][best % p]
    order = np.argsort(s2)[::-1]
    best, s2 = best[order], np.exp(s2[order])
    print(f"scored every a up to {A_MAX:,} in {time.perf_counter() - t0:.0f}s", flush=True)

    def full_score(x):
        return float(np.exp(sum(float(tables[p][x % p]) for p in primes)))

    chosen = [("cubic", int(x), float(c), "found") for x, c in zip(best[:TOP], s2[:TOP])]
    rng = random.Random(20261201)
    for _ in range(CONTROLS):
        x = rng.randrange(1, A_MAX)
        chosen.append(("cubic", x, full_score(x), "random"))
    refs = [("quad", 247757, None, "best quadratic, A <= 1e7"), ("quad", 41, None, "Euler")]

    with Pool() as pool:
        got = {(k, x): (h, r) for k, x, h, r in
               pool.imap_unordered(count, [(k, x) for k, x, _, _ in chosen + refs])}
    table = [{"kind": k, "a": x, "score": c, "label": lab, "primes": got[(k, x)][0],
              "richness": got[(k, x)][1]} for k, x, c, lab in chosen + refs]
    cub = [r for r in table if r["kind"] == "cubic"]
    rho = float(np.corrcoef(ranks([r["score"] for r in cub]), ranks([r["richness"] for r in cub]))[0, 1])
    top = max((r for r in cub if r["label"] == "found"), key=lambda r: r["richness"])
    ref = next(r for r in table if r["a"] == 247757 and r["kind"] == "quad")
    a_pass, b_pass = rho > 0.5, top["richness"] > ref["richness"]
    with open(os.path.join(OUT, "cubic3d_summary.json"), "w") as f:
        json.dump({"table": table, "5A": {"spearman": rho, "pass": bool(a_pass)},
                   "5B": {"best_cubic": top, "best_quadratic": ref, "pass": bool(b_pass)}}, f, indent=2)

    print(f"\n  kind          a  score   primes (n<={N_CHECK:,})  richness  label")
    for r in sorted(table, key=lambda r: -r["richness"]):
        sc = f"{r['score']:6.3f}" if r["score"] is not None else "      "
        print(f"  {r['kind']:<5} {r['a']:>10,}  {sc}  {r['primes']:>8,}          {r['richness']:6.3f}   {r['label']}")
    print(f"5A  rank corr score vs richness {rho:.3f}  -> {'PASS' if a_pass else 'FAIL'}")
    print(f"5B  best cubic a={top['a']:,} richness {top['richness']:.3f} vs best quadratic "
          f"{ref['richness']:.3f}  -> {'PASS' if b_pass else 'FAIL'}")


if __name__ == "__main__":
    main()
