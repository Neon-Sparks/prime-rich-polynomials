"""Round 29: the neighbour rule and the nine grids (the imaginary quadratic fields of class number one).

A grid is the ring Z[tau] with tau^2 = t*tau - n; Norm(x + y*tau) = x^2 + t*x*y + n*y^2.
    square grid      (t, n) = (0, 1)   tau = i          4 units   curve y^2 = x^3 - k*x
    x^2 + 2y^2       (t, n) = (0, 2)   tau = sqrt(-2)   2 units   j = 8000
    x^2 + xy + m y^2 (t, n) = (1, m)   m = 1 (triangular grid, 6 units, curve y^2 = x^3 + k), and
                     m = 2, 3, 5, 11, 17, 41 (2 units): Euler's lucky numbers.
The neighbour rule: modulo a prime N = Norm(pi), the grid's curve and its twists have Norm(pi - u) points, u the units.
The sibling formulas: N(z) = Norm(z^L + u0) with u0 = -i (square), omega (triangular), 1 (the others).

Pass/fail criteria are fixed in TESTS.md (round 29, tests 38A to 38D).

  python formulas/neighbour_lab.py 38A | 38B | 38C | 38D | all        results in results/neighbour_lab.json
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
import spiral_lab as sl

HERE = _paths.ROOT
OUT = os.path.join(HERE, "results", "neighbour_lab.json")
sys.set_int_max_str_digits(0)

# name, (t, n), discriminant, j-invariant, units as (x, y), the unit u0 of the sibling formula pi = z^L + u0
GRIDS = [
    ("square (x^2 + y^2)", (0, 1), -4, 1728, [(1, 0), (-1, 0), (0, 1), (0, -1)], (0, -1)),
    ("triangular (x^2 + xy + y^2)", (1, 1), -3, 0, [(1, 0), (-1, 0), (0, 1), (0, -1), (-1, 1), (1, -1)], (-1, 1)),
    ("x^2 + 2y^2", (0, 2), -8, 8000, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 2y^2", (1, 2), -7, -3375, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 3y^2", (1, 3), -11, -32768, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 5y^2", (1, 5), -19, -884736, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 11y^2", (1, 11), -43, -884736000, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 17y^2", (1, 17), -67, -147197952000, [(1, 0), (-1, 0)], (1, 0)),
    ("x^2 + xy + 41y^2", (1, 41), -163, -262537412640768000, [(1, 0), (-1, 0)], (1, 0)),
]


def norm(x, y, tn):
    t, n = tn
    return x * x + t * x * y + n * y * y


def mul(p, q, tn):
    t, n = tn
    return p[0] * q[0] - n * p[1] * q[1], p[0] * q[1] + p[1] * q[0] + t * p[1] * q[1]


def power(z, L, tn):
    r = (mpz(z[0]), mpz(z[1]))
    while L > 1:
        r = mul(r, r, tn)
        L //= 2
    return r


def sibling(z, L, grid):
    """pi = z^L + u0 and N = Norm(pi); also z^L."""
    tn, u0 = grid[1], grid[5]
    zl = power(z, L, tn)
    pi = (zl[0] + u0[0], zl[1] + u0[1])
    return norm(pi[0], pi[1], tn), pi, zl


def record(key, value):
    d = json.load(open(OUT)) if os.path.exists(OUT) else {}
    d[key] = value
    with open(OUT, "w") as f:
        json.dump(d, f, indent=2)


# ---------- 38A ----------
def counts_mod(N, grid):
    """The numbers of points, modulo the prime N, on the grid's curve and all its twists (PARI)."""
    from cypari import pari
    j, units = grid[3], grid[4]
    out = set()
    if j == 1728 or j == 0:
        k = 0
        while len(out) < len(units) and k < 400:
            k += 1
            if k % N == 0:
                continue
            out.add(int(pari(f"ellcard(ellinit([{-k}, 0], {N}))" if j == 1728 else f"ellcard(ellinit([0, {k}], {N}))")))
    else:
        c = int(pari(f"ellcard(ellinit(ellfromj(Mod({j}, {N}))))"))
        out = {c, 2 * int(N) + 2 - c}
    return out


def test_38a(want=100):
    rng = random.Random(38)
    res, ok = {}, True
    for grid in GRIDS:
        name, tn, units = grid[0], grid[1], grid[4]
        hits = done = 0
        while done < want:
            x, y = rng.randrange(-10 ** 9, 10 ** 9), rng.randrange(1, 10 ** 9)
            N = norm(mpz(x), mpz(y), tn)
            if N < 10 ** 11 or not gmpy2.is_prime(N, 25):
                continue
            neighbours = {int(norm(x - u[0], y - u[1], tn)) for u in units}
            hits += counts_mod(N, grid) == neighbours
            done += 1
        ok &= hits == want
        res[name] = {"primes": want, "neighbours": len(units), "counts_equal_neighbour_norms": hits}
        print(f"38A  {name:<28} {len(units)} neighbours: point counts equal the neighbours' norms for {hits} of {want} primes", flush=True)
    res["38A"] = bool(ok)
    record("38A", res)
    print("38A", "PASS" if ok else "FAIL")
    return ok


# ---------- 38B ----------
def test_38b():
    primes = [p for p in sl.small_primes(100000) if p >= 5]
    chunks = []
    for i in range(0, len(primes), 300):
        prod = mpz(1)
        for p in primes[i:i + 300]:
            prod *= p
        chunks.append((prod, primes[i:i + 300]))
    res, ok = {}, True
    for grid in GRIDS:
        name, tn, w = grid[0], grid[1], len(grid[4])
        split = inert = bad = total = 0
        examples = []
        for L in (4, 8):
            for x in range(-25, 26):
                for y in range(1, 26):
                    N = sibling((x, y), L, grid)[0]
                    if N < 10 ** 4 or N % 2 == 0 or N % 3 == 0:
                        continue
                    total += 1
                    for prod, ps in chunks:
                        if gmpy2.gcd(N, prod) == 1:
                            continue
                        for p in ps:
                            if N % p == 0 and N != p:
                                if p % (w * L) == 1:
                                    split += 1
                                elif (p * p - 1) % (w * L) == 0 and N % (p * p) == 0:
                                    inert += 1
                                else:
                                    bad += 1
                                    examples.append([x, y, L, p])
        ok &= bad == 0
        res[name] = {"values": total, "factors_1_mod_wL": split, "factors_dividing_twice": inert, "exceptions": bad, "examples": examples[:5]}
        print(f"38B  {name:<28} {total} values (L = 4, 8): {split} factors are 1 mod {w}L, {inert} divide twice; exceptions: {bad}", flush=True)
    res["38B"] = bool(ok)
    record("38B", res)
    print("38B", "PASS" if ok else "FAIL")
    return ok


# ---------- 38C ----------
def tw_add(P, Q, A, d, N):
    """Addition on d*y^2 = x^3 + A*x + B modulo N (B does not enter the formulas). None is the point at infinity."""
    if P is None:
        return Q
    if Q is None:
        return P
    x1, y1 = P
    x2, y2 = Q
    if x1 == x2:
        if (y1 + y2) % N == 0:
            return None
        if y1 != y2:
            raise sl.Composite
        num, den = (3 * x1 * x1 + A) % N, (2 * d * y1) % N
    else:
        num, den = (y2 - y1) % N, (x2 - x1) % N
    g = gmpy2.gcd(den, N)
    if g != 1:
        if g == N:
            return None
        raise sl.Composite
    lam = num * gmpy2.invert(den, N) % N
    x3 = (d * lam * lam - x1 - x2) % N
    return x3, (lam * (x1 - x3) - y1) % N


def tw_mul(m, P, A, d, N):
    R = None
    for bit in bin(int(m))[2:]:
        R = tw_add(R, R, A, d, N)
        if bit == "1":
            R = tw_add(R, P, A, d, N)
    return R


def random_curve(N, grid, rng):
    """A random twist of the grid's curve modulo N with a point on it: (A, d, point), or None if N is exposed as composite."""
    j = grid[3]
    x0, y0 = mpz(rng.randrange(2, int(N) - 1)), mpz(rng.randrange(2, int(N) - 1))
    if gmpy2.gcd(x0 * y0, N) != 1:
        return None
    if j == 1728:                                              # y^2 = x^3 - k*x through the point
        return (-(x0 * x0 * x0 - y0 * y0) * gmpy2.invert(x0, N)) % N, mpz(1), (x0, y0)
    if j == 0:                                                 # y^2 = x^3 + k through the point: A = 0
        return mpz(0), mpz(1), (x0, y0)
    if gmpy2.gcd(1728 - j, N) != 1:
        return None
    k = j * gmpy2.invert(1728 - j, N) % N                      # y^2 = x^3 + 3k*x + 2k has this j
    A, B = 3 * k % N, 2 * k % N
    f = (x0 * x0 * x0 + A * x0 + B) % N
    if gmpy2.gcd(f, N) != 1:
        return None
    return A, f * gmpy2.invert(y0 * y0, N) % N, (x0, y0)        # the twist d*y^2 = f(x) through the point


def prove(z, L, grid, N, tries, rng):
    """PROVEN: on some twist of the grid's curve a point has order exactly e, the largest order possible in a group
    shaped like the grid modulo z^L, and e > (N^(1/4) + 1)^2. If z^L is a whole number the classical proof is used."""
    tn = grid[1]
    X, Y = power(z, L, tn)
    nz = norm(z[0], z[1], tn)
    primes_of_nz = sl.prime_factors(int(nz))
    if Y == 0:                                                 # N - 1 has the completely factored part F
        F = X * X if grid[3] == 1728 else abs(X)
        if grid[3] not in (1728, 0) or F * F <= N or (N - 1) % F != 0 or gmpy2.gcd(nz, N) != 1:
            return "no proof here", 0
        for q in primes_of_nz:
            for c in range(2, 200):
                if gmpy2.powmod(c, N - 1, N) != 1:
                    return "COMPOSITE", 0
                if gmpy2.gcd(gmpy2.powmod(c, (N - 1) // q, N) - 1, N) == 1:
                    break
            else:
                return "not proven", 0
        return "PROVEN", 0
    e = nz ** L // gmpy2.gcd(X, Y)
    if e <= (gmpy2.iroot(N, 4)[0] + 2) ** 2:
        return "too small", 0
    qs = [q for q in primes_of_nz if e % q == 0]
    for t in range(1, tries + 1):
        c = random_curve(N, grid, rng)
        if c is None:
            return "COMPOSITE", t
        A, d, P = c
        try:
            if tw_mul(e, P, A, d, N) is not None:
                continue
            if all(tw_mul(e // q, P, A, d, N) is not None for q in qs):
                return "PROVEN", t
        except sl.Composite:
            return "COMPOSITE", t
    return "not proven", tries


def test_38c(want=100):
    rng = random.Random(3838)
    res, ok = {}, True
    for grid in GRIDS:
        name, tn = grid[0], grid[1]
        primes, composites, tried = [], [], 0
        while (len(primes) < want or len(composites) < want) and tried < 400000:
            tried += 1
            L = rng.choice((16, 32))
            z = (rng.randrange(-3000, 3000), rng.randrange(1, 3000))
            N = sibling(z, L, grid)[0]
            if N % 2 == 0 or not 60 <= len(str(N)) <= 230:
                continue
            if gmpy2.is_prime(N, 25):
                if len(primes) < want:
                    primes.append((z, L, N))
            elif len(composites) < want:
                composites.append((z, L, N))
        if len(primes) < want:                                # 38C': a grid whose formula never gives a prime is reported and skipped
            res[name] = {"primes": len(primes), "tries": tried, "skipped": "no primes: z^L + 1 factors in this grid"}
            print(f"38C  {name:<28} only {len(primes)} probable primes in {tried:,} tries: skipped", flush=True)
            continue
        t0 = time.perf_counter()
        proven = curves = worst = 0
        other = []
        for z, L, N in primes:
            v, t = prove(z, L, grid, N, 400, rng)
            proven += v == "PROVEN"
            curves += t
            worst = max(worst, t)
            if v != "PROVEN" and len(other) < 3:
                other.append([list(z), L, v])
        false_proofs = sum(prove(z, L, grid, N, 10, rng)[0] == "PROVEN" for z, L, N in composites)
        good = proven == want and false_proofs == 0
        ok &= good
        res[name] = {"primes": want, "proven": proven, "average_curves": curves / want, "most_curves": worst, "not_proven_examples": other,
                     "composites": want, "composites_proven": false_proofs, "seconds": time.perf_counter() - t0,
                     "digits": [min(len(str(p[2])) for p in primes), max(len(str(p[2])) for p in primes)]}
        print(f"38C  {name:<28} {proven} of {want} probable primes PROVEN ({res[name]['digits'][0]} to {res[name]['digits'][1]} digits; "
              f"{curves / want:.1f} curves on average, at most {worst}); composites PROVEN: {false_proofs} ({time.perf_counter() - t0:.0f}s)", flush=True)
    res["38C"] = bool(ok)
    record("38C", res)
    print("38C", "PASS" if ok else "FAIL")
    return ok


# ---------- 38D ----------
def test_38d(L=8, top=10 ** 40):
    res = {}
    for grid in GRIDS:
        name, tn = grid[0], grid[1]
        t, n = tn
        bound = int(round(top ** (1 / L)))                      # Norm(z) up to this
        count = primes = 0
        expect = 0.0
        ymax = int(math.sqrt(4 * bound / (4 * n - t * t))) + 1
        for y in range(1, ymax + 1):
            disc = t * t * y * y - 4 * (n * y * y - bound)
            if disc < 0:
                continue
            r = math.isqrt(disc)
            for x in range((-t * y - r) // 2, (-t * y + r) // 2 + 1):
                if norm(x, y, tn) > bound:
                    continue
                N = sibling((x, y), L, grid)[0]
                if N < 10 ** 6 or N % 2 == 0:
                    continue
                count += 1
                expect += 1 / math.log(N)
                primes += gmpy2.is_prime(N, 8)
        res[name] = {"candidates_odd": count, "primes": int(primes), "richness": primes / expect if expect else 0}
        print(f"38D  {name:<28} L = {L}, N below {top:.0e}: {count:,} odd candidates, {int(primes):,} primes, richness {res[name]['richness']:.2f}", flush=True)
    record("38D", res)
    return res


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("38A", test_38a), ("38B", test_38b), ("38C", test_38c), ("38D", test_38d)):
        if which in (name, "all"):
            fn()
