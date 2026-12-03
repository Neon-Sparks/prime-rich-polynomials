"""The numbers of the spiral formula, and Gaussian-integer helpers, on the processor (gmpy2).

    z = a + b*i,  a = b (mod 2),  L a power of two,  N(z) = |z^L - i|^2.

Nothing in this file prints or saves a big number. Digit counts are worked out without making a decimal string.
"""
import math

import gmpy2
from gmpy2 import mpz


# ---------- the formula ----------
def zpow(a, b, L):
    """(a + bi)^L for L a power of two, as exact integers (real part, imaginary part)."""
    x, y = mpz(a), mpz(b)
    while L > 1:
        x, y = x * x - y * y, 2 * x * y
        L //= 2
    return x, y


def spiral(a, b, L):
    """N = |(a + bi)^L - i|^2."""
    x, y = zpow(a, b, L)
    return x * x + (y - 1) * (y - 1)


def admissible(a, b):
    """N is odd exactly when a = b (mod 2)."""
    return a >= 1 and b >= 0 and (a - b) % 2 == 0


def digits(N):
    """The number of decimal digits of N > 0, exactly, without a decimal string."""
    N = mpz(N)
    d = gmpy2.num_digits(N, 10)                                 # exact or one too many
    return d - 1 if d > 1 and N < mpz(10) ** (d - 1) else d


def digits_of_norm(L, n):
    """Digits of N(z) for a^2 + b^2 = n (N is n^L to within a hair)."""
    return int(math.floor(L * math.log10(n))) + 1


def prime_factors(n):
    """The distinct prime factors of a small n, by trial division."""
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


def gmp_fermat3(args):
    """GMP's Fermat test to base 3 of N(a + bi): True for a probable prime. Takes (a, b, L) so a pool can map it."""
    a, b, L = args
    N = spiral(a, b, L)
    return bool(gmpy2.powmod(3, N - 1, N) == 1)


# ---------- Gaussian integers as pairs (real, imaginary) ----------
def g_mul(p, q):
    return p[0] * q[0] - p[1] * q[1], p[0] * q[1] + p[1] * q[0]


def g_div(p, q):
    """p / q when it is exact; None otherwise."""
    n = q[0] * q[0] + q[1] * q[1]
    s, t = p[0] * q[0] + p[1] * q[1], p[1] * q[0] - p[0] * q[1]
    return (s // n, t // n) if s % n == 0 and t % n == 0 else None


def two_squares(q):
    """q = c^2 + d^2 for a prime q = 1 (mod 4), c > d > 0."""
    x = 2
    while True:
        r = pow(x, (q - 1) // 4, q)
        if r * r % q == q - 1:
            break
        x += 1
    m, r = q, r
    while r * r > q:
        m, r = r, m % r
    d = int(gmpy2.isqrt(q - r * r))
    assert r * r + d * d == q
    return max(r, d), min(r, d)


def gauss_primes(a, b):
    """The Gaussian primes of a + bi with their multiplicities: [((c, d), m), ...]."""
    za, zb, out = int(a), int(b), []
    for q in prime_factors(za * za + zb * zb):
        q = int(q)
        if q == 2:
            cands = [(1, 1)]
        elif q % 4 == 3:
            cands = [(q, 0)]
        else:
            c, d = two_squares(q)
            cands = [(c, d), (c, -d)]
        for pw in cands:
            m = 0
            while True:
                nxt = g_div((za, zb), pw)
                if nxt is None:
                    break
                za, zb = nxt
                m += 1
            if m:
                out.append((pw, m))
    assert za * za + zb * zb == 1
    return out


def round_div(cr, ci, a, b, n):
    """The Gaussian integer nearest to (cr + ci*i) / (a + b*i); n = a^2 + b^2."""
    nr, ni = cr * a + ci * b, ci * a - cr * b
    return (2 * nr + n) // (2 * n), (2 * ni + n) // (2 * n)


def gauss_eval(dr, di, a, b):
    """sum_k (dr[k] + di[k] i) (a + b i)^k as an exact Gaussian integer (re, im). Halves are combined with the powers
    z^(2^j), so the cost is a few multiplications of the final size times log L, not L of them (no quadratic cost)."""
    vals = [(mpz(int(x)), mpz(int(y))) for x, y in zip(dr, di)]
    pw = (mpz(a), mpz(b))
    while len(vals) > 1:
        if len(vals) % 2:
            vals.append((mpz(0), mpz(0)))
        nxt = []
        for k in range(0, len(vals), 2):
            lo, hi = vals[k], vals[k + 1]
            t = g_mul(hi, pw)
            nxt.append((lo[0] + t[0], lo[1] + t[1]))
        vals = nxt
        pw = g_mul(pw, pw)
    return vals[0]


class Ring:
    """Z[i]/(z^L - i), which is Z/N whenever Im(z^L) - 1 is invertible modulo N. This is the reference against which the
    card's arithmetic is checked: a digit string is mapped to a whole number modulo N."""

    def __init__(self, a, b, L):
        self.a, self.b, self.L = a, b, L
        u, v = zpow(a, b, L)
        self.N = u * u + (v - 1) * (v - 1)
        assert gmpy2.gcd(v - 1, self.N) == 1
        self.I = (-u * gmpy2.invert(v - 1, self.N)) % self.N   # the image of i
        assert (self.I * self.I + 1) % self.N == 0
        self.z = (a + b * self.I) % self.N                     # the image of z
        assert (gmpy2.powmod(self.z, L, self.N) - self.I) % self.N == 0

    def image_horner(self, dr, di):
        """The old way (spiral_lab.Ring.image): L multiplications modulo N. Kept to check `image` on small cases."""
        acc = mpz(0)
        for k in range(self.L - 1, -1, -1):
            acc = (acc * self.z + int(dr[k]) + int(di[k]) * self.I) % self.N
        return acc

    def image(self, dr, di):
        """The same map, by divide and conquer: evaluate in the Gaussian integers, then send i to I."""
        re, im = gauss_eval(dr, di, self.a, self.b)
        return (re + im * self.I) % self.N

    def random_element(self, rng):
        n = self.a * self.a + self.b * self.b
        dr, di = [], []
        for _ in range(self.L):
            cr, ci = rng.randrange(-4 * n, 4 * n), rng.randrange(-4 * n, 4 * n)
            qr, qi = round_div(cr, ci, self.a, self.b, n)
            dr.append(cr - (qr * self.a - qi * self.b))
            di.append(ci - (qr * self.b + qi * self.a))
        return dr, di


# ---------- primes in an arithmetic progression ----------
def small_primes(limit):
    import numpy as np
    s = np.ones(limit + 1, bool)
    s[:2] = False
    for q in range(2, math.isqrt(limit) + 1):
        if s[q]:
            s[q * q::q] = False
    return np.nonzero(s)[0]


def ap_primes(m, lo, hi, seg=1 << 24):
    """The primes p = 1 (mod m) with lo < p <= hi, in increasing order, as uint64 arrays (m a power of two).
    (gpu_spiral_deep.ap_primes, unchanged.)"""
    import numpy as np
    small = [int(q) for q in small_primes(math.isqrt(hi) + 1) if q != 2]
    starts = [(-pow(m, -1, q)) % q for q in small]            # 1 + m k = 0 (mod q)  <=>  k = -1/m
    k_lo, k_hi = max(1, (lo - 1) // m + 1), (hi - 1) // m     # p = 1 + m k > lo  <=>  k > (lo - 1) / m
    for k0 in range(k_lo, k_hi + 1, seg):
        k1 = min(k0 + seg, k_hi + 1)
        ok = np.ones(k1 - k0, bool)
        for q, r in zip(small, starts):
            first = (r - k0) % q
            if 1 + m * (k0 + first) == q:                      # the prime itself
                first += q
            ok[first::q] = False
        ks = np.nonzero(ok)[0].astype(np.uint64) + np.uint64(k0)
        yield ks * np.uint64(m) + np.uint64(1)


def product(xs):
    """The product of many whole numbers, as a balanced tree."""
    xs = [mpz(int(x)) for x in xs]
    if not xs:
        return mpz(1)
    while len(xs) > 1:
        xs = [xs[k] * xs[k + 1] if k + 1 < len(xs) else xs[k] for k in range(0, len(xs), 2)]
    return xs[0]
