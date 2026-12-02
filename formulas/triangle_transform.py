"""Round 44: a transform for lengths with a factor 3 on the triangular grid, through the field with P^3 elements. Processor only.

    Z[omega][X] / (X^L - zeta),   zeta = 1 + omega (a sixth root of 1),   L = 3M, M a power of two.

Modulo the transform prime P = 2^64 - 2^32 + 1 there is no root of unity of order 6L when L has a factor 3 (9 does not divide P - 1).
Cut the L digits into three blocks of M and put Y = X^M, so that Y^3 = zeta.  The triples a0 + a1*Y + a2*Y^2 form the field with P^3
elements, and there the missing M-th root of Y exists and is a monomial:  psi = rho * Y^(10e),  rho^M = -1 in F_P,  e = 1/M mod 9.
So: rotate and scale each triple, run three ordinary transforms of length M, square the triples with Y^3 = zeta, and undo.

Pass/fail criteria are fixed in TESTS.md (round 44, tests 54A to 54C).

  python formulas/triangle_transform.py exact      54A
  python formulas/triangle_transform.py step       54B
  python formulas/triangle_transform.py fermat     54C
  python formulas/triangle_transform.py count      multiplications for each digit, this route against a power-of-two length
"""
import json
import math
import os
import random
import sys
import time

import gmpy2

import _paths
from space_spiral2 import emul, enorm

P = (1 << 64) - (1 << 32) + 1
GEN = 7
OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "triangle_transform.json")
W1 = pow(GEN, (P - 1) // 3, P)            # the two cube roots of 1 modulo P: the two places omega can be sent
W2 = W1 * W1 % P
MULS = [0]                                # multiplications modulo P, counted for the 'count' command


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


# ---------- an ordinary transform of power-of-two length modulo P ----------
def ntt(a, root):
    n = len(a)
    j = 0
    for i in range(1, n):
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    size = 2
    while size <= n:
        step = pow(root, n // size, P)
        half = size // 2
        for i in range(0, n, size):
            w = 1
            for k in range(half):
                u, v = a[i + k], a[i + k + half] * w % P
                a[i + k], a[i + k + half] = (u + v) % P, (u - v) % P
                w = w * step % P
        MULS[0] += (n // size) * half          # one multiplication for each butterfly (the roots come from a table on the card)
        size <<= 1


# ---------- squaring in F_P[X]/(X^L - g), g the image of zeta, two ways ----------
def square_blocks(c, W):
    """L = 3M: three transforms of length M and the field with P^3 elements."""
    L = len(c)
    M = L // 3
    assert L == 3 * M and M & (M - 1) == 0 and M >= 2
    g = (1 + W) % P
    rho = pow(GEN, (P - 1) // (2 * M), P)                      # rho^M = -1
    rho_inv, m_inv, e = pow(rho, -1, P), pow(M, -1, P), pow(M, -1, 9)
    blocks = [[0] * M, [0] * M, [0] * M]
    lam = 1
    for j in range(M):
        r = (10 * e * j) % 18                                  # psi^j = rho^j * Y^r,  Y^r = g^(r // 3) * Y^(r % 3)
        s = lam * pow(g, r // 3, P) % P
        t = [c[j] * s % P, c[j + M] * s % P, c[j + 2 * M] * s % P]
        sh = r % 3                                             # multiply by Y^sh: rotate, with a factor g on what wraps round
        if sh == 1:
            t = [g * t[2] % P, t[0], t[1]]
        elif sh == 2:
            t = [g * t[1] % P, g * t[2] % P, t[0]]
        blocks[0][j], blocks[1][j], blocks[2][j] = t
        lam = lam * rho % P
    MULS[0] += 3 * M                                           # one for each digit (the factor g folds into the table)
    root = rho * rho % P
    for b in blocks:
        ntt(b, root)
    for j in range(M):                                         # square a0 + a1 Y + a2 Y^2 with Y^3 = g
        a0, a1, a2 = blocks[0][j], blocks[1][j], blocks[2][j]
        blocks[0][j] = (a0 * a0 + 2 * g * (a1 * a2 % P)) % P
        blocks[1][j] = (2 * a0 * a1 + g * (a2 * a2 % P)) % P
        blocks[2][j] = (a1 * a1 + 2 * a0 * a2) % P
    MULS[0] += 8 * M
    root_inv = pow(root, -1, P)
    for b in blocks:
        ntt(b, root_inv)
    out = [0] * L
    lam = m_inv
    for j in range(M):
        r = (18 - (10 * e * j) % 18) % 18                      # psi^(-j)
        s = lam * pow(g, r // 3, P) % P
        t = [blocks[0][j] * s % P, blocks[1][j] * s % P, blocks[2][j] * s % P]
        sh = r % 3
        if sh == 1:
            t = [g * t[2] % P, t[0], t[1]]
        elif sh == 2:
            t = [g * t[1] % P, g * t[2] % P, t[0]]
        out[j], out[j + M], out[j + 2 * M] = t
        lam = lam * rho_inv % P
    MULS[0] += 3 * M
    return out


def square_plain(c, W):
    """L a power of two: the ordinary twisted transform (a control, and the yardstick for the count)."""
    L = len(c)
    assert L & (L - 1) == 0
    g = (1 + W) % P
    h = pow(GEN, (P - 1) // 6, P)
    m = next(k for k in (1, 5) if pow(h, k, P) == g)
    psi = pow(GEN, (P - 1) // (6 * L) * m, P)                  # psi^L = g
    psi_inv, l_inv = pow(psi, -1, P), pow(L, -1, P)
    root = pow(psi, 6, P)
    a, lam = [0] * L, 1
    for k in range(L):
        a[k] = c[k] * lam % P
        lam = lam * psi % P
    MULS[0] += L
    ntt(a, root)
    a = [x * x % P for x in a]
    MULS[0] += L
    ntt(a, pow(root, -1, P))
    lam = l_inv
    for k in range(L):
        a[k] = a[k] * lam % P
        lam = lam * psi_inv % P
    MULS[0] += L
    return a


def esquare(digits, route=None):
    """Square a string of triangular-grid digits (x, y) = x + y*omega in Z[omega][X]/(X^L - zeta) by a transform, carrying each digit twice."""
    L = len(digits)
    route = route or (square_blocks if L % 3 == 0 else square_plain)
    U = route([(x + y * W1) % P for x, y in digits], W1)
    V = route([(x + y * W2) % P for x, y in digits], W2)
    inv = pow(W1 - W2, -1, P)
    out = []
    for u, v in zip(U, V):
        y = (u - v) * inv % P
        x = (u - y * W1) % P
        out.append((x - P if x > P // 2 else x, y - P if y > P // 2 else y))
    return out


# ---------- the same by the schoolbook rule, with exact whole numbers ----------
def polymul(a, b, slot=200):
    A = B = 0
    for x in reversed(a):
        A = (A << slot) + x
    for x in reversed(b):
        B = (B << slot) + x
    v, out, half, full = A * B, [], 1 << (slot - 1), 1 << slot
    for _ in range(len(a) + len(b) - 1):
        d = v & (full - 1)
        if d >= half:
            d -= full
        out.append(d)
        v = (v - d) >> slot
    return out


def esquare_school(digits):
    L = len(digits)
    X, Y = [d[0] for d in digits], [d[1] for d in digits]
    xx, yy, xy = polymul(X, X), polymul(Y, Y), polymul(X, Y)
    out = [(0, 0)] * L
    full = [(xx[k] - yy[k], 2 * xy[k] - yy[k]) for k in range(2 * L - 1)]       # (x1 + y1 w)(x2 + y2 w), w^2 = -1 - w
    res = [list(full[k]) for k in range(L)]
    for k in range(L, 2 * L - 1):                                             # X^L = zeta = 1 + omega:  zeta (x + y w) = (x - y) + x w
        x, y = full[k]
        res[k - L][0] += x - y
        res[k - L][1] += x
    return [tuple(r) for r in res]


# ---------- 54A ----------
def exact():
    rng = random.Random(5401)
    res, ok = {}, True
    for L, count in ((16, 20), (64, 20)):                                     # control, not part of the test: power-of-two lengths the ordinary way
        bad = 0
        for _ in range(count):
            d = [(rng.randrange(-2 ** 22, 2 ** 22), rng.randrange(-2 ** 22, 2 ** 22)) for _ in range(L)]
            bad += esquare(d) != esquare_school(d)
        print(f"control  L = {L} (ordinary transform): {count} strings, {bad} differ from the schoolbook rule", flush=True)
        res[f"control_L{L}"] = {"strings": count, "differ": bad}
    for L, count in ((6, 100), (12, 100), (48, 100), (96, 100), (768, 20), (3072, 3)):
        bad, biggest, t0 = 0, 0, time.perf_counter()
        for _ in range(count):
            d = [(rng.randrange(-2 ** 22, 2 ** 22), rng.randrange(-2 ** 22, 2 ** 22)) for _ in range(L)]
            a, b = esquare(d), esquare_school(d)
            bad += a != b
            biggest = max(biggest, max(max(abs(x), abs(y)) for x, y in b))
        ok &= bad == 0
        res[f"L{L}"] = {"strings": count, "differ": bad, "largest_coefficient_bits": biggest.bit_length()}
        print(f"54A  L = {L} = 3 x {L // 3}: {count} strings, {bad} differ from the schoolbook rule (largest coefficient {biggest.bit_length()} bits; "
              f"{time.perf_counter() - t0:.1f}s)", flush=True)
    res["54A"] = bool(ok)
    record("exact", res)
    print("54A", "PASS" if ok else "FAIL", flush=True)
    return ok


# ---------- numbers: digits to base z, the carry, and the value modulo N ----------
ZETA = (1, 1)


def epow(z, e):
    r = (1, 0)
    while e:
        if e & 1:
            r = emul(r, z)
        z = emul(z, z)
        e >>= 1
    return r


class Tri:
    """Whole numbers modulo N = Norm(z^L - zeta), written with L triangular-grid digits to the base z."""

    def __init__(self, z, L):
        self.z, self.L = z, L
        u, v = epow(z, L)
        u, v = u - 1, v - 1                                                   # z^L - zeta = u + v*omega
        self.N = enorm((u, v))
        if self.N < 10 ** 6 or math.gcd(v, self.N) != 1:
            raise ValueError("not usable")
        self.w = -u * pow(v, -1, self.N) % self.N                             # omega modulo N
        assert (self.w * self.w + self.w + 1) % self.N == 0
        self.zv = (z[0] + z[1] * self.w) % self.N
        assert pow(self.zv, L, self.N) == (1 + self.w) % self.N
        self.n = enorm(z)
        self.zc = (z[0] - z[1], -z[1])                                        # the conjugate of z

    def value(self, d):
        v = 0
        for x, y in reversed(d):
            v = (v * self.zv + x + y * self.w) % self.N
        return v

    def carry(self, coefs, limit=8):
        """Reduce every coefficient modulo z, passing quotients up; what leaves the top comes back at the bottom times zeta. Returns (digits, passes)."""
        d, n, z, zc = [list(c) for c in coefs], self.n, self.z, self.zc
        for passes in range(1, limit + 1):
            cx = cy = 0
            for k in range(self.L):
                x, y = d[k][0] + cx, d[k][1] + cy
                ex, ey = emul((x, y), zc)
                cx, cy = (2 * ex + n) // (2 * n), (2 * ey + n) // (2 * n)      # the nearest grid point to (x + y w) / z
                qx, qy = emul((cx, cy), z)
                d[k][0], d[k][1] = x - qx, y - qy
            if cx == 0 and cy == 0:
                return [tuple(t) for t in d], passes
            d[0][0] += cx - cy                                                # zeta * (cx + cy w)
            d[0][1] += cx
        return [tuple(t) for t in d], None

    def square(self, d):
        return self.carry(esquare(d))

    def fermat3(self):
        d, _ = self.carry([(3, 0)] + [(0, 0)] * (self.L - 1))
        unsettled = 0
        for bit in bin(self.N - 1)[3:]:
            d, p = self.square(d)
            unsettled += p is None
            if bit == "1":
                d, p = self.carry([(3 * x, 3 * y) for x, y in d])
                unsettled += p is None
        return self.value(d) == 1, unsettled


def random_tri(rng, L, top):
    while True:
        z = (rng.randrange(-top, top + 1), rng.randrange(-top, top + 1))
        if enorm(z) < 7:
            continue
        try:
            return Tri(z, L)
        except ValueError:
            continue


# ---------- 54B ----------
def step():
    rng = random.Random(5402)
    res, ok = {}, True
    for L in (12, 48):
        bad = unsettled = most = digits = 0
        for _ in range(100):
            t = random_tri(rng, L, 2000)
            r = int(math.isqrt(t.n)) + 1
            d = [(rng.randrange(-r, r + 1), rng.randrange(-r, r + 1)) for _ in range(L)]
            before = t.value(d)
            after, passes = t.square(d)
            unsettled += passes is None
            most = max(most, passes or 9)
            bad += t.value(after) != before * before % t.N
            digits = max(digits, len(str(t.N)))
        ok &= bad == 0 and unsettled == 0
        res[f"L{L}"] = {"grid_points": 100, "wrong": bad, "unsettled": unsettled, "most_carry_passes": most, "largest_number_digits": digits}
        print(f"54B  L = {L}: 100 grid points, numbers of up to {digits} digits: {bad} wrong, {unsettled} carries unsettled (most passes {most})", flush=True)
    res["54B"] = bool(ok)
    record("step", res)
    print("54B", "PASS" if ok else "FAIL", flush=True)
    return ok


# ---------- 54C ----------
def fermat():
    rng = random.Random(5403)
    L, differ, primes, unsettled, digits, seen = 12, 0, 0, 0, 0, set()
    while len(seen) < 300:
        t = random_tri(rng, L, 300)
        if t.z in seen:
            continue
        seen.add(t.z)
        mine, u = t.fermat3()
        ref = bool(gmpy2.powmod(3, t.N - 1, t.N) == 1)
        differ += mine != ref
        primes += ref
        unsettled += u
        digits = max(digits, len(str(t.N)))
    ok = differ == 0 and primes >= 5
    record("fermat", {"L": L, "grid_points": 300, "verdicts_that_differ": differ, "probable_primes": primes, "unsettled_carries": unsettled,
                      "largest_number_digits": digits, "54C": bool(ok)})
    print(f"54C  L = {L}: 300 grid points, numbers of up to {digits} digits: {differ} verdicts differ from GMP; {primes} probable primes; "
          f"{unsettled} carries unsettled -> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


# ---------- the count ----------
def count():
    rng = random.Random(5404)
    res = {}
    for L in (3072, 4096):
        d = [(rng.randrange(-2 ** 20, 2 ** 20), rng.randrange(-2 ** 20, 2 ** 20)) for _ in range(L)]
        MULS[0] = 0
        esquare(d)
        res[f"L{L}"] = {"multiplications": MULS[0], "for_each_digit": MULS[0] / L}
        print(f"count  L = {L}: {MULS[0]:,} multiplications modulo P for one squaring (both copies), {MULS[0] / L:.2f} for each digit", flush=True)
    res["ratio_for_each_digit"] = res["L3072"]["for_each_digit"] / res["L4096"]["for_each_digit"]
    res["ratio_whole_squaring"] = res["L3072"]["multiplications"] / res["L4096"]["multiplications"]
    record("count", res)
    print(f"count  for each digit: {res['ratio_for_each_digit']:.2f} of the power-of-two length's; whole squaring at 3,072 against 4,096: "
          f"{res['ratio_whole_squaring']:.2f}", flush=True)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "exact"
    {"exact": exact, "step": step, "fermat": fermat, "count": count}[cmd]()
