"""Round 37: two threads from round 36 (processor only, small numbers).

Thread 1, neighbours:   N = |z^L - i*w^L|^2 with w = z + 1, z - 1, z + i, z - i, or with z = 3w + 1 ("locked").
Thread 2, step-changing: N = |z (z+1) (z+2) ... (z+m-1) - i|^2, and a 3 by 3 block of points in place of the row.

Pass/fail criteria are fixed in TESTS.md (round 37, tests 46A to 46G).

  python formulas/step_spiral.py neighbours   46A
  python formulas/step_spiral.py locked       46B
  python formulas/step_spiral.py dodge        46C
  python formulas/step_spiral.py steps        46D
  python formulas/step_spiral.py block        46E
  python formulas/step_spiral.py proof        46F
  python formulas/step_spiral.py known        46G
  python formulas/step_spiral.py pictures     report/figures/fig_step_how.png, fig_step_results.png, fig_neighbour_map.png
"""
import json
import math
import os
import random
import sys
import time

import gmpy2
from gmpy2 import mpz

import _paths
import space_spiral as ss
import space_spiral2 as s2
import space_spiral3 as s3

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "step_spiral.json")
LO, HI = 10 ** 30, 10 ** 40
SPACE = 7.38                                                   # the space spiral's richness, measured in round 36
OEIS_A046029 = [0, 1, 2, 3, 4, 5, 9, 10, 11, 13, 24, 65, 76]   # the terms up to 80, read from oeis.org/A046029 on 2026-12-02
sys.set_int_max_str_digits(0)


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def row_product(z, m):
    r = (1, 0)
    for k in range(m):
        r = ss.gmul(r, (z[0] + k, z[1]))
    return r


def block_product(z):
    r = (1, 0)
    for da in (-1, 0, 1):
        for db in (-1, 0, 1):
            r = ss.gmul(r, (z[0] + da, z[1] + db))
    return r


def minus_i_norm(p):
    """|p - i|^2."""
    return p[0] * p[0] + (p[1] - 1) ** 2


# ---------- 46A ----------
def neighbours():
    res, ok = {}, True
    for name, step in (("z + 1", (1, 0)), ("z - 1", (-1, 0)), ("z + i", (0, 1)), ("z - i", (0, -1))):
        def numbers():
            for a in range(1, 317):
                for b in range(0, 317):
                    z, w = (a, b), (a + step[0], b + step[1])
                    if ss.norm(w) >= 2:
                        yield ss.number(z, w, 8)
        r = s3.measure(s3.in_range(numbers()), s3.SPIRAL_LAW)
        good = abs(r["richness"] - SPACE) <= 0.15 * SPACE and r["break_the_factor_law"] == 0
        ok &= good
        res[name] = r
        print(f"46A  w = {name}: {r['primes']:,} primes in {r['numbers']:,}, richness {r['richness']:.2f}, {r['break_the_factor_law']} break the factor law -> {'ok' if good else 'NOT ok'}", flush=True)
    res["46A"] = bool(ok)
    record("neighbours", res)
    print("46A", "PASS" if ok else "FAIL", flush=True)


# ---------- 46B ----------
def locked_pair(w):
    return (3 * w[0] + 1, 3 * w[1]), w


def locked():
    grid = [(a, b) for a in range(1, 101) for b in range(0, 101)]
    admissible = sum(ss.admissible(*locked_pair(w)) for w in grid)
    part1 = admissible == len(grid)
    r = s3.measure(s3.in_range(ss.number(*locked_pair((a, b)), 8) for a in range(1, 110) for b in range(0, 110)), s3.SPIRAL_LAW)
    part2 = abs(r["richness"] - SPACE) <= 0.15 * SPACE and r["break_the_factor_law"] == 0
    print(f"46B(i)   {admissible:,} of {len(grid):,} grid points w give an admissible pair", flush=True)
    print(f"46B(ii)  {r['primes']:,} primes in {r['numbers']:,}, richness {r['richness']:.2f}, {r['break_the_factor_law']} break the factor law", flush=True)
    rng = random.Random(4602)
    part3, carry = True, {}
    for L, top, count, min_primes in ((8, 40, 2000, 0), (64, 20, 300, 10)):
        rows, primes = [], 0
        while len(rows) < count:
            w = (rng.randrange(1, top), rng.randrange(0, top))
            if ss.norm(w) < 2:
                continue
            z, w = locked_pair(w)
            N = mpz(ss.number(z, w, L))
            ref = gmpy2.powmod(3, N - 1, N) == 1
            if not ref and count - len(rows) <= min_primes - primes:
                continue
            rows.append((z, w, N, bool(ref)))
            primes += ref
        j = s2.judge(rows, L)
        good = j["wrong_composite"] == 0 and j["wrong_prime"] == 0 and j["flagged"] <= 0.01 * count
        part3 &= good
        carry[f"L{L}"] = j
        print(f"46B(iii) L = {L}: {count:,} candidates ({j['probable_primes_by_gmp']} probable primes): wrong {j['wrong_composite'] + j['wrong_prime']}, flagged {j['flagged']}", flush=True)
    ok = part1 and part2 and part3
    record("locked", {"grid_points": len(grid), "admissible": admissible, "richness": r, "carry": carry, "46B_i": bool(part1), "46B_ii": bool(part2), "46B_iii": bool(part3), "46B": bool(ok)})
    print("46B", "PASS" if ok else "FAIL", flush=True)


# ---------- 46C ----------
def step_numbers(m, lo, hi, seed, cap=100000, product=row_product):
    r_lo, r_hi = lo ** (1 / (2 * m)), hi ** (1 / (2 * m))
    top = int(r_hi) + 2
    if (2 * top + 1) ** 2 <= 3 * cap:                          # few enough points: take them all
        pts = [(a, b) for a in range(-top, top + 1) for b in range(-top, top + 1)]
        random.Random(seed).shuffle(pts)
    else:
        rng = random.Random(seed)
        pts = ((rng.randrange(-top, top + 1), rng.randrange(-top, top + 1)) for _ in range(40 * cap))
    got = 0
    for z in pts:
        N = minus_i_norm(product(z, m) if product is row_product else product(z))
        if lo <= N <= hi:
            got += 1
            yield N
            if got >= cap:
                return


PRIMES_TO_SHOW = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41]


def shares(numbers):
    counts, n = {p: 0 for p in PRIMES_TO_SHOW}, 0
    for N in numbers:
        n += 1
        for p in PRIMES_TO_SHOW:
            counts[p] += N % p == 0
    return {p: counts[p] / n for p in PRIMES_TO_SHOW}, n


def plain_squares(seed, cap=100000):
    rng = random.Random(seed)
    for _ in range(cap):
        yield rng.randrange(10 ** 15, 10 ** 20) ** 2 + rng.randrange(10 ** 15, 10 ** 20) ** 2


def dodge():
    step, n1 = shares(step_numbers(8, LO, HI, 4603))
    plain, n2 = shares(plain_squares(4604))
    block, n3 = shares(step_numbers(9, 10 ** 34, 10 ** 46, 4605, product=block_product))
    space, n4 = shares(s3.base_numbers(4606))
    ok = step[2] == 0 and step[5] == 0 and all(step[p] < plain[p] for p in (3, 7, 13, 17))
    record("dodge", {"numbers": {"row_of_8": n1, "plain_sums_of_two_squares": n2, "block_3x3": n3, "space_spiral": n4},
                     "share_divisible": {"row_of_8": step, "plain_sums_of_two_squares": plain, "block_3x3": block, "space_spiral": space}, "46C": bool(ok)})
    print("46C  share divisible by p (row of 8 steps / plain a^2 + b^2): " + ", ".join(f"{p}: {step[p]:.3f} / {plain[p]:.3f}" for p in (2, 3, 5, 7, 13, 17))
          + f" -> {'PASS' if ok else 'FAIL'}", flush=True)


# ---------- 46D ----------
RANGES = {2: (10 ** 30, 10 ** 40), 4: (10 ** 30, 10 ** 40), 8: (10 ** 30, 10 ** 40), 12: (10 ** 34, 10 ** 46), 16: (10 ** 34, 10 ** 48)}


def steps():
    rows, prev, ok = {}, 0.0, True
    for m in (2, 4, 8, 12, 16):
        lo, hi = RANGES[m]
        n, p, r = s2.richness(step_numbers(m, lo, hi, 4610 + m))
        rows[str(m)] = {"numbers": n, "primes": p, "richness": r, "range": [str(lo), str(hi)]}
        ok &= r > prev and n >= 1500
        prev = r
        print(f"46D  {m} steps: {p:,} primes in {n:,}, richness {r:.2f}", flush=True)
    rows["46D"] = bool(ok)
    record("steps", rows)
    print("46D", "PASS" if ok else "FAIL", flush=True)


# ---------- 46E ----------
def block():
    lo, hi = 10 ** 34, 10 ** 46
    n1, p1, r1 = s2.richness(step_numbers(9, lo, hi, 4620))
    n2, p2, r2 = s2.richness(step_numbers(9, lo, hi, 4621, product=block_product))
    ok = r2 >= 1.1 * r1
    record("block", {"row_of_9": {"numbers": n1, "primes": p1, "richness": r1}, "block_3x3": {"numbers": n2, "primes": p2, "richness": r2}, "ratio": r2 / r1, "46E": bool(ok)})
    print(f"46E  nine in a row: richness {r1:.2f} ({p1:,} in {n1:,}); nine in a block: {r2:.2f} ({p2:,} in {n2:,}); ratio {r2 / r1:.2f} -> {'PASS' if ok else 'FAIL'}", flush=True)


# ---------- 46F ----------
def proof():
    from cypari import pari
    rng = random.Random(4630)
    done = hit = 0
    digits = []
    while done < 100:
        z = (rng.randrange(-120, 121), rng.randrange(-120, 121))
        P = row_product(z, 8)
        N = minus_i_norm(P)
        if not (10 ** 14 < N < 10 ** 40 and gmpy2.is_prime(N, 25)):
            continue
        g = 2
        while gmpy2.jacobi(g, N) != -1 or pow(g, (N - 1) // 4, N) in (1, N - 1):
            g += 1
        counts = [int(pari(f"ellcard(ellinit([-{pow(g, k, N)}, 0], {N}))")) for k in range(4)]
        want = 1
        for k in range(8):
            want *= ss.norm((z[0] + k, z[1]))
        hit += want in counts
        digits.append(len(str(N)))
        done += 1
    ok = hit == done
    record("proof", {"primes": done, "digits": [min(digits), max(digits)], "with_a_curve_of_exactly_Norm_of_the_product_points": hit, "46F": bool(ok)})
    print(f"46F  {hit} of {done} primes ({min(digits)} to {max(digits)} digits) have a curve y^2 = x^3 - Dx with exactly Norm(z) Norm(z+1) ... Norm(z+7) points "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)


# ---------- 46G ----------
def known():
    def primes_from(start, top=80):
        out, P = [], (1, 0)
        for m in range(0, top + 1):
            if m:
                P = ss.gmul(P, (start[0] + m - 1, start[1]))
            if gmpy2.is_prime(minus_i_norm(P), 25):
                out.append(m)
        return out
    ours = primes_from((1, 0))
    ok = ours == OEIS_A046029
    others = {"1 + i": primes_from((1, 1)), "2 + i": primes_from((2, 1))}
    record("known", {"start_1_steps_giving_primes": ours, "oeis_A046029_up_to_80": OEIS_A046029, "other_starting_points": others, "46G": bool(ok)})
    print(f"46G  start at 1 (ordinary factorials): prime for m = {ours}; the OEIS list up to 80 is {OEIS_A046029} -> {'PASS' if ok else 'FAIL'}", flush=True)
    for k, v in others.items():
        print(f"     start at {k}: prime for m = {v}", flush=True)


# ---------- pictures ----------
def pictures():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    blue, orange, grey, ink = "#2a78d6", "#c7631d", "#b9b6ab", "#333333"
    fig_dir = os.path.join(_paths.ROOT, "report", "figures")
    d = json.load(open(PATH))

    # how the dodge works: eight neighbouring points, and which of them each small prime divides
    z = (5, 1)
    primes = [("2  (the grid prime 1 + i)", (1, 1)), ("5  (the grid prime 2 + i)", (2, 1)), ("17  (the grid prime 4 + i)", (4, 1))]
    fig, ax = plt.subplots(figsize=(11.0, 3.5))
    for row, (label, rho) in enumerate(primes):
        y = 2 - row
        hits = 0
        for k in range(8):
            pt = (z[0] + k, z[1])
            q = ss.ground(pt, rho)
            divisible = ss.gsub(pt, ss.gmul(q, rho)) == (0, 0)
            hits += divisible
            ax.add_patch(Rectangle((k, y - 0.36), 0.9, 0.72, facecolor=blue if divisible else "white", edgecolor=grey, lw=1))
            ax.text(k + 0.45, y, f"{pt[0]}+{pt[1]}i", ha="center", va="center", fontsize=8, color="white" if divisible else ink)
        ax.text(-0.2, y, label, ha="right", va="center", fontsize=9, color=ink)
        note = ("one is a multiple, so the product is,\nso the product minus i is not" if hits
                else "none is a multiple this time,\nso 17 gets its chance to divide")
        ax.text(8.15, y, note, ha="left", va="center", fontsize=8.5, color=ink)
    ax.set_xlim(-4.6, 13.0)
    ax.set_ylim(-0.7, 2.9)
    ax.axis("off")
    ax.set_title("Eight neighbouring grid points, starting at z = 5 + i. Blue: a multiple of the prime on the left", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(fig_dir, "fig_step_how.png"), dpi=170, bbox_inches="tight")
    plt.close(fig)

    # results: how often each small prime divides, and richness against the number of steps
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
    sh = d["dodge"]["share_divisible"]
    ps = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
    series = [("Plain a² + b²", "plain_sums_of_two_squares", grey), ("Row of 8 steps", "row_of_8", blue), ("3 by 3 block", "block_3x3", orange), ("Space spiral", "space_spiral", ink)]
    wbar = 0.2
    for i, (lab, key, col) in enumerate(series):
        ax1.bar([x + (i - 1.5) * wbar for x in range(len(ps))], [100 * sh[key][str(p)] for p in ps], width=wbar, color=col, label=lab)
    ax1.set_xticks(range(len(ps)))
    ax1.set_xticklabels([str(p) for p in ps])
    ax1.set_xlabel("Small prime")
    ax1.set_ylabel("% of the numbers it divides")
    ax1.set_title("Which small primes can divide the number?", fontsize=10)
    ax1.legend(frameon=False, fontsize=8.5)
    st = d["steps"]
    ms = [2, 4, 8, 12, 16]
    ax2.plot(ms, [st[str(m)]["richness"] for m in ms], "-o", color=blue, label="Row of m steps")
    ax2.axhline(SPACE, color=ink, lw=1, ls="--")
    ax2.text(2, SPACE + 0.15, "space spiral, power 8", fontsize=8.5, color=ink)
    bl = d["block"]
    ax2.plot([9], [bl["block_3x3"]["richness"]], "s", color=orange, label="3 by 3 block (9 points)")
    ax2.set_xlabel("Number of steps m")
    ax2.set_ylabel("Richness")
    ax2.set_xticks(ms)
    ax2.set_ylim(0, None)
    ax2.set_title("More steps, more dodging", fontsize=10)
    ax2.legend(frameon=False, fontsize=8.5, loc="lower right")
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(fig_dir, "fig_step_results.png"), dpi=170, bbox_inches="tight")
    plt.close(fig)

    # where the primes are on the grid: old spiral, neighbour version, step-changing spiral
    top = 160
    panels = [("Old spiral: |z⁸ − i|²", lambda a, b: ss.number((a, b), (1, 0), 8) if (a + b) % 2 == 0 else None),
              ("Neighbour: |z⁸ − i·(z+1)⁸|²", lambda a, b: ss.number((a, b), (a + 1, b), 8)),
              ("Step-changing: |z(z+1)···(z+7) − i|²", lambda a, b: minus_i_norm(row_product((a, b), 8)))]
    fig, axes = plt.subplots(1, 3, figsize=(11.4, 4.0))
    for ax, (title, fn) in zip(axes, panels):
        xs, ys = [], []
        for a in range(1, top):
            for b in range(0, top):
                N = fn(a, b)
                if N and gmpy2.is_prime(N, 15):
                    xs.append(a)
                    ys.append(b)
        ax.scatter(xs, ys, s=1.6, color=blue, linewidths=0)
        ax.set_aspect("equal")
        ax.set_xlim(0, top)
        ax.set_ylim(0, top)
        ax.set_title(f"{title}\n{len(xs):,} primes", fontsize=9)
        ax.set_xlabel("a")
    axes[0].set_ylabel("b   (z = a + bi)")
    fig.tight_layout()
    fig.savefig(os.path.join(fig_dir, "fig_neighbour_map.png"), dpi=170, bbox_inches="tight")
    print("wrote fig_step_how.png, fig_step_results.png, fig_neighbour_map.png")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.perf_counter()
    for name, fn in (("neighbours", neighbours), ("locked", locked), ("dodge", dodge), ("steps", steps), ("block", block), ("proof", proof), ("known", known),
                     ("pictures", pictures)):
        if cmd in (name, "all"):
            fn()
    print(f"({time.perf_counter() - t0:.0f}s)")
