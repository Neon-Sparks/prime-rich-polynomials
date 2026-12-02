"""Round 41: the pattern hunt. One fair score for any proposed pattern among the survivors of a sieve.

A pattern is anything, other than more dividing, that says which survivors of the sieve are more likely to be prime.
Score: rank the survivors by the pattern; lift = (share of primes in the top tenth) / (share of primes among all).

Pass/fail criteria are fixed in TESTS.md (round 41, tests 51A to 51D).

  python formulas/pattern_hunt.py run        all four tests, results in results/pattern_hunt.json
  python formulas/pattern_hunt.py picture    report/figures/fig_pattern_hunt.png
"""
import json
import math
import os
import sys
import time

import numpy as np

import _paths

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "pattern_hunt.json")
ZEROS = os.path.join(OUT, "zeta_zeros_to_10000.npy")


def small_primes(limit):
    s = np.ones(limit + 1, dtype=bool)
    s[:2] = False
    for i in range(2, int(limit ** 0.5) + 1):
        if s[i]:
            s[i * i::i] = False
    return np.nonzero(s)[0]


def window(lo, width, sieve_below):
    """For lo <= n < lo + width: (is prime, survives the sieve by primes below `sieve_below`), as boolean arrays."""
    prime = np.ones(width, dtype=bool)
    survive = np.ones(width, dtype=bool)
    for p in small_primes(int(math.isqrt(lo + width)) + 1):
        p = int(p)
        start = max(p * p, (lo + p - 1) // p * p) - lo
        prime[start::p] = False
        if p < sieve_below:
            first = (lo + p - 1) // p * p - lo
            survive[first::p] = False
            if lo <= p < lo + width:
                survive[p - lo] = True                         # the prime itself is not struck
    if lo <= 1:
        prime[:max(0, 2 - lo)] = False
        survive[:max(0, 2 - lo)] = False
    return prime, survive


def lift(score, is_prime, rng):
    """(lift of the top tenth, its z; lift of the bottom tenth, its z). Ties are broken at random."""
    order = np.lexsort((rng.random(len(score)), score))        # ascending by score
    base = is_prime.mean()
    k = max(1, len(score) // 10)
    se = math.sqrt(base * (1 - base) / k)
    top, bottom = is_prime[order[-k:]].mean(), is_prime[order[:k]].mean()
    return float(top / base), float((top - base) / se), float(bottom / base), float((bottom - base) / se)


def counts(row):
    return abs(row["top_lift"] - 1) >= 0.02 and abs(row["top_z"]) >= 5 or abs(row["bottom_lift"] - 1) >= 0.02 and abs(row["bottom_z"]) >= 5


def judge(name, score, is_prime, rng, res, quiet=False):
    t, tz, b, bz = lift(score, is_prime, rng)
    row = {"top_lift": t, "top_z": tz, "bottom_lift": b, "bottom_z": bz}
    row["counts_as_a_pattern"] = bool(counts(row))
    res[name] = row
    if not quiet:
        print(f"     {name}: top tenth {t:.3f} ({tz:+.1f} standard errors), bottom tenth {b:.3f} ({bz:+.1f}) -> "
              f"{'A PATTERN' if row['counts_as_a_pattern'] else 'no pattern'}", flush=True)
    return row


# ---------- the zeros of Riemann's zeta function, by the Riemann-Siegel formula ----------
def big_z(t):
    """Hardy's Z(t): real, and zero exactly where zeta(1/2 + it) is."""
    t = np.asarray(t, dtype=np.float64)
    theta = t / 2 * np.log(t / (2 * math.pi)) - t / 2 - math.pi / 8 + 1 / (48 * t) + 7 / (5760 * t ** 3)
    a = np.sqrt(t / (2 * math.pi))
    N = np.floor(a)
    total = np.zeros_like(t)
    for n in range(1, int(N.max()) + 1):
        total += np.where(n <= N, np.cos(theta - t * math.log(n)) / math.sqrt(n), 0.0)
    p = a - N
    c0 = np.cos(2 * math.pi * (p * p - p - 1 / 16)) / np.cos(2 * math.pi * p)
    return 2 * total + np.where(N % 2 == 1, 1.0, -1.0) * (t / (2 * math.pi)) ** -0.25 * c0


def zeros_to(T=10000.0, step=0.004):
    if os.path.exists(ZEROS):
        return np.load(ZEROS)
    grid = np.arange(10.0, T + step, step)
    z = big_z(grid)
    idx = np.nonzero(np.sign(z[:-1]) * np.sign(z[1:]) < 0)[0]
    lo, hi = grid[idx].copy(), grid[idx + 1].copy()
    flo = z[idx].copy()
    for _ in range(40):
        mid = (lo + hi) / 2
        fm = big_z(mid)
        left = np.sign(fm) == np.sign(flo)
        lo = np.where(left, mid, lo)
        flo = np.where(left, fm, flo)
        hi = np.where(left, hi, mid)
    zeros = (lo + hi) / 2
    zeros = zeros[zeros <= T]
    np.save(ZEROS, zeros)
    return zeros


def wave_height(n, zeros, T):
    """Minus the summed waves at n (weighted so the cut-off at height T does not ring): high where the primes are."""
    logs = np.log(np.asarray(n, dtype=np.float64))
    weights = 1 - zeros / T
    out = np.empty(len(logs))
    for i in range(0, len(logs), 4000):
        out[i:i + 4000] = -(np.cos(np.outer(logs[i:i + 4000], zeros)) * weights).sum(axis=1)
    return out


def run():
    rng = np.random.default_rng(5100)
    res = {}
    t0 = time.perf_counter()
    lo, width = 10 ** 12, 2 * 10 ** 7
    prime, survive = window(lo, width, 1000)
    idx = np.nonzero(survive)[0]
    n = (lo + idx).astype(np.int64)
    y = prime[idx]
    half = len(n) // 2
    test = slice(half, None)
    print(f"Survivors between 10^12 and 10^12 + 2x10^7 of the sieve by primes below 1,000: {len(n):,}; {int(y.sum()):,} are prime ({y.mean():.1%}) "
          f"[{time.perf_counter() - t0:.0f}s]", flush=True)
    res["survivors"] = {"count": int(len(n)), "primes": int(y.sum()), "share_prime": float(y.mean())}

    # 51A
    a = {}
    r1 = judge("random numbers", rng.random(len(n))[test], y[test], rng, a)
    cheat = np.zeros(len(n))
    for p in small_primes(5000):
        if p > 1000:
            cheat -= (n % int(p) == 0)
    r2 = judge("cheat: looks at factors from 1,009 to 5,000", cheat[test], y[test], rng, a)
    ok_a = (not r1["counts_as_a_pattern"]) and r2["counts_as_a_pattern"]
    a["51A"] = bool(ok_a)
    res["51A"] = a
    print("51A", "PASS" if ok_a else "FAIL", flush=True)

    # 51B
    b = {}
    nf = n.astype(np.float64)
    f_pi, f_inv, f_gold = np.mod(nf * math.pi, 1.0), np.mod(nf / math.pi, 1.0), np.mod(nf * (1 + 5 ** 0.5) / 2, 1.0)
    f_wave = np.cos(14.134725141734693 * np.log(nf))
    bits = ((n[:, None] >> np.arange(40)) & 1).astype(np.float64)
    judge("fractional part of n x pi", f_pi[test], y[test], rng, b)
    judge("fractional part of n / pi", f_inv[test], y[test], rng, b)
    judge("fractional part of n x golden ratio", f_gold[test], y[test], rng, b)
    judge("first Riemann wave, cos(14.1347 ln n)", f_wave[test], y[test], rng, b)
    judge("number of 1s in binary", bits.sum(axis=1)[test], y[test], rng, b)
    judge("last six decimal digits", (n % 10 ** 6).astype(np.float64)[test], y[test], rng, b)
    X = np.column_stack([bits, f_pi, f_inv, f_gold, f_wave, np.ones(len(n))])
    X[:, :44] -= X[:half, :44].mean(axis=0)
    w = np.zeros(X.shape[1])
    yt = y[:half].astype(np.float64)
    for _ in range(300):                                       # a fitted rule (logistic regression) on the first half
        pr = 1 / (1 + np.exp(-X[:half] @ w))
        w -= 0.5 * (X[:half].T @ (pr - yt)) / half
    judge("rule fitted by the computer on the first half", (X[half:] @ w), y[test], rng, b)
    ok_b = not any(v["counts_as_a_pattern"] for v in b.values())
    b["51B_none_counts"] = bool(ok_b)
    res["51B"] = b
    print("51B", "prediction held: no pattern" if ok_b else "A PATTERN WAS FOUND: check it", flush=True)

    # 51C
    c = {}
    crowd = np.searchsorted(n, n + 31) - np.searchsorted(n, n - 30) - 1
    pad = np.zeros(width + 4, dtype=bool)
    pad[2:width + 2] = prime
    twin = pad[idx] | pad[idx + 4]                             # n - 2 or n + 2 is prime
    primes_all = lo + np.nonzero(prime)[0]
    k = np.searchsorted(primes_all, n) - 1                     # index of the previous prime (strictly below n)
    good = k >= 1
    back = np.where(good, n - primes_all[np.maximum(k, 0)], 0)
    before = np.where(good, primes_all[np.maximum(k, 0)] - primes_all[np.maximum(k - 1, 0)], 0)
    keep = np.zeros(len(n), dtype=bool)
    keep[half:] = True
    keep &= good
    judge("survivors within 30 either side", crowd[keep].astype(np.float64), y[keep], rng, c)
    judge("n - 2 or n + 2 is prime", twin[keep].astype(np.float64), y[keep], rng, c)
    judge("distance back to the previous prime", back[keep].astype(np.float64), y[keep], rng, c)
    judge("size of the gap before that", before[keep].astype(np.float64), y[keep], rng, c)
    ok_c = not any(v["counts_as_a_pattern"] for v in c.values())
    c["51C_none_counts"] = bool(ok_c)
    res["51C"] = c
    print("51C", "prediction held: no pattern" if ok_c else "A PATTERN WAS FOUND: check it", flush=True)

    # 51D
    d = {}
    zeros = zeros_to()
    T = 10000.0
    expected = T / (2 * math.pi) * math.log(T / (2 * math.pi * math.e)) + 7 / 8
    d["zeros"] = {"count": int(len(zeros)), "expected_about": expected, "first_three": [float(v) for v in zeros[:3]]}
    print(f"     {len(zeros):,} zeros up to height 10,000 (the counting formula gives {expected:,.0f}); the first three: "
          + ", ".join(f"{v:.6f}" for v in zeros[:3]), flush=True)
    lifts = []
    for lo_r, hi_r in ((10 ** 3, 10 ** 4), (10 ** 4, 10 ** 5), (10 ** 5, 10 ** 6), (10 ** 6, 10 ** 7)):
        pr, sv = window(lo_r, hi_r - lo_r, 30)
        ix = np.nonzero(sv)[0]
        if len(ix) > 200000:
            ix = np.sort(rng.choice(ix, 200000, replace=False))
        nn = lo_r + ix
        row = judge(f"waves, {lo_r:,} to {hi_r:,}", wave_height(nn, zeros, T), pr[ix], rng, d)
        row["survivors"], row["share_prime"] = int(len(ix)), float(pr[ix].mean())
        lifts.append(row["top_lift"])
    ok_d = lifts[0] >= 1.5 and lifts[0] > lifts[1] > lifts[2] > lifts[3] and lifts[3] < 1.05
    d["lifts"] = lifts
    d["51D"] = bool(ok_d)
    res["51D"] = d
    print("51D", "PASS" if ok_d else "FAIL", "| lifts by range:", ", ".join(f"{v:.2f}" for v in lifts), flush=True)
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2)
    print(f"({time.perf_counter() - t0:.0f}s)")


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    res = json.load(open(PATH))
    zeros = zeros_to()
    blue, orange, grey, ink = "#2a78d6", "#c7631d", "#b9b6ab", "#333333"
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.2), gridspec_kw={"width_ratios": [1.2, 0.95, 0.9]})
    ax = axes[0]
    xs = np.linspace(60, 110, 3000)
    ax.plot(xs, wave_height(xs, zeros, 10000.0), color=blue, lw=0.9)
    pr, _ = window(60, 51, 2)
    for p in 60 + np.nonzero(pr)[0]:
        ax.axvline(p, color=orange, lw=0.8, ls=":")
    ax.set_xlabel("n   (dotted lines: the primes)")
    ax.set_ylabel("height of the summed waves")
    ax.set_title("10,000 of Riemann's waves, added up, from 60 to 110", fontsize=10)
    ax = axes[1]
    rows = res["51D_prime"]["rows"]
    labels = ["10³-10⁴", "10⁴-10⁵", "10⁵-10⁶", "10⁶-10⁷", "10⁷-10⁸", "10⁸-10⁹"]
    seps = [r["separation"] for r in rows]
    ax.bar(range(len(seps)), seps, color=blue, width=0.62)
    for i, v in enumerate(seps):
        ax.text(i, v + 0.02, f"{v:.2f}" if v >= 0.05 else f"{v:.3f}", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(seps)))
    ax.set_xticklabels(labels, fontsize=8, rotation=30)
    ax.set_ylim(0, 1.12)
    ax.set_xlabel("size of the numbers looked at")
    ax.set_ylabel("how well the waves tell primes apart\n(1 = perfectly, 0 = not at all)")
    ax.set_title("The same 10,000 waves, at bigger numbers", fontsize=10)
    ax = axes[2]
    rows = [(k, v) for part in ("51A", "51B", "51C") for k, v in res[part].items() if isinstance(v, dict)]
    names = [k for k, _ in rows]
    vals = [v["top_lift"] for _, v in rows]
    y = list(range(len(rows)))[::-1]
    ax.axvspan(0.98, 1.02, color=grey, alpha=0.35)
    ax.barh(y, [v - 1 for v in vals], left=1, color=[orange if v["counts_as_a_pattern"] else blue for _, v in rows], height=0.6)
    ax.axvline(1, color=ink, lw=1)
    ax.set_xlim(0.95, 1.26)
    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=8)
    ax.set_xlabel("lift of the top tenth (grey band = chance)")
    ax.set_title("Other patterns, at numbers near a trillion", fontsize=10)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_pattern_hunt.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run()
    elif cmd == "picture":
        picture()
