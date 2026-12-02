"""Round 49, tests 59A to 59C: the roof-specific reduction on the processor, and the speeds claimed for it in a note from another chat.

    N = B^2 - k*B + 1,  B = 2^m.   B^2 = k*B - 1 (mod N), so a square x*x = a + b*B + c*B^2 + d*B^3 folds to
        (a - c - k*d) + (b + k*c + (k^2 - 1)*d) * B        (mod N),
    with no division. This is the `fold` our graphics-card programs have used since round 16 (gpu_proven.py); here it is in
    ordinary whole numbers (gmpy2), against GMP's own x*x mod N and GMP's own modular exponentiation.

Pass/fail criteria are fixed in TESTS.md (round 49).

  python checks/roof_fold.py exact      59A
  python checks/roof_fold.py speed      59B and 59C
"""
import json
import os
import random
import sys
import time

import gmpy2
from gmpy2 import mpz

import _paths

OUT = os.path.join(_paths.ROOT, "results")
PATH = os.path.join(OUT, "roof_fold.json")


def record(key, value):
    d = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d[key] = value
    with open(PATH, "w") as fh:
        json.dump(d, fh, indent=2)


class Roof:
    def __init__(self, m, k):
        self.m, self.k = m, mpz(k)
        self.B = mpz(1) << m
        self.mask = self.B - 1
        self.N = self.B * self.B - self.k * self.B + 1
        self.k2 = self.k * self.k - 1

    def fold(self, s):
        """s (up to about N^2) reduced modulo N, with shifts, masks, two small multiplications and a final correction."""
        m, mask, k = self.m, self.mask, self.k
        a = s & mask
        b = (s >> m) & mask
        c = (s >> (2 * m)) & mask
        d = s >> (3 * m)
        r = (a - c - k * d) + ((b + k * c + self.k2 * d) << m)
        while r >> (2 * m):                                   # what is left above B^2: h*B^2 = h*(k*B - 1)
            h = r >> (2 * m)
            r = (r & ((mpz(1) << (2 * m)) - 1)) + ((h * k) << m) - h
        while r < 0:
            r += self.N
        while r >= self.N:
            r -= self.N
        return r

    def sqr(self, x):
        return self.fold(x * x)

    def proth3(self):
        """3^((N-1)/2) mod N with the folded squaring; N is prime if it equals N - 1."""
        e = (self.N - 1) >> 1
        x = mpz(3)
        for bit in bin(e)[3:]:
            x = self.fold(x * x)
            if bit == "1":
                x = x * 3
                if x >= self.N:
                    x = self.fold(x)
        return x


def exact():
    rng = random.Random(5901)
    wrong = cases = 0
    for m in (128, 1024, 16640):
        for _ in range(200):
            k = 3 * (2 * rng.randrange(1, 1 << 59) + 1)
            f = Roof(m, k)
            xs = [mpz(rng.randrange(f.N)) for _ in range(50)] + [mpz(0), mpz(1), mpz(2), f.B - 1, f.B, f.B + 1, f.N - 2, f.N - 1]
            for x in xs:
                wrong += f.sqr(x) != x * x % f.N
                cases += 1
    ok = wrong == 0
    record("exact", {"cases": cases, "wrong": wrong, "59A": bool(ok)})
    print(f"59A  {cases:,} squarings at m = 128, 1,024 and 16,640 (200 values of k each, edge values included): {wrong} differ from GMP's x*x mod N "
          f"-> {'PASS' if ok else 'FAIL'}", flush=True)
    return ok


def best_of(fn, repeats):
    best = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        out = fn()
        dt = time.perf_counter() - t0
        best = dt if best is None or dt < best else best
    return best, out


def speed():
    rng = random.Random(5902)
    res = {"squaring": []}
    claims = {256: 0.36, 2048: 2.14, 33280: 4.37}
    for bits, count in ((256, 2000), (2048, 2000), (33280, 200)):
        f = Roof(bits // 2, 11169)
        xs = [mpz(rng.randrange(f.N)) for _ in range(count)]
        N = f.N

        def plain():
            return [x * x % N for x in xs]

        def folded():
            return [f.sqr(x) for x in xs]

        t_plain, a = best_of(plain, 5)
        t_fold, b = best_of(folded, 5)
        assert a == b
        ratio, claim = t_plain / t_fold, claims[bits]
        row = {"bits": bits, "squarings": count, "gmp_ms": 1e3 * t_plain, "folded_ms": 1e3 * t_fold, "ratio": ratio, "claimed": claim,
               "reproduced": bool(0.8 * claim <= ratio <= 1.2 * claim)}
        res["squaring"].append(row)
        print(f"59B  {bits:,} bits, {count:,} squarings: GMP x*x mod N {1e3 * t_plain:.2f} ms, folded {1e3 * t_fold:.2f} ms: {ratio:.2f} times "
              f"(the note claims {claim}) -> {'reproduced' if row['reproduced'] else 'not reproduced'}", flush=True)
    f = Roof(16640, 11169)
    e = (f.N - 1) >> 1
    t_gmp, r1 = best_of(lambda: gmpy2.powmod(3, e, f.N), 3)
    t_fold, r2 = best_of(f.proth3, 3)
    ratio = t_gmp / t_fold
    ok = r1 == f.N - 1 and r2 == f.N - 1
    res["proof"] = {"number": "2^33280 - 11169*2^16640 + 1", "gmp_powmod_seconds": t_gmp, "folded_seconds": t_fold, "ratio": ratio, "claimed_ratio": 3.18,
                    "claimed_seconds": [5.331, 1.678], "both_prove_it": bool(ok), "reproduced": bool(ok and ratio >= 0.8 * 3.18)}
    res["gmp_version"] = gmpy2.mp_version()
    record("speed", res)
    print(f"59C  whole proof of 2^33280 - 11169*2^16640 + 1: GMP's powmod {t_gmp:.3f} s, folded {t_fold:.3f} s: {ratio:.2f} times (the note claims 3.18, "
          f"from 5.331 s and 1.678 s); both return N - 1: {ok} -> {'reproduced' if res['proof']['reproduced'] else 'not reproduced'}", flush=True)


if __name__ == "__main__":
    {"exact": exact, "speed": speed}[sys.argv[1] if len(sys.argv) > 1 else "exact"]()
