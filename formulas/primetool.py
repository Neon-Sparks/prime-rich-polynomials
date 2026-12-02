"""Prime-finding tool and speed benchmark (round 6, test 9).

  python formulas/primetool.py find DIGITS [COUNT]    print COUNT primes of DIGITS digits (formula + sieve)
  python formulas/primetool.py bench [SECONDS]        time every method; writes results/benchmark.json

Every method feeds candidates to the same test (a base-2 Fermat test). Reported primes are
re-checked afterwards with PARI's BPSW test. The clock includes each method's own overheads.
"""
import json
import math
import os
import random
import sys
import time

import numpy as np

import _paths
from families import FAMILIES
from quadratics import dodges, small_primes

OUT = os.path.join(_paths.ROOT, "results")
RNG = random.Random(2026)
PRIMES = np.array(small_primes(10 ** 6), np.int64)


def fermat(n):
    return pow(2, n - 1, n) == 1


def big_mod(value, primes):
    """value mod p for a big Python int and an int64 array of primes below 2^31."""
    p = primes.astype(np.uint64)
    acc = np.zeros(len(p), np.uint64)
    power = np.ones(len(p), np.uint64)
    two16 = np.uint64(65536) % p
    v = int(value)
    while v:
        acc = (acc + np.uint64(v & 0xFFFF) * power) % p
        power = power * two16 % p
        v >>= 16
    return acc.astype(np.int64)


def strike(arr, primes, offsets):
    """Clear arr[offset::p] for each prime; primes above len(arr) hit at most once."""
    w = len(arr)
    big = primes >= w
    hit = offsets[big]
    arr[hit[hit < w]] = False
    for p, o in zip(primes[~big].tolist(), offsets[~big].tolist()):
        arr[o::p] = False


def sqrt_mod(n, p):
    n %= p
    if n == 0:
        return 0
    if pow(n, (p - 1) // 2, p) != 1:
        return None
    if p % 4 == 3:
        return pow(n, (p + 1) // 4, p)
    q, s = p - 1, 0
    while q % 2 == 0:
        q //= 2
        s += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m, c, t, r = s, pow(z, q, p), pow(n, q, p), pow(n, (q + 1) // 2, p)
    while t != 1:
        i, t2 = 0, t
        while t2 != 1:
            t2 = t2 * t2 % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        m, c = i, b * b % p
        t, r = t * c % p, r * b % p
    return r


# ---------------------------------------------------------------- candidate sources
class RandomOdd:
    name = "Random"

    def __init__(self, digits, per_chunk):
        self.lo, self.hi, self.n = 10 ** (digits - 1), 10 ** digits, per_chunk

    def chunk(self):
        return [RNG.randrange(self.lo, self.hi) | 1 for _ in range(self.n)]


class StandardSieve:
    def __init__(self, digits, bound, width):
        self.name = f"Standard sieve to {bound:,}"
        self.start = RNG.randrange(10 ** (digits - 1), 9 * 10 ** (digits - 1)) | 1
        self.p = PRIMES[(PRIMES > 2) & (PRIMES < bound)]
        self.w = width
        # index i of the first odd number start + 2i divisible by p
        self.off = (-big_mod(self.start, self.p) * ((self.p + 1) // 2)) % self.p

    def chunk(self):
        arr = np.ones(self.w, bool)
        strike(arr, self.p, self.off)
        out = [self.start + 2 * int(i) for i in np.nonzero(arr)[0]]
        self.start += 2 * self.w
        self.off = (self.off - self.w) % self.p
        return out


class Formula:
    """Values |f(n)| for n = 1, 2, 3, ...; optionally with multiples of small primes struck out."""

    def __init__(self, label, coeffs, param, bound=0, width=4096):
        self.label, self.coeffs, self.w, self.n0 = label, coeffs(param), width, 1
        self.name = "Formula" if not bound else f"Formula + sieve to {bound:,}"
        self.setup = 0.0
        if bound:
            t0 = time.perf_counter()
            ps, rs = [], []
            if len(self.coeffs) == 3:                      # quadratic n^2 + n + A: roots by square root
                a = self.coeffs[2]
                pr = PRIMES[(PRIMES > 2) & (PRIMES < bound)]
                for p, am in zip(pr.tolist(), big_mod(a, pr).tolist()):
                    r = sqrt_mod(1 - 4 * am, p)
                    if r is not None:
                        half = (p + 1) // 2
                        for root in {(-1 + r) * half % p, (-1 - r) * half % p}:
                            ps.append(p)
                            rs.append(root)
            else:                                          # higher degree: try every n mod p
                for p in PRIMES[PRIMES < bound].tolist():
                    n = np.arange(p, dtype=np.int64)
                    acc = np.zeros(p, np.int64)
                    for c in self.coeffs:
                        acc = (acc * n + c % p) % p
                    for root in np.nonzero(acc == 0)[0].tolist():
                        ps.append(p)
                        rs.append(root)
            self.p, self.r = np.array(ps, np.int64), np.array(rs, np.int64)
            self.setup = time.perf_counter() - t0
        self.bound = bound

    def value(self, n):
        acc = 0
        for c in self.coeffs:
            acc = acc * n + c
        return abs(acc)

    def chunk(self):
        base = self.n0
        self.n0 += self.w
        if not self.bound:
            return [self.value(n) for n in range(base, base + self.w)]
        arr = np.ones(self.w, bool)
        strike(arr, self.p, (self.r - base) % self.p)
        return [self.value(base + int(i)) for i in np.nonzero(arr)[0]]


def quick_quadratic(digits, tries=400):
    """Build n^2 + n + A with A of `digits` digits that dodges every small prime it has room for."""
    forced, mod = [], 1
    for p in PRIMES.tolist():
        if len(str(mod * p)) > digits - 6:
            break
        forced.append(p)
        mod *= p
    a0, m = 0, 1
    for p in forced:
        r = RNG.choice([a for a in range(p) if dodges(p)[a]])
        a0 += m * ((r - a0) * pow(m, -1, p) % p)
        m *= p
    lo, hi = (10 ** (digits - 1)) // mod + 1, (10 ** digits) // mod - 1
    nxt = [p for p in PRIMES[:400].tolist() if p > forced[-1]]
    best, best_s = None, -1e9
    for _ in range(tries):                                  # small CPU search over t
        a = a0 + mod * RNG.randrange(lo, hi)
        s = 0.0
        for p in nxt:
            d = (1 - 4 * a) % p
            chi = 0 if d == 0 else (1 if pow(d, (p - 1) // 2, p) == 1 else -1)
            s += math.log1p(-chi / (p - 1))
        if s > best_s:
            best, best_s = a, s
    return best, forced[-1]


# ---------------------------------------------------------------- timing
def time_method(src, budget):
    t0 = time.perf_counter()
    tests = primes = 0
    sample, sizes, v = [], [], 11
    while time.perf_counter() - t0 < budget:
        for v in src.chunk():
            if v < 5:
                continue
            tests += 1
            if fermat(v):
                primes += 1
                if len(sample) < 100:
                    sample.append(v)
        sizes.append(v)
    secs = time.perf_counter() - t0
    mid = sizes[len(sizes) // 2] if sizes else 10
    return {"method": src.name, "tests": tests, "primes": primes, "seconds": secs,
            "primes_per_second": primes / secs, "primes_per_1000_tests": 1000 * primes / max(tests, 1),
            "richness": primes / max(tests, 1) * math.log(mid), "digits": len(str(mid)),
            "setup_seconds": getattr(src, "setup", 0.0), "sample": sample}


def test_cost(digits):
    v = RNG.randrange(10 ** (digits - 1), 10 ** digits) | 1
    t0 = time.perf_counter()
    for _ in range(30):
        fermat(v)
    return (time.perf_counter() - t0) / 30


def width_for(budget, cost, survive):
    return int(min(2 ** 20, max(1024, budget / 3 / (cost * survive))))


def bench_case(label, dim, coeffs, param, budget, sieve_bound):
    rows = []
    cost0 = test_cost(len(str(abs(Formula(label, coeffs, param).value(2000)))))
    budget = max(budget, 6000 * cost0)          # big numbers need longer to give a steady count
    f = time_method(Formula(label, coeffs, param, width=max(64, int(budget / 10 / cost0))), budget)
    digits = f["digits"]
    cost = test_cost(digits)
    rows.append(f)
    rich = max(f["richness"], 2.0)
    fs = Formula(label, coeffs, param, bound=sieve_bound,
                 width=width_for(budget, cost, rich / (1.781 * math.log(sieve_bound))))
    rows.append(time_method(fs, budget))
    rows.append(time_method(RandomOdd(digits, max(64, int(budget / 10 / cost))), budget))
    for b in (10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6):
        rows.append(time_method(StandardSieve(digits, b, width_for(budget, cost, 1.123 / math.log(b))), budget))
    return {"label": label, "dimension": dim, "digits": digits, "test_microseconds": cost * 1e6, "rows": rows}


def verify(cases):
    from cypari import pari
    bad = total = 0
    for c in cases:
        for r in c["rows"]:
            for v in r.pop("sample"):
                total += 1
                bad += not bool(pari(f"ispseudoprime({v})"))
    return total, bad


def bench(budget=1.5):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "gpu_forced401_seed0.json")) as fh:
        a182 = int(json.load(fh)["candidates"][0]["A"])
    quad, cub = FAMILIES["2D quadratic"][1], FAMILIES["3D Shanks cubic"][1]
    quar, quin = FAMILIES["4D Washington quartic"][1], FAMILIES["5D Lehmer quintic"][1]
    todo = [
        ("2D, 19-digit (GPU, certified)", 2, quad, 7973353767905339111, 10 ** 6),
        ("3D cubic (GPU)", 3, cub, 7719478819646615, 20000),
        ("4D quartic (GPU)", 4, quar, 122090569277057, 20000),
        ("5D quintic (GPU)", 5, quin, 288811946178199, 20000),
        ("2D, 69-digit (GPU)", 2, quad,
         103475563514804804043134778389755166858052043658154740914966895410781, 10 ** 6),
        ("2D, 182-digit (GPU)", 2, quad, a182, 10 ** 6),
    ]
    for d in (100, 200, 300):
        a, top = quick_quadratic(d)
        todo.append((f"2D, {d}-digit built on the spot (dodges all primes to {top})", 2, quad, a, 10 ** 6))
    cases = []
    for label, dim, coeffs, param, bound in todo:
        c = bench_case(label, dim, coeffs, param, budget, bound)
        cases.append(c)
        std = max((r for r in c["rows"] if r["method"].startswith("Standard")), key=lambda r: r["primes_per_second"])
        print(f"\n{label}: {c['digits']} digits, one test = {c['test_microseconds']:.1f} microseconds")
        print("  method                          primes/s   per 1000 tests   richness")
        for r in c["rows"]:
            mark = "  <- best standard" if r is std else ""
            print(f"  {r['method']:<30} {r['primes_per_second']:>9,.0f}   {r['primes_per_1000_tests']:>10.1f}"
                  f"   {r['richness']:>8.2f}{mark}", flush=True)
    total, bad = verify(cases)
    print(f"\nre-check with PARI's BPSW test: {total - bad:,} of {total:,} sampled primes confirmed")
    a_pass = b_pass = None
    ratios = []
    for c in cases:
        best_std = max(r["primes_per_second"] for r in c["rows"] if r["method"].startswith("Standard"))
        rnd = next(r["primes_per_second"] for r in c["rows"] if r["method"] == "Random")
        form = [r["primes_per_second"] for r in c["rows"] if r["method"].startswith("Formula")]
        c["formula_vs_random"] = form[0] / max(rnd, 1e-9)
        c["best_formula_vs_best_standard"] = max(form) / best_std
        ratios.append((c["digits"], c["formula_vs_random"], c["best_formula_vs_best_standard"]))
    a_pass = all(r[1] >= 4 for r in ratios)
    b_pass = any(r[2] >= 1.2 for r in ratios if r[0] >= 50)
    with open(os.path.join(OUT, "benchmark.json"), "w") as fh:
        json.dump({"budget_seconds": budget, "cases": cases, "bpsw_checked": total, "bpsw_failed": bad,
                   "9A": bool(a_pass), "9B": bool(b_pass)}, fh, indent=2)
    print("\n  case                                   formula / random   best formula / best standard")
    for c in cases:
        print(f"  {c['label'][:38]:<38} {c['formula_vs_random']:>10.1f}x   {c['best_formula_vs_best_standard']:>14.2f}x")
    print(f"9A  every formula at least 4x faster than random  -> {'PASS' if a_pass else 'FAIL'}")
    print(f"9B  some formula method 20% faster than the best standard sieve at 50+ digits  -> "
          f"{'PASS' if b_pass else 'FAIL'}")


def find(digits, count=10):
    from cypari import pari
    a, top = quick_quadratic(digits)
    src = Formula("quick", FAMILIES["2D quadratic"][1], a, bound=10 ** 5, width=1 << 16)
    print(f"formula: n^2 + n + A, A has {len(str(a))} digits and dodges every prime up to {top}")
    t0, found, tests = time.perf_counter(), 0, 0
    while found < count:
        for v in src.chunk():
            tests += 1
            if fermat(v) and bool(pari(f"ispseudoprime({v})")):
                found += 1
                print(v)
                if found == count:
                    break
    print(f"{found} probable primes (BPSW) from {tests} tests in {time.perf_counter() - t0:.2f}s")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["find"] and len(args) >= 2:
        find(int(args[1]), int(args[2]) if len(args) > 2 else 10)
    elif args[:1] == ["bench"]:
        bench(float(args[1]) if len(args) > 1 else 1.5)
    else:
        print(__doc__)
