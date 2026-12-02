"""Round 45: Montgomery's method with Q = B^n - 1 and R = B^n + 1 (McLaughlin's version), in ordinary Python. The reference for gpu/gpu_step2.py.

    One step:  x -> x * x / Q  (mod N),  N odd,  4N <= B^n,  B = 2^w,  numbers written with n digits to the base B.
        u = x * x  (mod Q)                 wrap-around product
        m = u * N' (mod Q)                 wrap-around product;  N' = -1/N (mod Q), fixed
        s = x * x + m * N  (mod R)         two wrap-around products with a sign change, added
        t = (x*x + m*N) / Q  is below 2N and  2t = -s (mod R),  because Q = -2 (mod R)
    Only products of n digits are used; nothing of double length is ever formed.

Pass/fail criteria are fixed in TESTS.md (round 45, test 55A).

  python formulas/mclaughlin.py test      55A
"""
import json
import math
import os
import random
import sys

import _paths

P = (1 << 64) - (1 << 32) + 1
OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "mclaughlin.json")


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


def params(bits):
    """The shortest power-of-two length n and digit size w (bits) with 4N <= 2^(n w) and every coefficient safely inside the transform prime."""
    for lg in range(4, 27):
        n = 1 << lg
        w = -(-(bits + 2) // n)
        if w <= 31 and 2 * n * ((1 << w) - 1) ** 2 < P // 2:
            return n, max(w, 8)
    raise ValueError(bits)


def to_digits(v, n, w):
    mask = (1 << w) - 1
    return [(v >> (w * k)) & mask for k in range(n)]


def from_digits(d, w):
    v = 0
    for x in reversed(d):
        v = (v << w) + x
    return v


def polymul(a, b, slot=160):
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


def wrap(a, b, sign):
    """The n coefficients of a * b with X^n = sign (+1: modulo B^n - 1; -1: modulo B^n + 1). What the transforms give."""
    n = len(a)
    full = polymul(a, b)
    return [full[k] + (sign * full[k + n] if k + n < len(full) else 0) for k in range(n)]


def settle(c, w, sign, limit=4):
    """Carry the coefficients into digits 0 .. B-1; what leaves the top comes back at the bottom times sign. Returns (digits, settled)."""
    d, mask = list(c), (1 << w) - 1
    for _ in range(limit):
        carry = 0
        for k in range(len(d)):
            v = d[k] + carry
            d[k] = v & mask
            carry = v >> w
        if carry == 0:
            return d, True
        d[0] += sign * carry
    return d, False


class Mc:
    def __init__(self, N, n=None, w=None):
        if n is None:
            n, w = params(N.bit_length())
        self.N, self.n, self.w = N, n, w
        self.Q, self.R = (1 << (n * w)) - 1, (1 << (n * w)) + 1
        assert N % 2 == 1 and 4 * N <= self.Q + 1 and math.gcd(N, self.Q) == 1
        self.Nd = to_digits(N, n, w)
        self.NPd = to_digits(-pow(N, -1, self.Q) % self.Q, n, w)
        self.one = self.Q % N                                     # the number 1 in Montgomery form

    def step(self, xd):
        """Digits of x (below N) -> digits of x*x/Q mod N. Returns (digits, value before the last correction, everything settled)."""
        n, w = self.n, self.w
        u, ok1 = settle(wrap(xd, xd, 1), w, 1)
        m, ok2 = settle(wrap(u, self.NPd, 1), w, 1)
        a, b = wrap(xd, xd, -1), wrap(m, self.Nd, -1)
        v, ok3 = settle([-(p + q) for p, q in zip(a, b)], w, -1)   # 2t = -s (mod R), and 0 <= 2t < B^n
        t2 = from_digits(v, w)
        assert t2 % 2 == 0
        t = t2 >> 1
        before = t
        if t >= self.N:
            t -= self.N
        return to_digits(t, n, w), before, ok1 and ok2 and ok3

    def fermat3(self):
        x = self.one
        for bit in bin(self.N - 1)[2:]:
            x = from_digits(self.step(to_digits(x, self.n, self.w))[0], self.w)
            if bit == "1":
                x = 3 * x % self.N
        return x == self.one


def test():
    rng = random.Random(5501)
    wrong = loose = unsettled = done = 0
    shapes = set()
    while done < 2000:
        bits = rng.randrange(200, 3001)
        w = rng.randrange(13, 27)
        n = -(-(bits + 2) // w)
        N = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        if math.gcd(N, (1 << (n * w)) - 1) != 1:
            continue
        mc = Mc(N, n, w)
        x = rng.randrange(1, N)
        d, before, ok = mc.step(to_digits(x, n, w))
        wrong += from_digits(d, w) != x * x * pow(mc.Q, -1, N) % N
        loose += not (0 <= before < 2 * N)
        unsettled += not ok
        shapes.add((n, w))
        done += 1
    extra = sum(Mc(N).fermat3() != (pow(3, N - 1, N) == 1) for N in (rng.getrandbits(400) | (1 << 399) | 1 for _ in range(60))
                if math.gcd(N, (1 << (params(400)[0] * params(400)[1])) - 1) == 1)
    ok = wrong == 0 and loose == 0 and unsettled == 0
    record("test", {"numbers": done, "wrong": wrong, "not_below_2N": loose, "unsettled": unsettled, "shapes_tried": len(shapes),
                    "whole_fermat_tests_that_differ_from_pow": extra, "55A": bool(ok)})
    print(f"55A  {done:,} random odd numbers of 200 to 3,000 bits, digits of 13 to 26 bits ({len(shapes)} different shapes): {wrong} wrong, "
          f"{loose} not below 2N before the correction, {unsettled} unsettled; whole tests on 400-bit numbers differing from pow: {extra} "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


if __name__ == "__main__":
    test()
