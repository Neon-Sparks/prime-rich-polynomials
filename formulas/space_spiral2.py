"""Round 34: the space spiral, repairs and variations (processor only, small numbers).

Pass/fail criteria are fixed in TESTS.md (round 34, tests 43A to 43F).

  python formulas/space_spiral2.py carry     43A  a carrying rule that always stops
  python formulas/space_spiral2.py bands     43B  how large can the second spiral be?
  python formulas/space_spiral2.py sieve     43C  a sieve for a fixed second spiral
  python formulas/space_spiral2.py twist     43D  is the quarter-turn the right twist?
  python formulas/space_spiral2.py triangle  43E  the triangular grid
  python formulas/space_spiral2.py four      43F  four dimensions
  python formulas/space_spiral2.py picture   report/figures/fig_space_variations.png
"""
import json
import math
import os
import random
import sys
import time

import gmpy2
import numpy as np
from gmpy2 import mpz

import _paths
import space_spiral as ss

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "space_spiral2.json")
sys.set_int_max_str_digits(0)


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


# ---------- 43A, 43B: the capped carry ----------
def capped_carry(cr, ci, z, w, cap, mult=1):
    """At most `cap` passes. Returns True if the carries died out; otherwise the pending carry is left in place 0."""
    za, zb = z
    wc, wd = w
    n, L = za * za + zb * zb, len(cr)
    two_n = 2 * n
    ir = ii = 0
    for p in range(cap):
        for k in range(L):
            if p and not ir and not ii:
                return True
            vr = (cr[k] * mult if p == 0 else cr[k]) + ir
            vi = (ci[k] * mult if p == 0 else ci[k]) + ii
            qr = (2 * (vr * za + vi * zb) + n) // two_n
            qi = (2 * (vi * za - vr * zb) + n) // two_n
            cr[k] = vr - (qr * za - qi * zb)
            ci[k] = vi - (qr * zb + qi * za)
            ir = qr * wc - qi * wd
            ii = qr * wd + qi * wc
        ir, ii = -ii, ir                                       # back in at the bottom, multiplied by i
    if ir or ii:
        cr[0] += ir
        ci[0] += ii
        return False
    return True


def fermat3_capped(z, w, L, N, passes=3, final=8):
    """1 probable prime, 0 composite, 2 flagged (the last carry did not settle)."""
    xr, xi = [0] * L, [0] * L
    xr[0] = 1
    for bit in bin(int(N) - 1)[2:]:
        if max(max(map(abs, xr)), max(map(abs, xi))) > 10 ** 7:
            return 2                                           # the digits have run away (carries left behind keep piling up): counted as flagged
        a, b = np.array(xr, dtype=np.int64), np.array(xi, dtype=np.int64)
        fr = np.convolve(a, a) - np.convolve(b, b)
        fi = 2 * np.convolve(a, b)
        hr, hi = fr[:L].copy(), fi[:L].copy()
        hr[:L - 1] -= fi[L:]                                   # the wrap X^L = i
        hi[:L - 1] += fr[L:]
        xr, xi = [int(v) for v in hr], [int(v) for v in hi]
        capped_carry(xr, xi, z, w, passes, 3 if bit == "1" else 1)
    xr[0] -= 1
    if not capped_carry(xr, xi, z, w, final):
        return 2
    return int(not any(xr) and not any(xi))


def sample(rng, L, top, count, min_primes, lo_ratio, hi_ratio):
    """`count` admissible pairs with lo_ratio <= |w|/|z| < hi_ratio, at least `min_primes` of them probable primes (GMP)."""
    out, primes = [], 0
    while len(out) < count:
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        nz, nw = ss.norm(z), ss.norm(w)
        if nw < 2 or not (lo_ratio * lo_ratio * nz <= nw < hi_ratio * hi_ratio * nz) or not ss.admissible(z, w):
            continue
        N = mpz(ss.number(z, w, L))
        ref = gmpy2.powmod(3, N - 1, N) == 1
        room = count - len(out)
        if not ref and room <= min_primes - primes:
            continue                                           # keep the remaining places for primes
        out.append((z, w, N, bool(ref)))
        primes += ref
    return out


def judge(rows, L):
    wrong_no = wrong_yes = flagged = primes = 0
    for z, w, N, ref in rows:
        got = fermat3_capped(z, w, L, N)
        primes += ref
        if got == 2:
            flagged += 1
        elif got == 1 and not ref:
            wrong_yes += 1
        elif got == 0 and ref:
            wrong_no += 1
    return {"candidates": len(rows), "probable_primes_by_gmp": primes, "flagged": flagged, "wrong_composite": wrong_no, "wrong_prime": wrong_yes}


def carry():
    rng = random.Random(4301)
    res, ok = {}, True
    for L, top, count, min_primes in ((8, 120, 2000, 0), (64, 60, 300, 10), (256, 60, 60, 5)):
        t0 = time.perf_counter()
        r = judge(sample(rng, L, top, count, min_primes, 0.0, 0.2), L)
        good = r["wrong_composite"] == 0 and r["wrong_prime"] == 0 and r["flagged"] <= 0.01 * count and r["probable_primes_by_gmp"] >= 1
        ok &= good
        res[f"L{L}"] = r
        print(f"43A  L = {L}: {count:,} candidates ({r['probable_primes_by_gmp']} probable primes): wrong verdicts {r['wrong_composite'] + r['wrong_prime']}, "
              f"flagged {r['flagged']} ({time.perf_counter() - t0:.0f}s) -> {'ok' if good else 'NOT ok'}", flush=True)
    res["43A"] = bool(ok)
    record("carry", res)
    print("43A", "PASS" if ok else "FAIL", flush=True)
    return ok


def bands():
    rng = random.Random(4302)
    res = {}
    for L, top, per_band, min_primes in ((8, 120, 334, 0), (64, 60, 56, 3)):
        rows = []
        for b in range(9):
            r = judge(sample(rng, L, top, per_band, min_primes, b / 10, (b + 1) / 10), L)
            r["band"] = [b / 10, (b + 1) / 10]
            rows.append(r)
            print(f"43B  L = {L}, |w|/|z| from {b / 10:.1f} to {(b + 1) / 10:.1f}: {r['candidates']} candidates ({r['probable_primes_by_gmp']} primes), "
                  f"flagged {r['flagged']}, wrongly composite {r['wrong_composite']}, wrongly prime {r['wrong_prime']}", flush=True)
        res[f"L{L}"] = rows
    good_bands = [b for b in range(4, 9) if all(res[k][b]["wrong_composite"] == 0 and res[k][b]["wrong_prime"] == 0
                                                 and res[k][b]["flagged"] <= 0.05 * res[k][b]["candidates"] for k in ("L8", "L64"))]
    ok = bool(good_bands)
    res["bands_at_or_above_0.4_that_work"] = [[b / 10, (b + 1) / 10] for b in good_bands]
    res["43B"] = ok
    record("bands", res)
    print("43B", "PASS" if ok else "FAIL", "| bands at or above 0.4 that work:", res["bands_at_or_above_0.4_that_work"], flush=True)
    return ok


# ---------- 43C: the sieve ----------
def sieve():
    L, w, top, limit = 8, (2, 1), 300, 100000
    m = 4 * L
    cand = {}
    for a in range(1, top + 1):
        for b in range(0, top + 1):
            z = (a, b)
            if 25 * ss.norm(w) <= ss.norm(z) and ss.admissible(z, w):
                cand[z] = 0
    ps = [p for p in range(m + 1, limit, m) if gmpy2.is_prime(p)]
    c, d = w
    for p in ps:
        x = 2
        while True:
            h = pow(x, (p - 1) // m, p)
            if pow(h, m // 2, p) == p - 1:
                break
            x += 1
        for j in range(2 * L):
            r = pow(h, 2 * j + 1, p)
            J = pow(r, L, p)
            rhs = r * (c + d * J) % p
            for b in range(0, top + 1):
                a0 = (rhs - b * J) % p
                for a in range(a0 if a0 else p, top + 1, p):
                    if (a, b) in cand and cand[(a, b)] == 0:
                        cand[(a, b)] = p
    wrong = missed = 0
    for z, p in cand.items():
        N = mpz(ss.number(z, w, L))
        if p:
            wrong += N % p != 0
        else:
            missed += any(N % q == 0 for q in ps)
    left = sum(1 for p in cand.values() if p == 0)
    share = left / len(cand)
    predicted = 1.0
    for p in ps:
        predicted *= 1 - (2 * L * p - L * L) / (p * p)
    ok = wrong == 0 and missed == 0 and abs(share - predicted) <= 0.1 * predicted
    record("sieve", {"L": L, "w": list(w), "candidates": len(cand), "primes_used": len(ps), "struck": len(cand) - left, "strikes_with_a_wrong_factor": int(wrong),
                     "left": left, "left_with_a_missed_factor": int(missed), "share_left": share, "predicted_share_left": predicted, "43C": bool(ok)})
    print(f"43C  L = {L}, w = {w[0]} + {w[1]}i: {len(cand):,} candidates, {len(ps)} primes = 1 (mod {m}) below {limit:,}: {len(cand) - left:,} struck "
          f"({wrong} with a wrong factor), {left:,} left ({missed} with a missed factor); share left {share:.4f}, predicted {predicted:.4f} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 43D: the plain twist ----------
def richness(numbers):
    """(candidates, primes, richness) for an iterable of numbers."""
    n = p = 0
    expect = 0.0
    for N in numbers:
        n += 1
        p += gmpy2.is_prime(N, 20)
        expect += 1 / math.log(N)
    return n, int(p), p / expect


def pairs_in_range(rng, top, count, value, lo=10 ** 30, hi=10 ** 40):
    got = 0
    while got < count:
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        if not (2 <= ss.norm(w) and 25 * ss.norm(w) <= ss.norm(z) and ss.admissible(z, w)):
            continue
        N = value(z, w)
        if lo <= N <= hi:
            got += 1
            yield N


def plain_number(z, w, L=8):
    u, v = ss.gpow2(z, L)
    s, t = ss.gpow2(w, L)
    return (u + s) ** 2 + (v + t) ** 2


def twist():
    n1, p1, r1 = richness(pairs_in_range(random.Random(4304), 317, 100000, lambda z, w: ss.number(z, w, 8)))
    n2, p2, r2 = richness(pairs_in_range(random.Random(4305), 317, 100000, plain_number))
    ok = r2 <= 0.8 * r1
    record("twist", {"quarter_turn": {"candidates": n1, "primes": p1, "richness": r1}, "no_turn": {"candidates": n2, "primes": p2, "richness": r2},
                     "ratio": r2 / r1, "43D": bool(ok)})
    print(f"43D  L = 8, 10^30 to 10^40: with the quarter-turn {p1:,} primes in {n1:,} (richness {r1:.2f}); without it {p2:,} in {n2:,} (richness {r2:.2f}); "
          f"ratio {r2 / r1:.2f} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 43E: the triangular grid (Eisenstein integers a + b*omega, omega^2 = -1 - omega) ----------
def emul(x, y):
    return (x[0] * y[0] - x[1] * y[1], x[0] * y[1] + x[1] * y[0] - x[1] * y[1])


def enorm(x):
    return x[0] * x[0] - x[0] * x[1] + x[1] * x[1]


def ediv_round(x, y):
    n = enorm(y)
    cy = (y[0] - y[1], -y[1])                                  # the conjugate of y
    t = emul(x, cy)
    return (ss.nearest(t[0], n), ss.nearest(t[1], n))


def egcd(x, y):
    while y != (0, 0):
        q = ediv_round(x, y)
        t = emul(q, y)
        x, y = y, (x[0] - t[0], x[1] - t[1])
    return x


def epow2(z, L):
    for _ in range(L.bit_length() - 1):
        z = emul(z, z)
    return z


def tri_number(z, w, L=8):
    zl, wl = epow2(z, L), epow2(w, L)
    t = emul((1, 1), wl)                                       # zeta = 1 + omega, a sixth root of 1
    return enorm((zl[0] - t[0], zl[1] - t[1]))


def tri_pairs(rng, top, count, lo, hi, small_w):
    got = 0
    while got < count:
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        nz, nw = enorm(z), enorm(w)
        if nw < 2 or nw >= nz or (small_w and 25 * nw > nz) or enorm(egcd(z, w)) != 1:
            continue
        N = tri_number(z, w)
        if N % 2 == 0 or not lo <= N <= hi:
            continue
        got += 1
        yield N


def triangle():
    from cypari import pari
    L = 8
    good = twice = bad = 0
    for N in tri_pairs(random.Random(4306), 440, 1000, 10 ** 6, 10 ** 45, False):
        f = pari(N).factor()
        for p, e in zip([int(x) for x in f[0]], [int(x) for x in f[1]]):
            if p <= 3:
                continue
            if p % (6 * L) == 1:
                good += 1
            elif e >= 2:
                twice += 1
            else:
                bad += 1
    n, p, r = richness(tri_pairs(random.Random(4307), 317, 100000, 10 ** 30, 10 ** 40, True))
    ref = json.load(open(PATH))["twist"]["quarter_turn"]["richness"]
    part1, part2 = bad == 0, abs(r - ref) <= 0.15 * ref
    ok = part1 and part2
    record("triangle", {"factor_law": {"pairs": 1000, "factors_1_mod_6L": good, "other_factors_dividing_twice_or_more": twice, "exceptions": bad},
                        "candidates": n, "primes": p, "richness": r, "square_grid_richness": ref, "ratio": r / ref, "43E_i": bool(part1), "43E_ii": bool(part2), "43E": bool(ok)})
    print(f"43E  triangular grid, L = 8: 1,000 pairs factored: {good:,} prime factors = 1 (mod 48), {twice} others dividing at least twice, exceptions {bad}. "
          f"Richness {r:.2f} ({p:,} primes in {n:,}) against the square grid's {ref:.2f}: ratio {r / ref:.2f} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 43F: four dimensions (a + b*t + c*t^2 + d*t^3 with t^4 = -1) ----------
def qmul(x, y):
    out = [0] * 4
    for i in range(4):
        if x[i]:
            for j in range(4):
                k = i + j
                if k < 4:
                    out[k] += x[i] * y[j]
                else:
                    out[k - 4] -= x[i] * y[j]
    return tuple(out)


def four_number(al, L=4):
    x = al
    for _ in range(L.bit_length() - 1):
        x = qmul(x, x)
    a, b, c, d = x[0], x[1] - 1, x[2], x[3]                    # alpha^L - t
    A, B = (a, c), (b, d)                                      # (A + B t) with A, B Gaussian, t^2 = i
    rel = ss.gsub(ss.gmul(A, A), ss.gmul((0, 1), ss.gmul(B, B)))
    return ss.norm(rel)


def four_points(rng, top, count, lo, hi):
    got = tries = 0
    while got < count and tries < 40 * count + 100000:
        tries += 1
        al = tuple(rng.randrange(-top, top + 1) for _ in range(4))
        if sum(al) % 2 or not any(al):
            continue
        N = four_number(al)
        if lo <= N <= hi:
            got += 1
            yield N


def four():
    from cypari import pari
    once_good = once_bad = more = 0
    for N in four_points(random.Random(4308), 400, 1000, 10 ** 6, 10 ** 45):
        f = pari(N).factor()
        for p, e in zip([int(x) for x in f[0]], [int(x) for x in f[1]]):
            if e >= 2:
                more += 1
            elif p % 32 == 1:
                once_good += 1
            else:
                once_bad += 1
    n, p, r = richness(four_points(random.Random(4309), 260, 100000, 10 ** 30, 10 ** 40))
    ref = json.load(open(os.path.join(OUT, "space_spiral.json")))["rich"]["richness_old"]
    part1, part2 = once_bad == 0, r >= 0.85 * ref
    ok = part1 and part2
    record("four", {"factor_law": {"points": 1000, "factors_dividing_once_1_mod_32": once_good, "factors_dividing_twice_or_more": more, "exceptions": once_bad},
                    "candidates": n, "primes": p, "richness": r, "square_grid_L8_richness": ref, "ratio": r / ref, "43F_i": bool(part1), "43F_ii": bool(part2), "43F": bool(ok)})
    print(f"43F  four dimensions, L = 4: 1,000 points factored: {once_good:,} prime factors dividing once are = 1 (mod 32), exceptions {once_bad} "
          f"({more} factors divide twice or more). Richness {r:.2f} ({p:,} primes in {n:,}) against the square grid's {ref:.2f} at L = 8: ratio {r / ref:.2f} "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.load(open(PATH))
    old = json.load(open(os.path.join(OUT, "space_spiral.json")))["rich"]
    blue, grey, ink = "#2a78d6", "#b9b6ab", "#333333"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.6), gridspec_kw={"width_ratios": [1.15, 1]})
    bars = [("Old spiral (one spiral)", old["richness_old"], grey), ("Space spiral (quarter-turn)", d["twist"]["quarter_turn"]["richness"], blue),
            ("Space spiral, no turn", d["twist"]["no_turn"]["richness"], grey), ("Triangular grid", d["triangle"]["richness"], grey),
            ("Four dimensions", d["four"]["richness"], grey)]
    y = list(range(len(bars)))[::-1]
    ax1.barh(y, [b[1] for b in bars], color=[b[2] for b in bars], height=0.6)
    for yy, b in zip(y, bars):
        ax1.text(b[1] + 0.1, yy, f"{b[1]:.1f}", va="center", fontsize=9, color=ink)
    ax1.set_yticks(y)
    ax1.set_yticklabels([b[0] for b in bars], fontsize=9)
    ax1.set_xlabel("Richness: times as many primes as random numbers of the same size")
    ax1.set_xlim(0, max(b[1] for b in bars) * 1.15)
    ax1.set_title("Which shape is richest? (numbers of 30 to 40 digits)", fontsize=10)
    for key, style, lab in (("L8", "-o", "L = 8"), ("L64", "--s", "L = 64")):
        rows = d["bands"][key]
        xs = [(r["band"][0] + r["band"][1]) / 2 for r in rows]
        ax2.plot(xs, [100 * (r["flagged"] + r["wrong_composite"] + r["wrong_prime"]) / r["candidates"] for r in rows], style, color=blue if key == "L8" else ink, label=lab, ms=4)
    ax2.set_xlabel("Size of the second spiral, |w| / |z|")
    ax2.set_ylabel("% of tests flagged or wrong")
    ax2.set_title("How big can the second spiral be?", fontsize=10)
    ax2.legend(frameon=False, fontsize=9)
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_space_variations.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.perf_counter()
    for name, fn in (("carry", carry), ("bands", bands), ("sieve", sieve), ("twist", twist), ("triangle", triangle), ("four", four), ("picture", picture)):
        if cmd in (name, "all"):
            fn()
    print(f"({time.perf_counter() - t0:.0f}s)")
