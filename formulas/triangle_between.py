"""Round 35: the spiral formula on the triangular grid with a factor 3 in L (sizes between the bands). Small numbers.

    N(z) = Norm(z^L - zeta),  z = a + b*omega on the triangular grid,  zeta = 1 + omega (a sixth root of 1),  L = 6, 12, 24.

Pass/fail criteria are fixed in TESTS.md (round 35, tests 44A and 44B).

  python formulas/triangle_between.py law      44A
  python formulas/triangle_between.py proof    44B
"""
import json
import os
import random
import sys

import gmpy2

import _paths
from space_spiral2 import emul, enorm

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "triangle_between.json")


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def epow(z, e):
    r = (1, 0)
    while e:
        if e & 1:
            r = emul(r, z)
        z = emul(z, z)
        e >>= 1
    return r


def number(z, L):
    p = epow(z, L)
    return enorm((p[0] - 1, p[1] - 1))                        # minus zeta = 1 + omega


def law():
    from cypari import pari
    rng = random.Random(4401)
    res, ok, primes_total = {}, True, 0
    for L in (6, 12, 24):
        top = int(10 ** (45 / (2 * L)) * 0.75) + 2
        seen, good, twice, bad, primes = set(), 0, 0, 0, 0
        tries = 0
        while len(seen) < 1000 and tries < 400000:
            tries += 1
            z = (rng.randrange(-top, top + 1), rng.randrange(-top, top + 1))
            if z in seen or enorm(z) < 2:
                continue
            N = number(z, L)
            if N < 10 ** 4 or N >= 10 ** 45:
                continue
            seen.add(z)
            primes += gmpy2.is_prime(N, 20)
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
        ok &= bad == 0 and len(seen) == 1000
        primes_total += primes
        res[f"L{L}"] = {"numbers": len(seen), "primes": int(primes), "factors_1_mod_6L": good, "others_dividing_at_least_twice": twice, "exceptions": bad}
        print(f"44A  L = {L}: {len(seen):,} numbers factored: {good:,} prime factors = 1 (mod {6 * L}), {twice} others dividing at least twice, exceptions {bad}; "
              f"{primes} of the numbers are prime", flush=True)
    ok = ok and primes_total >= 20
    res.update({"primes_in_all": int(primes_total), "44A": bool(ok)})
    record("law", res)
    print("44A", "PASS" if ok else "FAIL", flush=True)
    return ok


def proof():
    from cypari import pari
    rng = random.Random(4402)
    res, ok = {}, True
    for L, top in ((6, 400), (12, 30)):
        done = hit = 0
        while done < 40:
            z = (rng.randrange(-top, top + 1), rng.randrange(-top, top + 1))
            if enorm(z) < 2:
                continue
            N = number(z, L)
            if not (10 ** 14 < N < 10 ** 40 and gmpy2.is_prime(N, 25)):
                continue
            g = 2
            while pow(g, (N - 1) // 2, N) == 1 or pow(g, (N - 1) // 3, N) == 1:
                g += 1                                         # neither a square nor a cube, so its powers give the six classes
            counts = [int(pari(f"ellcard(ellinit([0, {pow(g, k, N)}], {N}))")) for k in range(6)]
            hit += enorm(z) ** L in counts
            done += 1
        ok &= hit == done
        res[f"L{L}"] = {"primes": done, "with_a_curve_of_Norm_z_to_the_L_points": hit}
        print(f"44B  L = {L}: {hit} of {done} primes have a curve y^2 = x^3 + D with exactly Norm(z)^L points", flush=True)
    res["44B"] = bool(ok)
    record("proof", res)
    print("44B", "PASS" if ok else "FAIL", flush=True)
    return ok


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("law", "all"):
        law()
    if cmd in ("proof", "all"):
        proof()
