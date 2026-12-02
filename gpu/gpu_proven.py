"""Round 16, test 24: the proven roof, N(m) = 2^b - 3m*2^a + 1, on the GPU.

b = 32*NL and a = 32*HL with HL = ceil(NL/2), so N - 1 = 2^a * k with k = 2^(b-a) - 3m < 2^a.
Proth's theorem: for such N, if 3^((N-1)/2) = -1 (mod N) then N is prime. N = 2 (mod 3) for every m
(b and a are even), so 3 is a non-residue of every prime N and every prime passes. One test, same
length as a Fermat test, and a pass is a proof.

Arithmetic mod N: 2^b = n*2^a - 1 with n = 3m, so whatever spills past 2^b is folded back with one
small multiplication (added HL limbs up) and one subtraction. n stays below 2^63. Squaring is done a row at a time.
Pass/fail criteria are fixed in TESTS.md.

  python gpu/gpu_proven.py selftest
  python gpu/gpu_proven.py bench [SECONDS]
  python gpu/gpu_proven.py find DIGITS [COUNT]
"""
import json
import math
import os
import sys
import time
import warnings
from multiprocessing import Pool

import numpy as np

warnings.filterwarnings("ignore", message="CUDA path could not be detected")
import cupy as cp  # noqa: E402

import _paths  # noqa: E402
import primetool as pt  # noqa: E402

OUT = pt.OUT
M_MAX = ((1 << 63) - 1) // 3                                  # n = 3m must stay below 2^63

KERNEL = r'''
typedef unsigned int u32;
typedef unsigned long long u64;

// t += v * (n*2^a - 1), because 2^b = n*2^a - 1 (mod N). Returns what spills past the top limb (0 or 1).
__device__ u32 fold(u32* t, u64 v, u64 n) {
    if (!v) return 0u;
    u64 lo = v * n, hi = __umul64hi(v, n);
    u32 w[4] = {(u32)lo, (u32)(lo >> 32), (u32)hi, (u32)(hi >> 32)};
    u64 cy = 0;
    for (int j = 0; j < 4; j++) { u64 s = (u64)t[HL + j] + w[j] + cy; t[HL + j] = (u32)s; cy = s >> 32; }
    for (int j = HL + 4; cy && j < NL; j++) { u64 s = (u64)t[j] + cy; t[j] = (u32)s; cy = s >> 32; }
    u64 d = (u64)t[0] - (u32)v; t[0] = (u32)d; u64 bw = (d >> 32) & 1ULL;
    d = (u64)t[1] - (u32)(v >> 32) - bw; t[1] = (u32)d; bw = (d >> 32) & 1ULL;
    for (int j = 2; bw && j < NL; j++) { d = (u64)t[j] - bw; t[j] = (u32)d; bw = (d >> 32) & 1ULL; }
    return (u32)(cy - bw);                           // a borrow out of the top only happens together with a carry
}

// x = x*x mod N, kept below 2^b: one row at a time from the top, folding the overflow straight away
__device__ void psqr(u32* x, u64 n) {
    u32 t[NL + 2];
    for (int j = 0; j < NL + 2; j++) t[j] = 0;
    for (int i = NL - 1; i >= 0; i--) {
        for (int j = NL + 1; j > 0; j--) t[j] = t[j - 1];
        t[0] = 0;
        u64 cy = 0; u32 xi = x[i];
        for (int j = 0; j < NL; j++) { u64 s = (u64)x[j] * xi + t[j] + cy; t[j] = (u32)s; cy = s >> 32; }
        u64 s = (u64)t[NL] + cy; t[NL] = (u32)s; t[NL + 1] += (u32)(s >> 32);
        u64 over = ((u64)t[NL + 1] << 32) | t[NL];
        t[NL] = 0; t[NL + 1] = 0;
        t[NL] = fold(t, over, n);
    }
    for (int j = 0; j < NL; j++) x[j] = t[j];
    u64 v = t[NL];
    while (v) v = fold(x, v, n);
}

// 1 if 3^((N-1)/2) = -1 (mod N) for N = 2^(32*NL) - 3m*2^(32*HL) + 1, which proves N prime
extern "C" __global__ void proth(const u64* ms, int count, unsigned char* pass) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    u64 n = 3ULL * ms[s];
    u64 klow = 0ULL - n;                             // low 64 bits of k = 2^(b-a) - n; every higher bit is 1
    u32 x[NL];
    for (int j = 0; j < NL; j++) x[j] = 0;
    x[0] = 3;
    for (int bit = 32 * (NL - HL) - 2; bit >= 0; bit--) {          // 3^k
        psqr(x, n);
        u32 on = (bit >= 64) ? 1u : (u32)((klow >> bit) & 1ULL);
        if (on) {
            u64 cy = 0;
            for (int j = 0; j < NL; j++) { u64 t = (u64)x[j] * 3u + cy; x[j] = (u32)t; cy = t >> 32; }
            while (cy) cy = fold(x, cy, n);
        }
    }
    for (int i = 0; i < 32 * HL - 1; i++) psqr(x, n);              // then a - 1 squarings: 3^(k * 2^(a-1))
    int ok = (x[HL] == (u32)klow && x[HL + 1] == (u32)(klow >> 32));          // N - 1 = 2^b - n*2^a
    for (int j = 0; j < HL; j++) if (x[j] != 0u) ok = 0;
    for (int j = HL + 2; j < NL; j++) if (x[j] != 0xFFFFFFFFu) ok = 0;
    pass[s] = (unsigned char)ok;
}

extern "C" __global__ void psieve(const u32* ps, const u32* m0p, const u32* root, int nsp, int count,
        unsigned char* alive) {
    int s = blockIdx.x * blockDim.x + threadIdx.x;
    if (s >= count) return;
    for (int k = 0; k < nsp; k++) {
        if ((m0p[k] + (u32)s) % ps[k] == root[k]) { alive[s] = 0; return; }
    }
    alive[s] = 1;
}
'''
_mods = {}


def kernels(nl):
    if nl not in _mods:
        mod = cp.RawModule(code=KERNEL, options=(f"-DNL={nl}", f"-DHL={(nl + 1) // 2}"))
        _mods[nl] = (mod.get_function("proth"), mod.get_function("psieve"))
    return _mods[nl]


def grid(total, block=128):
    return ((int(total) + block - 1) // block,), (block,)


class Proven:
    def __init__(self, nl, bound=10 ** 4):
        assert nl >= 8
        self.nl, self.hl, self.bound = nl, (nl + 1) // 2, bound
        self.b, self.a = 32 * nl, 32 * self.hl
        self.k_test, self.k_sieve = kernels(nl)
        pr = pt.PRIMES[(pt.PRIMES > 3) & (pt.PRIMES < bound)].tolist() if bound else []
        # N = 0 (mod p) exactly when m = (2^b + 1) / (3 * 2^a) (mod p)
        roots = [(pow(2, self.b, p) + 1) * pow(3 * pow(2, self.a, p), -1, p) % p for p in pr]
        self.ps = np.array(pr, np.uint64)
        self.d_ps = cp.asarray(self.ps.astype(np.uint32))
        self.d_root = cp.asarray(np.array(roots, np.uint32))
        self.batch = int(min(1 << 24, max(1 << 14, 8e9 / max(len(pr), 1))))
        self.chunk = 4096
        self.m0 = 1

    def value(self, m):
        return (1 << self.b) - 3 * m * (1 << self.a) + 1

    def test(self, ms):
        out = cp.zeros(len(ms), cp.uint8)
        lo = 0
        while lo < len(ms):
            part = ms[lo:lo + self.chunk]
            t0 = time.perf_counter()
            self.k_test(*grid(len(part)), (part, np.int32(len(part)), out[lo:lo + len(part)]))
            cp.cuda.Device(0).synchronize()
            dt = time.perf_counter() - t0
            lo += len(part)
            if len(part) == self.chunk:
                self.chunk = int(min(1 << 22, max(1024, self.chunk * 0.3 / max(dt, 1e-4))))
        return out

    def candidates(self, s):
        if len(self.ps):
            alive = cp.empty(s, cp.uint8)
            m0p = cp.asarray(np.array([self.m0 % p for p in self.ps.tolist()], np.uint32))
            self.k_sieve(*grid(s), (self.d_ps, m0p, self.d_root, np.int32(len(self.ps)), np.int32(s), alive))
            return cp.nonzero(alive)[0].astype(cp.uint64) + np.uint64(self.m0)
        return cp.arange(self.m0, self.m0 + s, dtype=cp.uint64)

    def step(self):
        s = self.batch
        if self.m0 + s >= M_MAX:
            raise RuntimeError("ran out of m; use a larger size")
        ms = self.candidates(s)
        self.m0 += s
        flags = self.test(ms)
        return [self.value(int(x)) for x in cp.asnumpy(ms[flags == 1][:400]).tolist()], int((flags == 1).sum()), len(ms)

    def run(self, seconds):
        t0 = time.perf_counter()
        primes = tests = 0
        sample = []
        while time.perf_counter() - t0 < seconds:
            hits, count, n = self.step()
            primes += count
            tests += n
            if len(sample) < 300:
                sample += hits[:300 - len(sample)]
        secs = time.perf_counter() - t0
        return {"primes": primes, "tests": tests, "seconds": secs, "primes_per_second": primes / secs,
                "tests_per_second": tests / secs, "bound": self.bound, "digits": len(str(self.value(1))),
                "sample": sample}


def py_proth(v):
    return pow(3, (v - 1) // 2, v) == v - 1


def pari_proof(v):
    from cypari import pari
    return bool(pari(f"isprime({v})"))


def selftest(samples=20000):
    ok = True
    for nl in (8, 12, 32):
        f = Proven(nl, bound=0)
        got = cp.asnumpy(f.test(cp.arange(1, samples + 1, dtype=cp.uint64))).astype(bool)
        with Pool() as pool:
            ref = np.array(pool.map(py_proth, [f.value(m) for m in range(1, samples + 1)], chunksize=200))
        bad = int((got != ref).sum())
        h = Proven(nl, bound=10 ** 4)
        h.batch = samples
        sieved, _, _ = h.step()
        plain = [f.value(i + 1) for i, v in enumerate(ref.tolist()) if v]
        same = sieved == plain[:400]
        base = (1 << 61) // 3                                 # the same check with n = 3m close to 2^61
        big = cp.asnumpy(f.test(cp.arange(base, base + 5000, dtype=cp.uint64))).astype(bool)
        with Pool() as pool:
            ref2 = np.array(pool.map(py_proth, [f.value(base + i) for i in range(5000)], chunksize=200))
        bad2 = int((big != ref2).sum())
        good = bad == 0 and same and bad2 == 0
        ok &= good
        print(f"{len(str(f.value(1)))} digits ({32 * nl}-bit): {samples - bad:,} of {samples:,} verdicts agree with "
              f"Python ({int(ref.sum()):,} passed); large n: {5000 - bad2:,} of 5,000 agree ({int(ref2.sum())} passed); "
              f"sieved = unsieved: {same} -> {'ok' if good else 'MISMATCH'}", flush=True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def tuned(make, seconds):
    best = None
    for bound in (0, 10 ** 3, 10 ** 4, 10 ** 5):
        r = make(bound).run(2.5)
        if best is None or r["primes_per_second"] > best["primes_per_second"]:
            best = r
    return make(best["bound"]).run(seconds)


def bench(seconds=8.0):
    import gpu_under as gu
    rows = []
    for nl in (8, 11, 19, 32):
        r = tuned(lambda b: Proven(nl, b), seconds)
        q = tuned(lambda b: gu.Under(nl, b), seconds)
        with Pool(10) as pool:
            proofs = pool.map(pari_proof, r["sample"], chunksize=5)
        row = {"digits": r["digits"], "proven_primes_per_second": r["primes_per_second"],
               "proven_tests_per_second": r["tests_per_second"], "proven_sieve_to": r["bound"],
               "roof_primes_per_second": q["primes_per_second"], "roof_tests_per_second": q["tests_per_second"],
               "roof_sieve_to": q["bound"], "ratio": r["primes_per_second"] / q["primes_per_second"],
               "tests_ratio": r["tests_per_second"] / q["tests_per_second"],
               "proofs_checked": len(proofs), "proofs_failed": len(proofs) - sum(proofs)}
        rows.append(row)
        print(f"{r['digits']:>3} digits: proven roof {r['primes_per_second']:>12,.0f} primes/s (sieve to {r['bound']:,}, "
              f"{r['tests_per_second']:,.0f} tests/s) | roof {q['primes_per_second']:>12,.0f} primes/s "
              f"({q['tests_per_second']:,.0f} tests/s) | {row['ratio']:.2f}x | PARI proved {sum(proofs)} of {len(proofs)}",
              flush=True)
    ok = all(r["ratio"] >= 0.8 for r in rows) and all(r["proofs_failed"] == 0 for r in rows)
    with open(os.path.join(OUT, "gpu_proven.json"), "w") as fh:
        json.dump({"rows": rows, "24B": bool(ok)}, fh, indent=2)
    print(f"24B  proven roof at least 0.8 of the roof formula's rate at every size -> {'PASS' if ok else 'FAIL'}")


def find(digits, count=5):
    nl = max(6, round(digits * math.log2(10) / 32))
    f = Proven(nl, 10 ** 4)
    out = []
    while len(out) < count:
        out += f.step()[0]
    for v in out[:count]:
        m = ((1 << f.b) + 1 - v) // (3 << f.a)
        print(f"2^{f.b} - {3 * m}*2^{f.a} + 1   ({len(str(v))} digits, proven prime by Proth's theorem)")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    if cmd == "selftest":
        selftest()
    elif cmd == "bench":
        bench(float(sys.argv[2]) if len(sys.argv) > 2 else 8.0)
    elif cmd == "find":
        find(int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 5)
