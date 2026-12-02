"""Round 36: bending the space spiral. Twelve variations, one measure (processor only, numbers of 30 to 40 digits).

Pass/fail criteria and a prediction for each variation are fixed in TESTS.md (round 36, tests 45A to 45L).

  python formulas/space_spiral3.py run        all twelve, results in results/space_spiral3.json
  python formulas/space_spiral3.py picture    report/figures/fig_space_bending.png
"""
import json
import math
import os
import random
import sys
import time

import gmpy2

import _paths
import space_spiral as ss

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "space_spiral3.json")
LO, HI = 10 ** 30, 10 ** 40
SMALL = [p for p in range(3, 1000) if gmpy2.is_prime(p)]
sys.set_int_max_str_digits(0)


def breaks_law(N, allowed):
    """True if some prime below 1,000 divides N exactly once and is not of the allowed kind."""
    if N % 2 == 0:
        return True
    for p in SMALL:
        if N % p == 0 and N % (p * p) != 0 and not allowed(p):
            return True
    return False


def measure(numbers, allowed, cap=100000):
    n = primes = breaks = 0
    expect = 0.0
    for N in numbers:
        n += 1
        primes += gmpy2.is_prime(N, 20)
        breaks += breaks_law(N, allowed)
        expect += 1 / math.log(N)
        if n >= cap:
            break
    return {"numbers": n, "primes": int(primes), "richness": primes / expect if n else 0.0, "break_the_factor_law": int(breaks)}


SPIRAL_LAW = lambda p: p % 32 == 1


def pairs(seed, top=317, max_ratio=0.4, tries=3000000):
    """Random admissible pairs, |w| at most max_ratio * |z|, w not a unit."""
    rng = random.Random(seed)
    for _ in range(tries):
        z = (rng.randrange(1, top), rng.randrange(0, top))
        w = (rng.randrange(1, top), rng.randrange(0, top))
        if 2 <= ss.norm(w) <= max_ratio * max_ratio * ss.norm(z) and ss.admissible(z, w):
            yield z, w


def in_range(values):
    for N in values:
        if LO <= N <= HI:
            yield N


def gpow(z, e):
    r = (1, 0)
    for _ in range(e):
        r = ss.gmul(r, z)
    return r


def rising(z, steps=8):
    """z (z+1) (z+2) ... (z+steps-1)."""
    r = (1, 0)
    for k in range(steps):
        r = ss.gmul(r, (z[0] + k, z[1]))
    return r


def minus_i_times(x):
    return (x[1], -x[0])


# ---------- the base line ----------
def base_numbers(seed):
    return in_range(ss.number(z, w, 8) for z, w in pairs(seed))


# ---------- group 1 ----------
def unequal(seed):
    for z, w in pairs(seed, top=317, max_ratio=1.0):
        u = gpow(z, 8)
        yield ss.norm(ss.gadd(u, minus_i_times(gpow(w, 4))))


def shifted(seed):
    for z, w in pairs(seed):
        P, Q = ss.pi_of(z, w, 8)
        yield (P - 1) ** 2 + Q ** 2


def odd_turn(seed):
    for z, w in pairs(seed):
        a = ss.gmul((2, -1), gpow(z, 8))
        b = ss.gmul((2, 1), gpow(w, 8))
        yield ss.norm(ss.gsub(a, b))


def by_direction(seed, fans=6):
    rows = [[] for _ in range(fans)]
    for z, w in pairs(seed):
        N = ss.number(z, w, 8)
        if LO <= N <= HI:
            k = min(fans - 1, int(math.atan2(z[1], z[0]) / (math.pi / 2) * fans))
            if len(rows[k]) < 20000:
                rows[k].append(N)
        if all(len(r) >= 20000 for r in rows):
            break
    return rows


# ---------- group 2 ----------
class Quartic:
    """Numbers a + b x + c x^2 + d x^3 with x^4 = r0 + r1 x + r2 x^2 + r3 x^3."""

    def __init__(self, rule, pari_modulus):
        self.rule, self.modulus = rule, pari_modulus
        from cypari import pari
        self.pari = pari

    def mul(self, p, q):
        c = [0] * 7
        for i in range(4):
            if p[i]:
                for j in range(4):
                    c[i + j] += p[i] * q[j]
        for k in (6, 5, 4):
            if c[k]:
                for j in range(4):
                    c[k - 4 + j] += c[k] * self.rule[j]
                c[k] = 0
        return tuple(c[:4])

    def norm(self, p):
        return abs(int(self.pari(f"norm(Mod({p[0]}+({p[1]})*x+({p[2]})*x^2+({p[3]})*x^3, {self.modulus}))")))


def angle_numbers(ring, root, seed, top=260, tries=3000000):
    rng = random.Random(seed)
    for _ in range(tries):
        al = tuple(rng.randrange(-top, top + 1) for _ in range(4))
        if not any(al):
            continue
        x = ring.mul(al, al)
        x = ring.mul(x, x)                                     # alpha^4
        N = ring.norm(tuple(x[k] - root[k] for k in range(4)))
        if N % 2 and LO <= N <= HI:
            yield N


def pi_digits(count):
    gmpy2.get_context().precision = int(count * 3.33) + 64
    s = str(gmpy2.const_pi())
    gmpy2.get_context().precision = 53
    return s.replace(".", "")[:count]


def from_pi_digits(digits):
    for k in range(len(digits) - 10):
        z = (int(digits[k:k + 3]), int(digits[k + 3:k + 6]))
        w = (int(digits[k + 6:k + 8]), int(digits[k + 8:k + 10]))
        if z[0] >= 1 and w[0] >= 1 and 2 <= ss.norm(w) <= 0.16 * ss.norm(z) and ss.admissible(z, w):
            yield ss.number(z, w, 8)


def shrunk_by_pi():
    for a in range(1, 317):
        for b in range(0, 317):
            z = (a, b)
            w = (round(a / math.pi), round(b / math.pi))
            if w[0] >= 1 and ss.norm(w) >= 2 and ss.admissible(z, w):
                yield ss.number(z, w, 8)


def times_pi(seed):
    pi_big = gmpy2.mpfr(0)
    gmpy2.get_context().precision = 400
    pi_big = gmpy2.const_pi()
    for z, w in pairs(seed, top=300):
        yield int(gmpy2.floor(pi_big * ss.number(z, w, 8)))


# ---------- group 3 ----------
def mirror():
    for a in range(1, 317):
        for b in range(1, 317):
            if a != b:
                yield ss.number((a, b), (a, -b), 8)


def neighbour():
    for a in range(1, 317):
        for b in range(0, 317):
            z, w = (a, b), (a + 1, b)
            if ss.admissible(z, w):
                yield ss.number(z, w, 8)


def changing_first():
    for a in range(1, 317):
        for b in range(0, 317):
            P = rising((a, b))
            yield P[0] ** 2 + (P[1] - 1) ** 2


def changing_second(seed):
    for z, w in pairs(seed):
        yield ss.norm(ss.gadd(gpow(z, 8), minus_i_times(rising(w))))


def run():
    res = {}
    base = measure(base_numbers(4500), SPIRAL_LAW)
    ref = base["richness"]
    res["base"] = base
    print(f"The space spiral itself: {base['primes']:,} primes in {base['numbers']:,}, richness {ref:.2f}, {base['break_the_factor_law']} break the factor law", flush=True)

    def judge(key, label, numbers, allowed=SPIRAL_LAW, prediction=""):
        t0 = time.perf_counter()
        r = measure(in_range(numbers), allowed)
        r["ratio_to_space_spiral"] = r["richness"] / ref
        r["label"], r["prediction"] = label, prediction
        r["pass"] = bool(r["numbers"] > 0 and r["richness"] >= 0.85 * ref and r["break_the_factor_law"] == 0)
        res[key] = r
        print(f"{key}  {label}: {r['primes']:,} primes in {r['numbers']:,}, richness {r['richness']:.2f} ({r['ratio_to_space_spiral']:.2f} of the space spiral), "
              f"{r['break_the_factor_law']:,} break the factor law -> {'PASS' if r['pass'] else 'FAIL'} (predicted {prediction}) [{time.perf_counter() - t0:.0f}s]", flush=True)

    judge("45A", "unequal heights", unequal(4501), prediction="FAIL")
    judge("45B", "one spiral moved sideways", shifted(4502), prediction="FAIL")
    judge("45C", "a turn of about 53 degrees", odd_turn(4503), prediction="FAIL")
    fans = [measure(rows, SPIRAL_LAW) for rows in by_direction(4504)]
    whole = sum(f["primes"] for f in fans) / sum(f["primes"] / f["richness"] for f in fans)
    ok = all(abs(f["richness"] - whole) <= 0.15 * whole for f in fans)
    res["45D"] = {"label": "direction of the first spiral", "fans": fans, "richness_of_all": whole, "pass": bool(ok), "prediction": "PASS"}
    print("45D  direction of the first spiral: richness by fan " + ", ".join(f"{f['richness']:.2f}" for f in fans) + f" (all together {whole:.2f}) -> "
          f"{'PASS' if ok else 'FAIL'} (predicted PASS)", flush=True)
    twelfth = Quartic((-1, 0, 1, 0), "x^4-x^2+1")
    judge("45E12", "a turn of pi/6 (twelfth roots, four coordinates)", angle_numbers(twelfth, (0, 1, 0, 0), 4505), lambda p: p % 48 == 1, "PASS")
    fifth = Quartic((-1, -1, -1, -1), "x^4+x^3+x^2+x+1")
    judge("45E10", "a turn of pi/5 (tenth roots, four coordinates)", angle_numbers(fifth, (0, -1, 0, 0), 4506), lambda p: p % 40 == 1 or p == 5, "PASS")
    judge("45F", "multiplied by pi and rounded down", times_pi(4507), prediction="FAIL")
    judge("45G", "grid points read from the digits of pi", from_pi_digits(pi_digits(3000000)), prediction="PASS")
    judge("45H", "second spiral = first shrunk by pi", shrunk_by_pi(), prediction="PASS")
    judge("45I", "second spiral = mirror image of the first", mirror(), prediction="FAIL")
    judge("45J", "second spiral starts at the neighbouring point", neighbour(), prediction="PASS")
    judge("45K", "first spiral's step changes every level", changing_first(), prediction="FAIL")
    judge("45L", "second spiral's step changes every level", changing_second(4508), prediction="FAIL")
    with open(PATH, "w") as fh:
        json.dump(res, fh, indent=2)


def picture():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = json.load(open(PATH))
    blue, grey, ink = "#2a78d6", "#b9b6ab", "#333333"
    order = ["base", "45J", "45H", "45G", "45E12", "45E10", "45K", "45A", "45C", "45Bx", "45L", "45F", "45B", "45I"]
    names = {"base": "The space spiral itself"}
    rows = [(names.get(k, d[k].get("label", k)), d[k]["richness"], k == "base" or d[k].get("pass", False)) for k in order if k in d]
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [r[1] for r in rows], color=[blue if r[2] else grey for r in rows], height=0.62)
    for yy, r in zip(y, rows):
        ax.text(r[1] + 0.1, yy, f"{r[1]:.1f}", va="center", fontsize=9, color=ink)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0][0].upper() + r[0][1:] for r in rows], fontsize=9)
    ax.set_xlabel("Richness: times as many primes as random numbers of the same size (30 to 40 digits)")
    ax.set_xlim(0, max(r[1] for r in rows) * 1.12)
    ax.set_title("Bending the space spiral: blue keeps the shape's strength, grey loses it", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(_paths.ROOT, "report", "figures", "fig_space_bending.png")
    fig.savefig(out, dpi=170, bbox_inches="tight")
    print("wrote", out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run()
    elif cmd == "picture":
        picture()
