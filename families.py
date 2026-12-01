"""Round 5: the dimension ladder. One cyclic polynomial family per dimension, 2D to 6D.

Each family is f_a(n) with one integer parameter a. Coefficients are listed highest power
first and must be polynomials in a, so they can be reduced mod p.
Pass/fail criteria are fixed in TESTS.md. CPU only: Python + numpy.
Run:  python families.py
"""
import json
import math
import os
import time
from multiprocessing import Pool

import numpy as np

from quadratics import small_primes

A_MAX = 10 ** 7
FIRST_P, FULL_P = 300, 2000
REFINE_TOP, TOP = 2000, 10
N_CHECK = 30_000
MR12 = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

# name -> (dimension, coefficient function a -> [c_d, ..., c_0]); works on ints and numpy arrays
FAMILIES = {
    "2D quadratic": (2, lambda a: [1, 1, a]),
    "3D Shanks cubic": (3, lambda a: [1, -a, -(a + 3), -1]),
    "4D Washington quartic": (4, lambda a: [1, -a * a, -(a * a * a + 2 * a * a + 4 * a + 2), -a * a, 1]),
    "4D Gras quartic": (4, lambda a: [1, -a, -6, a, 1]),
    "5D Lehmer quintic": (5, lambda a: [1, a * a, -(2 * a ** 3 + 6 * a * a + 10 * a + 10),
                                        a ** 4 + 5 * a ** 3 + 11 * a * a + 15 * a + 5,
                                        a ** 3 + 4 * a * a + 10 * a + 10, 1]),
    "6D Gras sextic": (6, lambda a: [1, -2 * a, -(5 * a + 15), -20, 5 * a, 2 * a + 6, 1]),
}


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


def root_counts(coeffs, p):
    """w[a mod p] = number of n mod p with f_a(n) = 0 mod p (brute force over the p x p grid)."""
    a = np.arange(p, dtype=np.int64)[:, None]
    n = np.arange(p, dtype=np.int64)[None, :]
    acc = np.zeros((p, p), np.int64)
    for c in coeffs(a):
        acc = (acc * n + np.asarray(c, np.int64) % p) % p
    return (acc == 0).sum(axis=1)


def log_table(coeffs, p):
    w = root_counts(coeffs, p)
    with np.errstate(divide="ignore"):
        return np.log((1 - w / p) / (1 - 1 / p)).astype(np.float32)


def evaluate(coeffs, a, n):
    acc = 0
    for c in coeffs(a):
        acc = acc * n + c
    return acc


def count(job):
    name, a = job
    coeffs = FAMILIES[name][1]
    hits, expected, digits = 0, 0.0, 0
    for n in range(1, N_CHECK + 1):
        v = abs(evaluate(coeffs, a, n))
        if v > 2:
            expected += 1 / math.log(v)
            if is_prime(v):
                hits += 1
    digits = len(str(abs(evaluate(coeffs, a, N_CHECK))))
    return name, a, hits, hits / expected, digits


def family_check(name, primes):
    """6A: are roots all-or-nothing, and is the no-root share (d-1)/d?"""
    d, coeffs = FAMILIES[name]
    clean = none = total = 0
    for a in (1001, 20003, 300007, 4000037, 9999991):
        for p in primes:
            if p <= d:
                continue
            n = np.arange(p, dtype=np.int64)
            acc = np.zeros(p, np.int64)
            for c in coeffs(a % p):
                acc = (acc * n + c % p) % p
            w = int((acc == 0).sum())
            total += 1
            clean += w in (0, d)
            none += w == 0
    return clean / total, none / total


def main():
    os.makedirs(OUT, exist_ok=True)
    primes = small_primes(FULL_P)
    check_primes = small_primes(5000)
    results, jobs, ok_family = {}, [], {}
    for name, (d, coeffs) in FAMILIES.items():
        t0 = time.perf_counter()
        clean, none = family_check(name, check_primes)
        good = clean >= 0.98 and abs(none - (d - 1) / d) <= 0.04
        ok_family[name] = good
        print(f"[{name}] roots all-or-nothing at {clean:.1%} of primes; no roots at {none:.1%} "
              f"(expected {(d - 1) / d:.1%}) -> {'ok' if good else 'DROPPED'}", flush=True)
        results[name] = {"dimension": d, "clean": clean, "no_root_share": none, "ok": good}
        if not good:
            continue
        tables = {p: log_table(coeffs, p) for p in primes}
        a = np.arange(1, A_MAX + 1, dtype=np.int64)
        s = np.zeros(len(a), np.float32)
        for p in primes:
            if p < FIRST_P:
                s += tables[p][a % p]
        best = a[np.argsort(s)[::-1][:REFINE_TOP]]
        s2 = np.zeros(len(best))
        for p in primes:
            s2 += tables[p][best % p]
        order = np.argsort(s2)[::-1][:TOP]
        results[name]["top"] = [{"a": int(best[i]), "score": float(np.exp(s2[i]))} for i in order]
        jobs += [(name, int(best[i])) for i in order]
        print(f"[{name}] scored every parameter up to {A_MAX:,} in {time.perf_counter() - t0:.0f}s; "
              f"best score {math.exp(s2[order[0]]):.3f}", flush=True)

    with Pool() as pool:
        got = {(n, a): (h, r, dg) for n, a, h, r, dg in pool.imap_unordered(count, jobs)}
    print(f"\n  family                      best a   score  richness  primes in {N_CHECK:,}  digits at n={N_CHECK:,}")
    best_rich = {}
    for name, res in results.items():
        if not res["ok"]:
            continue
        for row in res["top"]:
            row["primes"], row["richness"], row["digits"] = got[(name, row["a"])]
        top = max(res["top"], key=lambda r: r["richness"])
        res["best"] = top
        best_rich[name] = top["richness"]
        print(f"  {name:<24} {top['a']:>10,}  {top['score']:6.3f}   {top['richness']:6.3f}     "
              f"{top['primes']:>6,}          {top['digits']}")
    with open(os.path.join(OUT, "families_summary.json"), "w") as f:
        json.dump(results, f, indent=2)

    r = best_rich.get
    if all(n in best_rich for n in ("2D quadratic", "3D Shanks cubic", "4D Washington quartic")):
        b = r("4D Washington quartic") > r("3D Shanks cubic") > r("2D quadratic")
        print(f"6B  2D {r('2D quadratic'):.2f} < 3D {r('3D Shanks cubic'):.2f} < 4D "
              f"{r('4D Washington quartic'):.2f}  -> {'PASS' if b else 'FAIL'}")
    if all(n in best_rich for n in ("4D Washington quartic", "5D Lehmer quintic", "6D Gras sextic")):
        c = r("6D Gras sextic") > r("5D Lehmer quintic") > r("4D Washington quartic")
        print(f"6C  4D {r('4D Washington quartic'):.2f} < 5D {r('5D Lehmer quintic'):.2f} < 6D "
              f"{r('6D Gras sextic'):.2f}  -> {'PASS' if c else 'FAIL'}")
    if "4D Gras quartic" in best_rich:
        print(f"6D  Gras quartic {r('4D Gras quartic'):.2f} vs cubic {r('3D Shanks cubic'):.2f}")


if __name__ == "__main__":
    main()
