"""Round 17, test 25: a deep sieve for the roof formula.

The old GPU sieve checks every candidate against every prime. Here each prime strikes out its own hits
in a block of n, as in the Sieve of Eratosthenes, so primes up to a billion cost almost nothing.

  1. primes_upto(limit): all primes up to the limit, made once on the CPU and cached on disk.
  2. kernel `roots`: for each prime p, the two n (mod p) at which p divides N(n) = 2^b - (n^2 + n + A),
     that is, the roots of n^2 + n + (A - 2^b); square roots mod p by Tonelli-Shanks.
  3. kernel `strike`: one thread per prime marks its hits in a block of n.

Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_deep.py selftest
  python gpu/gpu_deep.py bench [SECONDS]
  python gpu/gpu_deep.py find DIGITS [COUNT]
"""
import json
import math
import os
import random
import sys
import time

import numpy as np

import _paths
import gpu_under as gu
from gpu_under import cp, pt

OUT = pt.OUT
sys.set_int_max_str_digits(0)
NONE = 0xFFFFFFFF

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

__device__ u32 mulmod(u32 a, u32 b, u32 p) { return (u32)((u64)a * b % p); }
__device__ u32 powmod(u32 a, u64 e, u32 p) {
    u32 r = 1;
    while (e) { if (e & 1ULL) r = mulmod(r, a, p); a = mulmod(a, a, p); e >>= 1; }
    return r;
}

// For each odd prime p: the roots of n^2 + n + (A - 2^b) mod p, or NONE if there are none.
extern "C" __global__ void roots(const u32* ps, int count, u64 A, u32 b, u32* r1, u32* r2) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 p = ps[i];
    u32 t = powmod(2u % p, b, p);
    u32 am = (u32)((A % p + p - t) % p);                      // A - 2^b
    u32 d = (u32)((1ULL + 4ULL * (u64)(p - am)) % p);         // discriminant 1 - 4(A - 2^b)
    u32 s;
    if (d == 0) s = 0;
    else {
        if (powmod(d, (p - 1) / 2, p) != 1u) { r1[i] = 0xFFFFFFFFu; r2[i] = 0xFFFFFFFFu; return; }
        u32 q = p - 1; int e = 0;                             // Tonelli-Shanks
        while (!(q & 1u)) { q >>= 1; e++; }
        if (e == 1) s = powmod(d, ((u64)p + 1) / 4, p);
        else {
            u32 z = 2;
            while (powmod(z, (p - 1) / 2, p) != p - 1) z++;
            u32 c = powmod(z, q, p), x = powmod(d, ((u64)q + 1) / 2, p), tt = powmod(d, q, p);
            int m = e;
            while (tt != 1u) {
                int k = 0; u32 w = tt;
                while (w != 1u) { w = mulmod(w, w, p); k++; }
                u32 bb = c;
                for (int j = 0; j < m - k - 1; j++) bb = mulmod(bb, bb, p);
                x = mulmod(x, bb, p); c = mulmod(bb, bb, p); tt = mulmod(tt, c, p); m = k;
            }
            s = x;
        }
    }
    u64 half = ((u64)p + 1) / 2;                              // n = (-1 +- s) / 2
    r1[i] = (u32)(((u64)(p - 1) + s) % p * half % p);
    r2[i] = (u32)(((u64)(p - 1) + (p - s)) % p * half % p);
}

// Each prime strikes out its own hits among n0, n0 + 1, ..., n0 + S - 1.
extern "C" __global__ void strike(const u32* ps, const u32* r1, const u32* r2, int count, u64 n0, u32 S,
        unsigned char* alive) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= count) return;
    u32 a = r1[i];
    if (a == 0xFFFFFFFFu) return;
    u32 p = ps[i], n0p = (u32)(n0 % p), b = r2[i];
    for (u64 j = (a >= n0p ? a - n0p : a + p - n0p); j < S; j += p) alive[j] = 0;
    if (b != a) for (u64 j = (b >= n0p ? b - n0p : b + p - n0p); j < S; j += p) alive[j] = 0;
}
'''
_mod = None
_primes = {}


def kernels():
    global _mod
    if _mod is None:
        _mod = cp.RawModule(code=KERNEL)
    return _mod.get_function("roots"), _mod.get_function("strike")


def primes_upto(limit):
    """Odd primes up to limit as uint32, from a segmented sieve; cached in results/."""
    limit = int(limit)
    if limit in _primes:
        return _primes[limit]
    path = os.path.join(OUT, f"primes_to_{limit}.npy")
    if os.path.exists(path):
        _primes[limit] = np.load(path)
        return _primes[limit]
    root = math.isqrt(limit)
    small = np.ones(root + 1, bool)
    small[:2] = False
    for p in range(2, math.isqrt(root) + 1):
        if small[p]:
            small[p * p::p] = False
    base = np.nonzero(small)[0][1:]                           # odd primes up to sqrt(limit)
    out = [base.astype(np.uint32)]
    seg = 1 << 25                                             # odd numbers per segment
    lo = root + 1 if (root + 1) % 2 else root + 2
    while lo <= limit:
        size = min(seg, (limit - lo) // 2 + 1)
        mark = np.ones(size, bool)
        for p in base.tolist():
            start = max(p * p, (lo + p - 1) // p * p)
            if start % 2 == 0:
                start += p
            mark[(start - lo) // 2::p] = False
        out.append((lo + 2 * np.nonzero(mark)[0]).astype(np.uint32))
        lo += 2 * size
    res = np.concatenate(out)
    np.save(path, res)
    _primes[limit] = res
    return res


class Deep:
    """Mixin: replaces the candidate sieve of gu.Under (or gpu_big.Big) with the deep one."""

    def __init__(self, nl, depth=10 ** 9, seed=0, **kw):
        self.depth = int(depth)
        self.k_roots, self.k_strike = kernels()
        self.d_primes = cp.asarray(primes_upto(self.depth))
        self.block = 1 << 24
        super().__init__(nl, 0, seed, **kw)

    def new_a(self):
        super().new_a()
        n = len(self.d_primes)
        self.d_q1, self.d_q2 = cp.empty(n, cp.uint32), cp.empty(n, cp.uint32)
        self.k_roots(*gu.grid(n, 256), (self.d_primes, np.int32(n), np.uint64(self.a), np.uint32(self.b), self.d_q1, self.d_q2))
        self.cap = self.block
        self.batch = min(self.cap, self.limit)

    def candidates(self, s):
        alive = cp.ones(s, cp.uint8)
        n = len(self.d_primes)
        self.k_strike(*gu.grid(n, 256), (self.d_primes, self.d_q1, self.d_q2, np.int32(n), np.uint64(self.n0), np.uint32(s), alive))
        return cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.n0)


class DeepUnder(Deep, gu.Under):
    pass


def selftest():
    ok = True
    rng = random.Random(3)
    # (i) same survivors as the old sieve at the same depth
    old = gu.Under(32, 10 ** 5)
    new = DeepUnder(32, 10 ** 5)
    assert old.a == new.a
    parts = []
    for k in range(4):
        old.n0 = 1 + k * (1 << 18)
        parts.append(old.candidates(1 << 18))
    a = cp.asnumpy(cp.concatenate(parts))
    new.n0 = 1
    b = cp.asnumpy(new.candidates(1 << 20))
    same = len(a) == len(b) and bool((a == b).all())
    ok &= same
    print(f"25A(i)   depth 100,000, 1,048,576 values of n: old sieve leaves {len(a):,}, deep sieve {len(b):,}; identical: {same}", flush=True)
    # (ii) the roots are right
    deep = DeepUnder(32, 10 ** 9)
    ps, q1, q2 = cp.asnumpy(deep.d_primes), cp.asnumpy(deep.d_q1), cp.asnumpy(deep.d_q2)
    has = np.nonzero(q1 != NONE)[0]
    none = np.nonzero(q1 == NONE)[0]
    bad_root = sum(deep.value(int(q1[i])) % int(ps[i]) != 0 or deep.value(int(q2[i])) % int(ps[i]) != 0
                   for i in (int(has[rng.randrange(len(has))]) for _ in range(2000)))
    bad_none = 0
    for _ in range(2000):
        p = int(ps[int(none[rng.randrange(len(none))])])
        d = (1 - 4 * (deep.a - (1 << deep.b))) % p
        bad_none += d == 0 or pow(d, (p - 1) // 2, p) == 1
    ok &= bad_root == 0 and bad_none == 0
    print(f"25A(ii)  {len(ps):,} primes to 10^9, {len(has):,} of them divide some value: 2,000 root pairs checked, {bad_root} wrong; "
          f"2,000 'never divides' checked, {bad_none} wrong", flush=True)
    # (iii) a sieve must not throw away primes
    shallow = gu.Under(32, 10 ** 5)
    assert shallow.a == deep.a
    hits = []
    for f in (shallow, deep):
        f.n0 = 1
        got = []
        for k in range(4):
            f.n0 = 1 + k * (1 << 18)
            ns = f.candidates(1 << 18)
            flags = f.fermat(ns)
            got.append(cp.asnumpy(ns[flags == 1]))
        hits.append(np.concatenate(got))
    same = len(hits[0]) == len(hits[1]) and bool((hits[0] == hits[1]).all())
    ok &= same
    print(f"25A(iii) 309 digits, n up to 1,048,576: {len(hits[0]):,} primes with the sieve to 100,000, {len(hits[1]):,} with the sieve "
          f"to 10^9; identical: {same}", flush=True)
    print("25A", "PASS" if ok else "FAIL")
    return ok


def bench(seconds=10.0):
    rows = []
    for nl, old_bounds in ((8, (0, 10 ** 3, 10 ** 4, 10 ** 5)), (19, (10 ** 3, 10 ** 4, 10 ** 5)),
                           (32, (10 ** 4, 10 ** 5, 10 ** 6)), (104, (10 ** 5, 10 ** 6))):
        best_old = max((gu.Under(nl, bd).run(3, pace=1.0) for bd in old_bounds), key=lambda r: r["primes_per_second"])
        old = gu.Under(nl, best_old["bound"]).run(seconds, pace=1.0)
        best_new = None
        for depth in (10 ** 7, 10 ** 8, 10 ** 9):
            r = DeepUnder(nl, depth).run(3, pace=1.0)
            r["bound"] = depth
            if best_new is None or r["primes_per_second"] > best_new["primes_per_second"]:
                best_new = r
        new = DeepUnder(nl, best_new["bound"]).run(seconds, pace=1.0)
        bad = sum(not gu.py_fermat3(v) for v in new["sample"][:50]) if nl <= 32 else 0
        row = {"digits": old["digits"], "old_primes_per_second": old["primes_per_second"], "old_sieve_to": old["bound"],
               "old_tests_per_second": old["tests_per_second"], "deep_primes_per_second": new["primes_per_second"],
               "deep_sieve_to": best_new["bound"], "deep_tests_per_second": new["tests_per_second"],
               "old_primes_per_1000_tests": 1000 * old["primes"] / old["tests"],
               "deep_primes_per_1000_tests": 1000 * new["primes"] / new["tests"],
               "ratio": new["primes_per_second"] / old["primes_per_second"], "sample_failures": bad}
        rows.append(row)
        print(f"{row['digits']:>5} digits: old sieve to {old['bound']:,}: {old['primes_per_second']:>12,.1f} primes/s "
              f"({row['old_primes_per_1000_tests']:.2f} per 1,000 tests) | deep sieve to {best_new['bound']:,}: "
              f"{new['primes_per_second']:>12,.1f} primes/s ({row['deep_primes_per_1000_tests']:.2f} per 1,000 tests) | "
              f"{row['ratio']:.2f}x", flush=True)
        with open(os.path.join(OUT, "gpu_deep.json"), "w") as fh:
            json.dump({"rows": rows}, fh, indent=2)
    ok = all(r["ratio"] >= 1.3 for r in rows if r["digits"] in (309, 1002))
    with open(os.path.join(OUT, "gpu_deep.json"), "w") as fh:
        json.dump({"rows": rows, "25B": bool(ok)}, fh, indent=2)
    print(f"25B  deep sieve at least 1.3 times faster at 309 and 1,002 digits -> {'PASS' if ok else 'FAIL'}")


def find(digits, count=5):
    nl = max(8, round(digits * math.log2(10) / 32))
    f = DeepUnder(nl, 10 ** 9)
    out = []
    while len(out) < count:
        out += f.run(1.0, pace=1.0)["sample"]
    for v in out[:count]:
        print(f"2^{f.b} - {(1 << f.b) - v}   ({len(str(v))} digits, probable prime)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "bench":
        bench(float(sys.argv[2]) if len(sys.argv) > 2 else 10.0)
    elif cmd == "find":
        find(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 5)
