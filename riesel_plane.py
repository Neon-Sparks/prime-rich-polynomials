"""Test 1: the Riesel plane, numbers k*2^n - 1.

Pass/fail criteria are fixed in TESTS.md. CPU only: Python + numpy.
Run:  python riesel_plane.py
"""
import json
import os
import time
from multiprocessing import Pool

import numpy as np

K_MAX = 6000                 # odd k below this
N_LO, N_SPLIT, N_HI = 300, 900, 1500
W_LO, W_HI = 2000, 6000      # separate n range used only for the pattern score
SIEVE_P = 2000               # knock out with primes below this
MR_BASES = (2, 5, 7, 11, 13)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def small_primes(limit):
    s = np.ones(limit, bool)
    s[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return [int(p) for p in np.nonzero(s)[0]]


def sieve(ks, n_lo, n_hi, primes, want_class=False):
    """survive[row, col] is True when no prime in `primes` divides k*2^n - 1."""
    n_count = n_hi - n_lo
    surv = np.ones((len(ks), n_count), bool)
    cls = np.zeros((len(ks), n_count), np.uint8) if want_class else None
    for p in primes:
        if p == 2:
            continue
        # p divides k*2^n - 1  <=>  2^n = k^-1 (mod p)
        pw = np.empty(n_count, np.int16)
        v = pow(2, n_lo, p)
        for i in range(n_count):
            pw[i] = v
            v = (v * 2) % p
        inv = np.array([pow(int(k), -1, p) if k % p else 0 for k in ks], np.int16)
        hit = pw[None, :] == inv[:, None]
        if want_class:
            c = 1 if p == 3 else 2 if p == 5 else 3 if p == 7 else 4 if p <= 13 else 5
            cls[hit & (cls == 0)] = c
        surv &= ~hit
    return (surv, cls) if want_class else surv


def is_prp(n):
    if pow(3, n - 1, n) != 1:
        return False
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in MR_BASES:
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


def test_row(job):
    k, ns = job
    t = time.perf_counter()
    found = [n for n in ns if is_prp((k << n) - 1)]
    return k, found, time.perf_counter() - t


def ranks(x):
    x = np.asarray(x, float)
    order = np.argsort(x, kind="stable")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    # average ranks over ties
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    sums = np.bincount(inv, r)
    return (sums / cnt)[inv]


def spearman(a, b):
    return float(np.corrcoef(ranks(a), ranks(b))[0, 1])


def main():
    os.makedirs(OUT, exist_ok=True)
    primes = small_primes(SIEVE_P)
    ks = np.arange(1, K_MAX, 2)
    t0 = time.perf_counter()

    weight = sieve(ks, W_LO, W_HI, primes).sum(axis=1)
    surv, cls = sieve(ks, N_LO, N_HI, primes, want_class=True)
    print(f"knock-out step: {time.perf_counter() - t0:.1f}s, "
          f"{surv.sum():,} of {surv.size:,} cells survive ({surv.mean():.1%})", flush=True)

    jobs = [(int(k), [int(n) + N_LO for n in np.nonzero(surv[i])[0]]) for i, k in enumerate(ks)]
    is_prime = np.zeros_like(surv)
    row_time = np.zeros(len(ks))
    t1 = time.perf_counter()
    done = 0
    with Pool() as pool:
        for k, found, secs in pool.imap_unordered(test_row, jobs, chunksize=8):
            i = (k - 1) // 2
            row_time[i] = secs
            for n in found:
                is_prime[i, n - N_LO] = True
            done += 1
            if done % 500 == 0:
                print(f"  {done}/{len(ks)} rows, {is_prime.sum():,} primes, "
                      f"{time.perf_counter() - t1:.0f}s", flush=True)
    wall = time.perf_counter() - t1
    print(f"primality tests: {wall:.0f}s wall, {row_time.sum():.0f}s CPU", flush=True)

    np.savez_compressed(os.path.join(OUT, "riesel_plane.npz"), ks=ks, weight=weight,
                        surv=surv, cls=cls, is_prime=is_prime, row_time=row_time,
                        n_lo=N_LO, n_split=N_SPLIT, n_hi=N_HI)

    split = N_SPLIT - N_LO
    p_train = is_prime[:, :split].sum(axis=1)
    p_test = is_prime[:, split:].sum(axis=1)
    t_test = surv[:, split:].sum(axis=1)
    t_all = surv.sum(axis=1)
    p_all = is_prime.sum(axis=1)

    order = np.argsort(weight, kind="stable")
    groups = np.array_split(order, 10)
    rows = []
    for g in groups:
        tests, hits = int(t_test[g].sum()), int(p_test[g].sum())
        rate = hits / tests
        rows.append({
            "weight_min": int(weight[g].min()), "weight_max": int(weight[g].max()),
            "primes_per_row": hits / len(g), "tests": tests, "primes": hits,
            "primes_per_1000_tests": 1000 * rate,
            "std_err_per_1000": 1000 * (rate * (1 - rate) / tests) ** 0.5,
            "primes_per_cpu_minute": 60 * float(p_all[g].sum()) / float(row_time[g].sum()),
        })
    overall = p_test.sum() / t_test.sum()
    top, bottom = rows[-1], rows[0]
    top_rate = top["primes"] / top["tests"]
    se_gap = (top_rate * (1 - top_rate) / top["tests"] + overall * (1 - overall) / t_test.sum()) ** 0.5
    z = (top_rate - overall) / se_gap

    rho_a = spearman(weight, p_test)
    rho_c = spearman(p_train, p_test)
    ratio = top["primes_per_row"] / max(bottom["primes_per_row"], 1e-9)
    a_pass = rho_a > 0.3 and ratio >= 2
    b_pass = top_rate >= 1.15 * overall and z > 3
    c_pass = rho_c > 0.3

    summary = {
        "rows": len(ks), "cells": int(surv.size), "tests_run": int(t_all.sum()),
        "primes_found": int(p_all.sum()), "largest_prime": None,
        "deciles_low_to_high_weight": rows,
        "1A": {"spearman": rho_a, "top_over_bottom": ratio, "pass": bool(a_pass)},
        "1B": {"top_rate_per_1000": 1000 * top_rate, "overall_per_1000": 1000 * float(overall),
               "gain": float(top_rate / overall - 1), "z": float(z), "pass": bool(b_pass)},
        "1C": {"spearman": rho_c, "pass": bool(c_pass)},
        "cpu_seconds": float(row_time.sum()), "wall_seconds": wall,
    }
    big = np.argwhere(is_prime)
    if len(big):
        j = big[:, 1].max()
        i = big[big[:, 1] == j][:, 0].max()
        k, n = int(ks[i]), int(j + N_LO)
        summary["largest_prime"] = {"k": k, "n": n, "digits": len(str((k << n) - 1))}
    with open(os.path.join(OUT, "riesel_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"\n{summary['primes_found']:,} primes from {summary['tests_run']:,} tests")
    print("tenths of rows, lowest weight to highest (held-back half, n 900..1499):")
    print("  weight        primes/row   tests    primes  per 1000 tests   primes/CPU-min")
    for r in rows:
        print(f"  {r['weight_min']:4d}-{r['weight_max']:<4d}   {r['primes_per_row']:9.2f}  {r['tests']:7,}  "
              f"{r['primes']:7,}   {r['primes_per_1000_tests']:6.2f} +-{r['std_err_per_1000']:.2f}"
              f"   {r['primes_per_cpu_minute']:8.1f}")
    print(f"1A  rank corr {rho_a:.3f}, top/bottom {ratio:.1f}x  -> {'PASS' if a_pass else 'FAIL'}")
    print(f"1B  top tenth {1000 * top_rate:.2f} vs average {1000 * overall:.2f} per 1000 tests "
          f"({top_rate / overall - 1:+.1%}, z={z:.1f})  -> {'PASS' if b_pass else 'FAIL'}")
    print(f"1C  rank corr first half vs held-back {rho_c:.3f}  -> {'PASS' if c_pass else 'FAIL'}")
    if summary["largest_prime"]:
        lp = summary["largest_prime"]
        print(f"largest: {lp['k']}*2^{lp['n']}-1 ({lp['digits']} digits)")


if __name__ == "__main__":
    main()
