"""Round 51: the roof N = 2^(2m) - k*2^m + 1 treated as a spiral, in ordinary Python. The reference for a card program.

    N = (2^m - t)(2^m - t'),  t and t' the roots of t^2 - k t + 1.
    A number has 2L digits; digit j starts at bit ceil(j m / L) (two digit widths: the weighted transform).
    Modulo P = 2^64 - 2^32 + 1, with k^2 - 4 not a square, u + v t is a field of P^2 elements, and the pair of
    digits (j, j + L) is the one element c_j + c_(j+L) t. One squaring:
        weight each digit by a power of an L-th root of 2      (makes the two digit widths look like one)
        multiply pair j by g^j,  g^L = t                         (turns "modulo Y^L - t" into a plain wrap-around)
        transform the two halves (length L each), square point by point in the field, transform back
        undo g^j and the weights: the 2L coefficients of x^2 modulo Y^(2L) - k Y^L + 1, exactly
    Nothing of double length is formed and nothing is folded.

Pass/fail criteria are fixed in TESTS.md (round 51, test 61A).

  python formulas/roof_slot.py test      61A
  python formulas/roof_slot.py scaled    61A': the scaled form, x * y / 2^m, which lets k be as large as about 500

The scaled form (added after 61A). Dividing every product by 2^m = Y^L (multiply the point values by 1/t = k - t) moves
the product's exponents from 0 .. 4L-2 to -L .. 3L-2, so each end is reduced once and no coefficient is multiplied by
k twice: the coefficients grow by k + 2 where the plain form's grow by k (k + 2). Numbers are then kept as x * 2^m
(Montgomery's form with R = 2^m): 3 is the digit string with a 3 in place L, and -1 is minus a 1 in place L.
"""
import json
import os
import random
import sys

import gmpy2

import _paths

P = (1 << 64) - (1 << 32) + 1
G = 7                                                         # a generator of the nonzero numbers modulo P
OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "roof_slot.json")


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def usable(k):
    """3 divides k (Proth's theorem with base 3) and k^2 - 4 is not a square modulo P (so u + v t is a field). k may be negative."""
    return k % 3 == 0 and abs(k) > 2 and pow(k * k - 4, (P - 1) // 2, P) == P - 1


def ntt(a, w):
    """Plain transform of length len(a) (a power of two) modulo P with root w."""
    n = len(a)
    if n == 1:
        return a
    w2 = w * w % P
    e, o = ntt(a[0::2], w2), ntt(a[1::2], w2)
    out, x = [0] * n, 1
    for i in range(n // 2):
        t = x * o[i] % P
        out[i], out[i + n // 2] = (e[i] + t) % P, (e[i] - t) % P
        x = x * w % P
    return out


class Roof:
    def __init__(self, m, k, L, scaled=False):
        assert usable(k) and L & (L - 1) == 0 and L <= 1 << 26
        self.scaled = scaled
        self.m, self.k, self.L = m, k, L
        self.N = (1 << (2 * m)) - (k << m) + 1
        self.pos = [-(-j * m // L) for j in range(2 * L + 1)]            # bit where digit j starts; pos[L] = m, pos[2L] = 2m
        self.width = max(self.pos[j + 1] - self.pos[j] for j in range(2 * L))
        self.bound = (L * (abs(k) + 2) if scaled else L * abs(k) * (abs(k) + 2)) << (2 * self.width - 1)
        assert self.bound < P // 2, "k or the digits are too large for one transform prime"
        # an L-th root of 2:  2 has order 192, so it is a power of a root of unity of order 192 L
        h = pow(G, (P - 1) // (192 * L), P)
        hl = pow(h, L, P)
        s = next(s for s in range(1, 192) if pow(hl, s, P) == 2)
        rho = pow(h, s, P)
        assert pow(rho, L, P) == 2
        r = [(L * self.pos[j] - j * m) % L for j in range(2 * L)]        # digit j carries the weight 2^(r_j / L)
        assert all(r[j] == r[j + L] for j in range(L))
        self.wt = [pow(rho, r[j], P) for j in range(L)]
        self.wti = [pow(x, P - 2, P) for x in self.wt]
        # an L-th root of t in the field of P^2 elements
        q = (P + 1) // 2                                                 # t has norm 1: its order divides P + 1 = 2 q, q odd
        sign = self.fpow((0, 1), q)
        assert sign in ((1, 0), (P - 1, 0))
        u = (0, 1) if sign == (1, 0) else (0, P - 1)                     # u = t or -t has odd order
        g = self.fpow(u, pow(L, -1, q))
        if sign != (1, 0):
            g = self.fmul(g, (pow(G, (P - 1) // (2 * L), P), 0))         # times a number whose L-th power is -1
        assert self.fpow(g, L) == (0, 1)
        self.gp = [(1, 0)]
        for _ in range(L - 1):
            self.gp.append(self.fmul(self.gp[-1], g))
        ginv = self.fpow(g, P * P - 2)
        self.gpi = [(1, 0)]
        for _ in range(L - 1):
            self.gpi.append(self.fmul(self.gpi[-1], ginv))
        self.w = pow(G, (P - 1) // L, P)
        self.wi = pow(self.w, P - 2, P)
        self.linv = pow(L, P - 2, P)
        self.largest = 0

    # the field of P^2 elements: (u, v) is u + v t, with t^2 = k t - 1
    def fmul(self, a, b):
        bd = a[1] * b[1]
        return ((a[0] * b[0] - bd) % P, (a[0] * b[1] + a[1] * b[0] + self.k * bd) % P)

    def fpow(self, a, e):
        r = (1, 0)
        while e:
            if e & 1:
                r = self.fmul(r, a)
            a = self.fmul(a, a)
            e >>= 1
        return r

    def digits(self, x):
        """2L balanced digits of 0 <= x < 2^(2m)."""
        d, carry = [], 0
        for j in range(2 * self.L):
            b = self.pos[j + 1] - self.pos[j]
            v = ((x >> self.pos[j]) & ((1 << b) - 1)) + carry
            carry = 0
            if v > 1 << (b - 1):
                v -= 1 << b
                carry = 1
            d.append(v)
        if carry:                                                        # 2^(2m) = k 2^m - 1 (mod N)
            d[self.L] += self.k
            d[0] -= 1
        return d

    def value(self, c):
        return sum(c[j] << self.pos[j] for j in range(2 * self.L))

    def coefficients(self, d):
        """The 2L whole-number coefficients of d(Y)^2 modulo Y^(2L) - k Y^L + 1, by the transform."""
        L = self.L
        pairs = [self.fmul((d[j] * self.wt[j] % P, d[j + L] * self.wt[j] % P), self.gp[j]) for j in range(L)]
        a, b = ntt([p[0] for p in pairs], self.w), ntt([p[1] for p in pairs], self.w)
        if self.scaled:                                                  # (u + v t)^2 / t = u (k u + 2 v) + (v - u)(v + u) t
            sq = [(a[i] * (self.k * a[i] + 2 * b[i]) % P, (b[i] - a[i]) * (b[i] + a[i]) % P) for i in range(L)]
        else:
            sq = [self.fmul((a[i], b[i]), (a[i], b[i])) for i in range(L)]
        a, b = ntt([s[0] for s in sq], self.wi), ntt([s[1] for s in sq], self.wi)
        out = [0] * (2 * L)
        for j in range(L):
            u, v = self.fmul((a[j] * self.linv % P, b[j] * self.linv % P), self.gpi[j])
            for i, x in ((j, u), (j + L, v)):
                x = x * self.wti[j] % P
                out[i] = x - P if x > P // 2 else x
        self.largest = max(self.largest, max(abs(x) for x in out))
        return out

    def school(self, d):
        """The same coefficients by schoolbook multiplication, in exact fractions of the weights (whole numbers after scaling)."""
        L, k, m = self.L, self.k, self.m
        S = [0] * (4 * L)
        for i in range(2 * L):
            for j in range(2 * L):
                n = i + j
                extra = self.pos[i] + self.pos[j] - (-(-n * m // L))      # 0 or 1: the weights multiply to the weight of n, or twice it
                S[n] += d[i] * d[j] << extra
        out = [0] * (2 * L)
        for j in range(L):
            if self.scaled:
                out[j] = S[L + j] + k * S[j] - S[3 * L + j]
                out[L + j] = S[2 * L + j] - S[j] + k * S[3 * L + j]
            else:
                out[j] = S[j] - S[2 * L + j] - k * S[3 * L + j]
                out[L + j] = S[L + j] + k * S[2 * L + j] + (k * k - 1) * S[3 * L + j]
        return out

    def sqr(self, x):
        return self.value(self.coefficients(self.digits(x))) % self.N

    def proth3(self):
        """3^((N-1)/2) = -1 (mod N), every squaring through the transform."""
        e = (self.N - 1) // 2
        x = 3
        for bit in bin(e)[3:]:
            x = self.sqr(x)
            if bit == "1":
                x = 3 * x % self.N
        return x == self.N - 1


def scaled():
    """61A': the scaled form."""
    rnd = random.Random(611)
    pos = [k for k in range(3, 510, 3) if usable(k)]
    neg = [-k for k in pos if usable(-k)]
    ks = pos[:2] + pos[len(pos) // 2:len(pos) // 2 + 1] + pos[-2:] + neg[:2] + neg[len(neg) // 2:len(neg) // 2 + 1] + neg[-2:]
    print(f"usable k up to 509: {len(pos)} positive and {len(neg)} negative; tested: {ks}", flush=True)
    res = {"usable_k_up_to_509": len(pos) + len(neg), "k": ks, "squarings": [], "wrong_squarings": 0, "wrong_coefficients": 0, "over_bound": 0}
    for L, ms in ((8, (67, 101, 131)), (32, (331, 500, 707)), (128, (1301, 2000, 2931))):
        for m in ms:
            wrong = wc = over = 0
            for k in ks:
                f = Roof(m, k, L, scaled=True)
                rinv = int(gmpy2.invert(1 << m, f.N))
                for _ in range(200):
                    x = rnd.randrange(f.N)
                    d = f.digits(x)
                    c = f.coefficients(d)
                    if f.value(c) % f.N != x * x * rinv % f.N:
                        wrong += 1
                    if L <= 32 and c != f.school(d):
                        wc += 1
                over += f.largest > f.bound
            res["squarings"].append({"L": L, "m": m, "k_values": len(ks), "squarings": 200 * len(ks), "wrong": wrong, "coefficients_compared": L <= 32,
                                     "wrong_coefficients": wc, "over_bound": over})
            res["wrong_squarings"] += wrong
            res["wrong_coefficients"] += wc
            res["over_bound"] += over
            print(f"61A' L={L:4d} m={m:5d}: {wrong} of {200 * len(ks)} squarings wrong, {wc} coefficient sets wrong, {over} over the bound", flush=True)
    kv = [pos[0], pos[-1], neg[0], neg[-1]]
    differ, primes, bad = 0, [], 0
    for m in range(100, 400):
        for k in kv:
            f = Roof(m, k, 16, scaled=True)
            x = 3 * (1 << m) % f.N                                       # 3, in the scaled form
            for bit in bin((f.N - 1) // 2)[3:]:
                x = f.sqr(x)
                if bit == "1":
                    x = 3 * x % f.N
            ours = x == (-(1 << m)) % f.N
            gmp = gmpy2.powmod(3, (f.N - 1) // 2, f.N) == f.N - 1
            differ += ours != gmp
            if ours:
                primes.append([m, k])
                bad += not gmpy2.is_prime(f.N, 25)
    res["verdicts"] = {"k": kv, "numbers": 300 * len(kv), "differ_from_gmp": differ, "called_prime": len(primes), "of_those_not_prime": bad, "primes_m_k": primes}
    ok = res["wrong_squarings"] == 0 and res["wrong_coefficients"] == 0 and res["over_bound"] == 0 and differ == 0 and bad == 0 and len(primes) >= 1
    verdict = "PASS" if ok else "FAIL"
    res["61A'"] = verdict
    record("scaled", res)
    print(f"61A' verdicts (k = {kv}): {differ} of {300 * len(kv)} differ from GMP; {len(primes)} called prime, {bad} of them not prime -> {verdict}", flush=True)


def test():
    rnd = random.Random(61)
    ks = [k for k in range(3, 31, 3) if usable(k)]
    print("usable k:", ks, flush=True)
    res = {"k": ks, "squarings": [], "wrong_squarings": 0, "wrong_coefficients": 0, "over_bound": 0}
    for L, ms in ((8, (67, 101, 131)), (32, (331, 500, 707)), (128, (1301, 2000, 2931))):
        for m in ms:
            for k in ks:
                f = Roof(m, k, L)
                wrong = wc = 0
                for _ in range(200):
                    x = rnd.randrange(f.N)
                    d = f.digits(x)
                    assert f.value(d) % f.N == x
                    c = f.coefficients(d)
                    if f.value(c) % f.N != int(gmpy2.powmod(x, 2, f.N)):
                        wrong += 1
                    if L <= 32 and c != f.school(d):
                        wc += 1
                over = f.largest > f.bound
                res["squarings"].append({"L": L, "m": m, "k": k, "digits_of_N": len(str(f.N)), "digit_bits": f.width, "squarings": 200,
                                         "wrong": wrong, "coefficients_compared": L <= 32, "wrong_coefficients": wc,
                                         "largest_coefficient_bits": f.largest.bit_length(), "bound_bits": f.bound.bit_length(), "over_bound": over})
                res["wrong_squarings"] += wrong
                res["wrong_coefficients"] += wc
                res["over_bound"] += over
                print(f"61A  L={L:4d} m={m:5d} k={k:2d}: {wrong} of 200 squarings wrong, {wc} coefficient sets wrong, "
                      f"largest coefficient 2^{f.largest.bit_length()} (bound 2^{f.bound.bit_length()})", flush=True)
    differ, primes, bad = 0, [], 0
    for m in range(100, 400):
        for k in ks:
            f = Roof(m, k, 16)
            ours = f.proth3()
            gmp = gmpy2.powmod(3, (f.N - 1) // 2, f.N) == f.N - 1
            differ += ours != gmp
            if ours:
                primes.append([m, k])
                bad += not gmpy2.is_prime(f.N, 25)
    res["verdicts"] = {"numbers": 300 * len(ks), "differ_from_gmp": differ, "called_prime": len(primes), "of_those_not_prime": bad, "primes_m_k": primes}
    ok = res["wrong_squarings"] == 0 and res["wrong_coefficients"] == 0 and res["over_bound"] == 0 and differ == 0 and bad == 0 and len(primes) >= 1
    res["61A"] = "PASS" if ok else "FAIL"
    record("exact", res)
    print(f"61A  verdicts: {differ} of {300 * len(ks)} differ from GMP; {len(primes)} called prime, {bad} of them not prime -> {res['61A']}", flush=True)


if __name__ == "__main__":
    {"test": test, "scaled": scaled}[sys.argv[1] if len(sys.argv) > 1 else "test"]()
