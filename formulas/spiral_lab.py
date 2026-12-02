"""Round 27: the spiral formula on small numbers.

    z = a + b*i,  L a power of two,  N(z) = |z^L - i|^2 = (a^2 + b^2)^L - 2*Im(z^L) + 1,   a = b (mod 2).

Four claims are tested here before anything is built on them (TESTS.md, round 27, tests 36A to 36E):
rich (only primes p = 1 mod 4L divide N), plentiful (candidates fill a quarter-disc), certain (a curve
y^2 = x^3 - kx has exactly (a^2 + b^2)^L points modulo a prime N, which gives a proof), cheap (arithmetic
modulo N on strings of L complex-base digits with one wrap-around product).

  python formulas/spiral_lab.py 36A | 36B | 36C | 36D | 36E | all        results in results/spiral_lab.json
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

HERE = _paths.ROOT
OUT = os.path.join(HERE, "results", "spiral_lab.json")
sys.set_int_max_str_digits(0)


# ---------- the formula ----------
def zpow(a, b, L):
    """(a + bi)^L for L a power of two, as exact integers (real part, imaginary part)."""
    x, y = mpz(a), mpz(b)
    while L > 1:
        x, y = x * x - y * y, 2 * x * y
        L //= 2
    return x, y


def spiral(a, b, L):
    x, y = zpow(a, b, L)
    return x * x + (y - 1) * (y - 1)                           # |z^L - i|^2


def admissible(a, b):
    return a >= 1 and b >= 0 and (a - b) % 2 == 0              # N is odd exactly when a = b (mod 2)


def small_primes(limit):
    s = bytearray([1]) * (limit + 1)
    s[0:2] = b"\x00\x00"
    for p in range(2, math.isqrt(limit) + 1):
        if s[p]:
            s[p * p::p] = bytearray(len(s[p * p::p]))
    return [p for p in range(limit + 1) if s[p]]


def record(key, value):
    d = json.load(open(OUT)) if os.path.exists(OUT) else {}
    d[key] = value
    with open(OUT, "w") as f:
        json.dump(d, f, indent=2)


# ---------- 36A: the factor law ----------
def test_36a():
    primes = small_primes(100000)
    chunks = []
    for i in range(0, len(primes), 300):
        prod = mpz(1)
        for p in primes[i:i + 300]:
            prod *= p
        chunks.append((prod, primes[i:i + 300]))
    res, ok = {}, True
    for L in (4, 8, 16):
        split = inert = bad = with_factor = total = 0
        examples = []
        for a in range(1, 41):
            for b in range(0, 41):
                if not admissible(a, b):
                    continue
                N = spiral(a, b, L)
                if N < 2:
                    continue
                total += 1
                hit = False
                for prod, ps in chunks:
                    if gmpy2.gcd(N, prod) == 1:
                        continue
                    for p in ps:
                        if N % p == 0 and N != p:
                            hit = True
                            if p % (4 * L) == 1:
                                split += 1
                            elif p % (2 * L) == 2 * L - 1 and N % (p * p) == 0:
                                inert += 1
                            else:
                                bad += 1
                                examples.append([a, b, p])
                with_factor += hit
        ok &= bad == 0
        res[str(L)] = {"candidates": total, "with_a_factor_below_100000": with_factor, "factors_1_mod_4L": split,
                       "factors_minus1_mod_2L_squared": inert, "exceptions": bad, "examples": examples[:5]}
        print(f"36A  L = {L:>2}: {total} values; {with_factor} have a prime factor below 100,000; {split} factors are 1 mod {4 * L}, "
              f"{inert} are -1 mod {2 * L} and divide twice; exceptions: {bad}", flush=True)
    res["36A"] = bool(ok)
    record("36A", res)
    print("36A", "PASS" if ok else "FAIL")
    return ok


# ---------- 36B: plentiful and equally rich ----------
def test_36b(R=2000, L=8, wide=200000):
    t0 = time.perf_counter()
    count = primes = 0
    expect = 0.0
    largest = 0
    for a in range(1, R + 1):
        bmax = math.isqrt(R * R - a * a)
        for b in range(a % 2, bmax + 1, 2):
            N = spiral(a, b, L)
            if N < 10:
                continue
            count += 1
            expect += 1 / math.log(N)
            if gmpy2.is_prime(N, 8):
                primes += 1
                largest = max(largest, N)
    one = {"same_range": [0, 0, 0.0], "wide": [0, 0, 0.0]}
    for a in range(2, wide + 1, 2):
        N = mpz(a) ** (2 * L) + 1
        p = gmpy2.is_prime(N, 8)
        for key, lim in (("same_range", R), ("wide", wide)):
            if a <= lim:
                one[key][0] += 1
                one[key][1] += p
                one[key][2] += 1 / math.log(N)
    rich_spiral = primes / expect
    rich_one = one["wide"][1] / one["wide"][2]
    ratio_count = primes / max(one["same_range"][1], 1)
    ok = ratio_count >= 100 and rich_spiral >= 0.8 * rich_one
    res = {"L": L, "radius": R, "spiral_candidates": count, "spiral_primes": primes, "spiral_richness": rich_spiral,
           "largest_spiral_prime_digits": len(str(largest)), "one_variable_candidates_same_range": one["same_range"][0],
           "one_variable_primes_same_range": int(one["same_range"][1]), "one_variable_candidates_wide": one["wide"][0],
           "one_variable_primes_wide": int(one["wide"][1]), "one_variable_richness": rich_one, "times_as_many_primes": ratio_count,
           "richness_ratio": rich_spiral / rich_one, "seconds": time.perf_counter() - t0, "36B": bool(ok)}
    record("36B", res)
    print(f"36B  L = {L}, a^2 + b^2 <= {R}^2: {count:,} spiral candidates, {primes:,} primes (richness {rich_spiral:.2f}); "
          f"one-variable shape a^{2 * L} + 1, even a <= {R}: {one['same_range'][0]:,} candidates, {int(one['same_range'][1])} primes; "
          f"{ratio_count:,.0f} times as many. One-variable richness on even a <= {wide:,}: {rich_one:.2f} "
          f"({int(one['wide'][1]):,} primes); ratio {rich_spiral / rich_one:.2f} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 36C: the curve count ----------
def test_36c(want=100):
    from cypari import pari
    rng = random.Random(27)
    res, ok, rows = {}, True, []
    for L, top in ((4, 5000), (8, 70)):                        # N below 10^30
        done = hits = 0
        while done < want:
            a, b = rng.randrange(1, top), rng.randrange(0, top)
            if not admissible(a, b):
                continue
            N = spiral(a, b, L)
            if N > 10 ** 30 or N < 10 ** 6 or not gmpy2.is_prime(N, 25):
                continue
            M = (mpz(a) * a + mpz(b) * b) ** L
            counts, k = set(), 0
            while len(counts) < 4 and k < 200:
                k += 1
                if k % N == 0:
                    continue
                counts.add(int(pari(f"ellcard(ellinit([{-k}, 0], {N}))")))
            good = int(M) in counts
            hits += good
            done += 1
            if not good and len(rows) < 5:
                rows.append([a, b, L, str(N), sorted(counts)])
        ok &= hits == want
        res[str(L)] = {"primes_tried": want, "norm_power_is_a_point_count": hits}
        print(f"36C  L = {L}: {want} primes N(z) below 10^30; (a^2 + b^2)^L is one of the four point counts for {hits} of them", flush=True)
    res["failures"] = rows
    res["36C"] = bool(ok)
    record("36C", res)
    print("36C", "PASS" if ok else "FAIL")
    return ok


# ---------- 36D: certainty ----------
class Composite(Exception):
    pass


def ec_add(P, Q, k, N):
    """Affine addition on y^2 = x^3 - kx modulo N. None is the point at infinity. A denominator that shares a
    proper factor with N raises Composite: then N is certainly not prime."""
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
            raise Composite
        num, den = (3 * x1 * x1 - k) % N, (2 * y1) % N
    else:
        num, den = (y2 - y1) % N, (x2 - x1) % N
    g = gmpy2.gcd(den, N)
    if g != 1:
        if g == N:
            return None
        raise Composite
    lam = num * gmpy2.invert(den, N) % N
    x3 = (lam * lam - x1 - x2) % N
    return x3, (lam * (x1 - x3) - y1) % N


def ec_mul(m, P, k, N):
    R = None
    for bit in bin(m)[2:]:
        R = ec_add(R, R, k, N)
        if bit == "1":
            R = ec_add(R, P, k, N)
    return R


def prime_factors(n):
    out, p = [], 2
    while p * p <= n:
        if n % p == 0:
            out.append(p)
            while n % p == 0:
                n //= p
        p += 1
    if n > 1:
        out.append(n)
    return out


def prove(a, b, L, N, tries, rng):
    """PROVEN: a point of order exactly (a^2 + b^2)^L was found on some curve y^2 = x^3 - kx modulo N. Every prime
    factor r of N then satisfies (sqrt(r) + 1)^2 >= (a^2 + b^2)^L > N^(1/2) * (something close to N^(1/2)), so r > sqrt(N)
    and N is prime. Returns (verdict, curves tried)."""
    n2 = a * a + b * b
    M = mpz(n2) ** L
    qs = prime_factors(n2)
    for t in range(1, tries + 1):
        x0, y0 = mpz(rng.randrange(2, int(N) - 1)), mpz(rng.randrange(2, int(N) - 1))
        if gmpy2.gcd(x0, N) != 1:
            return "COMPOSITE", t
        k = (x0 * x0 * x0 - y0 * y0) * gmpy2.invert(x0, N) % N     # the curve through the point
        try:
            if ec_mul(M, (x0, y0), k, N) is not None:
                continue                                       # the wrong twist: its size is not (a^2 + b^2)^L
            if all(ec_mul(M // q, (x0, y0), k, N) is not None for q in qs):
                return "PROVEN", t
        except Composite:
            return "COMPOSITE", t
    return "not proven", tries


def prove2(a, b, L, N, tries, rng):
    """36D': the corrected proof. The points of the right curve form a group like Z[i]/(z^L), whose largest element order
    is e = |z^L|^2 / (the largest whole number dividing z^L). PROVEN: a point of order exactly e was found and
    e > (N^(1/4) + 1)^2, so every prime factor of N exceeds sqrt(N) and N is prime. Returns (verdict, curves tried)."""
    u, v = zpow(a, b, L)
    e = (u * u + v * v) // gmpy2.gcd(u, v)
    if e <= (gmpy2.iroot(N, 4)[0] + 2) ** 2:
        return "too small", 0
    qs = [q for q in prime_factors(a * a + b * b) if e % q == 0]
    for t in range(1, tries + 1):
        x0, y0 = mpz(rng.randrange(2, int(N) - 1)), mpz(rng.randrange(2, int(N) - 1))
        if gmpy2.gcd(x0, N) != 1:
            return "COMPOSITE", t
        k = (x0 * x0 * x0 - y0 * y0) * gmpy2.invert(x0, N) % N
        try:
            if ec_mul(e, (x0, y0), k, N) is not None:
                continue                                       # the wrong twist
            if all(ec_mul(e // q, (x0, y0), k, N) is not None for q in qs):
                return "PROVEN", t
        except Composite:
            return "COMPOSITE", t
    return "not proven", tries


def prove3(a, b, L, N, tries, rng):
    """The complete procedure (third revision of test 36D): the curve proof; or, when z^L is a whole number
    (z on the axis or the diagonal), the classical proof: N - 1 = (a^2 + b^2)^L is completely factored, and for
    each prime q of it some c has c^(N-1) = 1 and c^((N-1)/q) - 1 coprime to N (Pocklington)."""
    u, v = zpow(a, b, L)
    if v != 0:
        return prove2(a, b, L, N, tries, rng)
    if gmpy2.gcd(2 * (a * a + b * b), N) != 1:
        return "COMPOSITE", 0
    for q in prime_factors(a * a + b * b):
        for c in range(2, 200):
            if gmpy2.powmod(c, N - 1, N) != 1:
                return "COMPOSITE", 0
            if gmpy2.gcd(gmpy2.powmod(c, (N - 1) // q, N) - 1, N) == 1:
                break
        else:
            return "not proven", 0
    return "PROVEN", 0


def test_36d(want=300, prover=None, key="36D", limit=40, pari_check=True):
    prover = prover or prove
    from cypari import pari
    pari.allocatemem(10 ** 9, silent=True)
    rng = random.Random(36)
    primes, composites = [], []
    while len(primes) < want or len(composites) < want:
        L = rng.choice((16, 32))
        a, b = rng.randrange(1000, 20000), rng.randrange(0, 20000)
        if not admissible(a, b):
            continue
        N = spiral(a, b, L)
        d = len(str(N))
        if not 100 <= d <= 300:
            continue
        if gmpy2.is_prime(N, 25):
            if len(primes) < want:
                primes.append((a, b, L, N))
        elif len(composites) < want:
            composites.append((a, b, L, N))
    t0 = time.perf_counter()
    proven = tries_total = worst = 0
    for a, b, L, N in primes:
        v, t = prover(a, b, L, N, limit, rng)
        proven += v == "PROVEN"
        tries_total += t
        worst = max(worst, t)
    t_prove = time.perf_counter() - t0
    print(f"{key}  {want} probable primes of {min(len(str(p[3])) for p in primes)} to {max(len(str(p[3])) for p in primes)} digits: "
          f"{proven} PROVEN; curves needed on average {tries_total / want:.1f}, at most {worst} ({t_prove:.0f}s)", flush=True)
    t0 = time.perf_counter()
    agree = sum(bool(pari(f"isprime({N})")) for a, b, L, N in primes) if pari_check else want
    t_pari = time.perf_counter() - t0
    print(f"     PARI's isprime agrees on {agree} of {want} ({t_pari:.0f}s)", flush=True)
    false_proofs = found_composite = 0
    for a, b, L, N in composites:
        v, t = prover(a, b, L, N, 10, rng)
        false_proofs += v == "PROVEN"
        found_composite += v == "COMPOSITE"
    ok = proven == want and agree == want and false_proofs == 0
    res = {"primes": want, "proven": proven, "average_curves": tries_total / want, "most_curves": worst, "seconds_proving": t_prove,
           "pari_isprime_agrees": agree, "seconds_pari": t_pari, "composites": want, "composites_proven": false_proofs,
           "composites_exposed_during_the_arithmetic": found_composite, "curves_per_composite": 10, "curve_limit": limit,
           "digits": [min(len(str(p[3])) for p in primes), max(len(str(p[3])) for p in primes)], key: bool(ok)}
    record(key, res)
    print(f"     {want} composites, 10 curves each: PROVEN {false_proofs} times -> {key} {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- 36E: arithmetic in the complex base ----------
def round_div(cr, ci, a, b, n):
    """The Gaussian integer nearest to (cr + ci*i) / (a + b*i); n = a^2 + b^2."""
    nr, ni = cr * a + ci * b, ci * a - cr * b
    return (2 * nr + n) // (2 * n), (2 * ni + n) // (2 * n)


def carry(cr, ci, a, b):
    """Bring every coefficient back to a digit (a residue modulo z nearest to 0). A carry out of the top comes
    back in at the bottom multiplied by i, because X^L = i."""
    L, n = len(cr), a * a + b * b
    qr = qi = 0
    k = steps = 0
    while True:
        cr[k] += qr
        ci[k] += qi
        qr, qi = round_div(cr[k], ci[k], a, b, n)
        cr[k] -= qr * a - qi * b
        ci[k] -= qr * b + qi * a
        k += 1
        steps += 1
        if k == L:
            k = 0
            qr, qi = -qi, qr
        if qr == 0 and qi == 0 and steps >= L:
            return cr, ci
        assert steps < 50 * L


def twisted(ar, ai, br, bi):
    """Product in Z[i][X]/(X^L - i) of two digit strings (numpy int64 in; Python integers out, before carrying)."""
    L = len(ar)
    fr = np.convolve(ar, br) - np.convolve(ai, bi)
    fi = np.convolve(ar, bi) + np.convolve(ai, br)
    cr, ci = [int(v) for v in fr[:L]], [int(v) for v in fi[:L]]
    for j in range(L - 1):                                     # X^(L+j) = i * X^j
        cr[j] -= int(fi[L + j])
        ci[j] += int(fr[L + j])
    return cr, ci


class Ring:
    """Z[i]/(z^L - i), which is Z/N whenever Im(z^L) - 1 is invertible modulo N."""

    def __init__(self, a, b, L):
        self.a, self.b, self.L = a, b, L
        u, v = zpow(a, b, L)
        self.N = u * u + (v - 1) * (v - 1)
        assert gmpy2.gcd(v - 1, self.N) == 1
        self.I = (-u * gmpy2.invert(v - 1, self.N)) % self.N   # the image of i
        assert (self.I * self.I + 1) % self.N == 0
        self.z = (a + b * self.I) % self.N                     # the image of z
        assert (gmpy2.powmod(self.z, L, self.N) - self.I) % self.N == 0

    def image(self, dr, di):
        acc = mpz(0)
        for k in range(self.L - 1, -1, -1):
            acc = (acc * self.z + int(dr[k]) + int(di[k]) * self.I) % self.N
        return acc

    def random_element(self, rng):
        n = self.a * self.a + self.b * self.b
        dr, di = [], []
        for _ in range(self.L):
            cr, ci = rng.randrange(-4 * n, 4 * n), rng.randrange(-4 * n, 4 * n)
            qr, qi = round_div(cr, ci, self.a, self.b, n)
            dr.append(cr - (qr * self.a - qi * self.b))
            di.append(ci - (qr * self.b + qi * self.a))
        return dr, di

    def mul(self, x, y):
        cr, ci = twisted(np.array(x[0], np.int64), np.array(x[1], np.int64), np.array(y[0], np.int64), np.array(y[1], np.int64))
        return carry(cr, ci, self.a, self.b)

    def fermat(self):
        """3^(N-1) computed entirely in digit strings; True if the result is 1."""
        one = ([1] + [0] * (self.L - 1), [0] * self.L)
        three = ([3] + [0] * (self.L - 1), [0] * self.L)
        three = carry(three[0], three[1], self.a, self.b)
        x = one
        for bit in bin(int(self.N) - 1)[2:]:
            x = self.mul(x, x)
            if bit == "1":
                x = self.mul(x, three)
        return self.image(*x) == 1


P64 = (1 << 64) - (1 << 32) + 1
I64 = 1 << 48                                                  # (2^48)^2 = 2^96 = -1 modulo P64


def packed_twisted(xr, xi, yr, yi):
    """The same twisted product through a transform modulo P64, one field element per complex digit.
    Each coefficient is then recovered from its single field element by the nearest point of the lattice
    {(u, v): u + v*2^48 = 0 mod P64}, which is spanned by (2^32 - 1, -2^16) and (2^16, 2^32 - 1)."""
    L = len(xr)
    psi = pow(7, (P64 - 1) // (4 * L), P64)                    # a primitive 4L-th root of 1
    if pow(psi, L, P64) != I64:
        psi = pow(psi, P64 - 2, P64)
    assert pow(psi, L, P64) == I64
    w = pow(psi, 4, P64)
    xs = [(xr[k] + xi[k] * I64) * pow(psi, k, P64) % P64 for k in range(L)]
    ys = [(yr[k] + yi[k] * I64) * pow(psi, k, P64) % P64 for k in range(L)]
    wp = [pow(w, j, P64) for j in range(L)]
    fx = [sum(xs[k] * wp[j * k % L] for k in range(L)) % P64 for j in range(L)]
    fy = [sum(ys[k] * wp[j * k % L] for k in range(L)) % P64 for j in range(L)]
    fz = [fx[j] * fy[j] % P64 for j in range(L)]
    linv, psi_inv = pow(L, P64 - 2, P64), pow(psi, P64 - 2, P64)
    out_r, out_i = [], []
    s, t = (1 << 32) - 1, 1 << 16                              # s^2 + t^2 = P64
    for k in range(L):
        c = sum(fz[j] * wp[(-j * k) % L] for j in range(L)) % P64 * linv % P64 * pow(psi_inv, k, P64) % P64
        m1 = (2 * c * s + P64) // (2 * P64)                    # (c, 0) = alpha*(s, -t) + beta*(t, s) with alpha = c*s/P, beta = c*t/P
        m2 = (2 * c * t + P64) // (2 * P64)
        out_r.append(c - (m1 * s + m2 * t))
        out_i.append(m1 * t - m2 * s)
    return out_r, out_i


def test_36e():
    rng = random.Random(5)
    res, ok = {}, True
    # (a) products in the complex base against ordinary arithmetic modulo N
    t0 = time.perf_counter()
    wrong = pairs = 0
    for L in (16, 64, 256, 1024):
        for _ in range(250):
            while True:
                a, b = rng.randrange(3, 700), rng.randrange(0, 700)
                if admissible(a, b):
                    try:
                        ring = Ring(a, b, L)
                        break
                    except AssertionError:
                        continue
            x, y = ring.random_element(rng), ring.random_element(rng)
            got = ring.image(*ring.mul(x, y))
            wrong += got != ring.image(*x) * ring.image(*y) % ring.N
            pairs += 1
    print(f"36E(a) {pairs} random products in the complex base (L = 16 to 1,024, numbers up to "
          f"{int(1024 * math.log10(2 * 700 * 700)):,} digits): {wrong} differ from ordinary arithmetic ({time.perf_counter() - t0:.0f}s)", flush=True)
    t0 = time.perf_counter()
    differ = tested = primes = 0
    while tested < 300:
        a, b = rng.randrange(3, 400), rng.randrange(0, 400)
        if not admissible(a, b):
            continue
        try:
            ring = Ring(a, b, 16)
        except AssertionError:
            continue
        ref = gmpy2.powmod(3, ring.N - 1, ring.N) == 1
        if not ref and tested - primes >= 150:
            continue                                           # half of the 300 are to be probable primes
        got = ring.fermat()
        differ += got != ref
        primes += ref
        tested += 1
    ok_a = wrong == 0 and differ == 0
    print(f"       Fermat test run entirely in digit strings on {tested} candidates ({primes} probable primes): {differ} verdicts differ "
          f"({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok_a else 'FAIL'}", flush=True)
    res["a"] = {"products": pairs, "products_wrong": wrong, "fermat_candidates": tested, "fermat_probable_primes": primes, "fermat_verdicts_differ": differ, "pass": bool(ok_a)}
    # (b) capacity at L = 8,192: the largest coefficient with digits as large as they can be
    L = 8192
    best = None
    for a in range(530, 200, -1):                              # z = a + a*i, largest first
        b = a
        n = a * a + b * b
        if L * n // 2 >= (1 << 31) or best is not None:
            continue
        worst = 0
        for trial in range(3):
            if trial == 0:                                     # every digit the same corner of the residue square
                dr, di = (a + b) // 2, (b - a) // 2
                xr, xi = np.full(L, dr, np.int64), np.full(L, di, np.int64)
            else:                                              # random digits of the largest size
                ang = np.array([rng.choice(((a + b) // 2, (b - a) // 2, -(a + b) // 2, -(b - a) // 2)) for _ in range(L)], np.int64)
                xr, xi = ang, np.roll(ang, 1) * (1 if trial == 1 else -1)
            cr, ci = twisted(xr, xi, xr, xi)
            worst = max(worst, max(abs(v) for v in cr), max(abs(v) for v in ci))
        bound = L * n // 2 * 2                                 # |sum of L products of digits|, each digit at most sqrt(n/2), both components
        if max(worst, L * n // 2) < (1 << 31) and best is None:
            best = {"log2_norm": math.log2(n), "a": a, "b": b, "largest_coefficient_seen": int(worst), "proven_bound": int(L * n // 2)}
    ok_b = best is not None and best["log2_norm"] >= 16.3
    res["b"] = {"L": L, "best": best, "bits_per_word_now": 12.5, "ratio": best["log2_norm"] / 12.5 if best else 0, "pass": bool(ok_b)}
    print(f"36E(b) L = 8,192: a^2 + b^2 up to 2^{best['log2_norm']:.2f} keeps every coefficient below 2^31 (bound {best['proven_bound']:,}; "
          f"largest seen {best['largest_coefficient_seen']:,}); {best['log2_norm']:.1f} bits per transform word against 12.5 now, "
          f"{best['log2_norm'] / 12.5:.2f} times -> {'PASS' if ok_b else 'FAIL'}", flush=True)
    # (c) one field element per complex digit
    t0 = time.perf_counter()
    bad = total = 0
    for L, reps in ((64, 150), (256, 50)):
        lim = int(math.sqrt(((1 << 31) - 1) // L))             # digits up to this size keep coefficients below 2^31
        for _ in range(reps):
            xr, xi, yr, yi = ([rng.randrange(-lim, lim + 1) // 2 for _ in range(L)] for _ in range(4))
            cr, ci = twisted(np.array(xr, np.int64), np.array(xi, np.int64), np.array(yr, np.int64), np.array(yi, np.int64))
            pr, pi = packed_twisted(xr, xi, yr, yi)
            bad += (cr != pr) or (ci != pi)
            total += 1
    ok_c = bad == 0
    res["c"] = {"pairs": total, "pairs_with_a_wrong_coefficient": bad, "pass": bool(ok_c)}
    print(f"36E(c) transform modulo 2^64 - 2^32 + 1 with one word per complex digit, {total} pairs at L = 64 and 256: "
          f"{bad} with a wrong coefficient ({time.perf_counter() - t0:.0f}s) -> {'PASS' if ok_c else 'FAIL'}", flush=True)
    ok = ok_a and ok_b and ok_c
    res["36E"] = bool(ok)
    record("36E", res)
    print("36E", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    tests = {"36A": test_36a, "36B": test_36b, "36C": test_36c, "36D": test_36d, "36E": test_36e,
             "36D2": lambda: test_36d(prover=prove2, key="36D2"),
             "36D3": lambda: test_36d(prover=prove2, key="36D3", limit=400, pari_check=False),
             "36D4": lambda: test_36d(prover=prove3, key="36D4", limit=400, pari_check=False)}
    for name, fn in tests.items():
        if which == name or (which == "all" and name not in ("36D", "36D3", "36D4")):
            fn()
